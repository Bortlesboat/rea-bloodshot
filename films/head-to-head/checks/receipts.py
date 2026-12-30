"""Build or verify the small, media-free evidence package for The Jump Test."""
import argparse
import csv
import json
import math
import re
import runpy
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
# This first experiment completed on the pin in effect at its launch.
# Later trials use the current pin. Never combine the two timing series.
ARCHIVE = {"049ab2fb9a0ec6d42dfe292842b1330227986070": "bff3b01c24acaa8564f964c62149c5c6db4de633"}
CHECK = runpy.run_path(str(ROOT / "tests/paired_summary.py"))
need, digest, save = [CHECK[k] for k in ("need", "digest", "save")]


def read(file):
    return json.loads(file.read_text())


def build(a):
    folder = a.directory
    folder.mkdir(parents=True, exist_ok=False)
    for key in ("comparison", "runs", "motion"):
        obj = read(a.film / f"{key}.json")
        need(not re.search(r"/(home|tmp|Users|mnt)/", json.dumps(obj)), "unexpected private path")
        save(folder / f"{key}.json", obj)
    for name in "video", "cels":
        values = read(a.film / f"{name}-frames.json")
        need([item["frame"] for item in values] == list(range(766)), "missing per-frame data")
        if name == "video":
            stock = values
        else:
            cels = values
    with (folder / "frames.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("frame", "stock_mae", "cels_mae", "stock_ssim_yuv", "cels_ssim_yuv"))
        for i, (v, b) in enumerate(zip(stock, cels, strict=True)):
            writer.writerow((i, v["mae"], b["mae"], v["ssim_yuv"], b["ssim_yuv"]))
    controls = {}
    for tool in "bloodshot", "video":
        raw = a.diagnostics / ("diag-" + tool)
        job = read(raw / "receipt.json")
        CHECK["check_drawing"](raw, job, 766)
        need(digest(raw / job["picture"]) == job["picture_sha256"], "wrong control movie")
        controls[tool] = job
    need(not re.search(r"/(home|tmp|Users|mnt)/", json.dumps(controls)), "unexpected private path")
    save(folder / "control.json", controls)


def close(a, b, why):
    need(math.isclose(a, b, rel_tol=0, abs_tol=1e-8), why)


def verify(folder):
    table = read(folder / "comparison.json")
    records = read(folder / "runs.json")
    control = read(folder / "control.json")
    need(set(records) == set(CHECK["schedule"](False, "cels")), "exactly 11 receipts required")
    need(CHECK["validate"](records, table["input_sha256"], False, "cels") is False, "routing changed")
    anchor = records["auto-video"]
    for key in "cpus", "cpu_model", "engine", "harness":
        need(anchor[key] == table[key], f"environment changed {key}")
    need(table["ffmpeg_sha256"] == anchor["ffmpeg"] and table["stock"] == anchor["revision"], "wrong versions")
    pin = ARCHIVE.get(anchor["harness"], (ROOT / "scripts/BLOODSHOT_REV").read_text().strip())
    need(table["engine"] == pin, "wrong engine pin")
    with (folder / "frames.csv").open() as file:
        frames = list(csv.DictReader(file))
    need([int(x["frame"]) for x in frames] == list(range(766)), "expected 766 comparisons")
    for name, column in (("video", "stock"), ("cels", "cels")):
        measured = [records[f"{name}-{k}"] for k in range(1, 5)]
        m = table["runs"][name]
        first = measured[0]
        need(m["revision"] == first["revision"] and m["sha256"] == first["picture_sha256"] and
             m["bytes"] == first["bytes"], "mismatched preview")
        need(m["times"] == [t["elapsed_s"] for t in measured], "wrong time series")
        need(m["peak_rss_kib"] == max(t["max_rss_kib"] for t in measured), "incorrect RSS")
        close(m["median_s"], statistics.median(m["times"]), "incorrect wall time")
        for j, stage in enumerate(("fit_s", "draw_s")):
            close(m[stage], statistics.median(r["steps"][j]["elapsed_s"] for r in measured), "stage median")
        for metric, field in (("ssim", "ssim_yuv"), ("mae", "mae")):
            data = [float(f[f"{column}_{field}"]) for f in frames]
            need(all(0 <= x <= (1 if metric == "ssim" else 255) for x in data), "invalid score")
            close(m[metric], statistics.mean(data), "wrong average")
    old, new = (table["runs"][k] for k in ("video", "cels"))
    close(table["speed_ratio"], old["median_s"] / new["median_s"], "wrong speedup")
    close(table["seconds_saved"], old["median_s"] - new["median_s"], "wrong seconds")
    close(table["elapsed_drop_pct"], (1 - new["median_s"] / old["median_s"]) * 100, "wrong time saved")
    close(table["mean_bgra_error_drop_pct"], (1 - new["mae"] / old["mae"]) * 100, "wrong error drop")
    evidence = records["cels-1"]["evidence"]
    need(evidence["edits"] == 0 and evidence["frames"] == 766 and evidence["mode"] == "cels", "wrong cel mode")
    close(table["held_tile_pct_after_first"], (1 - (evidence["updates"] - 8160) / (765 * 8160)) * 100,
          "held tiles")
    jump = table["jump"]
    need(jump["window"] == [159, 248] and jump["roi_xywh"] == [768, 96, 864, 1440] and
         jump["order"] == ["source", "video", "cels"], "jump definition")
    motion = read(folder / "motion.json")
    for k, name in enumerate(jump["order"]):
        track = motion[name]
        want = table["input_sha256"] if name == "source" else table["runs"][name]["sha256"]
        need(track["sha256"] == want, "wrong movement movie")
        need(len(track["changed_pixels"]) == 89 and len(track["sum_abs_luma_difference"]) == 90, "short window")
        counts = [[int(row[j] * 400 >= 864 * 1440) for row in track["changed_pixels"]] for j in range(3)]
        need([sum(c) for c in counts] == jump["sensitivity_at_8_12_20"][name], "threshold count changed")
        if k == 0:
            truth = counts[1]
        hits = sum(a*b for a, b in zip(truth, counts[1], strict=True))
        need(hits == jump["matched_transitions"][k] and sum(counts[1]) - hits == jump["additional"][k],
             "motion result changed")
        close(sum(track["sum_abs_luma_difference"]) / (90 * 864 * 1440),
              jump["mean_abs_luma_error"][name], "wrong regional error")
    need(set(control) == {"video", "bloodshot"}, "missing control run")
    for side, entry in control.items():
        need(entry["tool"] == side and entry["clean"] and entry["status"] == "complete" and not entry["code_label"],
             "invalid control run")
        for field in ("cpu_model", "cpus", "engine", "ffmpeg", "input_sha256"):
            need(entry[field] == anchor[field], f"different control {field}")
        need([s["stage"] for s in entry["steps"]] == ["decompose", "code-remake"], "incorrect control stages")
        for step in entry["steps"]:
            need(step["argv"] == CHECK["expected_command"](side, step["stage"]) and step["exit"] == 0,
                 "control command changed")
        close(sum(s["elapsed_s"] for s in entry["steps"]), entry["elapsed_s"], "incorrect control total")
    need(control["video"]["picture_sha256"] == old["sha256"], "different stock output in control")
    print("PASS  Four timed pairs, two warm-ups, automatic pilot, two control jobs and 766 frame scores per tool")
    print(f"Median {old['median_s']:.3f}s vs {new['median_s']:.3f}s, {table['speed_ratio']:.3f}x speed ratio")
    print("Matched changes", jump["matched_transitions"], "additional", jump["additional"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    evidence = HERE.parent / "evidence"
    default = evidence if (evidence / "comparison.json").exists() else evidence / "first"
    parser.add_argument("directory", nargs="?", type=Path, default=default)
    parser.add_argument("--film", type=Path)
    parser.add_argument("--diagnostics", type=Path)
    args = parser.parse_args()
    if args.film or args.diagnostics:
        if not args.film or not args.diagnostics:
            parser.error("provide both evidence inputs")
        build(args)
    verify(args.directory)
    archive = args.directory / "first"
    if archive.exists():
        verify(archive)
        old = read(archive / "comparison.json")
        new = read(args.directory / "comparison.json")
        need(old["harness"] in ARCHIVE and new["harness"] != old["harness"], "wrong experiment order")
        for key in "cpus", "cpu_model", "ffmpeg_sha256", "input_sha256", "stock":
            need(old[key] == new[key], f"replication changed {key}")
        for key in "video", "cels":
            need(old["runs"][key]["sha256"] == new["runs"][key]["sha256"], f"changed {key} output")
        need((archive / "frames.csv").read_bytes() == (args.directory / "frames.csv").read_bytes(),
             "different frame measurements")
        print("PASS  Both revisions produced identical first renders and per-frame scores")
