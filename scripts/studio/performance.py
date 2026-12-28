"""Extract evidence and propose face locations using optional local models."""

import math
import subprocess
from pathlib import Path

from common import Take, arguments, check, decode, directory, integer, local, native, save, sha


def configure(parser, command):
    arguments(parser)
    parser.add_argument("--source", type=Path, help="original movie for a take without a master")
    parser.add_argument("--roi", help="x,y,width,height for the initial subject")
    parser.add_argument("--shot", help="restrict to a single shot ID")
    parser.add_argument(
        "--slowdown",
        type=int,
        default=6,
        help="multiply focus-roll exposure lengths without changing the mask clock",
    )
    parser.add_argument("--min-area", type=int, default=12)
    parser.add_argument("--model", type=Path, help="optional local YuNet ONNX for face landmarks")
    parser.add_argument("--margin", type=float, default=0.25)


def execute(command, args):
    take = Take(args.take, getattr(args, "reviewed", None))
    source = take.master(args.source)
    with directory(args.output) as out:
        return faces(take, source, args, out)


def rect(text, take):
    if not text:
        return 0, 0, take.w, take.h
    x, y, w, h = (int(i) for i in text.split(","))
    check(
        x >= 0 and y >= 0 and w > 0 and h > 0 and x + w <= take.w and y + h <= take.h,
        "Crop or region outside the frame",
    )
    return x, y, w, h


def extract(source, folder, indices, crop=None, edge=None):
    """Extract by picture ordinal. A seek in rounded seconds can select an adjacent frame."""
    indices = sorted(set(indices))
    check(indices, "No frame selected")
    folder.mkdir(exist_ok=True)
    size = len(indices) if indices[-1] - indices[0] + 1 == len(indices) else 1500
    for offset in range(0, len(indices), size):
        batch = indices[offset : offset + size]
        expression = (
            f"between(n\\,{batch[0]}\\,{batch[-1]})"
            if batch[-1] - batch[0] + 1 == len(batch)
            else "+".join(f"eq(n\\,{k})" for k in batch)
        )
        chain = ["select=" + expression, "format=rgba"]
        if crop:
            x, y, w, h = crop
            chain.append(f"crop={w}:{h}:{x}:{y}:exact=1")
        if edge:
            chain.append(f"scale={edge}:{edge}:force_original_aspect_ratio=decrease:flags=lanczos")
        decode(
            "-i",
            source,
            "-map",
            "0:v:0",
            "-an",
            "-vf",
            ",".join(chain),
            "-fps_mode",
            "passthrough",
            "-frames:v",
            len(batch),
            "-threads:v",
            1,
            "-start_number",
            0,
            "-n",
            folder / "pick-%06d.png",
        )
        for index, number in enumerate(batch):
            (folder / f"pick-{index:06d}.png").rename(folder / f"f{number}.png")


def picture_stream(take, source):
    import numpy as np

    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-protocol_whitelist",
        "file",
        "-filter_threads",
        "1",
        "-i",
        str(source),
        "-map",
        "0:v:0",
        "-an",
        "-fps_mode",
        "passthrough",
        "-threads:v",
        "1",
        "-pix_fmt",
        "bgr24",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL) as pipe:
        try:
            for index in range(take.n):
                buf = pipe.stdout.read(take.w * take.h * 3)
                check(len(buf) == take.w * take.h * 3, f"Short frame at {index}")
                yield index, np.frombuffer(buf, dtype=np.uint8).reshape(take.h, take.w, 3)
            check(not pipe.stdout.read(1) and pipe.wait() == 0, "Reader failed or saw extra pictures")
        finally:
            if pipe.poll() is None:
                pipe.kill()


def bbox(take, x, y, w, h):
    width, height = max(1, min(take.w, round(w))), max(1, min(take.h, round(h)))
    return max(0, min(take.w - width, round(x))), max(0, min(take.h - height, round(y))), width, height


