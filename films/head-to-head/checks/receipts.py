"""Build or verify the small, media-free evidence package for The Jump Test."""
import argparse
import csv
import json
import math
import re
import runpy
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
# Keep the experiment pins immutable as the project moves forward. The
# intermediate build was superseded before its separate diagnostic.
FIRST = "049ab2fb9a0ec6d42dfe292842b1330227986070"
SECOND = "be4accffe1be7b562ab60f4fc521a46b3b720eb4"
RELEASE = "2b66ea22ac99e4798afb9e2ee42a2cf8c9898348"
PINS = {
    FIRST: "bff3b01c24acaa8564f964c62149c5c6db4de633",
    SECOND: "9be9c1b008b9f858e079470298a2df0077ae06f1",
    RELEASE: "06445288c85eda4ed9cca72636174b2d3c7916fc",
}
CHECK = runpy.run_path(str(ROOT / "tests/paired_summary.py"))
need, digest, save = [CHECK[k] for k in ("need", "digest", "save")]


def read(file):
    return json.loads(file.read_text())


def build(a):
    folder = a.directory
    folder.mkdir(parents=True, exist_ok=False)
    for key in ("comparison", "runs", "motion"):
        obj = read(a.film / f"{key}.json")
        need(not re.search(r"/(home|tmp|Users|mnt)/", json.dumps(obj)), "unexpected private path")
        save(folder / f"{key}.json", obj)
    for name in "video", "cels":
        values = read(a.film / f"{name}-frames.json")
        need([item["frame"] for item in values] == list(range(766)), "missing per-frame data")
        if name == "video":
            stock = values
        else:
            cels = values
    with (folder / "frames.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("frame", "stock_mae", "cels_mae", "stock_ssim_yuv", "cels_ssim_yuv"))
        for i, (v, b) in enumerate(zip(stock, cels, strict=True)):
            writer.writerow((i, v["mae"], b["mae"], v["ssim_yuv"], b["ssim_yuv"]))
    if a.overlap:
        save(folder / "overlap.json", read(a.overlap))
    if a.replay:
        proof = read(a.replay)
        need(not re.search(r"/(home|tmp|Users|mnt)/", json.dumps(proof)), "unexpected replay path")
        save(folder / "replay.json", proof)
    if read(folder / "comparison.json")["harness"] == SECOND:
        need(a.diagnostics is None, "no general control belongs to this pre-fix build")
        return
    need(a.diagnostics, "general control directory required")
    controls = {}
    for tool in "bloodshot", "video":
        raw = a.diagnostics / ("diag-" + tool)
        job = read(raw / "receipt.json")
        CHECK["check_drawing"](raw, job, 766)
        need(digest(raw / job["picture"]) == job["picture_sha256"], "wrong control movie")
        controls[tool] = job
    need(not re.search(r"/(home|tmp|Users|mnt)/", json.dumps(controls)), "unexpected private path")
    save(folder / "control.json", controls)


def close(a, b, why):
    need(math.isclose(a, b, rel_tol=0, abs_tol=1e-8), why)


def check_overlap(data, motion):
    need(data["source"] == motion["source"]["sha256"] and data["thresholds"] == [8, 12, 20],
         "invalid overlap input")
    for name in ("video", "cels"):
        run = data["runs"][name]
        need(run["sha256"] == motion[name]["sha256"], "invalid overlap drawing")
        ref = motion["source"]["changed_pixels"]
        out = motion[name]["changed_pixels"]
        hit = run["matched_pixels"]
        need(len(hit) == 89 and all(len(r) == 3 for r in hit), "invalid overlap extent")
        for a, b, h in zip(ref, out, hit, strict=True):
            need(all(type(n) is int and 0 <= n <= min(x, y) for n, x, y in zip(h, a, b, strict=True))
                 and h[0] >= h[1] >= h[2], "inconsistent overlap")
        same, original, drawn = (sum(row[1] for row in series) for series in (hit, ref, out))
        print(f"{name} at 12 luma levels: {same} matched, {original} reference, {drawn} drawn")


def summarize(records, frames):
    """Recompute the CPU and robustness figures from the raw rows."""
    times = {}
    for side in ("video", "cels"):
        jobs = [records[f"{side}-{i}"] for i in range(1, 5)]
        cpu = [sum(s["user_s"] + s["sys_s"] for s in j["steps"]) for j in jobs]
        need(min(cpu) > 0, "missing process time")
        times[side] = statistics.median(cpu)
    print(f"Median CPU seconds {times['video']:.3f} vs {times['cels']:.3f}")

    rows = [(float(f["stock_mae"]), float(f["cels_mae"])) for f in frames]
    lower = sum(v > c for v, c in rows)
    tied = sum(v == c for v, c in rows)
    print(f"Cels mean error lower on {lower}, tied on {tied}, higher on {len(rows) - lower - tied} frames")

    def drop(subset):
        video, cels = zip(*subset, strict=True)
        return (1 - math.fsum(cels) / math.fsum(video)) * 100
    peak = max(range(len(rows)), key=lambda i: rows[i][0])
    without = rows[:peak] + rows[peak+1:]
    print(f"Mean error reduction without peak frame {peak}: {drop(without):.3f}%")
    print(f"Mean error reduction on jump frames 159–248: {drop(rows[159:249]):.3f}%")


def verify_snapshot(data, records):
    """A later output check stays separate from the actual benchmark."""
    jobs = data["runs"]
    need(data["base"] == RELEASE and set(jobs) == {"video", "cels"}, "unknown upstream check")
    need(data["tree"] == "616d5ead4c19fc4df0bf277487207c8c3476e8d9", "different snapshot tree")
    need(jobs["video"]["revision"] == "52d2e0a2007272dc565961aba6fd198feba99139",
         "different reference revision in snapshot")
    need(jobs["video"]["rea_binary"] == jobs["cels"]["rea_binary"] and
         jobs["video"]["harness"] == jobs["cels"]["revision"] == jobs["cels"]["harness"],
         "mixed checkouts in snapshot")
    need(int(jobs["video"]["end_ns"]) <= int(jobs["cels"]["begin_ns"]), "snapshot checks overlapped")
    for side, job in jobs.items():
        ref = records[f"{side}-1"]
        need(job["engine"] == "703ceeb2ac3c89e744568c4c7d412f71bfa07610", "different snapshot engine")
        for key in ("tool", "schema", "input_sha256", "status", "clean", "code_label", "cpu_model", "cpus",
                    "ffmpeg", "packages", "picture", "picture_sha256", "bytes", "evidence"):
            need(job[key] == ref[key], f"upstream {side} changed {key}")
        for s, expected in zip(job["steps"], ref["steps"], strict=True):
            need(s["exit"] == 0 and s["stage"] == expected["stage"] and s["argv"] == expected["argv"],
                 "changed snapshot command")
        close(job["elapsed_s"], sum(x["elapsed_s"] for x in job["steps"]), "wrong snapshot total")
    print("PASS  Both newer upstream outputs match the measured files byte for byte")


def verify(folder):
    table = read(folder / "comparison.json")
    records = read(folder / "runs.json")
    need(set(records) == set(CHECK["schedule"](False, "cels")), "exactly 11 receipts required")
    need(CHECK["validate"](records, table["input_sha256"], False, "cels") is False, "routing changed")
    anchor = records["auto-video"]
    for key in "cpus", "cpu_model", "engine", "harness":
        need(anchor[key] == table[key], f"environment changed {key}")
    need(table["ffmpeg_sha256"] == anchor["ffmpeg"] and table["stock"] == anchor["revision"], "wrong versions")
    pin = PINS.get(anchor["harness"], (ROOT / "scripts/BLOODSHOT_REV").read_text().strip())
    need(table["engine"] == pin, "wrong engine pin")
    with (folder / "frames.csv").open() as file:
        frames = list(csv.DictReader(file))
    need([int(x["frame"]) for x in frames] == list(range(766)), "expected 766 comparisons")
    for name, column in (("video", "stock"), ("cels", "cels")):
        measured = [records[f"{name}-{k}"] for k in range(1, 5)]
        m = table["runs"][name]
        first = measured[0]
        need(m["revision"] == first["revision"] and m["sha256"] == first["picture_sha256"] and
             m["bytes"] == first["bytes"], "mismatched preview")
        need(m["times"] == [t["elapsed_s"] for t in measured], "wrong time series")
        need(m["peak_rss_kib"] == max(t["max_rss_kib"] for t in measured), "incorrect RSS")
        close(m["median_s"], statistics.median(m["times"]), "incorrect wall time")
        for j, stage in enumerate(("fit_s", "draw_s")):
            close(m[stage], statistics.median(r["steps"][j]["elapsed_s"] for r in measured), "stage median")
        for metric, field in (("ssim", "ssim_yuv"), ("mae", "mae")):
            data = [float(f[f"{column}_{field}"]) for f in frames]
            need(all(0 <= x <= (1 if metric == "ssim" else 255) for x in data), "invalid score")
            close(m[metric], statistics.mean(data), "wrong average")
    old, new = (table["runs"][k] for k in ("video", "cels"))
    close(table["speed_ratio"], old["median_s"] / new["median_s"], "wrong speedup")
    close(table["seconds_saved"], old["median_s"] - new["median_s"], "wrong seconds")
    close(table["elapsed_drop_pct"], (1 - new["median_s"] / old["median_s"]) * 100, "wrong time saved")
    close(table["mean_bgra_error_drop_pct"], (1 - new["mae"] / old["mae"]) * 100, "wrong error drop")
    evidence = records["cels-1"]["evidence"]
    need(evidence["edits"] == 0 and evidence["frames"] == 766 and evidence["mode"] == "cels", "wrong cel mode")
    close(table["held_tile_pct_after_first"], (1 - (evidence["updates"] - 8160) / (765 * 8160)) * 100,
          "held tiles")
    if table["harness"] == RELEASE:
        need((folder / "replay.json").is_file(), "missing isolation report")
    if (folder / "replay.json").is_file():
        replay = read(folder / "replay.json")
        need(replay["network"] is False and replay["user_home"] is False and replay["source_movie"] is False
             and replay["byte_identical"] is True and replay["frames"] == 766 and replay["project_files"] == 2,
             "replay included unexpected inputs")
        need(replay["rea_sha256"] == anchor["rea_binary"] and replay["ffmpeg_sha256"] == anchor["ffmpeg"] and
             replay["geometry_sha256"] == evidence["geometry_sha256"] and replay["picture_sha256"] == new["sha256"]
             and re.fullmatch("[0-9a-f]{64}", replay["sheet_sha256"]), "replay digest mismatch")
        print("PASS  Isolated two-file replay matches the measured binary, geometry, codec and output")
    jump = table["jump"]
    need(jump["window"] == [159, 248] and jump["roi_xywh"] == [768, 96, 864, 1440] and
         jump["order"] == ["source", "video", "cels"], "jump definition")
    motion = read(folder / "motion.json")
    for k, name in enumerate(jump["order"]):
        track = motion[name]
        want = table["input_sha256"] if name == "source" else table["runs"][name]["sha256"]
        need(track["sha256"] == want, "wrong movement movie")
        need(len(track["changed_pixels"]) == 89 and len(track["sum_abs_luma_difference"]) == 90, "short window")
        counts = [[int(row[j] * 400 >= 864 * 1440) for row in track["changed_pixels"]] for j in range(3)]
        need([sum(c) for c in counts] == jump["sensitivity_at_8_12_20"][name], "threshold count changed")
        if k == 0:
            truth = counts[1]
        hits = sum(a*b for a, b in zip(truth, counts[1], strict=True))
        need(hits == jump["matched_transitions"][k] and sum(counts[1]) - hits == jump["additional"][k],
             "motion result changed")
        close(sum(track["sum_abs_luma_difference"]) / (90 * 864 * 1440),
              jump["mean_abs_luma_error"][name], "wrong regional error")
    if table["harness"] == RELEASE:
        check_overlap(read(folder / "overlap.json"), motion)
        if (folder / "upstream.json").is_file():
            verify_snapshot(read(folder / "upstream.json"), records)
    summarize(records, frames)
    print("PASS  Four timed pairs, two warm-ups, automatic pilot and 766 frame scores per tool")
    print(f"Median {old['median_s']:.3f}s vs {new['median_s']:.3f}s, {table['speed_ratio']:.3f}x speed ratio")
    print("Matched changes", jump["matched_transitions"], "additional", jump["additional"])
    if table["harness"] == SECOND:
        need(not (folder / "control.json").exists(), "unexpected control for intermediate build")
        return
    control = read(folder / "control.json")
    need(set(control) == {"video", "bloodshot"}, "missing control run")
    expected = "18f02469c04195ee978226e32403654f807bdf5b" if table["harness"] == FIRST else table["harness"]
    need(control["bloodshot"]["rea_binary"] == control["video"]["rea_binary"], "different control binaries")
    for side, entry in control.items():
        need(entry["tool"] == side and entry["clean"] and entry["status"] == "complete" and not entry["code_label"],
             "invalid control run")
        need(entry["schema"] == "paired.v3" and entry["harness"] == expected and
             entry["revision"] == (expected if side == "bloodshot" else table["stock"]), "wrong control revision")
        if table["harness"] != FIRST:
            need(entry["rea_binary"] == anchor["rea_binary"], "control used a different program")
        for field in ("cpu_model", "cpus", "engine", "ffmpeg", "input_sha256"):
            need(entry[field] == anchor[field], f"different control {field}")
        need([s["stage"] for s in entry["steps"]] == ["decompose", "code-remake"], "incorrect control stages")
        for step in entry["steps"]:
            need(step["argv"] == CHECK["expected_command"](side, step["stage"]) and step["exit"] == 0,
                 "control command changed")
        need(0 < entry["elapsed_s"] <= (int(entry["end_ns"]) - int(entry["begin_ns"])) / 1e9 + 0.05,
             "control finished before its measured steps")
        need(all(all(math.isfinite(s[k]) and s[k] >= 0 for k in ("elapsed_s", "user_s", "sys_s"))
                 and s["max_rss_kib"] > 0 for s in entry["steps"]), "invalid control resources")
        need(entry["max_rss_kib"] == max(s["max_rss_kib"] for s in entry["steps"]), "wrong control RSS")
        close(sum(s["elapsed_s"] for s in entry["steps"]), entry["elapsed_s"], "incorrect control total")
    need(int(control["video"]["begin_ns"]) >= int(control["bloodshot"]["end_ns"]) or
         int(control["bloodshot"]["begin_ns"]) >= int(control["video"]["end_ns"]), "controls overlapped")
    need(control["video"]["picture_sha256"] == old["sha256"], "different stock output in control")
    print("PASS  Two separate general workflow controls")


def crosscheck(current, previous, harness):
    verify(previous)
    old, new = (read(p / "comparison.json") for p in (previous, current))
    need(old["harness"] == harness and new["harness"] == RELEASE, "wrong experiment order")
    for key in "cpus", "cpu_model", "ffmpeg_sha256", "input_sha256", "stock":
        need(old[key] == new[key], f"replication changed {key}")
    for key in "video", "cels":
        need(old["runs"][key]["sha256"] == new["runs"][key]["sha256"], f"changed {key} output")
    for key in "frames.csv", "motion.json":
        need((previous / key).read_bytes() == (current / key).read_bytes(), f"different {key}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    evidence = HERE.parent / "evidence"
    parser.add_argument("directory", nargs="?", type=Path, default=evidence)
    parser.add_argument("--film", type=Path)
    parser.add_argument("--diagnostics", type=Path)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--overlap", type=Path)
    args = parser.parse_args()
    if args.film:
        build(args)
    elif args.diagnostics or args.replay or args.overlap:
        parser.error("provide --film to assemble evidence")
    verify(args.directory)
    if args.directory.resolve() == evidence or (args.directory / "first").exists():
        need((args.directory / "upstream.json").is_file(), "missing upstream parity report")
        crosscheck(args.directory, args.directory / "first", FIRST)
        crosscheck(args.directory, args.directory / "second", SECOND)
        print("PASS  Three revisions produced identical first renders, motion and per-frame scores")
