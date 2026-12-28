"""Local OCR. Sample arbitrary pictures or follow one fixed line of outlined captions."""

import bisect
import csv
import re
import subprocess

from common import ROOT, check, inside, local, save, sha
from performance import rect
from sound import subtitle


def read_words(file, lang, models, offset=(0, 0), raw_line=False):
    band = isinstance(file, bytes)
    cmd = [
        ROOT / "scripts/rea-ocr",
        "stdin" if band else file,
        "stdout",
        "-l",
        lang,
        "--psm",
        "13" if raw_line else "7" if band else "11",
    ]
    if models:
        cmd.extend(["--tessdata-dir", models])
    # A local language folder can contain only the desired traineddata.
    # Avoid depending on the presence of Tesseract's optional tsv config.
    response = subprocess.run(
        [*cmd, "-c", "tessedit_create_tsv=1"], input=file if band else b"", capture_output=True
    )
    check(response.returncode == 0, response.stderr.decode(errors="replace")[-1024:])
    raw = response.stdout.decode()
    check(raw.startswith("level\tpage_num\t"), "Tesseract did not return word boxes")
    for row in csv.DictReader(raw.splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row["level"] == "5" and row["text"].strip():
            x, y, w, h = [int(row[k]) for k in ("left", "top", "width", "height")]
            yield dict(
                text=row["text"].strip(),
                confidence=float(row["conf"]),
                box=[offset[0] + x, offset[1] + y, w, h],
            )


def scan(take, book, extra, args):
    check((ROOT / "target/ocr/usr/bin/tesseract").is_file(), "Run ./rea setup-ocr first")
    check(re.fullmatch(r"[A-Za-z0-9_]+(?:\+[A-Za-z0-9_]+)*", args.ocr), "Use local Tesseract language IDs")
    check(0 <= args.ocr_min <= 100, "Use an OCR confidence from zero to 100")
    if args.tessdata:
        args.tessdata = args.tessdata.resolve(strict=True)
        for name in args.ocr.split("+"):
            inside(args.tessdata, name + ".traineddata")
    if args.ocr_band:
        return follow(take, book, extra, args)
    samples = []
    for index, row in enumerate(take.shots.values(), 1):
        sid = row["id"]
        key = take.decisions.get(sid, {}).get("key", row["key"])
        for frame, name in {row["start"]: "first", key: "key", row["end"] - 1: "last"}.items():
            file = f"frames/{index}-{name}.png"
            words = [
                w
                for w in read_words(inside(book, file), args.ocr, args.tessdata)
                if w["confidence"] >= args.ocr_min and any(ch.isalnum() for ch in w["text"])
            ]
            sample = dict(id=sid, file=file, words=words, **take.moment(frame))
            samples.append(sample)
            if words:
                extra[sid]["reading"].append(sample)
    save(
        book / "packaging/ocr.json",
        take.record(
            language=args.ocr,
            samples=samples,
            min_confidence=args.ocr_min,
            caveat="Sparse Tesseract estimates. Boxes use pixels of the corresponding picture. Inspect every reading.",
        ),
    )
    return dict(sampled=len(samples), words=sum(len(s["words"]) for s in samples))


def bands(take, source, box):
    import numpy as np

    x, y, w, h = box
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
        source,
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        f"crop={w}:{h}:{x}:{y}:exact=1,format=gray",
        "-fps_mode",
        "passthrough",
        "-threads:v",
        "1",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL) as child:
        try:
            for index in range(take.n):
                buf = child.stdout.read(w * h)
                check(len(buf) == w * h, f"Short OCR band at frame {index}")
                yield np.frombuffer(buf, np.uint8).reshape(h, w)
            check(not child.stdout.read(1) and child.wait() == 0, "Unexpected OCR frame count")
        finally:
            if child.poll() is None:
                child.kill()


def glyphs(gray):
    """Find light lettering enclosed by a dark stroke, in a user-specified band."""
    import cv2
    import numpy as np

    height, width = gray.shape
    n, labels, stats, _ = cv2.connectedComponentsWithStats(np.uint8(gray > 174))
    accept = np.zeros(n, bool)
    # A one-pixel ring can land entirely on the anti-aliased edge of
    # straight stems. Inspect the next pixel of the actual outline too.
    radius = max(2, round(height / 80))
    kernel = np.ones((radius * 2 + 1, radius * 2 + 1), np.uint8)
    for i, (x, y, w, h, area) in enumerate(stats[1:], 1):
        if (
            min(x, y, width - x - w, height - y - h) < radius
            or area < max(5, 0.0018 * height**2)
            or h < height / 18
            or w > height * 0.83
            or w > h * 1.95
        ):
            continue
        slices = (slice(y - radius, y + h + radius), slice(x - radius, x + w + radius))
        inside = labels[slices] == i
        boundary = (cv2.dilate(np.uint8(inside), kernel) > 0) & ~inside
        rim = gray[slices][boundary]
        if len(rim) and np.count_nonzero(rim < 85) * 2 >= len(rim):
            accept[i] = True
    # Anchor the line on a letter body near the middle of the nominated
    # band. Keep its neighbours, including detached dots and punctuation.
    spans = []
    visible = np.flatnonzero(accept)
    for i in visible:
        x, y, w, h, area = map(int, stats[i])
        if h >= 0.24 * height and 0.32 * height < y + h / 2 < 0.73 * height:
            spans.append((x, x + w, i, area))
    accept[:] = False
    groups = []
    for left, right, index, weight in sorted(spans):
        if not groups or left - groups[-1][1] > 0.49 * height:
            groups.append([left, right, weight])
        else:
            groups[-1][1] = max(groups[-1][1], right)
            groups[-1][2] += weight
    if groups:
        left, right, _ = max(groups, key=lambda g: g[2] / (1 + abs(g[0] + g[1] - width) / width))
        for i in visible:
            x, y, w, h, _ = stats[i]
            if x + w >= left - 0.23 * height and x <= right + 0.23 * height:
                accept[i] = True
    return np.uint8(accept[labels]) * 255


