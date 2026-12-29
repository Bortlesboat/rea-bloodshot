"""Verify a separate full recovery and assemble a private Two renders handoff."""

import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

here = Path(__file__).resolve().parent
rea = here.parents[2] / "rea"
release = runpy.run_path(str(here / "delivery.py"))
check = release["check"]
need, digest = check["need"], check["digest"]
fixed = check["reader"]["fixed"]
CONTROL = (
    "native.json",
    "editor.json",
    "draft.json",
    "remake.json",
    "take/master.mov",
    "editor/base.mov",
    "draft/drawing.mp4",
)


def load(path):
    return json.loads(path.read_text())


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def local_file(root, name):
    path = root / name
    need(
        path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root),
        f"missing or linked {name}",
    )
    return path


def fileset(folder, expected):
    # The pair and master validators have already checked the exact allowlists.
    path = local_file(folder, "SHA256SUMS")
    content = path.read_bytes()
    need(sha256(content).hexdigest() == expected, "manifest changed")
    hashes = {"SHA256SUMS": expected}
    for line in content.decode().splitlines():
        value, key = line.split("  ", 1)
        hashes[key] = value
    return {k: (local_file(folder, k), v) for k, v in hashes.items()}


def check_control(pair, control):
    film = load(pair / "film.json")
    data = {name: digest(local_file(control, name)) for name in CONTROL}
    expected = "".join(f"{v}  {k}\n" for k, v in data.items())
    need(local_file(control, "SHA256SUMS").read_text() == expected, "control manifest changed")
    native, editor, preview = (load(control / k) for k in CONTROL[:3])
    cost, verdict = map(json.loads, (control / "remake.json").read_text().splitlines())
    need(
        native == verdict
        and native["exact"]
        and native["native_metadata_matches"]
        and native["matched_frames"] == native["matched_native_frames"] == film["frames"]
        and native["timing_errors"] == 0,
        "failed native recovery",
    )
    matches = film["bloodshot"]["evidence"]["base_matches"]
    need(
        editor["matched_frames"]
        == editor["editor"]["matched_after_detail"]
        == preview["verified_base_frames"]
        == film["frames"]
        and editor["uncorrected"]["matched_frames"]
        == preview["exact_before_encode"]
        == cost["exact_before_detail"]
        == matches,
        "editor or preview disagrees with the measured drawing",
    )
    need(
        preview["source_sha256"] == film["input_sha256"]
        and data["draft/drawing.mp4"] == film["bloodshot"]["sha256"],
        "control and scored drawing differ",
    )
    return data


def recover(pair, out):
    check["verify"](pair, False)
    film = load(pair / "film.json")
    cpus = film["cpus"]
    need(film["frames"] > 0 and re.fullmatch(r"[0-9,-]+", cpus), "invalid recovery parameters")
    effective = subprocess.check_output(
        ["taskset", "-c", cpus, "awk", "/^Cpus_allowed_list:/{print $2}", "/proc/self/status"], text=True
    )
    need(effective.strip() == cpus, "the measured CPUs are unavailable")
    out.mkdir()

    def record(name, *args):
        with (out / name).open("xb") as f:
            subprocess.run(["taskset", "-c", cpus, rea, *args], stdout=f, check=True)

    take = out / "take"
    record("remake.json", "remake", pair / "source.mp4", "--native", "-o", take)
    record("native.json", "verify", pair / "source.mp4", take / "master.mov", "--native")
    record("editor.json", "code-remake", take, "-o", out / "editor")
    record("draft.json", "code-remake", take, "-o", out / "draft", "--preview")
    (out / "SHA256SUMS").write_text("".join(f"{digest(out / k)}  {k}\n" for k in CONTROL))
    check_control(pair, out)
    print(f"PASS  {film['frames']} display and native frames, restored editor and byte-identical first export")


def audit(pair, temp):
    count = load(pair / "film.json")["frames"]
    rows = []
    for key, title_ in zip(release["NAMES"], ("Source", "Rea Video", "Rea for Bloodshot")):
        movie = pair / (key + ".mp4")
        result = subprocess.run([rea, "audit", movie, "--strict"], capture_output=True)
        if result.returncode not in (0, 1):
            raise ValueError(result.stderr.decode(errors="replace")[:400])
        data = json.loads(result.stdout)
        picture = data["picture"]
        need(
            data["source_sha256"] == digest(movie)
            and picture["frames"] == count
            and data["passed"] == (result.returncode == 0),
            "invalid recording audit",
        )
        if key == "source":
            need(data["passed"] and not picture["flash_violations"], "input failed the picture audit")
        write(temp / (key + "-audit.json"), data)
        rows.append(
            f"| {title_} | {picture['flash_violations']} | {picture['flash_warnings']} | {len(picture['frozen_spans'])} |"
        )
    return rows


