"""Independent check of a Two renders export and the recordings it quotes."""
import argparse
import contextlib
import json
import math
from bisect import bisect_right
import runpy
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

check = runpy.run_path(str(Path(__file__).resolve().with_name("check_pair.py")))
need, digest = check["need"], check["digest"]
NAMES = ("source", "video", "bloodshot")
SAMPLES = 38 * 48000


def decode(movie, seek=()):
    return ["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-protocol_whitelist", "file",
            *seek, "-threads", "3", "-i", movie, "-threads:v", "1"]


def samples(movie):
    raw = subprocess.check_output(decode(movie) + ["-map", "0:a:0", "-f", "f32le", "-"])
    a = np.frombuffer(raw, dtype="<f4").reshape(-1, 2)
    need(np.isfinite(a).all(), "non-finite audio")
    return a


def playbacks(samples):
    # Source, A, B, then the split. Check the actual mix, including any
    # spill across edits. Each clip shares the seat at exposure 74.
    rows = []
    reference = samples[4*48000:8*48000].astype("f8")
    for start in (4, 12, 16, 20):
        clip = samples[start*48000:(start+4)*48000].astype("f8")
        power = (clip * clip).mean()
        need(power > 0, f"silent playback at {start} s")
        level = float(10 * np.log10(power))
        corr = float((clip * reference).mean() / np.sqrt(power * (reference * reference).mean()))
        need(corr > 0.97, f"different effects under playback at {start} s")
        # A 1 ms energy window locates the main impact among the sub-hits.
        landing = clip[2950*48:3220*48].reshape(-1, 48, 2)
        peak = 2950 + int((landing * landing).sum(axis=(1, 2)).argmax())
        need(abs(peak - 74000/24) <= 1000/60, f"late or early housing impact at {start} s")
        rows.append({"start_s": start, "rms_dbfs": level, "peak_ms": peak, "correlation": corr})
    levels = [row["rms_dbfs"] for row in rows]
    need(max(levels) - min(levels) < 0.2, "unequal playback levels")
    return rows


def sound(master, effects, production=False):
    original, actual = samples(effects), samples(master)
    extra = len(actual) - SAMPLES
    need(len(original) == SAMPLES and 0 <= extra < 1024, "mix duration or AAC padding changed")
    segs = []
    for start in range(0, 38, 4):
        sl = slice(start * 48000, min(38, start + 4) * 48000)
        a, b = original[sl].astype("f8"), actual[sl].astype("f8")
        def correlation(other):
            return (a * other).sum(axis=0) / np.sqrt((a*a).sum(axis=0) * (other*other).sum(axis=0))
        same = correlation(b)
        swapped = correlation(b[:, ::-1])
        need(float(same.min()) > 0.95 and same.mean() > swapped.mean(), f"effects mismatch at {start} s")
        segs.append({"start_s": start, "left": float(same[0]), "right": float(same[1])})
    result = {"samples": SAMPLES, "decoded_padding": extra, "correlations": segs}
    # Early rehearsals used a different motion and a longer entrance sting.
    if production:
        result["playbacks"] = playbacks(actual)
    return result