def runs(frames):
    """A word may scale or shimmer in place. Group by the overlap of the actual strokes."""
    import cv2
    import numpy as np

    start = 0
    anchor = occupancy = None
    count = 0
    end = 0

    def stable(steps):
        # Moving details can share the outline color. A letter must persist
        # through most of the exposure before it enters the recognition image.
        return np.uint8(occupancy >= steps * 0.62) * 255

    for index, gray in enumerate(frames):
        end = index + 1
        ink = glyphs(gray)
        size = cv2.countNonZero(ink)
        if size < gray.shape[0] ** 2 * 0.018:
            size = 0
        if count and size and 2 * cv2.countNonZero(cv2.bitwise_and(anchor, ink)) >= 0.65 * (count + size):
            occupancy += ink > 0
            continue
        if count:
            yield start, index, stable(index - start)
        start, count, anchor = index, size, ink
        if size:
            occupancy = np.uint32(ink > 0)
    if count:
        yield start, end, stable(end - start)


def match_script(cues, reference):
    """Transfer supplied punctuation and spacing only across a perfect lexical match.

    The observed intervals remain authoritative. A missing letter, an extra
    number or a boundary in the middle of a supplied word blocks the proposal.
    """

    def normalize(text):
        return "".join(ch for ch in text.casefold() if ch.isalnum())

    if not cues or not reference:
        return []
    source = " ".join(cue["text"] for cue in reference).split()
    if not source or any(not normalize(word) for word in source):
        return []
    result = []
    index = 0
    for cue in cues:
        text = normalize(cue["text"])
        if not text:
            return []
        start = index
        found = ""
        while index < len(source) and len(found) < len(text):
            found += normalize(source[index])
            index += 1
        if found != text:
            return []
        result.append(dict(cue, text=" ".join(source[start:index])))
    return result if index == len(source) else []


def follow(take, book, extra, args):
    import cv2

    cv2.setNumThreads(1)
    box = rect(args.ocr_band, take)
    if args.input.is_dir() and not args.source:
        source = take.master()
    else:
        source = local(args.source or args.input)
        check(sha(source) == take.ids["source_sha256"], "OCR source differs from the take")
    samples = []
    transcript = []
    ids = list(take.shots)
    cuts = take.scene["cuts"]
    tries = 0
    for first, stop, mask in runs(bands(take, source, box)):
        tries += 1
        x, y, w, h = cv2.boundingRect(mask)
        if not w or not h:
            continue
        pad = max(4, round(h * 0.24))
        crop = cv2.copyMakeBorder(
            255 - mask[y : y + h, x : x + w], pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=255
        )
        ok, data = cv2.imencode(".png", crop)
        check(ok, "Could not prepare local OCR sample")
        actual = data.tobytes()
        origin = (box[0] + x - pad, box[1] + y - pad)
        # Short words without an ascender can leave Tesseract's automatic line
        # segmentation empty. Ask for a raw line before dropping a visible run.
        for raw in (False, True):
            words = [
                w
                for w in read_words(actual, args.ocr, args.tessdata, origin, raw_line=raw)
                if any(c.isalnum() for c in w["text"])
            ]
            if words:
                break
        if not words:
            continue
        confidence = sum(w["confidence"] for w in words) / len(words)
        if confidence < args.ocr_min:
            continue
        sid = ids[bisect.bisect_right(cuts, first) - 1]
        sample = dict(
            id=sid,
            words=words,
            end=stop,
            end_ns=take.times[stop],
            confidence=confidence,
            **take.moment(first),
        )
        samples.append(sample)
        extra[sid]["reading"].append(sample)
        text = (" " if args.ocr.split("+")[0] not in {"chi_sim", "chi_tra", "jpn"} else "").join(
            w["text"] for w in words
        )
        if transcript and transcript[-1]["text"] == text and transcript[-1]["end_ns"] == take.times[first]:
            transcript[-1]["end_ns"] = take.times[stop]
        else:
            transcript.append(dict(start_ns=take.times[first], end_ns=take.times[stop], text=text))
    subtitle(book / "packaging/estimated.srt", transcript)
    proposed = match_script(transcript, take.b["cues"])
    if proposed:
        subtitle(book / "packaging/aligned.srt", proposed)
    save(
        book / "packaging/ocr.json",
        take.record(
            language=args.ocr,
            samples=samples,
            band=box,
            cues=transcript,
            script_aligned=proposed,
            min_confidence=args.ocr_min,
            candidates=tries,
            caveat="Estimated bright outlined captions only. Check timing and spelling against the original.",
        ),
    )
    return dict(
        sampled=take.n,
        candidates=tries,
        cues=len(transcript),
        script_aligned=len(proposed),
        words=sum(len(s["words"]) for s in samples),
    )
