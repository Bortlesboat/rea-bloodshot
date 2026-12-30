"""How often did the lamp area actually change during the jump excerpt?

An illustration of the limits of global SSIM. No threshold estimates pose
quality. Count changed luma samples inside one fixed region of all five
3840 x 2160 recordings. Use frame numbers, never a seek to rounded seconds.
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np


FIRST, STOP = 159, 249
X, Y, WIDTH, HEIGHT = 768, 96, 864, 1440
THRESHOLDS = (8, 12, 20)


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path, expected, samples, *, reference=False):
    if digest(path) != expected:
        raise ValueError("unexpected movie")
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
                                   "-select_streams", "v:0", "-show_streams", "-of", "json", path])
    v = json.loads(raw)["streams"][0]
    if (v["width"], v["height"], v["pix_fmt"], v["avg_frame_rate"], v["nb_frames"]) != (
            3840, 2160, "yuv420p", "30/1", "766"):
        raise ValueError("requires a 4K 30 Hz master")
    filters = (f"trim=start_frame={FIRST}:end_frame={STOP},crop={WIDTH}:{HEIGHT}:{X}:{Y},"
               "extractplanes=y")
    command = ["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-threads", "2", "-protocol_whitelist", "file",
               "-i", path, "-map", "0:v:0", "-vf", filters, "-fps_mode", "passthrough",
               "-threads:v", "1", "-f", "rawvideo", "-"]
    values, distance = [], []
    with subprocess.Popen(command, stdout=subprocess.PIPE) as process:
        prev = None
        for index in range(FIRST, STOP):
            image = np.frombuffer(process.stdout.read(WIDTH * HEIGHT), dtype=np.uint8)
            if len(image) != WIDTH * HEIGHT:
                raise ValueError(f"incomplete picture {index}")
            if reference:
                samples.append(image)
                distance.append(0)
            else:
                difference = np.subtract(image, samples[index-FIRST], dtype=np.int16)
                distance.append(int(np.abs(difference, out=difference).sum(dtype=np.int64)))
            if prev is not None:
                change = np.abs(np.subtract(image, prev, dtype=np.int16))
                values.append([int(np.count_nonzero(change >= amount)) for amount in THRESHOLDS])
            prev = image
        if process.stdout.read(1) or process.wait():
            raise ValueError("decoding error")
    if digest(path) != expected:
        raise ValueError("movie changed during read")
    return {
        "sha256": expected,
        "pairs_above_quarter_percent": [sum(row[i]*400 >= WIDTH*HEIGHT for row in values)
                                       for i in range(len(THRESHOLDS))],
        "changed_pixels": values,
        "sum_abs_luma_difference": distance,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("pair", "video", "bloodshot", "video_score", "bloodshot_score"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    f = json.loads((a.pair / "film.json").read_text())
    if f["input_sha256"] != "c19c105d155b00bcbf5c36f822cb2daea95e9249c36a8372f62f32d1c18738b4":
        raise ValueError("need the supplied reference")
    samples = []
    result = {"frames_inclusive": [FIRST, STOP-1], "pairs": STOP-FIRST-1,
              "xywh": [X, Y, WIDTH, HEIGHT], "luma_steps": THRESHOLDS,
              "source": read(a.pair / "source.mp4", f["input_sha256"], samples, reference=True)}
    for name in ("video", "bloodshot"):
        report = json.loads((getattr(a, name + "_score") / "quality.json").read_text())
        if (report["scope"], report["side"], report["input_sha256"]) != ("directed", name, f["input_sha256"]):
            raise ValueError("incorrect quality report")
        result["automatic_" + name] = read(a.pair / (name+".mp4"), f[name]["sha256"], samples)
        result["directed_" + name] = read(getattr(a, name), report["sha256"], samples)
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