def clock(movie, expected, frames_expected=2280):
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-show_streams", "-show_entries", "stream=codec_type,codec_name,width,height,channels,sample_rate,"
        "start_pts,duration_ts,time_base,pix_fmt,color_range,color_space,color_primaries,color_transfer:"
        "frame=media_type,pts,duration", "-show_frames", "-of", "json", movie])
    data = json.loads(raw)
    need(len(data["streams"]) == 2, "expected one picture and one audio stream")
    video, audio = data["streams"]
    need(video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p" and
         (video["width"], video["height"]) == expected and video["color_range"] == "tv" and
         all(video[name] == "bt709" for name in ("color_space", "color_primaries", "color_transfer")),
         "delivery size, codec or color changed")
    need(audio["codec_name"] == "aac" and audio["channels"] == 2 and audio["sample_rate"] == "48000",
         "wrong delivery audio")
    duration = Fraction(frames_expected, 60)
    for stream in (video, audio):
        need(stream["start_pts"] == 0 and Fraction(stream["time_base"]) * stream["duration_ts"] == duration,
             "stream offset or length changed")
    end = 0
    for row in data["frames"]:
        if row["media_type"] == "audio":
            need(row["pts"] == end and row["duration"] > 0, "gap or overlap in audio timestamps")
            end += row["duration"]
    need(end == audio["duration_ts"], "wrong audio end timestamp")
    frames = [row for row in data["frames"] if row["media_type"] == "video"]
    base = Fraction(video["time_base"])
    need(len(frames) == frames_expected and all(base * r["duration"] * 60 == 1 and base * r["pts"] * 60 == i
                                    for i, r in enumerate(frames)), "irregular presentation timestamps")
    return len(frames)


def gray(width, height):
    return ["-map", "0:v:0", "-vf", f"scale={width}:{height}:flags=area,format=gray",
            "-fps_mode", "passthrough", "-f", "rawvideo", "-"]


def still(path, seek=None):
    opts = [] if seek is None else ["-ss", f"{seek/60:.9f}"]
    raw = subprocess.check_output(decode(path, opts) + ["-frames:v", "1"] + gray(640, 360))
    return np.frombuffer(raw, dtype="u1").reshape(360, 640)


def screen_plan(film):
    # Recalculate the cut points independently of the Blood timeline. At
    # 60 Hz a fractional duration needs one last, partly occupied exposure.
    rate = Fraction(film["rate"])
    n = film["frames"]
    need(0 < rate <= 60 and 2 <= n <= 3600 and n <= rate*60, "invalid screening rate or length")
    play = math.ceil(n * 60 / rate)
    starts = [0]
    for length in (240, play, 240, play, play, play, 240, 240, 240):
        starts.append(starts[-1] + length)
    return {"numerator": rate.numerator, "denominator": rate.denominator, "pictures": n,
            "play": play, "starts": starts, "stop": starts[-1]+120}


def selected_stills(plan):
    a = plan["starts"]
    x = plan["play"]//5
    return (0, 158, a[1]+x, a[2]+160, a[3]+x, a[4]+x, a[5]+x,
            a[6]+80, a[7]+120, a[8]+140, a[9]+70)


def locations(i, plan, aspect):
    starts = plan["starts"]
    shot = bisect_right(starts, i)-1
    if shot not in (1, 3, 4, 5):
        return
    local = i-starts[shot]
    frame = local * plan["numerator"] // (60*plan["denominator"])
    if shot == 5:
        slots = [(1, 23, 259/3, 288), (2, 329, 259/3, 288)]
    else:
        width = (1584 - 158 * local / (plan["play"]-1)) / 3
        slots = [({1: 0, 3: 1, 4: 2}[shot], (640-width)/2, (360-width*9/16)/2, width)]
    for role, left, top, width in slots:
        height = width*9/16
        if aspect < 16/9:
            left += (width-height*aspect)/2
            width = height*aspect
        elif aspect > 16/9:
            top += (height-width/aspect)/2
            height = width/aspect
        label = ("split-" if shot == 5 else "solo-") + NAMES[role]
        yield label, role, frame, left, top, width, height


def screening_audio(master, effects, plan):
    expected, actual = samples(effects), samples(master)
    n = plan["stop"] * 800
    need(len(expected) == n and n <= len(actual) < n+1024, "unexpected soundtrack length")
    edges = plan["starts"] + [plan["stop"]]
    sections = []
    for start, end in zip(edges, edges[1:]):
        a = expected[800*start:800*end].astype("f8")
        b = actual[800*start:800*end].astype("f8")
        power = (a*a).sum(axis=0) * (b*b).sum(axis=0)
        need(min(power) > 0, f"silent section at frame {start}")
        match = (a*b).sum(axis=0) / np.sqrt(power)
        need(min(match) > 0.95, f"effects do not match the mix at frame {start}")
        if not start:
            need((a*b).sum() > (a*b[:, ::-1]).sum(), "opening stereo channels reversed")
        sections.append({"frame": start, "left": float(match[0]), "right": float(match[1])})
    return {"samples": n, "decoded_padding": len(actual)-n, "correlations": sections}


