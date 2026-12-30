"""Independent paired benchmark checks. No network or third-party imports."""
import argparse
import hashlib
import json
import math
import re
import shutil
import statistics
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Public default used by existing film checkers through runpy.
SIDES = ("video", "bloodshot")
PICTURES = {"video": "take/code/remake.mp4", "bloodshot": "project/drawing.mp4", "cels": "project/drawing.mp4"}


def need(test, why):
    if not test:
        raise ValueError(why)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def output(*args):
    return subprocess.check_output(args, text=True)


def schedule(draft, candidate="bloodshot"):
    sides = (SIDES[0], candidate)
    rows = ["auto-video"]
    if not draft:
        rows.extend("warm-" + side for side in sides)
    for i in range(1, 2 if draft else 5):
        rows.extend(f"{side}-{i}" for side in (sides if i % 2 else sides[::-1]))
    return rows


def expected_command(side, stage):
    """Independent contract for the invocations advertised by the comparison."""
    if side == "video":
        cli = ("uv run --no-project --no-config --offline --python <tool>/.venv/bin/python "
               "python -IB -m rea_video --lang en")
        flags = {
            "decompose": ("<input> -o <run>/take --no-vlm --no-whole --no-survey --no-moments "
                          "--no-ocr --no-packaging --no-stems --no-asr --no-speakers"),
            "correct": "<run>/take --shots all --label code_render",
            "code-remake": "<run>/take --reset --no-compare",
        }
    elif side == "cels":
        cli = "<tool>/rea"
        flags = {
            "cels": "<input> -o <run>/take",
            "draw-cels": "<run>/take -o <run>/project",
        }
    else:
        cli = "<tool>/rea"
        flags = {
            "decompose": "<input> --measure-only --bgra -o <run>/take",
            "code-remake": "<run>/take -o <run>/project --preview",
        }
    return (cli + " " + stage + " " + flags[stage]).split()


def fixed(x):
    # GNU time records hundredths. The median can be a half-hundredth.
    # Allow for binary addition at that boundary in every display.
    return f"{math.floor(x * 100 + 0.500000001) / 100:.2f}"


def validate(records, sha, draft, candidate="bloodshot"):
    """Reject partial runs, unequal setups, edited timings and interleaved jobs."""
    baseline = records["auto-video"]
    reference = (ROOT / "tests/REA_VIDEO_REV").read_text().strip()
    need(baseline["revision"] == reference, "unexpected Rea Video revision")
    assist = baseline["status"] == "declined"
    last = 0
    need(candidate in ("bloodshot", "cels"), "unknown comparison")
    if candidate == "cels":
        need(not assist and baseline["schema"] == "paired.v3", "cel comparison requires both automatic routes")
    for name in schedule(draft, candidate):
        r = records[name]
        side = candidate if candidate in name else "video"
        declined = assist and name == "auto-video"
        routed = assist and side == "video" and not declined
        need(r["schema"] == baseline["schema"] and r["schema"] in ("paired.v2", "paired.v3")
             and r["tool"] == side, f"{name} has the wrong tool or schema")
        need(r["clean"] is True or draft, f"{name} has uncommitted changes")
        need(r["status"] == ("declined" if declined else "complete"), f"{name} incomplete")
        need(r["input_sha256"] == sha and r["code_label"] is routed, f"{name} input or route changed")
        for k in ("cpus", "cpu_model", "harness", "engine", "ffmpeg", "rea_binary"):
            need(bool(r[k]) and r[k] == baseline[k], f"{name} changed {k}")
        for k in ("harness", "engine", "revision", "ffmpeg", "rea_binary"):
            need(re.fullmatch(r"[0-9a-f]{%d}" % (64 if k in ("ffmpeg", "rea_binary") else 40), r[k]),
                 f"{name} invalid {k}")
        if side == "video":
            need(r["revision"] == baseline["revision"] and r["packages"] == baseline["packages"]
                 and re.fullmatch("[0-9a-f]{64}", r["packages"]), f"{name} reference setup changed")
            need(r["evidence"]["labels"] == baseline["evidence"]["labels"], f"{name} different initial labels")
        else:
            need(r["revision"] == r["harness"], f"{name} wrong harness")
        start, end = int(r["begin_ns"]), int(r["end_ns"])
        need(last <= start < end, f"{name} overlapping or out of order")
        last = end
        order = ["decompose"] + (["correct"] if routed else []) + ["code-remake"]
        if side == "cels":
            order = ["cels", "draw-cels"]
        steps = r["steps"]
        need([s["stage"] for s in steps] == order, f"{name} wrong stages")
        for s in steps:
            if r["schema"] == "paired.v3":
                need(s.get("argv") == expected_command(side, s["stage"]), f"{name} command changed")
            need(s["exit"] == int(declined and s["stage"] == "code-remake"), f"{name} stage failed")
            need(all(math.isfinite(s[k]) and s[k] >= 0 for k in ("elapsed_s", "user_s", "sys_s"))
                 and s["max_rss_kib"] > 0, f"{name} invalid process measurements")
        elapsed = sum(s["elapsed_s"] for s in steps)
        need(0 < elapsed <= (end - start) / 1e9 + 0.05 and abs(elapsed - r["elapsed_s"]) < 1e-6
             and r["max_rss_kib"] == max(s["max_rss_kib"] for s in steps), f"{name} totals changed")
        if declined:
            need(r["bytes"] == 0 and not r["picture"] and not r["picture_sha256"], "declined render has media")
        else:
            need(r["picture"] == PICTURES[side] and r["bytes"] > 0, f"{name} unexpected picture")
            first = records[side + "-1"]
            for field in ("picture_sha256", "evidence", "bytes"):
                need(r[field] == first[field], f"{name} differs from first delivery in {field}")
    return assist


