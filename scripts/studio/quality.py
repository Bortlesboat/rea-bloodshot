"""Local diagnostics with cited evidence and evaluation against independent labels."""

import bisect
import difflib
import html
import math
import re
import statistics
import time
from collections import Counter
from pathlib import Path

from common import (
    ROOT,
    Take,
    arguments,
    check,
    color,
    directory,
    integer,
    load,
    local,
    native,
    probe,
    run,
    save,
    sha,
)
from editorial import json_script
from performance import extract
from sound import tokens, validate_speech


def configure(p, cmd):
    arguments(p, take=False)
    if cmd == "diagnose":
        p.add_argument("reference", type=Path)
        p.add_argument("candidate", type=Path)
        p.add_argument("--sound", action="store_true", help="compare decoded PCM, rate, layout and offset")
        p.add_argument("--project", type=Path, help="attach source-bound track evidence")
        select = p.add_mutually_exclusive_group()
        select.add_argument("--ink", help="RRGGBB or RRGGBB:tolerance")
        select.add_argument("--track", help="use the observed ink of one stable-color track")
        p.add_argument("--reference-srt", type=Path)
        p.add_argument("--candidate-srt", type=Path)
        p.add_argument("--limit", type=int, default=5)
    else:
        p.add_argument("labels", type=Path, help="versioned JSON or YAML evaluation cases")
        p.add_argument("--only", help="comma-separated case IDs")
        p.add_argument("--tolerance", type=int, default=0, help="allowed boundary offset in pictures")
        p.add_argument("--strict", action="store_true", help="exit nonzero on measured misses")
        if cmd == "benchmark":
            p.add_argument("--asr", action="store_true", help="use included audio with cached base.en")


def execute(command, args):
    if command == "diagnose":
        return diagnose(args)
    return evaluate(args, command == "benchmark")


def srt_difference(left, right, clock=None):
    a, b = native("cues", local(left)), native("cues", local(right))

    def normalized(rows):
        return [tuple(tokens(row["text"])) or (row["text"],) for row in rows]

    comparisons = []
    matcher = difflib.SequenceMatcher(None, normalized(a), normalized(b), autojunk=False)
    for kind, i, j, u, v in matcher.get_opcodes():
        if kind != "equal":
            comparisons.append(
                dict(
                    kind=kind,
                    reference=[i, j],
                    candidate=[u, v],
                    advice="Check wording, cue grouping and order. Alignment is unknown.",
                )
            )
            continue
        for n in range(j - i):
            ref, cand = a[i + n], b[u + n]
            first = cand["start_ns"] - ref["start_ns"]
            last = cand["end_ns"] - ref["end_ns"]
            if first or last:
                row = dict(
                    kind="timing",
                    reference=i + n,
                    candidate=u + n,
                    start_delta_ns=first,
                    end_delta_ns=last,
                    advice="Subtract the signed differences from the candidate boundaries.",
                )
                if clock:
                    row.update(
                        reference_frame=bisect.bisect_right(clock, ref["start_ns"]) - 1,
                        candidate_frame=bisect.bisect_right(clock, cand["start_ns"]) - 1,
                    )
                comparisons.append(row)
    return dict(reference=len(a), candidate=len(b), differences=comparisons)


def intersection(a, b):
    return (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))


def area(rect):
    return max(0, rect[2] - rect[0]) * max(0, rect[3] - rect[1])


def corners(pos):
    return (pos["x"], pos["y"], pos["x"] + pos["width"], pos["y"] + pos["height"])


