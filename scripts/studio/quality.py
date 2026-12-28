"""Local diagnostics with cited evidence."""

import bisect
import difflib
import html
import statistics
from pathlib import Path

from common import (
    Take,
    arguments,
    check,
    directory,
    integer,
    load,
    local,
    native,
    probe,
    save,
    sha,
)
from performance import extract
from sound import tokens


def configure(p, cmd):
    arguments(p, take=False)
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


def execute(command, args):
    return diagnose(args)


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