def sample(index, box, confidence, **details):
    x, y, w, h = box
    return dict(frame=index, x=x, y=y, width=w, height=h, confidence=round(float(confidence), 5), **details)


def shot_range(take, args):
    if args.shot:
        s = take.shot(args.shot)
        return range(s["start"], s["end"])
    check(len(take.shots) == 1, "Select one --shot for tracking. Link identities across cuts in review")
    return range(take.n)


def focus(take, source, positions, out, margin, args):
    region = shot_range(take, args)
    integer(args.slowdown, 1, 32, "slowdown")
    check(0 <= margin <= 4, "Choose a margin between 0 and 4")
    check(positions, "No subject to reframe")
    w = min(take.w, math.ceil(max(s["width"] for s in positions) * (1 + margin * 2)))
    h = min(take.h, math.ceil(max(s["height"] for s in positions) * (1 + margin * 2)))
    found = {s["frame"]: s for s in positions}
    current = positions[0]
    origins = []
    for i in region:
        current = found.get(i, current)
        x = current["x"] + (current["width"] - w) / 2
        y = current["y"] + (current["height"] - h) / 2
        left, top, _, _ = bbox(take, x, y, w, h)
        origins.append([left, top])
    save(
        out / "crop.json",
        take.record(
            width=w, height=h, origins=origins, first=region.start, stop=region.stop, slowdown=args.slowdown
        ),
    )
    proof = native("reframe", take.root, source, "--crop", out / "crop.json", "-o", out / "focus.mov")
    check(proof["exact"], "Focus roll failed readback")
    save(out / "verification.json", proof)


def faces(take, source, args, out):
    import cv2

    cv2.setNumThreads(1)
    region = shot_range(take, args)
    minimum = integer(args.min_area, 1, take.w * take.h, "minimum area")
    seed = rect(args.roi, take)
    if args.model:
        model = cv2.FaceDetectorYN.create(str(local(args.model)), "", (take.w, take.h), 0.78, 0.3, 500)
    else:
        model = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    positions, issues = [], []
    previous = None
    for i, pic in picture_stream(take, source):
        if i not in region:
            continue
        if args.model:
            _, raw = model.detect(pic)
        else:
            raw = model.detectMultiScale(cv2.cvtColor(pic, cv2.COLOR_BGR2GRAY), 1.12, 6, minSize=(24, 24))
        candidates = []
        for row in raw if raw is not None else []:
            x, y, w, h = map(float, row[:4])
            if w * h < minimum:
                continue
            cx, cy = x + w / 2, y + h / 2
            if previous is None:
                a, b, c, d = seed
                if not (a <= cx < a + c and b <= cy < b + d):
                    continue
                score = -w * h
            else:
                px, py, pw = previous
                score = math.hypot(px - cx, py - cy) / pw + abs(math.log(w / pw))
                if score > 1.3:
                    continue
            item = sample(i, bbox(take, x, y, w, h), float(row[-1]) if args.model else 0)
            if args.model:
                item["points"] = {
                    name: [round(float(x), 2), round(float(y), 2)]
                    for name, (x, y) in zip(
                        ("right_eye", "left_eye", "nose", "right_lip", "left_lip"), row[4:14].reshape(5, 2)
                    )
                }
            else:
                item["confidence"] = None
            candidates.append((score, (cx, cy, w), item))
        if not candidates:
            issues.append({"frame": i, "reason": "no detection"})
            continue
        if len(candidates) > 1:
            issues.append({"frame": i, "reason": "multiple faces"})
        _, previous, sample_i = min(candidates, key=lambda item: item[0])
        positions.append(sample_i)
    if positions:
        focus(take, source, positions, out, args.margin, args)
    info = take.record(
        method="YuNet" if args.model else "frontal cascade",
        positions=positions,
        issues=issues,
        crop_on_miss="hold nearest previous detection, first before entry",
        model_sha256=sha(args.model) if args.model else None,
    )
    save(out / "faces.json", info)
    return {"observations": len(positions), "flags": len(issues), "clip": bool(positions)}