def attribution(take, region, track):
    i, bounds = region["frame"], region["bounds"]
    sid = "s" + str(take.scene["cuts"][bisect.bisect_right(take.scene["cuts"], i) - 1])
    shot = take.shot(sid)
    touched = []
    for path in shot["tracks"]:
        index = bisect.bisect_left(path["samples"], i, key=lambda x: x["frame"])
        if index == len(path["samples"]) or path["samples"][index]["frame"] != i:
            continue
        item = path["samples"][index]
        box = corners(item)
        if area(intersection(bounds, box)):
            touched.append(dict(id=path["id"], box=box, layer=item["layer"]))
    touched.sort(key=lambda x: x["layer"])
    order = []
    # A shared bounding box is only a hypothesis, so give the exact layers
    # and overlap for inspection. Do not automatically change depth.
    for k, low in enumerate(touched):
        for high in touched[k + 1 :]:
            if track and track not in (low["id"], high["id"]):
                continue
            overlap = intersection(low["box"], high["box"])
            if area(intersection(overlap, bounds)) >= 0.8 * area(bounds):
                order.append([low["id"], high["id"]])
    return dict(shot=sid, tracks=[p["id"] for p in touched], possible_occlusion=order)


def ranked_crops(out, source, candidate, geometry, rows):
    from PIL import Image

    w, h = geometry
    panels = []
    if rows:
        for name, path in (("before", source), ("after", candidate)):
            folder = out / name
            extract(path, folder, [item["frame"] for item in rows])
            for item in rows:
                x0, y0, x1, y1 = item["bounds"]
                bounds = (max(0, x0 - 12), max(0, y0 - 12), min(w, x1 + 12), min(h, y1 + 12))
                image = folder / f"f{item['frame']}.png"
                item["crop"] = bounds
                with Image.open(image) as pic:
                    window = pic.crop(bounds)
                window.save(image)
        for item in rows:
            frame = item["frame"]
            desc = html.escape(item["advice"])
            labels = html.escape(", ".join(item.get("tracks", [])))
            images = "".join(
                f'<figure><img src="{k}/f{frame}.png" alt="{k}"><figcaption>{k.title()}</figcaption></figure>'
                for k in ("before", "after")
            )
            panels.append(f"<section><h2>F{frame} · {labels}</h2><p>{desc}</p><div>{images}</div></section>")
    return panels