def video_clock(file):
    data = json.loads(output(
        "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-show_frames", "-show_entries",
        "stream=codec_type,codec_name,pix_fmt,width,height,sample_aspect_ratio,time_base,duration_ts,"
        "color_primaries,color_transfer,color_space,color_range:frame=pts,duration", "-of", "json", "-i", file))
    need(len(data["streams"]) == 1, f"{file.name} expects one silent video stream")
    s = data["streams"][0]
    need(s["codec_type"] == "video" and s["codec_name"] == "h264" and s["pix_fmt"] == "yuv420p"
         and s.get("sample_aspect_ratio", "1:1") == "1:1", f"{file.name} format changed")
    f = data["frames"]
    need(f and f[0]["duration"] > 0, "empty movie or missing exposure")
    step = f[0]["duration"]
    need(all(row["duration"] == step and row["pts"] - f[0]["pts"] == i * step
             for i, row in enumerate(f)) and s["duration_ts"] == len(f) * step, f"{file.name} unequal exposures")
    return (s["width"], s["height"], len(f), str(1 / (Fraction(s["time_base"]) * step))), data


def scores(folder, side, source, candidate, n):
    # The command reads both MP4 files at full resolution. FFmpeg also
    # measures every native YUV420 frame independently, without RGB sampling.
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        d = Path(temp, "compared")
        subprocess.run([ROOT / "rea", "compare", source, candidate, "-o", d],
                       stdout=subprocess.DEVNULL, check=True)
        v = json.loads((d / "comparison.json").read_text())["verdict"]
        frames = json.loads((d / "frames.json").read_text())
    need(v["frame_count"] == v["candidate_frames"] == len(frames) == n and v["dimensions_match"] and
         v["aspect_matches"] and v["duration_matches"] and v["timing_errors"] == 0, f"{side} lost sync")
    raw = output("ffmpeg", "-v", "error", "-xerror", "-nostdin", "-i", source, "-i", candidate,
                 "-filter_complex", "[0:v]setpts=PTS-STARTPTS[x];[1:v]setpts=PTS-STARTPTS[y];"
                 "[x][y]ssim=stats_file=-", "-f", "null", "-")
    result = re.findall(r"^n:(\d+) .*?All:([0-9.\-]+)", raw, re.MULTILINE)
    need(len(result) == n, "missing SSIM frames")
    for i, ((k, score), frame) in enumerate(zip(result, frames, strict=True)):
        value = float(score)
        need(int(k) == i + 1 and frame["frame"] == i and -1 <= value <= 1 and
             0 <= frame["mae"] <= 255, f"{side} missing or invalid sample")
        frame["ssim_yuv"] = value
    save(folder / (side + "-frames.json"), frames)
    return {"mae": statistics.mean(q["mae"] for q in frames),
            "ssim": statistics.mean(q["ssim_yuv"] for q in frames),
            "exact_after_encode": v["matched_frames"], "color_matches": v["color_matches"],
            "worst_frame": max(frames, key=lambda q: q["mae"])["frame"],
            "errors": [q["mae"] for q in frames]}


