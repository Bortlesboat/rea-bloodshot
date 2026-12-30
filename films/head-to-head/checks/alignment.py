"""Check the two panels of the encoded proof against their respective MP4s.

Also check the edited 60 fps panels. Decode the screen pixels independently
of the render code. A low error and a preference for zero lag across both
outputs can catch a swapped input, stuck player or shifted cut. Identical
holds do not support an inference about the displayed frame number.
"""
import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path

import numpy as np

COUNT, W, H = 766, 480, 270


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def luma(path, screen=False, count=COUNT, portrait=False):
    w, h = (H, W) if portrait else (W * (2 if screen else 1), H)
    region = "crop=3840:1080:0:540," if screen else ""
    vf = f"{region}scale={w}:{h}:flags=area+accurate_rnd,format=yuv420p,extractplanes=y"
    data = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "3",
        "-filter_threads", "2", "-protocol_whitelist", "file", "-i", str(path),
        "-map", "0:v:0", "-an", "-vf", vf, "-fps_mode", "passthrough",
        "-threads:v", "1", "-f", "rawvideo", "-"
    ])
    if len(data) != count * w * h:
        raise ValueError("wrong number of decoded luma samples")
    return np.frombuffer(data, np.uint8).reshape(count, h, w)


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


def aligned(result):
    """Holds can prove identity, while movement must uniquely prefer zero lag."""
    if not (result["mean_abs_luma"] < 3 and result["max_frame_mean_abs_luma"] < 6):
        return False
    if not result.get("motion_required", True):
        return result["preferred_offset"] is None
    costs = result["offset_cost"]
    return (result["preferred_offset"] == 0 and set(costs) == set(range(-2, 3))
            and all(costs[0] < costs[k] for k in (-2, -1, 1, 2)))


# Independent editorial decision list. Coordinates are in 1920 x 1080.
# Each row gives output start/end (exclusive), first input, and each slot.
SCENES = {
    "opening": (0, 180, 159, ("video", "cels")),
    "motion": (888, 1068, 159, ("source", "video", "cels")),
    "arrivals": (1410, 1566, 366, ("video", "cels")),
    "blackout": (1566, 1662, 698, ("source", "video", "cels")),
}


PHONE = {
    "jump": (0, 180, 159, ("video", "cels")),
    "entrance": (348, 504, 366, ("video", "cels")),
    "switch": (504, 600, 698, ("video", "cels")),
}


def viewport(scene, k, f):
    if scene in PHONE:
        center = (1210, 810, 2140) if scene == "jump" else (1920, 1080, 3840)
        return 86, 480+k*621, 872, 490.5, *center
    if scene == "opening":
        # The two lenses tighten by 98 source pixels on a quintic ease.
        t = min(1, max(0, (f / 60 - 0.15) / 2.81))
        span = 2080 - 98 * t**3 * (10 - 15*t + 6*t*t)
        return 68+k*904, 227, 880, 626, 1210, 805, span
    if scene == "motion":
        return 80+k*596, 351, 568, 390, 1210, 800, 2176
    if scene == "arrivals":
        return 54+k*920, 361, 892, 501.75, 1920, 1080, 3840
    return 80+k*596, 396, 568, 319.5, 1920, 1080, 3840


def feature_panel(movie, ref, scene, tool):
    """Measure visible decoded pixels, never rendered titles or player state."""
    import cv2
    cv2.setNumThreads(1)
    first, end, initial, screens = (PHONE if scene in PHONE else SCENES)[scene]
    k = screens.index(tool)
    moving = scene not in ("switch", "blackout")
    offsets = range(-2, 3) if moving else (0,)
    errors = {d: [] for d in offsets}
    for f in range(first, end):
        i = initial + ((f-first)//2 if moving else 0)
        x, y, w, h, cx, cy, span = viewport(scene, k, f)
        # Compare on the 480x270 area grid, ignoring only the illuminated rim.
        left, top = math.ceil(x/4)+2, math.ceil(y/4)+2
        right, bottom = math.floor((x+w)/4)-2, math.floor((y+h)/4)-2
        actual = movie[f, top:bottom, left:right]
        yy, xx = np.mgrid[top:bottom, left:right].astype(np.float32)
        xx = (cx + ((xx+0.5)*4-x-w/2)*span/w)/8 - 0.5
        yy = (cy + ((yy+0.5)*4-y-h/2)*span/w)/8 - 0.5
        for d in offsets:
            target = cv2.remap(ref[i+d], xx, yy, cv2.INTER_LINEAR)
            errors[d].append(float(cv2.absdiff(actual, target).mean()))
    avg = {k: float(np.mean(v)) for k, v in errors.items()}
    # The automatic stock lamp is held still. Do not infer frame timing from a hold.
    dynamic = moving and tool != "video"
    verdict = min(avg, key=avg.get) if dynamic else None
    return {"output_frames": [first, end-1], "source_frames": [initial, initial + ((end-first-1)//2 if moving else 0)],
            "mean_abs_luma": avg[0], "max_frame_mean_abs_luma": max(errors[0]),
            "worst_frame": first + int(np.argmax(errors[0])),
            "offset_cost": avg, "preferred_offset": verdict,
            "motion_required": dynamic}


def reference(film, ref, tool, cache):
    """Decode each verified 4K original once for all screen sizes in this run."""
    path = film / (tool + ".mp4")
    sha = ref["input_sha256"] if tool == "source" else ref["runs"][tool]["sha256"]
    key = (path, sha)
    if key not in cache:
        if digest(path) != sha:
            raise ValueError("unexpected film input")
        cache[key] = luma(path)
    return cache[key]


def feature(film, path, ref, portrait=False, cache=None):
    cache = {} if cache is None else cache
    scenes = PHONE if portrait else SCENES
    movie = luma(path, count=720 if portrait else 1860, portrait=portrait)
    results = {}
    for tool in ("video", "cels", "source"):
        if portrait and tool == "source":
            continue
        video = reference(film, ref, tool, cache)
        for scene, (_, _, _, screens) in scenes.items():
            if tool in screens:
                results[f"{scene}/{tool}"] = feature_panel(movie, video, scene, tool)
    passed = all(map(aligned, results.values()))
    return {"passed": passed, "sha256": digest(path), "panels": results,
            "frames_with_pictures": sum(e-s for s, e, _, _ in scenes.values()),
            "offset_units": "30 fps source frames. Null means a still or a stock drawing with insufficient motion."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film", type=Path)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--feature", type=Path)
    parser.add_argument("--hd", type=Path)
    parser.add_argument("--short", type=Path)
    args = parser.parse_args()
    ref = json.loads((args.film / "comparison.json").read_text())
    screen = luma(args.proof, True)
    result = {
        "proof_sha256": digest(args.proof),
        "dimensions": [W, H],
        "metric": "Mean absolute luma difference after area downsampling. Offsets in frames, tested on frames 2 through 763.",
        "panels": {},
    }
    cache = {}
    for i, tool in enumerate(("video", "cels")):
        data = score(screen[:, :, i*W:(i+1)*W], reference(args.film, ref, tool, cache))
        result["panels"][tool] = {"sha256": ref["runs"][tool]["sha256"], **data}
    del screen
    ok = all(map(aligned, result["panels"].values()))
    for name in ("feature", "hd", "short"):
        path = getattr(args, name)
        if path:
            result[name] = feature(args.film, path, ref, portrait=name == "short", cache=cache)
            ok = ok and result[name]["passed"]
    print(json.dumps({"passed": ok, **result}, indent=2, allow_nan=False))
    if not ok:
        raise ValueError("inspect the proof for drift or color mismatch")


if __name__ == "__main__":
    main()