def diagnose(args):
    take = Take(args.project) if args.project else None
    source = take.master(args.reference) if take else local(args.reference)
    candidate = local(args.candidate)
    ink = args.ink
    if args.track:
        check(take and args.track in take.tracks, "Select a valid track from --project")
        values = {s["rgb"] for s in take.tracks[args.track]["samples"]}
        check(len(values) == 1, "Changing fill. Supply a stable --ink or inspect the full difference")
        ink = f"{values.pop():06x}"
    integer(args.limit, 1, 30, "crop limit")
    check(bool(args.reference_srt) == bool(args.candidate_srt), "Supply both caption files")
    with directory(args.output) as out:
        refclock = native("probe", source)
        report = native(
            "compare", source, candidate, "-o", out / "comparison", *(["--ink", ink] if ink else [])
        )
        verdict = report["verdict"]
        metadata = {}
        for label in (
            "timing_errors",
            "first_time_mismatch",
            "frame_count",
            "candidate_frames",
            "color_matches",
            "dimensions_match",
            "duration_matches",
            "aspect_matches",
            "native_format",
            "native_metadata_matches",
            "matched_native_frames",
            "first_native_mismatch",
        ):
            metadata[label] = verdict[label]
        data = dict(
            version=1,
            reference_sha256=sha(source),
            candidate_sha256=sha(candidate),
            geometry_and_clock=metadata,
            first_pixel=verdict["first_pixel_mismatch"],
            reference_exact=verdict["exact"],
            issues=[],
            ranked=[],
            ink=ink,
        )
        issues = data["issues"]
        if args.sound:

            def sound_info(path):
                streams = probe(path, "stream=codec_type,start_time,channels,sample_rate")["streams"]
                sound = next((a for a in streams if a["codec_type"] == "audio"), None)
                if not sound:
                    return None
                picture = next(v for v in streams if v["codec_type"] == "video")
                return {
                    "rate": int(sound["sample_rate"]),
                    "channels": sound["channels"],
                    "offset_us": round(
                        1e6 * (float(sound.get("start_time", 0)) - float(picture.get("start_time", 0)))
                    ),
                }

            a, b = sound_info(source), sound_info(candidate)
            data["sound"] = {"reference": a, "candidate": b}
            if a and b:
                audio_check = native("verify", source, candidate, "--sound", "--bgra", allowed=(0, 1))
                data["audio_matches"] = audio_check["audio_matches"]
                difference = b["offset_us"] - a["offset_us"]
                data["sound"]["offset_delta_us"] = difference
                if not data["audio_matches"]:
                    if abs(difference) > 2 + 1_000_000 // a["rate"]:
                        issues.append(
                            f"Check audio start. The candidate is {difference / 1000:+.3f} ms from the source."
                        )
                    if a["rate"] != b["rate"] or a["channels"] != b["channels"]:
                        issues.append("Restore audio sample rate and channel count.")
                    issues.append("Verify decoded audio samples and start offset after the edit.")
            else:
                data["audio_matches"] = a == b
                if a != b:
                    issues.append(
                        "Restore the missing audio track."
                        if a
                        else "Unexpected audio. Check export settings."
                    )
        if (
            not all(
                verdict[k]
                for k in ("dimensions_match", "duration_matches", "aspect_matches", "color_matches")
            )
            or verdict["timing_errors"]
        ):
            issues.append("Restore raster size, color and presentation intervals before comparing the edit.")
        if verdict["native_metadata_matches"] is False:
            issues.append("Restore the native sample format, range and matrix before checking source planes.")
        if verdict["first_native_mismatch"] is not None:
            issues.append(
                f"Check chroma, sample depth and native corrections at F{verdict['first_native_mismatch']}."
            )
        if args.reference_srt:
            data["captions"] = srt_difference(
                args.reference_srt, args.candidate_srt, take.times if take else None
            )
            if data["captions"]["differences"]:
                issues.append("Correct the listed subtitle differences on the original presentation clock.")
        if verdict["dimensions_match"]:
            repairs = load(out / "comparison/repairs.json")
            metrics = load(out / "comparison/frames.json")
            data.update(
                lag_frames=repairs["lag"],
                mask_iou=repairs["overlap"],
                ink_missing_frames=repairs["missing"],
                ink_extra_frames=repairs["extra"],
            )
            if repairs["lag"]:
                delta = -repairs["lag"]
                issues.append(
                    f"Candidate timing offset. Test moving the pictures {delta:+d} frames, then compare again."
                )
            regions = [s for s in repairs["regions"] if s["bounds"]]
            if args.track:
                valid = {s["frame"] for s in take.tracks[args.track]["samples"]}
                regions = [r for r in regions if r["frame"] in valid]
                data["scope"] = "Global ink measurements. Crops use observed frames for the selected track."
            if regions:
                data["first_region"] = regions[0]["frame"]
                ranked = sorted(regions, key=lambda a: (-metrics[a["frame"]]["mae"], a["frame"]))[
                    : args.limit
                ]
                if regions[0] not in ranked and args.limit > 1:
                    ranked[-1] = regions[0]
                for region in ranked:
                    i = region["frame"]
                    row = dict(region, **metrics[i])
                    if take:
                        row.update(attribution(take, region, args.track))
                        row.update(time_ns=take.times[i])
                        if row["possible_occlusion"]:
                            row["advice"] = (
                                "Check the foreground order and protection matte for the intersecting layers."
                            )
                    if not row["advice"]:
                        row["advice"] = "Check the affected region's position, fill and opacity."
                    data["ranked"].append(row)
                if repairs["missing"]:
                    issues.append("Missing ink. Check the asset lifetime and visibility.")
                if repairs["extra"]:
                    issues.append("Extra ink. Check the out point or an occluding foreground.")
                offsets = [r for r in regions if r["dx"] is not None and r["dy"] is not None]
                depth = any(item.get("possible_occlusion") for item in data["ranked"])
                if depth:
                    issues.append(
                        "Check foreground order. The changed region lies inside overlapping tracked subjects."
                    )
                if offsets and not repairs["lag"] and not depth:
                    dx = statistics.median(s["dx"] for s in offsets)
                    dy = statistics.median(s["dy"] for s in offsets)
                    data["median_offset_px"] = [dx, dy]
                    if max(abs(dx), abs(dy)) >= 0.5:
                        issues.append(
                            f"Median displacement. Test a translation of ({-dx + 0.0:.2f}, {-dy + 0.0:.2f}) px."
                        )
        panels = ranked_crops(out, source, candidate, (refclock["width"], refclock["height"]), data["ranked"])
        save(out / "diagnosis.json", data)
        top = f"Compared {report['compared']} pictures. First pixel mismatch {data['first_pixel']}."
        intro = "".join(f"<li>{html.escape(i)}</li>" for i in issues)
        (out / "report.html").write_text(
            """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Rea | Edit checks</title>
<style>body{max-width:960px;margin:auto;padding:5%;font:16px/1.6 system-ui;color:#19263b;background:#f3f6fa}
div{display:grid;grid-template-columns:1fr 1fr;gap:12px}section{background:white;border-radius:14px;padding:20px;margin:20px auto}
figure{margin:0}img{width:100%;max-height:460px;object-fit:contain;background:#f4f6f8;image-rendering:pixelated}
figcaption{font-weight:600;color:#2258bc}</style><h1>Edit checks</h1>"""
            + top
            + "<ul>"
            + intro
            + "</ul>"
            + "".join(panels)
            + "</html>"
        )
        return dict(exact=data["reference_exact"] and not issues, issues=issues, ranked=len(data["ranked"]))


