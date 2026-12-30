"""Extract layout measurements. Never stage footage or texture maps in either drawing."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np


PICTURE = "c19c105d155b00bcbf5c36f822cb2daea95e9249c36a8372f62f32d1c18738b4"
UPLOAD = "cf4925b5cfaa1a48961af692bfe1213c82a3e6161232e53c1ba45e55ae71e101"


def read_plate(src):
    with src.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest not in (PICTURE, UPLOAD):
        raise ValueError("Wrong recording for this choreography. Use the checked silent input or the supplied 4K master.")
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-threads", "2", "-i", str(src),
        "-an", "-vf", r"select=eq(n\,23)", "-frames:v", "1", "-pix_fmt", "rgb24",
        "-f", "rawvideo", "-"
    ])
    return np.frombuffer(raw, np.uint8).reshape(2160, 3840, 3)


def tracery(polygons):
    # Each trapezoid starts at a contour vertex. Taking horizontal intervals
    # in pairs preserves the holes inside the type, even for a sloping stroke.
    levels = sorted({v[1] for c in polygons for v in c})
    edges = [(a, b) for c in polygons for a, b in zip(c, c[1:] + c[:1]) if a[1] != b[1]]
    result = []
    for low, high in zip(levels, levels[1:]):
        y = (low + high) / 2
        crossings = []
        for (x0, y0), (x1, y1) in edges:
            if min(y0, y1) < y < max(y0, y1):
                k = (x1 - x0) / (y1 - y0)
                crossings.append((x0 + k * (y - y0), x0 + k * (low - y0), x0 + k * (high - y0)))
        crossings.sort()
        if len(crossings) % 2:
            raise ValueError("unpaired type boundary")
        for (_, a, b), (_, c, d) in zip(crossings[::2], crossings[1::2]):
            result.append([round(v, 4) for v in (a, low, c, d, high, b)])
    return result


def lettering(frame):
    units = [[] for _ in range(6)]
    # Find subpixel edges, especially for the small, single-stroke type.
    # Sampling the centres of thresholded native pixels loses a pixel of
    # ink on both sides of a fine counter. Work on a narrow strip only.
    for l, t, r, b, scale, threshold, tol in [
        (560, 1060, 3240, 1400, 3, 113, 0.84),
        (2250, 1400, 3320, 1520, 6, 136, 0.49),
    ]:
        area = frame[t:b, l:r, 2]
        samples = cv2.resize(area, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        mask = (samples < threshold).astype(np.uint8)
        polys, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        for p in polys:
            x, y, w, h = cv2.boundingRect(p)
            if h < 4*scale and w < 5*scale:
                continue
            band = 5 if t == 1400 else int(np.searchsorted([1000, 1440, 2090, 2750], l+x/scale))
            p = cv2.approxPolyDP(p, tol*scale, True).reshape(-1, 2).astype(float)
            if len(p) >= 3:
                units[band].append((((p+0.5)/scale + (l, t))/2.4).round(4).tolist())
    if any(not p for p in units):
        raise ValueError("incomplete wordmark")
    # Sweep each disconnected letter on its own set of levels. A counter
    # overlaps its parent's x interval and therefore stays with that letter.
    strips = []
    for paths in units:
        groups = []
        right = -1
        for path in sorted(paths, key=lambda a: min(v[0] for v in a)):
            if min(v[0] for v in path) > right:
                groups.append([])
            groups[-1].append(path)
            right = max(right, max(v[0] for v in path))
        strips.append([s for group in groups for s in tracery(group)])
    return units, strips


def lighting(frame):
    # Colour swatches from a single empty set, sampled outside the letters.
    # Omit the wandering cone of light at the far right of the floor.
    rows = [0, 90, 210, 330, 410, 468, 503, 532, 552, 568, 578, 592, 610, 642, 695, 786, 900]
    columns = [0, 155, 235, 368, 443, 563, 653, 855, 919, 1100, 1183, 1375, 1465, 1600]
    values = []
    for y in rows:
        for x in columns:
            cx, cy = round(x * 2.4), round(y * 2.4)
            crop = frame[max(0, cy-15):cy+16, max(0, cx-33):cx+34].reshape(-1, 3)
            crop = crop[crop[:, 2] > 150]
            if len(crop) == 0:
                raise ValueError("meter occluded")
            # The codec round trip loses one code at this blue-grey level.
            # Apply the same small pedestal correction to every swatch.
            level = np.percentile(crop, 54, axis=0).round() + np.array([1, 2, 1])
            values.append(np.clip(level, 0, 255).astype(int).tolist())
    return columns, rows, values


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("source", type=Path)
    arg.add_argument("out", type=Path)
    args = arg.parse_args()
    cv2.setNumThreads(1)
    frame = read_plate(args.source)
    paths, bands = lettering(frame)
    x, y, swatches = lighting(frame)
    data = dict(x=x, y=y, swatches=swatches, ink=bands)
    args.out.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name, obj in (("set", data), ("paths", paths)):
        with (args.out / f"{name}.json").open("x") as f:
            json.dump(obj, f, separators=(",", ":"), allow_nan=False)
            f.write("\n")
    print(len(swatches), "studio light readings,", sum(map(len, bands)), "line segments")


if __name__ == "__main__":
    main()