def shrink(picture, x, y, w, h):
    # Compare the picture interior only. Subsample at pixel centers, then
    # average 4x4 blocks so edge filtering differences have little weight.
    a = x + (np.arange(320)+0.5)*w/320 - 0.5
    # Retain the exact floating-point evaluation used for archived 16:9 scores.
    vertical = np.arange(180)+0.5
    b = y + (vertical*w/320 if h == w*9/16 else vertical*h/180) - 0.5
    ix, iy = np.floor(a).astype(int), np.floor(b).astype(int)
    u, v = a-ix, (b-iy)[:, None]
    def line(rows):
        return picture[rows[:, None], ix]*(1-u) + picture[rows[:, None], ix+1]*u
    out = line(iy)*(1-v) + line(iy+1)*v
    return out.reshape(45, 4, 80, 4).mean(axis=(1, 3))[1:-1, 1:-1]


def pictures(pair, master, folder, film, plan):
    stills = selected_stills(plan)
    aspect = film["width"]/film["height"]
    count = plan["pictures"]
    refs = []
    for key in NAMES:
        raw = subprocess.check_output(decode(pair / (key+".mp4")) + gray(320, 180))
        clips = np.frombuffer(raw, dtype="u1").reshape(count, 45, 4, 80, 4)
        refs.append(clips.mean(axis=(2, 4))[:, 1:-1, 1:-1])
    saved, scores = {}, {}
    cmd = decode(master) + gray(640, 360)
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for i in range(plan["stop"]):
            pixels = np.frombuffer(proc.stdout.read(640*360), dtype="u1").reshape(360, 640)
            if i in stills:
                saved[i] = pixels
            for label, k, index, x, y, w, h in locations(i, plan, aspect):
                ref = refs[k][index]
                error = np.abs(shrink(pixels, x, y, w, h) - ref).mean()
                scores.setdefault(label, []).append((float(error), i))
        need(not proc.stdout.read(1) and proc.wait() == 0, "unexpected delivery frame count")
    views = {}
    need(set(scores) == {"solo-source", "solo-video", "solo-bloodshot", "split-video", "split-bloodshot"},
         "missing projection")
    for key, series in scores.items():
        peak, frame = max(series)
        mean = sum(value for value, _ in series)/len(series)
        need(len(series) == plan["play"] and peak < 6 and mean < 3, f"check {key} at {frame}: {peak:.3f}, mean {mean:.3f}")
        views[key] = {"frames": len(series), "mean": mean, "peak": peak, "worst_frame": frame}
    aligned = []
    for i in reversed(stills):
        actual = saved[i]
        need(np.array_equal(actual, still(master, i)), f"reverse seek changed at frame {i}")
        reference = still(folder / "frames" / f"f{i}.png")
        error = float(np.abs(actual.astype("i2") - reference).mean())
        need(error < 4, f"check title frame {i}: {error:.3f}")
        aligned.append({"frame": i, "mean": error})
    return {"views": views, "decoded_stills": aligned}