def check_drawing(base, r, frames):
    """Recount source imagery and motion from the projects before scoring."""
    def read(name):
        return json.loads((base / name).read_text())

    evidence = r["evidence"]
    if r["tool"] == "cels":
        project = base / "take"
        need(sorted(x.name for x in project.iterdir()) == ["fills.bin", "sheet.json"] and
             all(x.is_file() and not x.is_symlink() for x in project.iterdir()), "unexpected cel inputs")
        sheet = read("take/sheet.json")
        geometry = project / "fills.bin"
        need(sheet["schema"] == "rea.cels.1" and sheet["exposures"] == [1] * frames and
             len(sheet["clock"]["pts"]) == frames and sheet["inks"] == [], "modified cel sheet")
        need(evidence == read("project/quality.json") and evidence["mode"] == "cels" and
             evidence["source_sha256"] == sheet["source_sha256"] == r["input_sha256"] and
             evidence["geometry_sha256"] == sheet["geometry_sha256"] == digest(geometry) and
             evidence["bytes"] == geometry.stat().st_size and evidence["frames"] == frames and
             evidence["edits"] == 0 and evidence["fills"] >= evidence["updates"] > 0, "invalid cel evidence")
        return
    breakdown = read("take/breakdown.json")
    if r["tool"] == "video":
        original = [s["base"]["label"] for s in read("initial.json")["shots"]]
        expected = ["code_render"] * len(original) if r["code_label"] else original
        need(evidence["shots"] == len(original) and evidence["labels"] == original,
             "initial labels disagree with the import")
        need(expected == [s["base"]["label"] for s in breakdown["shots"]], "unrecorded route change")
        if r["status"] != "declined":
            spec = read("take/code/spec.json")
            need(evidence["size"] == spec["size"] and evidence["draw"] == [s["draw"] for s in spec["scenes"]],
                 "draw operations disagree with the project")
        return

    scene = read("take/scene.json")
    poses, keys = scene["poses"], scene["plates"]
    pictures = breakdown["frames"]
    need(len(poses) == len(pictures) == frames and breakdown["source_sha256"] == r["input_sha256"]
         and breakdown["measure_only"] is True, "wrong drawing source or frame count")
    need(all(p["plate"] is None or 0 <= p["plate"] < len(keys) for p in poses), "invalid key index")
    counts = {
        "shots": len(scene["cuts"]),
        "anchors": keys,
        "shapes": sum(p["drawing"] is not None for p in poses),
        "tracked": sum(p["motion"]["inliers"] > 0 for p in poses),
        "locked": sum(p["motion"].get("lock_border", False) for p in poses),
        "from_next": sum(p["plate"] is not None and keys[p["plate"]] > i for i, p in enumerate(poses)),
        "mesh": sum(bool(p["pins16"]) for p in poses),
        "holds_on_change": sum(a["base_sha256"] == b["base_sha256"] and a["source_sha256"] != b["source_sha256"]
                               for a, b in zip(pictures, pictures[1:])),
        "base_matches": sum(p["base_sha256"] == p["source_sha256"] for p in pictures),
        "verified": read("project/quality.json")["verified_base_frames"],
    }
    if r["schema"] == "paired.v2":
        for key in ("locked", "from_next"):
            if key not in evidence:
                counts.pop(key)
    need(counts == evidence, "drawing evidence disagrees with the measured project")
    need(all(not p["motion"].get("lock_border") or (p["motion"]["inliers"] > 0 and not p["pins16"])
             for p in poses), "invalid camera and mesh combination")


