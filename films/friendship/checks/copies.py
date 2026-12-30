"""Measure encoding loss for either cut, independently of the lamp benchmark."""
import argparse
import json
from pathlib import Path
import re
import runpy
import statistics
import subprocess

edition = runpy.run_path(str(Path(__file__).with_name("edition.py")))
need, probe = edition["need"], edition["probe"]


def dimensions(path):
    video = json.loads(probe(path, "-select_streams", "v:0", "-show_streams", "-of", "json"))["streams"][0]
    need(video["avg_frame_rate"] == "30/1" and video["pix_fmt"] == "yuv420p", "unexpected picture format")
    return video["width"], video["height"], int(video["nb_frames"])


def compare(original, copy, frames):
    w, h, n = dimensions(copy)
    need(n == frames and (w, h) in ((3840, 2160), (1920, 1080), (1280, 720)), f"wrong size or cut in {copy.name}")
    resize = "null" if w == 3840 else f"scale={w}:{h}:flags=lanczos"
    chain = (f"[0:v:0]{resize},settb=1/30,setpts=N[r];[1:v:0]null,settb=1/30,setpts=N[c];"
             "[r][c]ssim=stats_file=-:shortest=1[v]")
    args = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-filter_complex_threads", "2"]
    for path in (original, copy):
        args.extend(["-protocol_whitelist", "file", "-threads", "2", "-i", path])
    out = subprocess.check_output(args + ["-filter_complex", chain, "-map", "[v]", "-an",
                                  "-fps_mode", "passthrough", "-threads:v", "1", "-f", "null", "-"], text=True)
    scores = re.findall(r"^n:(\d+) .*?\bAll:([0-9.\-]+)", out, re.M)
    need([int(i) for i, _ in scores] == list(range(1, n+1)), f"incomplete comparison for {copy.name}")
    values = [float(s) for _, s in scores]
    need(all(-1 <= x <= 1 for x in values), "invalid SSIM")
    worst = min(values)
    return dict(frames=n, mean=statistics.mean(values), minimum=worst, worst=values.index(worst))


def measure(original, copies):
    width, height, n = dimensions(original)
    need((width, height) == (3840, 2160) and n in (4050, 2566), "expected a 4K edit")
    need(len({p.name for p in [original, *copies]}) == len(copies)+1, "duplicate movie")
    for copy in copies:
        yield {copy.name: compare(original, copy, n)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("copies", type=Path, nargs="+")
    options = parser.parse_args()
    for score in measure(options.master, options.copies):
        print(json.dumps(score, allow_nan=False), flush=True)
