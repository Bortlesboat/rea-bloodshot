"""Exercise the independent film clock and the crop used to audit a supplied pair."""
import math
import runpy
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

check = runpy.run_path(str(Path(__file__).with_name("delivery.py")))
schedule = check["screen_plan"]
locations = check["locations"]
stills = check["selected_stills"]


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def verify(n, rate, aspect):
    f = Fraction(rate)
    plan = schedule({"frames": n, "rate": rate})
    picks = stills(plan)
    require(len(set(picks)) == 11 and sorted(picks) == list(picks) and picks[-1] < plan["stop"], "stills")
    paths = {}
    for tick in range(plan["stop"]):
        for label, role, index, x, y, w, h in locations(tick, plan, aspect):
            require(0 <= role < 3 and 0 <= index < n, "invalid source picture")
            require(0 <= x < x+w <= 640 and 0 <= y < y+h <= 360, "outside the aperture")
            require(math.isclose(w/h, aspect, rel_tol=1e-10), "distorted projection")
            paths.setdefault(label, []).append(index)
    require(len(paths) == 5, "missing view")
    count = math.ceil(60*n/f)
    reference = [math.floor(Fraction(t, 60)*f) for t in range(count)]
    require(set(reference) == set(range(n)), "lost source frame")
    for name, frames in paths.items():
        require(frames == reference, f"{name} disagrees with rational clock")
    require(plan["stop"] == 22*60 + 4*count, "wrong cut length")


def check_launcher(folder):
    # Bash reads a script in stages. Simulate an in-place edit during the
    # long call, keeping the launcher's actual final invocation and exit.
    source = Path(__file__).resolve().parents[1] / "render"
    _, start, body = source.read_text().partition("\nrender_comparison() {")
    require(bool(start), "missing comparison entry point")
    scratch = folder / "launcher"
    for status in (0, 19):
        scratch.write_text("set -Eeuo pipefail" + start +
                           r"""
    printf '\nexit 87\n' >>"$0"
    return "$1"
""" + body)
        result = subprocess.run(["bash", scratch, str(status)])
        require(result.returncode == status, "a live edit changed the render exit status")


def check_mux(folder, count):
    # Match the edit's default MP4 container clock, including both ways
    # that a 60 Hz tick can fall between milliseconds. The blank frames
    # and silent samples here are codec fixtures, outside the benchmark.
    original = folder / f"original {count}.mp4"
    fixed = folder / f"fixed {count}.mp4"
    helper = Path(__file__).resolve().with_name("movie-clock")
    subprocess.run([
        "ffmpeg", "-v", "error", "-xerror", "-nostdin", "-n",
        "-f", "lavfi", "-i", f"color=black:size=64x36:rate=60,trim=end_frame={count}",
        "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo,atrim=end_sample={800*count}",
        "-c:v", "libx264", "-threads:v", "1", "-pix_fmt", "yuv420p",
        "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
        "-color_trc", "bt709", "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709",
        "-c:a", "aac", "-movie_timescale", "1000", original
    ], check=True)
    if count == 61:
        silent = folder / "video only"
        extract = helper.with_name("silent")
        subprocess.run([extract, original, silent], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["sha256sum", "-c", "--strict", "--quiet", "SHA256SUMS"],
                       cwd=silent, check=True)
        again = subprocess.run([extract, original, silent], stderr=subprocess.DEVNULL)
        require(again.returncode != 0, "overwrote an existing extraction")
        rates = check["check"]["reader"]["video_clock"](silent / "silent.mp4")[0]
        require(rates == (64, 36, count, "60"), "silent track changed")
    subprocess.run([helper, original, str(count), fixed], check=True, stdout=subprocess.DEVNULL)
    require(check["clock"](fixed, (64, 36), count) == count, "wrong presentation clock")
    wrong = folder / f"rejected {count}.mp4"
    result = subprocess.run([helper, original, str(count+1), wrong], stdout=subprocess.DEVNULL)
    require(result.returncode != 0 and not wrong.exists(), "accepted a different frame count")


def main():
    for rate, n in (("24", 96), ("25", 73), ("2997/100", 75), ("24000/1001", 289),
                    ("30000/1001", 119), ("60000/1001", 317), ("60", 2), ("60", 3600)):
        for aspect in (16/9, 9/16, 1, 2.39):
            verify(n, rate, aspect)
    require(stills(schedule({"frames": 96, "rate": "24"})) ==
            (0, 158, 288, 640, 768, 1008, 1248, 1520, 1800, 2060, 2230), "legacy timing")
    for rate, frames in (("0", 96), ("120", 10), ("1", 61), ("24", 0), ("30", 1)):
        try:
            schedule({"frames": frames, "rate": rate})
        except ValueError:
            continue
        raise AssertionError("accepted invalid schedule")
    with tempfile.TemporaryDirectory() as folder:
        check_launcher(Path(folder))
        for count in (61, 62, 63):
            check_mux(Path(folder), count)
    print("PASS 32 rate and aspect combinations, five projections each, legacy stills, invalid schedules, launcher exits, silent tracks and MP4 clocks")


if __name__ == "__main__":
    main()