def title(side):
    return "Rea Video" if side == "video" else "Rea for Bloodshot"


def report(f, runs, proof, qa, kind, draft, audits):
    a, b = f["video"], f["bloodshot"]
    drawing = b["evidence"]
    count = f["frames"]
    seconds = format(proof["frames"]/60, ".6f").rstrip("0").rstrip(".")
    tracking = f"Rea for Bloodshot used {len(drawing['anchors'])} source pictures and {drawing['mesh']} local motion fits. "
    if "locked" in drawing:
        tracking += (
            f"Of {drawing['tracked']} frames with camera tracking, {drawing['locked']} held the outside edge fixed. "
            f"{drawing['from_next']} frames used a later key picture. These counts can overlap. "
        )
    route = (
        (
            "Rea Video classified the input as `"
            + ", ".join(f["labels"])
            + "` and declined the local drawing. "
            f"The automatic probe took {runs['auto-video']['elapsed_s']:.2f} s and is excluded from assisted timing. The timed run includes `correct --shots all --label code_render`. "
            "Rea for Bloodshot selected its own route."
        )
        if f["assisted"]
        else "Both tools selected their own route."
    )

    def row(s):
        r = f[s]
        times = r["times"]
        span = "—" if draft else f"{min(times):.2f}–{max(times):.2f} s"
        return (
            f"| {title(s)} | {fixed(r['median_s'])} s | {span} | "
            f"{fixed(r['mae'])} | {r['ssim']:.4f} | {r['worst_frame']} | "
            f"{r['peak_rss_kib'] / 1024:.1f} MiB | {r['bytes']:,} B |"
        )

    def trial(line):
        r = runs[line]
        labels = {s["stage"]: s["elapsed_s"] for s in r["steps"]}
        correction = f"{labels['correct']:.2f}" if "correct" in labels else "—"
        return f"| {line} | {labels['decompose']:.2f} | {correction} | {labels['code-remake']:.2f} | {r['elapsed_s']:.2f} |"

    order = sorted(
        (name for name in runs if name.rsplit("-", 1)[-1].isnumeric()), key=lambda name: runs[name]["begin_ns"]
    )
    video_rev, blood_rev = a["revision"], b["revision"]
    tag = (
        "Private rehearsal of a motion study. Each tool ran once."
        if draft
        else "An original Bloop motion study for private review. Each tool ran four timed trials."
    )
    if proof.get("screening") and not draft:
        tag = "Private screening of the supplied clip. Each tool ran four timed trials."
    links = (
        f"[JuneYaooo/rea-video](https://github.com/JuneYaooo/rea-video/tree/{video_rev}) · "
        f"[blooplabs-ai/rea-bloodshot](https://github.com/blooplabs-ai/rea-bloodshot/tree/{blood_rev}) · "
        f"[Bloodshot](https://github.com/anomalyco/bloodshot/tree/{f['engine']})"
    )
    track = proof["audio"]
    correlation = min(min(r["left"], r["right"]) for r in track["correlations"])
    motion = []
    if not draft and not proof.get("screening"):
        levels = [row["rms_dbfs"] for row in track["playbacks"]]
        peaks = [row["peak_ms"] for row in track["playbacks"]]
        position = f"at {peaks[0]} ms" if len(set(peaks)) == 1 else f"between {min(peaks)} and {max(peaks)} ms"
        motion = [
            f"The four playback levels spanned {max(levels) - min(levels):.3f} dB. "
            f"The housing impact peaked {position} into each pass. "
            "The intended contact was at frame 74 of the original shot.",
            "",
        ]
    timing = "Time" if draft else "Median"
    values = [
        f"# Two renders · {kind}",
        "",
        tag,
        "",
        links,
        "",
        "Play `master/Two-Renders.mp4`. The opening pullback and Rex command windows are a condensed replay. "
        f"Open `review.html` offline to scrub all {count} exposures. Use the two worst-frame buttons to inspect each drawing against its source. "
        "The `pair` folder contains the three unscaled recordings.",
        "",
        "## What was measured",
        "",
        f"One {f['width']} × {f['height']} silent H.264 movie at {f['rate']} fps. Both tools received the same bytes. "
        f"The test used logical CPUs {f['cpus']} on {f['cpu_model']}. This comparison covers these two local workflows on this input only.",
        "",
        route,
        "",
        f"| Tool | {timing} | Range | BGRA MAE ↓ | YUV SSIM ↑ | Worst frame | Peak RSS | Movie size |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        row("video"),
        row("bloodshot"),
        "",
        "Mean absolute error includes the opaque alpha channel on a 0–255 scale. SSIM measures structural similarity on the native YUV planes. "
        "Frame indexes begin at zero. Both scores compare first drawings after H.264 encoding at CRF 18. "
        "The two tools can use cutouts and selected source pictures. Rea for Bloodshot fits motion against source pixels. Both exports exclude stored pixel corrections.",
        "",
        "At least one drawing has different color metadata from the source. See `pair/clocks.json`."
        if not (a["color_matches"] and b["color_matches"])
        else "See `pair/clocks.json` for color metadata.",
        "",
        tracking
        + f"{drawing['base_matches']} of {f['frames']} first drawings were exact before encoding. Rea estimated correction sizes during import. "
        "A corrected master is a separate integrity test.",
        "",
        "## Process times in seconds",
        "",
        "| Trial | Import | Label | Draw and encode | Total |",
        "| --- | ---: | ---: | ---: | ---: |",
        *map(trial, order),
        "",
        "Each launch ran in an isolated local home. The totals cover each CLI process from start through return. "
        "Rea for Bloodshot checks the encoded MP4 and its timestamps before the timer stops. "
        "Installation, automatic routing probe, warmups, independent scoring and editing of this comparison film are excluded. "
        "Peak RSS is the largest per-process GNU time reading. The first recorded trial supplies each movie. "
        "The full receipts and recorded totals are in `pair/runs.json`.",
        "",
        "## Unscaled recordings",
        "",
        "The figures below describe the three original clips. The finished edit has its own picture and sound report.",
        "",
        "| Recording | Flash violations | Local advisories | Frozen spans |",
        "| --- | ---: | ---: | ---: |",
        *audits,
        "",
        "See the audit files in `control/` for affected regions and frame numbers.",
        "",
        "## Separate lossless recovery test",
        "",
        f"All {count} decoded pictures and all {count} native YUV frames matched, with no timing errors. "
        f"The editable timeline also returned {count} of {count} pictures after recovery. "
        "The preview exported from that take is byte-identical to `pair/bloodshot.mp4`. "
        "The scores and performance measurements exclude this test.",
        "",
        "## Export checks",
        "",
        f"The comparison film is {proof['resolution'][0]} × {proof['resolution'][1]} at 60 fps. All {proof['frames']:,} presentation timestamps were checked. "
        "Five projection views were compared against the expected exposures on a grayscale grid. Eleven reverse seeks matched forward decodes. "
        "The original effects contain no music, speech or reference audio.",
        "",
        f"The mix contains {track['samples']:,} stereo samples per channel at 48 kHz. The encoded track measured "
        f"{qa['audio']['integrated_lufs']:.2f} LUFS and {qa['audio']['true_peak_dbtp']:.2f} dBTP. "
        f"The lowest channel correlation against the original effects in any section was {correlation:.4f}. "
        f"The decoded AAC stream had {track['decoded_padding']} trailing samples beyond the {seconds}-second presentation clock.",
        "",
        *motion,
        f"Bloodshot reported {qa['picture']['flash_violations']} flash violations and {qa['picture']['flash_warnings']} localized advisories. "
        "Inspect `master/audit.json` and `delivery.json` for details. These are technical checks, with no guarantee of accessibility for every viewer.",
        "",
        "## File integrity",
        "",
        "Run `shasum -a 256 -c SHA256SUMS` in this directory on macOS or `sha256sum -c SHA256SUMS` on Linux. Keep the archive digest separately.",
        "",
        f"Master SHA-256  `{proof['master_sha256']}`",
        "",
        f"Input SHA-256  `{f['input_sha256']}`",
        "",
        f"Video SHA-256  `{a['sha256']}`",
        "",
        f"Bloodshot SHA-256  `{b['sha256']}`",
        "",
    ]
    return "\n".join(values)


