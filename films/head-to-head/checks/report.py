"""Derive film labels from checked trials. No values for display are hand-entered."""
from __future__ import annotations

import argparse
import json
import math
import runpy
import shutil
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PAIR = runpy.run_path(str(ROOT / "tests/paired_summary.py"))
JUMP = runpy.run_path(str(ROOT / "films/friendship/checks/jump.py"))
need, digest, save = (PAIR[key] for key in ("need", "digest", "save"))
TOOLS = ("video", "cels")


def read(path):
    return json.loads(path.read_text())


def motion(files):
    """Use the pre-existing jump window and thresholds on every candidate."""
    samples = []
    measurements = {}
    area = JUMP["WIDTH"] * JUMP["HEIGHT"]
    for k, path in enumerate(files):
        measurements[path.stem] = JUMP["read"](path, digest(path), samples, reference=k == 0)
    need(JUMP["THRESHOLDS"][1] == 12, "jump test changed")
    flags = [[int(row[1] * 400 >= area) for row in v["changed_pixels"]] for v in measurements.values()]
    hits = [sum(a * b for a, b in zip(flags[0], cells, strict=True)) for cells in flags]
    extras = [sum(cells) - matched for cells, matched in zip(flags, hits, strict=True)]
    for values in measurements.values():
        values["region_mae"] = sum(values["sum_abs_luma_difference"]) / len(samples) / area
    return {"flags": flags, "hits": hits, "extra": extras}, measurements