def delivery(pair, folder):
    master = folder / "Two-Renders.mp4"
    effects = folder / "foley.wav"
    names = ["film.json", "input.sha256", "fonts.sha256", "runs.json", "scene.json",
             "mix.json", "foley.wav", "Two-Renders.mp4", "streams.json", "audit.json"]
    film = json.loads((pair/"film.json").read_text())
    plan = screen_plan(film)
    screening = (folder/"clock.json").exists()
    if screening:
        names.append("clock.json")
    else:
        need(film["rate"] == "24" and film["frames"] == 96 and
             film["width"] * 9 == film["height"] * 16, "wrong clock for the Seed edit")
    names += [f"frames/f{i}.png" for i in selected_stills(plan)]
    # The first labeled rehearsals were exported without a cover.
    include_cover = (folder / "cover.png").exists()
    if include_cover:
        names.append("cover.png")
    for name in [*names, "SHA256SUMS"]:
        path = folder / name
        need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(folder),
             f"missing or linked export file {name}")
    hashes = {name: digest(folder / name) for name in names}
    manifest = sorted(f"{value}  {key}" for key, value in hashes.items())
    need(sorted((folder / "SHA256SUMS").read_text().splitlines()) == manifest, "export manifest changed")
    for name in ("film.json", "runs.json"):
        need(hashes[name] == digest(pair/name), "export uses different " + name)

    def load(name):
        return json.loads((folder / name).read_text())

    need(film == load("film.json"), "film changed during delivery")
    audit = load("audit.json")
    label = (folder / "input.sha256").read_text().strip()
    known = (Path(__file__).resolve().parent.parent / "inputs.sha256").read_text().splitlines()
    expected = {960: "Seed-SD.mp4", 1920: "Seed-HD.mp4", 3840: "Seed-4K.mp4"}.get(film["width"])
    named = film["input_sha256"] + "  " + (expected or "")
    generic = film["input_sha256"] + "  source.mp4"
    if screening:
        record = load("clock.json")
        mode = record.get("mode")
        need(mode == "proof" or (mode == "screen" and not film["rehearsal"]), "invalid screening mode")
        need(record == dict(plan, mode=mode, input_sha256=film["input_sha256"]), "screening clock changed")
        need(label == film["input_sha256"] + "  clip.mp4", "screening source changed")
        need(include_cover, "missing screening cover")
        large = film["width"] >= 3840 or film["height"] >= 2160
        resolution = (960, 540) if mode == "proof" else ((3840, 2160) if large else (1920, 1080))
    else:
        need((expected and named in known and label == named) or (film["rehearsal"] and label == generic),
             "unexpected master source label")
        resolution = (1280, 720) if film["rehearsal"] else (film["width"], film["height"])
    need(load("mix.json")["frames"] == plan["stop"]*800 and
         load("scene.json")["frames"] == plan["stop"], "scene or audio clock changed")
    need(audit["passed"] is True and audit["source_sha256"] == hashes[master.name] and
         audit["picture"]["passed"] and audit["audio"]["passed"] and
         load("mix.json")["passed"] and load("scene.json")["clean"], "failed audit or wrong master")
    need(film["rehearsal"] or include_cover, "missing cover")
    if include_cover:
        meta = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
            "-show_entries", "stream=codec_name,width,height", "-of", "json", folder/"cover.png"]))
        need(meta["streams"] == [{"codec_name": "png", "width": resolution[0], "height": resolution[1]}],
             "cover dimensions changed")
        need(still(folder/"cover.png").std() > 5, "blank cover")
    proof = {"schema": "two-renders.delivery.v1", "master_sha256": hashes[master.name],
             "pair_manifest_sha256": digest(pair / "SHA256SUMS"), "resolution": resolution,
             "frames": clock(master, resolution, plan["stop"]),
             "audio": screening_audio(master, effects, plan) if screening else sound(master, effects, not film["rehearsal"]),
             "picture": pictures(pair, master, folder, film, plan),
             "flash_warnings": audit["picture"]["flash_warnings"]}
    if screening:
        proof["screening"] = mode
    need(hashes[master.name] == digest(master), "master changed during inspection")
    return proof


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pair", type=Path)
    ap.add_argument("export", type=Path)
    args = ap.parse_args()
    try:
        pair_path = args.pair.resolve(strict=True)
        with contextlib.redirect_stdout(sys.stderr):
            check["verify"](pair_path, False)
        result = delivery(pair_path, args.export.resolve(strict=True))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, OSError, KeyError, IndexError, TypeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Invalid export: {exc}") from exc