def archive(target, name, files):
    # Fix member order, permissions and dates. A repeated pack of the same
    # inputs must not depend on the host clock or workspace location.
    with ZipFile(target, "x") as z:
        for key, (path, _) in sorted(files.items()):
            if path.suffix in (".json", ".md", ".sha256", ".html"):
                text = path.read_text()
                need(
                    not re.search(
                        r"/(?:home|tmp|mnt|Users)/|(?i:access_token|password|api_key|authorization:)|\bgh[pousr]_",
                        text,
                    ),
                    f"private path or credential marker in {key}",
                )
            member = ZipInfo(name + "/" + key)
            member.external_attr = 0o100600 << 16
            member.compress_type = ZIP_STORED if key.endswith((".mp4", ".png")) else ZIP_DEFLATED
            with path.open("rb") as src, z.open(member, "w") as dst:
                shutil.copyfileobj(src, dst)
    with ZipFile(target) as z:
        need(len(z.namelist()) == len(files), "unexpected ZIP contents")
        for key, (_, expected) in files.items():
            with z.open(name + "/" + key) as stream:
                need(file_digest(stream, "sha256").hexdigest() == expected, "archive changed " + key)


def package(pair, master, control, out):
    need(not out.exists() and not out.is_symlink(), "choose a new package directory")
    manifests = [digest(p / "SHA256SUMS") for p in (pair, master)]
    hashes = check_control(pair, control)
    with tempfile.TemporaryDirectory(dir=out.parent) as work:
        temp = Path(work)
        page = temp / "review.html"
        runpy.run_path(str(here / "review.py"))["export"](pair, page)
        proof = release["delivery"](pair, master)
        write(temp / "delivery.json", proof)
        files = {
            f"{sub}/{k}": v
            for sub, folder, before in zip(("pair", "master"), (pair, master), manifests)
            for k, v in fileset(folder, before).items()
        }
        film = load(pair / "film.json")
        draft = film["rehearsal"]
        kind = "Rehearsal" if draft else {960: "Proof", 1920: "HD", 3840: "4K"}[proof["resolution"][0]]
        name = "Two-Renders-" + kind
        diagnostics = audit(pair, temp)
        summary = temp / "README.md"
        summary.write_text(
            report(film, load(pair / "runs.json"), proof, load(master / "audit.json"), kind, draft, diagnostics)
        )
        for key in CONTROL[:3]:
            files["control/" + key] = (control / key, hashes[key])
        write(
            temp / "integrity.json",
            {
                "decoded_source": film["input_sha256"],
                "artifacts": hashes,
                "recovery": json.loads((control / "remake.json").read_text().splitlines()[0]),
            },
        )
        for key in ["integrity.json"] + [k + "-audit.json" for k in release["NAMES"]]:
            files["control/" + key] = (temp / key, digest(temp / key))
        for key in ("delivery.json", "review.html", "README.md"):
            files[key] = (temp / key, digest(temp / key))
        sums = temp / "SHA256SUMS"
        sums.write_text("".join(f"{value}  {key}\n" for key, (_, value) in sorted(files.items())))
        files["SHA256SUMS"] = (sums, digest(sums))
        zip_path = temp / (name + "-Evidence.zip")
        archive(zip_path, name, files)
        out.mkdir()
        for src, dest in (
            (summary, name + "-Results.md"),
            (zip_path, zip_path.name),
            (page, page.name),
            (temp / "delivery.json", "delivery.json"),
        ):
            os.link(src, out / dest)
        print(f"PASS  {len(files)} checked files, {zip_path.stat().st_size} bytes")
        print(digest(zip_path), zip_path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for mode, names in [("control", ("pair", "out")), ("pack", ("pair", "master", "control", "out"))]:
        p = sub.add_parser(mode)
        for name in names:
            p.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        pair = args.pair.resolve(strict=True)
        out = args.out.absolute()
        if args.action == "control":
            recover(pair, out)
        else:
            package(pair, args.master.resolve(strict=True), args.control.resolve(strict=True), out)
    except (ValueError, KeyError, IndexError, OSError, TypeError, subprocess.CalledProcessError) as err:
        parser.exit(2, f"{args.action} rejected: {err}\n")
