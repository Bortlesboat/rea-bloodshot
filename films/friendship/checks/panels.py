"""Independent decode of all five projections, in display order.

No frames are sampled out. Compare luma after normalizing the resolution,
allowing for YUV rounding, the subpixel placement of the video planes and
the separate H.264 encode. This is a layout/sync check, not a fidelity score.
"""
import argparse
import contextlib
import json
import math
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


@contextlib.contextmanager
def feed(path):
    args = ["ffmpeg", "-nostdin", "-xerror", "-v", "error", "-protocol_whitelist", "file",
            "-threads", "2", "-i", str(path.resolve(strict=True)), "-map", "0:v:0", "-filter_threads", "1",
            "-vf", "scale=1920:1080:flags=area,format=gray", "-fps_mode", "passthrough",
            "-pix_fmt", "gray", "-threads", "1", "-f", "rawvideo", "-"]
    with subprocess.Popen(args, stdout=subprocess.PIPE) as p:
        try:
            yield p.stdout
            require(not p.stdout.read(1), f"{path.name} extra pictures")
            require(p.wait() == 0, f"{path.name} failed decoding")
        finally:
            if p.poll() is None:
                p.terminate()


def read(pipe):
    frame = pipe.read(1920 * 1080)
    require(len(frame) == 1920 * 1080, "incomplete exposure")
    return np.frombuffer(frame, dtype=np.uint8).reshape(1080, 1920)


def lift(x, a, b):
    u = max(0.0, min(1.0, (x-a)/(b-a)))
    return u**3 * (10 + u * (6*u - 15))


def focus(path):
    poses = np.asarray(json.loads(path.read_text()))
    require(poses.shape == (766, 4, 74) and np.isfinite(poses).all(), "pose file")
    points = poses[:, 2]
    xy = np.column_stack((points[:, 5]*0.38 + points[:, 10]*0.62, points[:, 6]*0.414 + points[:, 11]*0.586))
    kernel = np.array([1, 2, 3, 4, 5, 4, 3, 2, 1])/25
    return np.column_stack([np.convolve(np.pad(p, 4, mode='edge'), kernel, 'valid') for p in xy.T])


def detail(index, centre):
    a = lift(index, 4, 31)
    b = lift(index, 365, 442)
    x, y = ((1-a)*np.array([800, 500]) + a*centre)*(1-b) + b*np.array([514, 432])
    w = 1400 - 510 * lift(index, 364, 445)
    h = 0.5625 * w
    ax = np.clip(x*w/1600, 292, w-292)
    ay = np.clip(y*h/900, 116, h-116)
    s = w/1920
    return np.array([[s, 0, 292-ax+(s-1)*0.5], [0, s, 116-ay+(s-1)*0.5]])


def delta(a, b):
    return cv2.norm(a, b, cv2.NORM_L1)/a.size


def contrast(a):
    # Measure motion after removing the common luma offset. A global fade
    # changes the DC term without moving a single edge. Absolute luma
    # error (including fades) stays in the independent layout check.
    return cv2.subtract(a, float(round(cv2.mean(a)[0])), dtype=cv2.CV_16S)


def inspect(args):
    cv2.setNumThreads(1)
    axis = focus(args.poses)
    err = []
    exchanged = []
    motion = []
    previous = None
    with contextlib.ExitStack() as stack:
        inputs = [stack.enter_context(feed(p)) for p in [args.movie, args.left, args.reference, args.right]]
        for i in range(766):
            screen, left, centre, right = [read(s) for s in inputs]
            full = [screen[178:678, x:x+888] for x in (56, 976)]
            zoom = [screen[750:982, x:x+584] for x in (57, 668, 1279)]
            small = [cv2.resize(im, (888, 500), interpolation=cv2.INTER_AREA) for im in (left, right)]
            window = detail(i, axis[i])
            expected = small + [cv2.warpAffine(im, window, (584, 232)) for im in (left, centre, right)]
            projected = full + zoom
            err.append([delta(x, y) for x, y in zip(projected, expected, strict=True)])
            exchanged.append([delta(zoom[0], expected[4]), delta(zoom[2], expected[2])])
            expected = [contrast(x) for x in expected]
            projected = [contrast(x) for x in projected]
            if previous is not None:
                # Compare both possible one-frame slips when a frame changes.
                motion.append([[delta(ref, old), delta(new, ref), delta(new, old),
                                delta(old_screen, old), delta(old_screen, ref)]
                               for old, old_screen, ref, new in zip(*previous, expected, projected, strict=True)])
            previous = (expected, projected)

    errors = np.asarray(err)
    movement = np.asarray(motion)
    changes = movement[:, :, 0] > 3
    ahead = (movement[:, :, 1]+0.5 > movement[:, :, 2]) & changes
    behind = (movement[:, :, 3]+0.5 > movement[:, :, 4]) & changes
    normal = np.mean(errors[:, [2, 4]])
    swapped = np.mean(exchanged)
    report = dict(frames=len(err), panes=["A", "B", "detail A", "source", "detail B"],
                  mean=errors.mean(axis=0).round(4).tolist(), peak=errors.max(axis=0).round(4).tolist(),
                  peak_frame=errors.argmax(axis=0).tolist(), detail_mae=float(normal), reversed_mae=float(swapped),
                  changing_pairs=int(changes.sum()), possible_leads=int(behind.sum()), possible_lags=int(ahead.sum()))
    report["leads"] = np.argwhere(behind).tolist()
    report["lags"] = np.argwhere(ahead).tolist()
    print(json.dumps(report, indent=2, allow_nan=False), flush=True)
    require(np.max(errors) < 4 and math.isfinite(swapped) and normal < swapped, "layout or label mismatch")
    require(changes.sum() > 200 and not ahead.any() and not behind.any(), "review motion timing")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("movie", "left", "reference", "right", "poses"):
        parser.add_argument(arg, type=Path)
    try:
        inspect(parser.parse_args())
    except ValueError as exc:
        sys.exit(str(exc))
