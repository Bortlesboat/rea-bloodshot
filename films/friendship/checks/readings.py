"""Derive the two extra scoreboards from checked records. Never accept a rehearsal."""
from pathlib import Path
from statistics import median, mean
import argparse
import json
import runpy

CORE = Path(__file__).resolve().parents[2] / "two-renders" / "checks"
CHECK = runpy.run_path(str(CORE / "check_pair.py"))
require = CHECK["need"]
SIDES = CHECK["sides"]


def read(path):
    return json.loads(path.read_text())


def facts(folder):
    f = read(folder / "film.json")
    runs = read(folder / "runs.json")
    series = {s: read(folder / f"{s}-frames.json") for s in SIDES}
    CHECK["check_receipts"](f, runs, series)
    require(f["runs"] == 4 and not f["rehearsal"] and not f["assisted"] and f["frames"] == 766
            and f["input_sha256"] == "c19c105d155b00bcbf5c36f822cb2daea95e9249c36a8372f62f32d1c18738b4"
            and (f["width"], f["height"], f["rate"], f["cpus"]) == (3840, 2160, "30", "2-5"),
            "wrong source, trials or CPU set")
    jump = read(folder / "jump.json")
    require(jump["frames_inclusive"] == [159, 248] and jump["xywh"] == [768, 96, 864, 1440]
            and jump["pairs"] == 89 and jump["luma_steps"] == [8, 12, 20], "wrong motion sample")

    def events(name, sha):
        record = jump[name]
        rows = record["changed_pixels"]
        delta = record["sum_abs_luma_difference"]
        require(len(delta) == 90 and all(type(x) is int and 0 <= x <= 255*864*1440 for x in delta)
                and (name != "source" or not any(delta)), "invalid jump distance")
        require(record["sha256"] == sha and len(rows) == 89 and
                all(len(row) == 3 and 864*1440 >= row[0] >= row[1] >= row[2] >= 0 for row in rows),
                "invalid motion readback")
        totals = [sum(row[i]*400 >= 864*1440 for row in rows) for i in range(3)]
        require(totals == record["pairs_above_quarter_percent"], "incorrect motion count")
        return totals[1]

    data = dict(stage_s=[], draw_s=[], peak=[], error=[], similarity=[], checked=True,
                original=events("source", f["input_sha256"]), automatic=[], keyed=[])
    for s in SIDES:
        receipt = [runs[f"{s}-{i}"] for i in range(1, 5)]
        require(all(r["picture_sha256"] == f[s]["sha256"] for r in receipt), "nonidentical runs")
        steps = [{p["stage"]: p["elapsed_s"] for p in r["steps"]} for r in receipt]
        data["stage_s"].append(median(a["decompose"] for a in steps))
        data["draw_s"].append(median(a["code-remake"] for a in steps))
        data["peak"].append(f[s]["peak_rss_kib"]/1048576)
        post = read(folder / f"directed-{s}.json")
        frames = read(folder / f"directed-{s}-frames.json")
        require(post["scope"] == "directed" and post["side"] == s and post["input_sha256"] == f["input_sha256"]
                and post["pictures"] == 766 and [q["frame"] for q in frames] == list(range(766)), "directed clock")
        require(post["mae"] == mean(q["mae"] for q in frames) and post["ssim"] == mean(q["ssim_yuv"] for q in frames)
                and post["worst_frame"] == max(frames, key=lambda q: q["mae"])["frame"]
                and post["exact_after_encode"] == sum(q["changed_pixels"] == 0 for q in frames), "directed scores")
        data["error"].append(post["mae"])
        data["similarity"].append(post["ssim"])
        data["automatic"].append(events("automatic_"+s, f[s]["sha256"]))
        data["keyed"].append(events("directed_"+s, post["sha256"]))
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    print(json.dumps(facts(parser.parse_args().records), sort_keys=True, allow_nan=False))
