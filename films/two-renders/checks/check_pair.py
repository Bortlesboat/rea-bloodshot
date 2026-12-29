"""Check the exact numbers used in the edit against the recordings and receipts."""
import argparse
import json
import runpy
import statistics
import subprocess
from contextlib import ExitStack
from pathlib import Path

reader = runpy.run_path(str(Path(__file__).resolve().parents[3] / "tests/paired_summary.py"))
digest, need, sides = (reader[k] for k in ("digest", "need", "SIDES"))


def check_receipts(film, runs, series):
    draft = film["rehearsal"]
    n = 1 if draft else 4
    need(film["schema"] == "two-renders.v1" and type(draft) is bool and film["runs"] == n,
         "unknown edit or wrong trial count")
    need(set(runs) == set(reader["schedule"](draft)), "extra or missing run")
    assist = reader["validate"](runs, film["input_sha256"], draft)
    probe = runs["auto-video"]
    need(film["assisted"] is assist and film["labels"] == probe["evidence"]["labels"],
         "changed routing or labels")
    for field in ("cpus", "cpu_model", "engine"):
        need(film[field] == probe[field], "changed " + field)
    for side in sides:
        metric = film[side]
        first = runs[side + "-1"]
        timed = [runs[f"{side}-{i+1}"] for i in range(n)]
        times = [x["elapsed_s"] for x in timed]
        need(metric["times"] == times and metric["median_s"] == statistics.median(times)
             and metric["peak_rss_kib"] == max(x["max_rss_kib"] for x in timed), side + " timing changed")
        need(metric["sha256"] == first["picture_sha256"] and all(
            metric[k] == first[k] for k in ("bytes", "evidence", "revision")), side + " provenance changed")
        rows = series[side]
        need(len(rows) == film["frames"] and all(
            r["frame"] == i and 0 <= r["mae"] <= 255 and -1 <= r["ssim_yuv"] <= 1
            for i, r in enumerate(rows)), side + " frame list changed")
        errors = [row["mae"] for row in rows]
        need(metric["errors"] == errors and metric["mae"] == statistics.mean(errors)
             and metric["ssim"] == statistics.mean(row["ssim_yuv"] for row in rows)
             and metric["worst_frame"] == errors.index(max(errors)), side + " score changed")


def check_pixels(files, series, w, h, count):
    # Optional outside check. Compute all three quantities without running
    # either product. Keep one picture per clip in memory, even for UHD.
    import numpy as np

    with ExitStack() as stack:
        children = {k: stack.enter_context(subprocess.Popen([
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
            "-threads", "2", "-i", path, "-map", "0:v:0", "-fps_mode", "passthrough",
            "-threads:v", "1", "-pix_fmt", "bgra", "-f", "rawvideo", "-"], stdout=subprocess.PIPE))
                    for k, path in files.items()}
        size = w * h * 4

        def read(key):
            data = children[key].stdout.read(size)
            need(len(data) == size, key + " truncated")
            return np.frombuffer(data, dtype="u1").reshape((-1, 4))

        for i in range(count):
            original = read("source")
            for side in sides:
                diff = np.subtract(original, read(side), dtype=np.int16)
                np.abs(diff, out=diff)
                row = series[side][i]
                need(int(diff.max()) == row["max_error"] and
                     int(np.count_nonzero(diff.any(axis=1))) == row["changed_pixels"] and
                     abs(int(diff.sum()) / size - row["mae"]) < 1e-10,
                     f"{side} independent pixel check failed on frame {i}")
        for key, child in children.items():
            need(not child.stdout.read(1) and child.wait() == 0, key + " decoder failed or extra picture")


def verify(folder, pixels):
    files = {k: folder / (k + ".mp4") for k in ("source", *sides)}
    names = sorted(["clocks.json", "film.json", "runs.json"] + [p.name for p in files.values()]
                   + [s + "-frames.json" for s in sides])
    for name in names + ["SHA256SUMS"]:
        need((folder / name).is_file() and not (folder / name).is_symlink(), name + " is missing or a link")
    hashes = {name: digest(folder / name) for name in names}
    expected = "".join(f"{value}  {key}\n" for key, value in hashes.items())
    need((folder / "SHA256SUMS").read_bytes() == expected.encode(), "changed contents or manifest")

    def load(name):
        return json.loads((folder / (name + ".json")).read_text())

    film = load("film")
    rows = {s: load(s + "-frames") for s in sides}
    check_receipts(film, load("runs"), rows)
    clocks = load("clocks")
    w, h, count = (film[k] for k in ("width", "height", "frames"))
    for key, path in files.items():
        sha = film["input_sha256"] if key == "source" else film[key]["sha256"]
        need(hashes[path.name] == sha, key + " wrong recording")
        need(key == "source" or film[key]["bytes"] == path.stat().st_size, key + " size changed")
        clock, details = reader["video_clock"](path)
        need(clock == (w, h, count, film["rate"]) and details == clocks[key], key + " clock changed")
    if pixels:
        check_pixels(files, rows, w, h, count)
    print(f"PASS  {w}x{h}, {count} aligned frames, both receipts and all displayed figures"
          + (", independent BGRA pixel checks" if pixels else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair", type=Path)
    parser.add_argument("--pixels", action="store_true", help="cross-check every pixel with NumPy")
    args = parser.parse_args()
    try:
        verify(args.pair.resolve(strict=True), args.pixels)
    except (ValueError, OSError, KeyError, IndexError, TypeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Invalid pair: {exc}") from exc
