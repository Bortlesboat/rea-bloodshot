"""Check the two panels of the encoded proof against their respective MP4s.

Run this after packaging. It decodes actual screen pixels independently of
the render code. A low error and a preference for zero lag across both
outputs can catch a swapped input, stuck player or shifted cut. Identical
holds do not support an inference about the displayed frame number.
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

COUNT, W, H = 766, 480, 270


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def luma(path, screen=False):
    w = W * (2 if screen else 1)
    region = "crop=3840:1080:0:540," if screen else ""
    vf = f"{region}scale={w}:{H}:flags=area+accurate_rnd,extractplanes=y"
    data = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "3",
        "-filter_threads", "2", "-protocol_whitelist", "file", "-i", str(path),
        "-map", "0:v:0", "-an", "-vf", vf, "-fps_mode", "passthrough",
        "-threads:v", "1", "-f", "rawvideo", "-"
    ])
    if len(data) != COUNT * w * H:
        raise ValueError("wrong number of decoded luma samples")
    return np.frombuffer(data, np.uint8).reshape(COUNT, H, w)


def distances(a, b):
    for start in range(0, len(a), 32):
        delta = np.subtract(a[start:start+32], b[start:start+32], dtype=np.int16)
        yield from np.abs(delta).mean(axis=(1, 2))


def score(panel, expected):
    exact = np.array(list(distances(panel, expected)))
    lag = {}
    # Always compare the same central frames, including key changes and the fade.
    for offset in range(-2, 3):
        values = list(distances(panel[2:-2], expected[2+offset:COUNT-2+offset]))
        lag[offset] = float(np.mean(values))
    return {
        "frames": int(len(exact)),
        "mean_abs_luma": float(exact.mean()),
        "worst_frame": int(np.argmax(exact)),
        "max_frame_mean_abs_luma": float(exact.max()),
        "offset_cost": lag,
        "preferred_offset": min(lag, key=lag.get),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film", type=Path)
    parser.add_argument("proof", type=Path)
    args = parser.parse_args()
    ref = json.loads((args.film / "comparison.json").read_text())
    screen = luma(args.proof, True)
    result = {
        "proof_sha256": digest(args.proof),
        "dimensions": [W, H],
        "metric": "Mean absolute luma difference after area downsampling. Offsets in frames, tested on frames 2 through 763.",
        "panels": {},
    }
    for i, tool in enumerate(("video", "cels")):
        path = args.film / (tool + ".mp4")
        sha = digest(path)
        if sha != ref["runs"][tool]["sha256"]:
            raise ValueError("wrong first render")
        data = score(screen[:, :, i*W:(i+1)*W], luma(path))
        result["panels"][tool] = {"sha256": sha, **data}
    ok = all(d["preferred_offset"] == 0 and d["mean_abs_luma"] < 3 and d["max_frame_mean_abs_luma"] < 6
             for d in result["panels"].values())
    print(json.dumps({"passed": ok, **result}, indent=2, allow_nan=False))
    if not ok:
        raise ValueError("inspect the proof for drift or color mismatch")


if __name__ == "__main__":
    main()
