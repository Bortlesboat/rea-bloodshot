"""Verify a conformed take against the original painted plate, with no color conversion."""
import argparse
from contextlib import ExitStack, contextmanager
import json
import math
from pathlib import Path
import subprocess

import cv2 as cv
import numpy as np

N = 3840 * 2160
PLANE_BYTES = N * 3 // 2
COUNT = 766


def needed(ok, message):
    if not ok:
        raise ValueError(message)


@contextmanager
def frames(path):
    proc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
                             "-threads", "2", "-i", path, "-map", "0:v:0", "-fps_mode", "passthrough",
                             "-threads:v", "1", "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"],
                            stdout=subprocess.PIPE)
    try:
        def read():
            data = np.frombuffer(proc.stdout.read(PLANE_BYTES), dtype=np.uint8)
            needed(data.size == PLANE_BYTES, "short video")
            return data

        yield read
        needed(not proc.stdout.read(1) and not proc.wait(), "bad decode or surplus frame")
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
        proc.stdout.close()


def verify(painted, locked, exposure):
    cv.setNumThreads(1)
    order = json.loads(exposure.read_text())
    needed(len(order) == COUNT and all(type(v) is int and abs(v-i) <= 1 for i, v in enumerate(order)), "map length")
    repeats = [i for i in range(1, COUNT) if order[i] == order[i-1]]
    needed(order == sorted(order) and repeats == list(range(26, 672, 5)) and order[241] == 240,
           "unexpected exposure map")
    errors = []
    energy = []
    with ExitStack() as stack:
        get_ink, get_lock = (stack.enter_context(frames(p)) for p in (painted, locked))
        n = 0
        for k in range(COUNT):
            plate = get_ink()
            while n < COUNT and order[n] == k:
                result = get_lock()
                errors.append(cv.norm(plate, result, cv.NORM_L1)/PLANE_BYTES)
                energy.append(cv.norm(plate, result, cv.NORM_L2SQR)/PLANE_BYTES)
                n += 1
    needed(len(errors) == COUNT and max(errors) <= 0.50, "film diverges from selected drawings")
    mse = sum(energy)/COUNT
    return {"frames": COUNT, "holds": len(repeats), "mae_yuv": sum(errors)/COUNT,
            "worst_mae": max(errors), "worst": errors.index(max(errors)),
            "psnr_db": 10 * math.log10(255**2/mse) if mse else None}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for field in ("painted", "locked", "exposure"):
        ap.add_argument(field, type=Path)
    print(json.dumps(verify(**vars(ap.parse_args())), allow_nan=False))
