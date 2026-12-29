"""Rebuild the published comparison from command receipts and per-frame scores."""
import json
from pathlib import Path
from statistics import median
import runpy

HERE = Path(__file__).resolve().parent
PROOF = runpy.run_path(str(HERE / "check_pair.py"))
fixed = PROOF["reader"]["fixed"]
need = PROOF["need"]
FILES = HERE.parent / "measurements"
CASES = (
    ("transit", "Transit", 640, 360),
    ("seed-hd", "Seed HD", 1920, 1080),
    ("seed-4k", "Seed 4K", 3840, 2160),
)


def wins(rows, metric, higher=False):
    a, b = 0, 0
    for left, right in rows:
        x, y = left[metric], right[metric]
        a += x < y
        b += x > y
    return (b, a) if higher else (a, b)


def tables():
    measures = [
        "| Input | Drawing | Time to MP4 | Range | Peak RSS | BGRA error | YUV SSIM | Worst frame |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    counts = [
        "| Input | Lower error A / B | Higher SSIM A / B | Drawing size A / B | Source keys in B |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    by_step = [
        "| Input | A import | B import | A drawing and export | B replay and export |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    approved = (HERE.parent / "inputs.sha256").read_text().splitlines()
    environment = set()
    for key, title, width, height in CASES:
        path = FILES / (key + ".json")
        data = json.loads(path.read_text())
        f, runs, frames = (data[k] for k in ("film", "runs", "frames"))
        need(not f["rehearsal"] and not f["assisted"] and
             (f["width"], f["height"], f["frames"], f["rate"]) == (width, height, 96, "24"),
             key + " has the wrong input or route")
        need(all(stage["schema"] == "paired.v3" for stage in runs.values()), "expected command receipts")
        PROOF["check_receipts"](f, runs, frames)
        environment.add(tuple(runs["auto-video"][k] for k in
                              ("cpus", "cpu_model", "engine", "packages", "ffmpeg", "rea_binary")))
        if key.startswith("seed-"):
            source = title.replace(" ", "-") + ".mp4"
            need(f["input_sha256"] + "  " + source in approved, "unknown source " + title)
        for tool, name in zip(PROOF["sides"], ("Rea Video", "Rea for Bloodshot")):
            m = f[tool]
            t = m["times"]
            need(m["exact_after_encode"] == 0, key + " changed its exact-frame count")
            measures.append(
                f"| [{title}](measurements/{path.name}) | {name} | {fixed(m['median_s'])} s | "
                f"{fixed(min(t))}–{fixed(max(t))} s | {m['peak_rss_kib'] / 1024:.1f} MiB | "
                f"{fixed(m['mae'])} | {m['ssim']:.4f} | {m['worst_frame']} |"
            )
        stages = []
        for index, command in enumerate(("decompose", "code-remake")):
            for side in PROOF["sides"]:
                phase = [runs[f"{side}-{i}"]["steps"] for i in range(1, 5)]
                need(all(len(p) == 2 and p[index]["stage"] == command for p in phase), "unexpected stage")
                stages.append(fixed(median(p[index]["elapsed_s"] for p in phase)) + " s")
        by_step.append("| " + title + " | " + " | ".join(stages) + " |")
        a, b = f["video"], f["bloodshot"]
        rows = list(zip(frames["video"], frames["bloodshot"]))
        fewer = wins(rows, "mae")
        higher = wins(rows, "ssim_yuv", higher=True)
        counts.append(
            f"| {title} | {fewer[0]} / {fewer[1]} | {higher[0]} / {higher[1]} | "
            f"{a['bytes']:,} / {b['bytes']:,} B | {len(b['evidence']['anchors'])} |"
        )
    need(len(environment) == 1, "CPU selection or installed tools changed between sources")
    return tuple("\n".join(section) for section in (measures, counts, by_step))



def preview_table():
    """The optional import preview skips the checked replay. Keep this trial separate."""
    from math import isfinite
    import re

    runs = json.loads((FILES / "preview.json").read_text())
    need(runs["blood"] == "0.0.26" and runs["src_tree"] == "4796db8ab1bf97d835afb704a5cdf61f85e9474a"
         and runs["rea_binary"] == "d26b495818d1beeee12f52b7f9d1736dc8d66ef95e24019425c1b63f21f01eef",
         "unexpected preview build")
    lines = [
        "| Input | Import and checked replay | During import | Same MP4 |",
        "| --- | ---: | ---: | ---: |",
    ]
    order = [(i, mode) for i in range(5) for mode in
             (("direct", "replay") if i in (2, 4) else ("replay", "direct"))]
    last = 0
    for key, title, *_ in CASES:
        record = json.loads((FILES / (key + ".json")).read_text())["runs"]["bloodshot-1"]
        need(all(runs[k] == record[r] for k, r in (
            ("processor", "cpu_model"), ("cpus", "cpus"), ("ffmpeg", "ffmpeg"), ("bloodshot", "engine")
        )), "different host or renderer in " + key)
        seq = runs[key]
        need([(q["trial"], q["mode"]) for q in seq] == order, "preview order differs in " + key)
        totals = {"direct": [], "replay": []}
        for q in seq:
            need(q["drawing_sha256"] == record["picture_sha256"] and
                 q["source_sha256"] == record["input_sha256"], "changed preview or input in " + key)
            for h in ("scene_sha256", "measurements_sha256"):
                need(q[h] == seq[0][h] and re.fullmatch("[0-9a-f]{64}", q[h]), "changed " + h)
            steps = q["steps"]
            stages = ["decompose"] + (["code-remake"] if q["mode"] == "replay" else [])
            need([s["stage"] for s in steps] == stages and
                 all(s["exit"] == 0 and s["peak_rss_kib"] > 0 and
                     isfinite(s["elapsed_s"]) and s["elapsed_s"] > 0 for s in steps),
                 "wrong preview command or failed step")
            elapsed = sum(s["elapsed_s"] for s in steps)
            start, end = int(q["begin_ns"]), int(q["end_ns"])
            need(last <= start < end and elapsed <= (end - start) / 1e9 + .025, "overlapping or invalid preview run")
            last = end
            if q["trial"]:
                totals[q["mode"]].append(elapsed)

        def show(times):
            return f"{fixed(median(times))} s ({fixed(min(times))}–{fixed(max(times))})"

        lines.append(f"| {title} | {show(totals['replay'])} | {show(totals['direct'])} | 8/8 |")
    return "\n".join(lines)


if __name__ == "__main__":
    report = (HERE.parent / "results.md").read_text()
    for expected in tables():
        need(report.count("\n" + expected + "\n") == 1, "results.md differs from the measurements\n" + expected)
    print("PASS  three recording sets, 24 timed runs and 576 frame measurements match results.md")
    need(report.count("\n" + preview_table() + "\n") == 1, "preview table differs from the run receipts")
    print("PASS  six preview warmups and 24 timed exports match the recorded drawings")
