"""Build a local frame inspector from the two sealed, automatic outputs."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def read(path):
    return json.loads(path.read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def frames(path):
    # Still previews keep seeking synchronous even on machines with no 4K codec.
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n",
            "-threads", "3", "-filter_threads", "2", "-protocol_whitelist", "file",
            "-i", str(path), "-map", "0:v:0", "-an", "-sn", "-dn", "-fps_mode", "passthrough",
            "-vf", "scale=960:540:flags=lanczos+accurate_rnd:out_color_matrix=bt601",
            "-c:v", "libwebp", "-compression_level", "4", "-quality", "88", "-threads:v", "2",
            "-start_number", "0", str(Path(tmp) / "%04d.webp"),
        ], check=True)
        files = sorted(Path(tmp).glob("*.webp"))
        require(len(files) == 766, "expected all 766 frames")
        return [base64.b64encode(f.read_bytes()).decode("ascii") for f in files]


def page(film):
    race = read(film / "race.json")
    check = read(film / "comparison.json")
    require(race["rehearsal"] is False and race["schema"] == "jump.v1", "expected the published cut")
    require(race["input_sha256"] == check["input_sha256"] and len(race["runs"]) == 2, "different input")
    for name, run in zip(("video", "cels"), race["runs"], strict=True):
        path = film / (name + ".mp4")
        ref = check["runs"][name]
        require(digest(path) == run["picture"] == ref["sha256"], "wrong video")
        require(all(run[k] == ref[k] for k in ("median_s", "times", "fit_s", "draw_s", "mae", "ssim")),
                "changed measurement")
        require(len(run["trace"]) == 766 and len(run["times"]) == 4, "incomplete run")
        run["frames"] = frames(path)
    data = json.dumps(race, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    return Path(__file__).with_name("view.html").read_text().replace("@@DATA@@", data)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("film", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    html = page(args.film)
    with args.output.open("x", encoding="utf-8") as output:
        output.write(html)
    print("Saved 766 synchronized frame pairs to", args.output)
