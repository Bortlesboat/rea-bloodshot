"""Compute full-frame directed errors with the existing paired reader.

This is quality control for one animated master. It produces no timing
observations and cannot substitute for the independent four-trial run.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SOURCE = "c19c105d155b00bcbf5c36f822cb2daea95e9249c36a8372f62f32d1c18738b4"


def fingerprint(movie):
    with movie.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("side", choices=("video", "bloodshot"))
    parser.add_argument("movie", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    args = parser.parse_args()
    sys.path.insert(0, str(args.root.resolve(strict=True) / "tests"))
    from paired_summary import scores, video_clock

    expected = (3840, 2160, 766, "30")
    if fingerprint(args.source) != SOURCE:
        raise SystemExit("Input does not match the normalized silent take")
    output_digest = fingerprint(args.movie)
    args.dest.mkdir(mode=0o700, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=args.dest) as temp:
        picture = Path(temp, "image.mp4")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
                        "-i", args.movie, "-map", "0:v:0", "-c", "copy", "-map_metadata", "-1",
                        "-movie_timescale", "48000", picture], check=True)
        if video_clock(picture)[0] != expected:
            raise SystemExit("Expected 766 equally spaced 4K pictures at 30 Hz")
        stats = scores(args.dest, "directed-" + args.side, args.source, picture, expected[2])
    if fingerprint(args.movie) != output_digest or fingerprint(args.source) != SOURCE:
        raise SystemExit("Media changed during measurement")
    stats.pop("errors")
    record = dict(scope="directed", side=args.side, sha256=output_digest, input_sha256=SOURCE,
                  pictures=expected[2], **stats)
    (args.dest / "quality.json").write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
    print(json.dumps(stats, allow_nan=False))


if __name__ == "__main__":
    main()