def detail(svg):
    """Recover the pre-encode paints of one 128x96 patch of exported geometry."""
    answer = [None] * 3072
    rectangles = 0
    for _, node in ET.iterparse(svg, events=("end",)):
        if node.tag == "{http://www.w3.org/2000/svg}svg":
            need(node.get("viewBox") == "0 0 3840 2160", "unexpected SVG canvas")
            continue
        need(node.tag == "{http://www.w3.org/2000/svg}rect", "only paint rectangles are permitted")
        x, y, w, h = [int(node.attrib[key]) for key in ("x", "y", "width", "height")]
        need(all(v % 2 == 0 for v in (x, y, w, h)) and w >= 2 and h >= 2, "invalid cel geometry")
        paint = int(node.attrib["fill"].removeprefix("#"), 16)
        node.clear()
        rectangles += 1
        for row in range(max(402, y), min(498, y + h), 2):
            for col in range(max(1246, x), min(1374, x + w), 2):
                i = ((row - 402) // 2) * 64 + (col - 1246) // 2
                need(answer[i] is None, "overlapping SVG cells")
                answer[i] = paint
    need(None not in answer and len(set(answer)) > 32, "missing surface detail")
    return answer, rectangles


def check(pair):
    film = read(pair / "film.json")
    records = read(pair / "runs.json")
    names = PAIR["schedule"](False, "cels")
    need(set(records) == set(names) and film["schema"] == "rea.cel-pair.v1" and
         film["rehearsal"] is False and film["assisted"] is False and film["runs"] == 4,
         "require one pilot, two warm-ups and four unaided pairs")
    need((film["width"], film["height"], film["frames"], film["rate"]) == (3840, 2160, 766, "30"),
         "wrong fixture")
    sha = digest(pair / "source.mp4")
    need(film["input_sha256"] == sha, "reference bytes changed")
    need(PAIR["validate"](records, sha, False, "cels") is False, "assisted result")
    for field in ("engine", "cpus", "cpu_model"):
        need(film[field] == records["auto-video"][field], "different " + field)
    need(film["engine"] == (ROOT / "scripts/BLOODSHOT_REV").read_text().strip(), "wrong engine revision")
    cpus = set()
    for segment in film["cpus"].split(","):
        first, _, last = segment.partition("-")
        lo, hi = int(first), int(last or first)
        need(0 <= lo <= hi <= lo + 3, "invalid CPU set")
        cpus.update(range(lo, hi + 1))
    need(len(cpus) == 4, "the film title uses a four-CPU allocation")
    for tool in TOOLS:
        points = read(pair / f"{tool}-frames.json")
        m = film[tool]
        trials = [records[f"{tool}-{i}"] for i in range(1, 5)]
        first = trials[0]
        timestamps = [t["elapsed_s"] for t in trials]
        need(m["times"] == timestamps and m["median_s"] == statistics.median(timestamps) and
             m["revision"] == first["revision"] and m["evidence"] == first["evidence"] and
             m["peak_rss_kib"] == max(t["max_rss_kib"] for t in trials), f"bad {tool} labels")
        for i, stage in enumerate(("fit_s", "draw_s")):
            need(m[stage] == statistics.median(t["steps"][i]["elapsed_s"] for t in trials), stage)
        need(digest(pair / f"{tool}.mp4") == m["sha256"] == first["picture_sha256"], "wrong preview bytes")
        need([p["frame"] for p in points] == list(range(766)) and
             [p["mae"] for p in points] == m["errors"], f"incorrect {tool} plot")
        for key, attr in (("mae", "mae"), ("ssim", "ssim_yuv")):
            need(math.isclose(m[key], statistics.mean(p[attr] for p in points), abs_tol=1e-10), key)
    return film, records


def layout(film, files, svg, dest, rehearsal):
    motion_values, measurements = motion(files)
    cells, count = detail(svg)
    tiles = math.ceil(film["width"] / 32) * math.ceil(film["height"] / 32)
    total = (film["frames"] - 1) * tiles
    fresh = film["cels"]["evidence"]["updates"] - tiles
    need(0 < fresh <= total, "wrong changed-tile count")
    runs = []
    for tool in TOOLS:
        m = film[tool]
        runs.append(dict(revision=m["revision"], picture=m["sha256"], times=m["times"], median_s=m["median_s"],
                         fit_s=m["fit_s"], draw_s=m["draw_s"], memory_gib=m["peak_rss_kib"] / 1048576,
                         mae=m["mae"], ssim=m["ssim"], trace=m["errors"]))
    sheet = dict(schema="jump.v1", rehearsal=rehearsal, runs=runs, engine=film["engine"],
                 input_sha256=film["input_sha256"], cpu_count=4, held=100 * (1 - fresh / total), **motion_values)
    save(dest / "race.json", sheet)
    save(dest / "motion.json", measurements)
    save(dest / "detail.json", cells)
    save(dest / "detail-proof.json", dict(frame=213, x=1246, y=402, w=128, h=96, rects=count,
                                          svg_sha256=digest(svg), grid_sha256=digest(dest / "detail.json")))
    print("Motion matches", motion_values["hits"], "additional changes", motion_values["extra"])
    print("Geometry", count, "rectangles in frame 213")


def assemble(pair, svg, dest):
    film, records = check(pair)
    dest.mkdir(parents=True, exist_ok=False)
    files = [pair / f"{k}.mp4" for k in ("source", *TOOLS)]
    for file in files:
        shutil.copyfile(file, dest / file.name)
        need(digest(file) == digest(dest / file.name), "file changed during staging")
    layout(film, files, svg, dest, False)
    for filename in ("film.json", "runs.json", "video-frames.json", "cels-frames.json", "clocks.json"):
        shutil.copyfile(pair / filename, dest / filename)
    save(dest / "comparison.json", compact(film, records, read(dest / "race.json"), read(dest / "motion.json")))


def compact(film, records, sheet, motion_data):
    a, b = (film[k] for k in TOOLS)
    keys = ("revision", "sha256", "times", "median_s", "fit_s", "draw_s", "peak_rss_kib", "mae", "ssim", "bytes")
    return {
        "scope": "Same silent 4K clip, 766 frames at 30 fps. Median total of four alternate-order runs per tool.",
        "protocol": "First automatic H.264 preview. Local CPU. No routing overrides, remote models, hand animation, audio or recovery.",
        "harness": records["auto-video"]["harness"], "engine": film["engine"], "stock": a["revision"],
        "input_sha256": film["input_sha256"], "cpu_model": film["cpu_model"], "cpus": film["cpus"],
        "ffmpeg_sha256": records["auto-video"]["ffmpeg"], "runs": {k: {x: film[k][x] for x in keys} for k in TOOLS},
        "speed_ratio": a["median_s"] / b["median_s"],
        "elapsed_drop_pct": 100 * (1 - b["median_s"] / a["median_s"]),
        "seconds_saved": a["median_s"] - b["median_s"],
        "mean_bgra_error_drop_pct": 100 * (1 - b["mae"] / a["mae"]),
        "held_tile_pct_after_first": sheet["held"],
        "jump": {"window": [159, 248], "roi_xywh": [768, 96, 864, 1440],
                 "condition": "At least 0.25 percent of luma samples change by 12 or more levels in adjacent frames.",
                 "order": ["source", *TOOLS], "matched_transitions": sheet["hits"], "additional": sheet["extra"],
                 "sensitivity_at_8_12_20": {k: v["pairs_above_quarter_percent"] for k, v in motion_data.items()},
                 "mean_abs_luma_error": {k: v["region_mae"] for k, v in motion_data.items()}},
        "limitations": ["One locked-camera animation. No general speed claim.",
                        "Cels fits adaptive solid fills. Stock uses its own automatic cutout workflow.",
                        "The cel program can be larger than the source. Neither approach infers a 3D rig.",
                        "The motion test counts visible changes in a fixed region. It does not score pose accuracy.",
                        "Peak process RSS is the maximum reported by GNU time over the measured stages. It excludes a sum across processes."],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair", type=Path)
    parser.add_argument("svg", type=Path)
    parser.add_argument("dest", type=Path)
    opts = parser.parse_args()
    assemble(opts.pair, opts.svg, opts.dest)