def rate(n, d):
    return n / d if d else None


def match_events(truth, candidates, tolerance):
    """One-to-one matches in temporal order. No repeated credit for neighbouring cuts."""
    expected = sorted(truth)
    found = sorted(candidates)
    pairs, missing, extra = [], [], []
    i, j = 0, 0
    while i < len(expected) and j < len(found):
        if found[j] < expected[i] - tolerance:
            extra.append(found[j])
            j += 1
        elif expected[i] < found[j] - tolerance:
            missing.append(expected[i])
            i += 1
        else:
            pairs.append([expected[i], found[j]])
            i += 1
            j += 1
    return dict(
        expected=len(expected),
        found=len(found),
        matched=len(pairs),
        pairs=pairs,
        missing=missing + expected[i:],
        extra=extra + found[j:],
        precision=rate(len(pairs), len(found)),
        recall=rate(len(pairs), len(expected)),
        f1=rate(2 * len(pairs), len(found) + len(expected)),
    )


def distance(left, right):
    if len(left) < len(right):
        return distance(right, left)
    prev = list(range(len(right) + 1))
    for i, x in enumerate(left, 1):
        row = [i]
        for j, y in enumerate(right, 1):
            row.append(min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = row
    return prev[-1]


def track_score(take, labels):
    measurements = []
    for ref in labels:
        check(ref["samples"], "Each reference track needs at least one observation")
        expected = {integer(s["frame"], 0, take.n - 1, "label frame"): s for s in ref["samples"]}
        check(len(expected) == len(ref["samples"]), "Duplicate track observations")
        first = next((e for e in expected.values() if e.get("visible", True)), None)
        check(first, "Need a visible reference point to bind identity")

        def error(pred, label):
            return math.hypot(
                pred["x"] + pred["width"] / 2 - label["cx"], pred["y"] + pred["height"] / 2 - label["cy"]
            )

        options = []
        for tid, path in take.tracks.items():
            if "kind" in ref and ref["kind"] != path["kind"]:
                continue
            anchor = next((s for s in path["samples"] if s["frame"] == first["frame"]), None)
            if anchor and ("ink" not in ref or anchor["rgb"] == color(ref["ink"])):
                options.append((error(anchor, first), tid))
        if "id" in ref:
            check(ref["id"] in take.tracks, "Unknown explicit track ID")
            tid = ref["id"]
        else:
            tid = min(options)[1] if options and min(options)[0] <= ref.get("anchor_px", 10) else None
        rows = take.tracks[tid]["samples"] if tid else []
        predicted = {s["frame"]: s for s in rows}
        passed = 0
        offsets = []
        skipped = []
        for frame, e in expected.items():
            actual = predicted.get(frame)
            if not e.get("visible", True):
                ok = actual is None
            elif actual is None:
                ok = False
            else:
                offset = error(actual, e)
                offsets.append(offset)
                ok = offset <= ref.get("tolerance_px", 2)
            if ok:
                passed += 1
            else:
                skipped.append(frame)
        measurements.append(
            dict(
                id=tid,
                observations=len(expected),
                matched=passed,
                mean_error_px=statistics.fmean(offsets) if offsets else None,
                max_error_px=max(offsets, default=None),
                missed_frames=skipped,
            )
        )
    return measurements


def correction_peaks(frames):
    """Keep the first maximum in each span so short errors survive the plot."""
    step = (len(frames) + 255) // 256
    peaks = []
    for start in range(0, len(frames), step):
        sample = range(start, min(start + step, len(frames)))
        i = max(sample, key=lambda j: frames[j]["changed_pixels"])
        peaks.append([i, frames[i]["changed_pixels"]])
    return {"step": step, "peaks": peaks}


def score(take, truth, speech, tolerance):
    n = take.n
    changed = sum(f["changed_pixels"] for f in take.frames)
    total = n * take.w * take.h
    data = dict(
        frames=n,
        shots=len(take.shots),
        duration_ns=take.times[-1],
        changed_pixels=changed,
        pixels=total,
        corrected_fraction=changed / total,
        corrections=correction_peaks(take.frames),
        traced=take.summary["traced"],
        base_exact=take.summary["exact_before_detail"],
        display_detail_bytes=take.summary["detail_bytes"],
        native_detail_bytes=take.summary["native_detail_bytes"],
        plate_count=take.summary["plates"],
        track_count=len(take.tracks),
        untracked_shots=sum(not s["tracks"] for s in take.shots.values()),
        ambiguous=sum(t["ambiguous"] for t in take.tracks.values()),
        base_ssim=statistics.fmean(f["sampled_ssim"] for f in take.frames),
    )
    failures = []
    allowed = {
        "cuts",
        "frames",
        "max_changed_fraction",
        "tracks",
        "categories",
        "speech",
        "onsets_ns",
        "onset_tolerance_ns",
        "captions",
        "caption_tolerance_ns",
        "min_base_exact",
        "max_word_error",
    }
    check(isinstance(truth, dict) and truth and truth.keys() <= allowed, "Unexpected or empty truth fields")
    if "frames" in truth and truth["frames"] != n:
        failures.append("frame count")
    if "cuts" in truth:
        cuts = [integer(k, 1, n - 1, "boundary") for k in truth["cuts"] if k != 0]
        check(cuts == sorted(set(cuts)), "Duplicate or unordered reference cuts")
        data["cuts"] = match_events(cuts, take.scene["cuts"][1:], tolerance)
        if data["cuts"]["missing"] or data["cuts"]["extra"]:
            failures.append("boundaries")
    if "categories" in truth:
        measurements = []
        for item in truth["categories"]:
            at = integer(item["frame"], 0, n - 1, "category frame")
            sid = "s" + str(take.scene["cuts"][bisect.bisect_right(take.scene["cuts"], at) - 1])
            shot = take.shot(sid)
            label = item["field"]
            check(label in ("medium_hint", "role_hint", "route", "boundary_hint"), "Unknown category")
            measurements.append(
                dict(
                    frame=at,
                    field=label,
                    expected=item["value"],
                    actual=shot[label],
                    matched=shot[label] == item["value"],
                )
            )
        if any(not m["matched"] for m in measurements):
            failures.append("categories")
        data["categories"] = measurements
    if "tracks" in truth:
        data["tracks"] = track_score(take, truth["tracks"])
        if any(t["missed_frames"] for t in data["tracks"]):
            failures.append("track identity or position")
    if "onsets_ns" in truth:
        actual = [t for s in take.shots.values() for t in s["onset_ns"]]
        data["attacks"] = match_events(truth["onsets_ns"], actual, truth.get("onset_tolerance_ns", 40000000))
        if data["attacks"]["missing"] or data["attacks"]["extra"]:
            failures.append("sound attacks")
    if "captions" in truth:
        actual = take.b["cues"]
        errors = []
        cap = truth.get("caption_tolerance_ns", 0)
        for i in range(max(len(actual), len(truth["captions"]))):
            if i >= len(actual) or i >= len(truth["captions"]):
                errors.append(i)
                continue
            expected = truth["captions"][i]
            check(expected and set(expected) <= set(("start_ns", "end_ns", "text")), "Invalid caption label")
            for attr, target in expected.items():
                if (attr == "text" and target != actual[i]["text"]) or (
                    attr != "text" and abs(target - actual[i][attr]) > cap
                ):
                    errors.append(i)
                    break
        data["captions"] = dict(expected=len(truth["captions"]), found=len(actual), errors=errors)
        if errors:
            failures.append("captions")
    if "speech" in truth:
        check(speech is not None, "No transcript for the speech benchmark")
        check(speech.get("source_sha256") == take.ids["source_sha256"], "Speech belongs to different media")
        if speech.get("clock_sha256") is not None:
            validate_speech(take, speech)
        ref = tokens(truth["speech"])
        hyp = tokens(" ".join(s["text"] for s in speech["segments"]))
        edits = distance(ref, hyp)
        data["speech"] = dict(
            reference_words=len(ref), recognized_words=len(hyp), edits=edits, wer=rate(edits, len(ref))
        )
        if edits > len(ref) * truth.get("max_word_error", 0):
            failures.append("word error")
    if changed / total > truth.get("max_changed_fraction", 1):
        failures.append("corrected area")
    if data["base_exact"] < truth.get("min_base_exact", 0):
        failures.append("uncorrected frames")
    data["failures"] = failures
    return data


def rollup(rows):
    total = Counter()
    for r in rows:
        total.update({k: r[k] for k in ("frames", "base_exact", "changed_pixels", "pixels")})
        if "cuts" in r:
            for field in ("matched", "found", "expected"):
                total[field] += r["cuts"][field]
        for t in r.get("tracks", []):
            total["observations"] += t["observations"]
            total["matched_positions"] += t["matched"]
        for item in r.get("categories", []):
            total["categories"] += 1
            total["category_matches"] += int(item["matched"])
        if "speech" in r:
            total["edits"] += r["speech"]["edits"]
            total["words"] += r["speech"]["reference_words"]
    checked = [r for r in rows if r.get("delivery") is not None]
    return dict(
        cases=len(rows),
        passed=sum(not r["failures"] for r in rows),
        frames=total["frames"],
        base_exact=total["base_exact"],
        verified_frames=sum(r["delivery"]["matched_frames"] for r in checked),
        deliveries=len(checked),
        exact_deliveries=sum(r["delivery"]["exact"] for r in checked),
        pixel_correction_rate=rate(total["changed_pixels"], total["pixels"]),
        expected_cuts=total["expected"],
        found_cuts=total["found"],
        matched_cuts=total["matched"],
        precision=rate(total["matched"], total["found"]),
        recall=rate(total["matched"], total["expected"]),
        cut_f1=rate(2 * total["matched"], total["found"] + total["expected"]),
        observations=total["observations"],
        matched_positions=total["matched_positions"],
        categories=total["categories"],
        category_matches=total["category_matches"],
        reference_words=total["words"],
        wer=rate(total["edits"], total["words"]),
    )


def case_result(item, root, take_root, tolerance, rebuild, asr):
    source = local(root / item["source"]) if item.get("source") else None
    sid = item["id"]
    started = time.monotonic()
    if rebuild:
        check(source, "Each benchmark needs a source file")
        check("take" not in item and "candidate" not in item, "Run eval to score existing builds")
        flags = ["--sound"] if item.get("sound") or asr else []
        if item.get("captions"):
            flags += ["--srt", local(root / item["captions"])]
        native("remake", source, "-o", take_root, *flags)
    else:
        take_root = (root / item["take"]).resolve(strict=True)
    take = Take(take_root)
    if source:
        check(sha(source) == take.ids["source_sha256"], f"Source differs from the take for {sid}")
    elapsed = time.monotonic() - started if rebuild else None
    speech = load(root / item["speech"]) if item.get("speech") else None
    if asr:
        check(not speech, "Choose either supplied speech or --asr")
        result = take_root.parent / (sid + "-speech")
        run(ROOT / "rea", "asr", take_root, "-o", result)
        speech = load(result / "speech.json")
    row = score(take, item["truth"], speech, tolerance)
    bytes_on_disk = sum(p.stat().st_size for p in take_root.rglob("*") if p.is_file() and not p.is_symlink())
    row.update(
        id=sid,
        split=item["split"],
        family=item["family"],
        source_sha256=take.ids["source_sha256"],
        package_bytes=bytes_on_disk,
        input_bytes=source.stat().st_size if source else None,
        import_and_render_seconds=elapsed,
        manual_seconds=item.get("manual_seconds"),
        disk_amplification=bytes_on_disk / source.stat().st_size if source else None,
        delivery=None,
    )
    candidate = local(root / item["candidate"]) if "candidate" in item else take_root / "master.mov"
    if candidate.exists():
        verify = ["--sound"] if take.b["audio_included"] else []
        row["delivery"] = native("verify", take_root, candidate, *verify, allowed=(0, 1))
        if not row["delivery"]["exact"]:
            row["failures"].append("delivery")
    elif rebuild or item.get("require_delivery"):
        row["failures"].append("missing delivery")
    return row


def load_cases(path):
    if path.suffix in (".yaml", ".yml"):
        import yaml

        data = yaml.safe_load(path.read_text())
    else:
        data = load(path)
    check(
        data["version"] == 1 and type(data["cases"]) is list and data["cases"], "Expected version 1 and cases"
    )
    ids = set()
    ownership = {}
    for row in data["cases"]:
        for k in ("id", "family", "creator", "template"):
            check(
                re.fullmatch(r"[a-zA-Z0-9._-]{1,96}", row[k]) and row[k] not in (".", ".."),
                f"Use a short identifier for {k}",
            )
        check(row["id"] not in ids, "Duplicate case ID")
        ids.add(row["id"])
        check(row["split"] in ("development", "heldout"), "Use development or heldout")
        for k in ("creator", "template"):
            check(
                ownership.setdefault((k, row[k]), row["split"]) == row["split"],
                f"Cases from the same {k} leaked across evaluation splits",
            )
        if "manual_seconds" in row:
            check(
                type(row["manual_seconds"]) in (float, int) and row["manual_seconds"] >= 0,
                "Invalid manual time",
            )
    return data["cases"]


def evaluation_page(summary, rows):
    def pct(value):
        return f"{value:.3%}" if value is not None else "n/a"

    def count(n, noun):
        return f"{n} {noun}{'' if n == 1 else 's'}"

    def ratio(got, total):
        return f"{got}/{total}" if total else "n/a"

    doc = [
        "# Rea evaluation",
        "",
        "Frame numbers start at zero. Each cut can match at most one reference cut. "
        "The table shows n/a when no measurement is available.",
        "",
        "| Split | Cases | Verified pictures | Uncorrected exact | Corrected pixels | Cut precision | Cut recall | Cut F1 | Track samples | Word error |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key, row in summary.items():
        doc.append(
            f"| {key} | {row['cases']} | {row['verified_frames']}/{row['frames']} | {row['base_exact']} | "
            f"{pct(row['pixel_correction_rate'])} | {pct(row['precision'])} | {pct(row['recall'])} | "
            f"{pct(row['cut_f1'])} | {ratio(row['matched_positions'], row['observations'])} | {pct(row['wer'])} |"
        )
    doc += ["", "## Cases", ""]
    for r in rows:
        doc += [
            f"### {r['id']} · {r['family']}",
            "",
            f"{count(r['frames'], 'picture')}, {count(r['shots'], 'shot')} and {count(r['track_count'], 'shape path')}. "
            f"Shots without an independent shape path — {r['untracked_shots']}. "
            f"Before correction, {r['base_exact']} of {r['frames']} pictures matched exactly. "
            f"Corrections cover {pct(r['corrected_fraction'])} of pixels.",
            "",
        ]
        if r.get("delivery") is not None:
            d = r["delivery"]
            doc.append(
                ("Exact delivery verified. " if d["exact"] else "Delivery verification failed. ")
                + f"{count(d['matched_frames'], 'matching picture')}, {count(d['timing_errors'], 'timing error')}.\n"
            )
        else:
            doc.append("No delivery supplied. Visual recovery remains unchecked.\n")
        if "cuts" in r:
            c = r["cuts"]
            if c["expected"] or c["found"]:
                doc.append(
                    f"Matched {c['matched']} of {c['expected']} reference cuts. "
                    f"Missing {c['missing']}. Extra {c['extra']}.\n"
                )
            else:
                doc.append("No cuts expected or detected.\n")
        if r["disk_amplification"] is not None:
            doc.append(f"Working package size — {r['disk_amplification']:.2f}× the encoded source.\n")
        if "speech" in r:
            s = r["speech"]
            doc.append(
                f"Word error {pct(s['wer'])} from {s['edits']} edits against {s['reference_words']} reference words.\n"
            )
        if "captions" in r:
            s = r["captions"]
            doc.append(f"Caption cues {s['found']} of {s['expected']}. Mismatched indices {s['errors']}.\n")
        for key, label in [
            ("import_and_render_seconds", "Import and render"),
            ("manual_seconds", "Manual work"),
        ]:
            if r.get(key) is not None:
                doc.append(f"{label} took {r[key]:.2f} s.\n")
        if r["failures"]:
            doc.append("Review " + ", ".join(r["failures"]) + ".\n")
    return "\n".join(doc)


def evaluate(args, rebuild):
    import tempfile

    path = local(args.labels)
    cases = load_cases(path)
    selected = set(args.only.split(",")) if args.only else {c["id"] for c in cases}
    check(selected and selected <= {c["id"] for c in cases}, "Unknown --only case")
    tolerance = integer(args.tolerance, 0, 300, "cut tolerance")
    rows = []
    sources = {}
    with directory(args.output) as out:
        for item in cases:
            if item["id"] not in selected:
                continue
            with tempfile.TemporaryDirectory(dir=out) as tmp:
                row = case_result(
                    item, path.parent, Path(tmp) / "take", tolerance, rebuild, getattr(args, "asr", False)
                )
            check(row["source_sha256"] not in sources, "Duplicate source in the labeled evaluation")
            sources[row["source_sha256"]] = item["id"]
            rows.append(row)
        summary = {
            name: rollup([r for r in rows if r["split"] == name])
            for name in sorted({r["split"] for r in rows})
        }
        doc = dict(
            version=1, tolerance_frames=tolerance, labels_sha256=sha(path), summary=summary, cases=rows
        )
        save(out / "evaluation.json", doc)
        template = Path(__file__).with_name("evaluation.html").read_text()
        (out / "evaluation.html").write_text(template.replace("@@EVALUATION@@", json_script(doc)))
        (out / "evaluation.md").write_text(evaluation_page(summary, rows))
    if args.strict:
        check(all(not r["failures"] for r in rows), "Evaluation found misses. See evaluation.md")
    return summary