def summarize(source, runs, dest, draft, candidate="bloodshot"):
    need(not dest.exists() and not dest.is_symlink(), "use a new output directory")
    names = schedule(draft, candidate)
    records = {k: json.loads((runs / k / "receipt.json").read_text()) for k in names}
    sha = digest(source)
    assist = validate(records, sha, draft, candidate)
    auto = records["auto-video"]
    need(digest(Path(shutil.which("ffmpeg"))) == auto["ffmpeg"], "codec binary differs")
    need(digest(ROOT / "target/rea") == auto["rea_binary"], "measurement binary differs")
    clock, src_info = video_clock(source)
    width, height, n, fps = clock
    clocks = {"source": src_info}
    for name, r in records.items():
        base = runs / name
        timing = [json.loads(line) for line in (base / "stages.jsonl").read_text().splitlines()]
        need(timing == r["steps"], f"{name} stage log changed")
        for step in timing:
            timestamp = json.loads((base / "logs" / (step["stage"] + ".time")).read_text())
            if r["schema"] == "paired.v3":
                timestamp["argv"] = json.loads((base / "logs" / (step["stage"] + ".argv.json")).read_text())
            need({**timestamp, "stage": step["stage"]} == step, f"{name} process record changed")
        need(json.loads((base / "evidence.json").read_text()) == r["evidence"], f"{name} altered evidence")
        check_drawing(base, r, n)
        if r["status"] == "declined":
            need(not (base / PICTURES["video"]).exists(), "unexpected automatic movie")
            continue
        movie = base / r["picture"]
        need(not movie.is_symlink() and movie.stat().st_size == r["bytes"] and
             digest(movie) == r["picture_sha256"], f"{name} changed bytes")
        if r["tool"] == "bloodshot":
            need(r["evidence"]["verified"] == n, "missing native drawing hashes")
        # All attempts on each side must be byte identical. Probe once per unique output.
        if r["tool"] not in clocks:
            other, info = video_clock(movie)
            need(other == clock, f"{name} expected {clock} got {other}")
            clocks[r["tool"]] = info
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        stage = Path(temp, "pair")
        stage.mkdir()
        original = stage / "source.mp4"
        shutil.copyfile(source, original)
        need(digest(original) == sha, "source changed during staging")
        summary = {"schema": "two-renders.v1", "rehearsal": draft, "input_sha256": sha, "assisted": assist,
                   "width": width, "height": height, "frames": n, "rate": fps, "cpus": auto["cpus"],
                   "cpu_model": auto["cpu_model"], "runs": 1 if draft else 4, "engine": auto["engine"],
                   "labels": auto["evidence"]["labels"]}
        if candidate == "cels":
            summary["schema"] = "rea.cel-pair.v1"
        for side in (SIDES[0], candidate):
            first = records[side + "-1"]
            movie = stage / (side + ".mp4")
            shutil.copyfile(runs / (side + "-1") / first["picture"], movie)
            need(digest(movie) == first["picture_sha256"], f"{side} changed during staging")
            attempts = [records[side + "-" + str(i + 1)] for i in range(summary["runs"])]
            times = [r["elapsed_s"] for r in attempts]
            summary[side] = {
                "revision": first["revision"], "sha256": first["picture_sha256"], "bytes": first["bytes"],
                "evidence": first["evidence"], "times": times, "median_s": statistics.median(times),
                "fit_s": statistics.median(r["steps"][0]["elapsed_s"] for r in attempts),
                "draw_s": statistics.median(r["steps"][-1]["elapsed_s"] for r in attempts),
                "peak_rss_kib": max(r["max_rss_kib"] for r in attempts),
                **scores(stage, side, original, movie, n)}
        save(stage / "film.json", summary)
        save(stage / "runs.json", records)
        save(stage / "clocks.json", clocks)
        (stage / "SHA256SUMS").write_text("".join(f"{digest(f)}  {f.name}\n" for f in sorted(stage.iterdir())))
        stage.rename(dest)
    for side in (SIDES[0], candidate):
        s = summary[side]
        print(f"{side:10}  {fixed(s['median_s']):>6} s   mean BGRA error {s['mae']:.4f}   YUV SSIM {s['ssim']:.5f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("runs", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rehearsal", action="store_true", help="allow one unclean pilot, clearly labeled")
    parser.add_argument("--cels", action="store_true", help="verify the automatic flat-animation comparison")
    opts = parser.parse_args()
    try:
        summarize(opts.source, opts.runs, opts.output, opts.rehearsal, "cels" if opts.cels else "bloodshot")
    except (ValueError, KeyError, OSError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"pair rejected: {error}\n")
