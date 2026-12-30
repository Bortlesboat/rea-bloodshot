"""Recompute the published Friendship Day tables without any video files."""
import argparse
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
facts = runpy.run_path(str(HERE / "readings.py"))
read, SIDES = facts["read"], facts["SIDES"]
fixed = facts["CHECK"]["reader"]["fixed"]
NAMES = ["Rea Video", "Rea for Bloodshot"]


def report(directory):
    data = facts["facts"](directory)
    f = read(directory / "film.json")
    first = [f[name] for name in SIDES]
    retakes = [read(directory / f"directed-{name}.json") for name in SIDES]
    runs = read(directory / "runs.json")
    jump = read(directory / "jump.json")
    a, b = first
    lower = 100 * (1-b["mae"]/a["mae"])
    duration = b["median_s"]/a["median_s"]
    lines = [
        "# Seven lamps on one clock",
        "",
        f"Rea Video finished the automatic workflow faster. Its four-run median was **{fixed(a['median_s'])} s** "
        f"versus **{fixed(b['median_s'])} s** for Rea for Bloodshot. On this shot, the Bloodshot workflow took "
        f"{fixed(duration)} times as long and had {fixed(lower)}% lower mean absolute error. "
        "Both missed the jump. The largest part of the picture is a stationary blue wall.",
        "",
        f"Import accounts for the speed gap. Rea for Bloodshot took **{fixed(data['stage_s'][1])} s** to "
        f"analyze the clip at the median, compared with **{fixed(data['stage_s'][0])} s** for Rea Video. "
        f"Once that was done, drawing and encoding took **{fixed(data['draw_s'][1])} s** in the Bloodshot "
        f"workflow and **{fixed(data['draw_s'][0])} s** in Rea Video. This points to import as a useful "
        "place to start profiling this workload.",
        "",
        "## Automatic exports",
        "",
        "The input was the same silent, 3840 × 2160 recording in both Rex sessions. The uploaded AV1 video "
        "and the lossless H.264 input have matching decoded YUV frame hashes and presentation timestamps. "
        "Both tools chose their own route. They could use source pixels. Neither received the custom motion tracks.",
        "",
        "| Workflow | Run 1 | Run 2 | Run 3 | Run 4 | Median |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for label, m in zip(NAMES, first, strict=True):
        elapsed = " | ".join(f"{fixed(t)} s" for t in m["times"])
        lines.append(f"| {label} | {elapsed} | **{fixed(m['median_s'])} s** |")
    lines += [
        "",
        "| Workflow | Median import | Median render | Peak RSS | File size |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for i, (label, m) in enumerate(zip(NAMES, first, strict=True)):
        lines.append(f"| {label} | {fixed(data['stage_s'][i])} s | {fixed(data['draw_s'][i])} s "
                     f"| {fixed(data['peak'][i])} GiB | {m['bytes']:,} bytes |")
    lines += [
        "",
        "Time to MP4 adds the wall times of `decompose` and `code-remake` in each trial. "
        "Stage medians are computed independently. Peak RSS is the highest maximum resident set size "
        "reported for either command in any of the four runs. It does not sum simultaneous processes.",
        "",
        "Rea Video labelled one shot as `cg_3d` and used three cutout scenes. Rea for Bloodshot used "
        f"{len(b['evidence']['anchors'])} key pictures and {b['evidence']['mesh']} local fits, checking all "
        f"{b['evidence']['verified']} pictures in its workflow. Its timer includes that work. Both workflows "
        "exclude installation, the routing probe, warm-ups, scoring, external checks and the directed production. "
        "Each workflow produced a byte-identical MP4 on all four measured runs.",
        "",
        "### Why report every trial?",
        "",
        "Rea Video’s fourth run took longer. The time spent in the operating system during its render "
        "also increased. The table shows the process CPU seconds for `code-remake` alone. The CPU clock "
        "sums work across threads and can exceed wall time. This observation does not identify a cause. "
        "All eight observations contribute to the reported medians.",
        "",
        "| Workflow | Trial | Render elapsed | User CPU | System CPU |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for s, label in zip(SIDES, NAMES, strict=True):
        for i in range(1, 5):
            part = next(row for row in runs[f"{s}-{i}"]["steps"] if row["stage"] == "code-remake")
            lines.append(f"| {label} | {i} | {fixed(part['elapsed_s'])} s | {fixed(part['user_s'])} s "
                         f"| {fixed(part['sys_s'])} s |")
    lines += [
        "",
        "## What changed on screen",
        "",
        "At frame 231 the white lamp is high above the letter. Rea Video has already put the lamp "
        "on the floor. The Bloodshot draft still shows it perched at the top of the letter. "
        "The [directed remakes](README.md#native-drawing) use 365 hand-authored poses, a common exposure sheet "
        "and two drawing implementations. The Rea Video version adds a custom OpenCV scene to its generated "
        "renderer. The other uses Blood and Baku in Bloodshot. The remakes share the set measurements, "
        "letter paths and original stereo sound effects. Their scores describe extra production work.",
        "",
        "| Version | BGRA MAE ↓ | YUV SSIM ↑ | Worst frame by MAE | Exact frames |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for key, group in [("Automatic", first), ("Directed", retakes)]:
        for label, m in zip(NAMES, group, strict=True):
            lines.append(f"| {key} · {label} | {m['mae']:.4f} | {m['ssim']:.4f} | {m['worst_frame']} "
                         f"| {m['exact_after_encode']} / 766 |")
    lines += [
        "",
        "Each picture contributes equally. MAE averages absolute differences across the four decoded BGRA "
        "channels, including the constant alpha channel. SSIM uses FFmpeg’s native YUV420 plane-weighted "
        "All score. The automatic MP4s differ from the input in color tags. The directed versions carry "
        "limited-range Rec. 709 primaries, matrix and transfer. The viewer reports the tags separately.",
        "",
        "## Did the lamp move?",
        "",
        "The fixed jump window spans frames 159 through 248 at 30 fps. Frame numbers start at zero. "
        "The crop starts at (768, 96) and measures 864 × 1440 pixels. For each of 89 consecutive pairs, "
        "count a change if at least 0.25% of those pixels differ by the indicated number of luma steps "
        "or more. The film uses 12. The two adjacent columns test sensitivity to this choice. "
        "The last column measures a separate quantity, the average absolute luma error against the "
        "reference in the same crop over all 90 pictures. It uses every pixel without thresholding.",
        "",
        "| Version | 8 steps | 12 steps | 20 steps | Decisions matching the source at 12 | Crop Y MAE ↓ |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    flags = lambda key: [x[1]*400 >= 864*1440 for x in jump[key]["changed_pixels"]]
    for label, key in [("Source", "source")] + [
            (prefix.title()+" · "+label, prefix+"_"+side) for prefix in ("automatic", "directed")
            for label, side in zip(NAMES, SIDES, strict=True)]:
        matches = sum(x == y for x, y in zip(flags("source"), flags(key), strict=True))
        row = " | ".join(str(v) for v in jump[key]["pairs_above_quarter_percent"])
        crop = sum(jump[key]["sum_abs_luma_difference"]) / (864 * 1440 * 90)
        lines.append(f"| {label} | {row} | {matches} / 89 | {crop:.4f} |")
    lines += [
        "",
        "The test measures when the picture changes. It cannot establish the exact shape or position of "
        "the reflector, and a reflection can trigger it. Compare the white shade in midair at frame 231, "
        "the blur on the large red lamp as it lands at 419, the hinges at 570 and the brief afterglow at "
        "720–722. The lamps have the same timing in the two directed versions. Their joints, reflections "
        "and shadows differ from the recording. Neither matches a full reference frame exactly.",
        "",
        "## Where the drawings differ",
        "",
        "The following means use all pixels in each listed group of frames. The final 43 black pictures "
        "are included in the whole-film comparisons above. The active intervals below keep those holds "
        "separate so that a long black tail cannot mask the motion.",
        "",
        "| Part of shot | Frames | Rea Video MAE ↓ | Rea for Bloodshot MAE ↓ |",
        "| --- | ---: | ---: | ---: |",
    ]
    active = [[row["mae"] for row in read(directory / f"directed-{s}-frames.json")] for s in SIDES]
    spans = [(0, 25, "Opening"), (25, 159, "Approach"), (159, 249, "Jump"), (249, 356, "Recovery"),
             (356, 452, "Entrances"), (452, 551, "Turns"), (551, 665, "Lineup"),
             (665, 720, "Fade"), (720, 723, "Afterglow"), (723, 766, "Tail")]
    for i, j, title in spans:
        left, right = [sum(series[i:j]) / (j-i) for series in active]
        lines.append(f"| {title} | {i}–{j-1} | {left:.4f} | {right:.4f} |")
    lines += [
        "",
        "## Reproduce the measurements",
        "",
        f"Both sessions shared CPUs `{f['cpus']}` on an {f['cpu_model']} host. The benchmark commands ran "
        "serially in the order AB, BA, AB, BA. A is Rea Video. Other production renders used separate CPUs "
        "on the same virtual machine. Hardware, shared memory traffic, background activity, the input and "
        "the chosen routes can all affect the results. This single clip cannot establish a general speed ranking.",
        "",
        f"- [Rea Video at {a['revision'][:10]}](https://github.com/JuneYaooo/rea-video/tree/{a['revision']})",
        f"- [Rea for Bloodshot at {b['revision'][:10]}](https://github.com/blooplabs-ai/rea-bloodshot/tree/{b['revision']})",
        f"- [Bloodshot at {f['engine'][:10]}](https://github.com/anomalyco/bloodshot/tree/{f['engine']})",
        f"- Silent input SHA-256 `{f['input_sha256']}`",
        "",
        "The [run receipts](measurements/runs.json), [picture scores](measurements/film.json) "
        "and [motion observations](measurements/jump.json) contain no video. Follow the "
        "[production guide](README.md) to rebuild with the supplied input. Use this offline command "
        "from the repository root to regenerate the tables from the receipts.",
        "",
        "```sh",
        "uv run --no-project --no-config --offline --python /usr/bin/python3 python -IB films/friendship/checks/results.py --check",
        "```",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, default=HERE.parent / "measurements")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    text = report(a.directory)
    if a.check:
        if text != (HERE.parent / "results.md").read_text():
            sys.exit("measured tables changed")
        print("PASS  eight timed runs, four motion series and 3,064 picture scores")
    else:
        sys.stdout.write(text)
