"""Build an offline, frame-steppable comparison from the release files.

Usage: viewer.py PAIR VIDEO_MASTER BLOOD_MASTER VIDEO_SCORE BLOOD_SCORE OUTPUT [--poses POSES]
The masters are the directed MP4s and the score folders come from score.py.
No reference audio, private paths or browser/network access enter the page.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import runpy
import statistics
import subprocess
import sys
import tempfile

CORE = Path(__file__).resolve().parents[2] / "two-renders" / "checks"
view = runpy.run_path(str(CORE / "review.py"))
checks = view["check"]
need = checks["need"]
sides = checks["sides"]
fields = ("color_primaries", "color_transfer", "color_space", "color_range")


def load(p):
    return json.loads(p.read_text())


def directed(pair, movies, readings, work):
    film = load(pair / "film.json")
    need((film["width"], film["height"], film["rate"], film["frames"]) == (3840, 2160, "30", 766),
         "requires the measured UHD pair")
    data = {k: film[k] for k in ("width", "height", "rate", "frames", "input_sha256", "engine")}
    data.update(runs=0, rehearsal=False)
    tags = [[load(pair / "clocks.json")["source"]["streams"][0].get(k) for k in fields]]
    series = {}
    files = {"source": pair / "source.mp4"}
    for side, path, folder in zip(sides, movies, readings, strict=True):
        s = load(folder / "quality.json")
        need(s["scope"] == "directed" and s["side"] == side and s["input_sha256"] == data["input_sha256"]
             and s["sha256"] == checks["digest"](path), "wrong directed film or measurements")
        frames = load(folder / f"directed-{side}-frames.json")
        need([r["frame"] for r in frames] == list(range(766)), "missing exposure")
        errors = [r["mae"] for r in frames]
        need(abs(statistics.mean(errors)-s["mae"]) < 1e-10 and max(errors) == errors[s["worst_frame"]]
             and s["exact_after_encode"] == sum(r["changed_pixels"] == 0 for r in frames)
             and abs(statistics.mean(r["ssim_yuv"] for r in frames)-s["ssim"]) < 1e-10, "inconsistent scores")
        meta = json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-show_streams", "-of", "json", path]))
        h = meta["streams"][0]
        need(h["width"] == 3840 and h["height"] == 2160 and h["avg_frame_rate"] == "30/1"
             and h["nb_frames"] == "766", "incorrect master clock")
        tags.append([h.get(k) for k in fields])
        data[side] = dict(**s, revision=film[side]["revision"], errors=errors, bytes=path.stat().st_size)
        files[side] = path
        series[side] = frames
    checks["check_pixels"](files, series, 3840, 2160, 766)
    checks["check_similarity"](files, series)
    plates, frames_dir = work / "plates", work / "frames"
    plates.mkdir()
    frames_dir.mkdir()
    for k, v in files.items():
        (plates / (k + ".mp4")).symlink_to(v.resolve(strict=True))
    size = view["dimensions"](3840, 2160)
    strips = view["strips"](plates, frames_dir, 766, *size)
    for k in sides:
        need(checks["digest"](files[k]) == data[k]["sha256"], "changed master")
    need(checks["digest"](files["source"]) == data["input_sha256"], "changed reference")
    return {"film": data, "directed": True, "label": "Hand-keyed", "size": size, "start": 231,
            "tags": tags, "strips": strips}, series


def lens(poses):
    # Use the same smooth centre as the edit. Both comparisons get the
    # same 1280 x 720 window. Decode the original 4K frames for this view.
    helper = runpy.run_path(str(Path(__file__).with_name("panels.py")))
    centre = helper["focus"](poses)
    xy = [(2*round(max(0, min(1280, x*1.2-320))), 2*round(max(0, min(720, y*1.2-180))))
          for x, y in centre]
    need(len(xy) == 766 and len(set(xy)) > 200, "incomplete lamp path")
    return 1280, 720, xy, 30


def add_detail(data, path, folder, window):
    folder.mkdir()
    data["detail"] = view["strips"](path, folder, 766, *data["size"], aperture=window)
    data["moments"] = [[57, "Entrance"], [231, "Jump"], [240, "Landing"],
                       [402, "Friends arrive"], [570, "All seven"], [720, "Lights out"]]


def write_csv(path, pair, directed_frames):
    auto = {s: load(pair / f"{s}-frames.json") for s in sides}
    fields = ["mae", "ssim_yuv", "max_error", "changed_pixels"]
    with path.open("x", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["frame", "seconds"] + [f"{kind}_{side}_{field}" for kind in ("automatic", "directed")
                                                for side in sides for field in fields])
        for i in range(766):
            writer.writerow([i, f"{i/30:.9f}"] + [table[side][i][field] for table in (auto, directed_frames)
                                                  for side in sides for field in fields])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("pair", "video", "blood", "video_score", "blood_score", "output"):
        p.add_argument(field, type=Path)
    p.add_argument("--poses", type=Path, help="include an offline 3× close-up from the 4K picture")
    p.add_argument("--parallel", action="store_true", help="check both versions concurrently on a large machine")
    p.add_argument("--await-release", action="store_true",
                   help="after inspecting pictures read the final four-run directory from stdin")
    a = p.parse_args()
    a.output.mkdir(mode=0o700, exist_ok=False)
    pair = a.pair.resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=a.output) as tmp:
        work = Path(tmp)
        window = lens(a.poses) if a.poses else None

        def build_auto():
            data = view["read_pair"](pair, a.output)
            need(a.await_release or (data["film"]["runs"] == 4 and not data["film"]["rehearsal"]),
                 "use a checked release")
            data["label"] = "Automatic"
            if window:
                add_detail(data, pair, work / "early", window)
            print("Verified automatic pictures and prepared the inspection views", flush=True)
            return data

        def build_directed():
            data, values = directed(pair, [a.video, a.blood], [a.video_score, a.blood_score], work)
            if window:
                add_detail(data, work / "plates", work / "late", window)
            print("Verified hand-keyed pictures and prepared the inspection views", flush=True)
            return data, values

        # The views have distinct scratch directories. Finishing either path first
        # cannot affect the ordering of the tabs or any score in the CSV.
        checks["verify"](pair, False)
        with ThreadPoolExecutor(max_workers=2 if a.parallel else 1) as pool:
            one, two = pool.submit(build_auto), pool.submit(build_directed)
            early, (late, series) = one.result(), two.result()
        for name, path in zip(sides, [a.video, a.blood], strict=True):
            need(checks["digest"](path) == late["film"][name]["sha256"], "changed directed file")
        checks["verify"](pair, False)
        need(load(pair / "film.json") == early["film"]
             and late["film"]["input_sha256"] == early["film"]["input_sha256"], "source or results changed")
        if a.await_release:
            # Validate the visuals while the last trials are still running. Accept new
            # timings only after matching the video streams, clocks and frame logs.
            print("Supply the release directory on stdin", flush=True)
            path = sys.stdin.readline().rstrip("\n")
            need(path and Path(path).is_absolute(), "supply the full release path")
            release = Path(path).resolve(strict=True)
            checks["verify"](release, False)
            for name in ["source.mp4", "video.mp4", "bloodshot.mp4", "clocks.json",
                         "video-frames.json", "bloodshot-frames.json"]:
                need(checks["digest"](pair / name) == checks["digest"](release / name),
                     "a release picture, frame measurement or clock changed")
            pair = release
            results = load(pair / "film.json")
            need(results["runs"] == 4 and not results["rehearsal"] and not results["assisted"]
                 and results["input_sha256"] == late["film"]["input_sha256"]
                 and results["engine"] == late["film"]["engine"]
                 and all(results[s]["revision"] == late["film"][s]["revision"] for s in sides),
                 "wrong release or pins")
            early.update(film=results, **view["report_fields"](pair, results))
            checks["verify"](pair, False)
        write_csv(work / "frames.csv", pair, series)
        template = (CORE / "review.html").read_text()
        need(template.count("@@REVIEW_DATA@@") == 1, "reviewer template")
        payload = json.dumps([late, early], separators=(",", ":"), ensure_ascii=True,
                             allow_nan=False).replace("<", "\\u003c")
        html = work / "index.html"
        html.write_text(template.replace("@@REVIEW_DATA@@", payload))
        os.link(html, a.output / "Friendship-Day-Frame-Review.html")
        os.link(work / "frames.csv", a.output / "Friendship-Day-Frames.csv")
        print("Verified 766 rows for each of two comparisons", html.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
