"""Independent check of a Two renders export and the recordings it quotes."""
import argparse
import contextlib
import json
import runpy
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

check = runpy.run_path(str(Path(__file__).resolve().with_name("check_pair.py")))
need, digest = check["need"], check["digest"]
STILLS = (0, 158, 288, 640, 768, 1008, 1248, 1520, 1800, 2060, 2230)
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


def clock(movie, expected):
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
    for stream in (video, audio):
        need(stream["start_pts"] == 0 and Fraction(stream["time_base"]) * stream["duration_ts"] == 38,
             "stream offset or length changed")
    end = 0
    for row in data["frames"]:
        if row["media_type"] == "audio":
            need(row["pts"] == end and row["duration"] > 0, "gap or overlap in audio timestamps")
            end += row["duration"]
    need(end * Fraction(audio["time_base"]) == 38, "wrong audio end timestamp")
    frames = [row for row in data["frames"] if row["media_type"] == "video"]
    base = Fraction(video["time_base"])
    need(len(frames) == 2280 and all(base * r["duration"] * 60 == 1 and base * r["pts"] * 60 == i
                                    for i, r in enumerate(frames)), "irregular presentation timestamps")
    return len(frames)


def gray(width, height):
    return ["-map", "0:v:0", "-vf", f"scale={width}:{height}:flags=area,format=gray",
            "-fps_mode", "passthrough", "-f", "rawvideo", "-"]


def still(path, seek=None):
    opts = [] if seek is None else ["-ss", f"{seek/60:.9f}"]
    raw = subprocess.check_output(decode(path, opts) + ["-frames:v", "1"] + gray(640, 360))
    return np.frombuffer(raw, dtype="u1").reshape(360, 640)


def locations(i):
    j, local = divmod(i, 240)
    if j in (1, 3, 4):
        w = (1584 - 158 * local / 239) / 3
        yield {1: 0, 3: 1, 4: 2}[j], (640-w)/2, (360-w*9/16)/2, w
    elif j == 5:
        for k in range(2):
            yield k+1, 23 + 306*k, 259/3, 288


def shrink(picture, x, y, w):
    # Compare the picture interior only. Subsample at pixel centers, then
    # average 4x4 blocks so edge filtering differences have little weight.
    a = x + (np.arange(320)+0.5)*w/320 - 0.5
    b = y + (np.arange(180)+0.5)*w/320 - 0.5
    ix, iy = np.floor(a).astype(int), np.floor(b).astype(int)
    u, v = a-ix, (b-iy)[:, None]
    def line(rows):
        return picture[rows[:, None], ix]*(1-u) + picture[rows[:, None], ix+1]*u
    out = line(iy)*(1-v) + line(iy+1)*v
    return out.reshape(45, 4, 80, 4).mean(axis=(1, 3))[1:-1, 1:-1]


def pictures(pair, master, folder):
    refs = []
    for key in NAMES:
        raw = subprocess.check_output(decode(pair / (key+".mp4")) + gray(320, 180))
        clips = np.frombuffer(raw, dtype="u1").reshape(96, 45, 4, 80, 4)
        refs.append(clips.mean(axis=(2, 4))[:, 1:-1, 1:-1])
    saved, scores = {}, {}
    cmd = decode(master) + gray(640, 360)
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for i in range(2280):
            pixels = np.frombuffer(proc.stdout.read(640*360), dtype="u1").reshape(360, 640)
            if i in STILLS:
                saved[i] = pixels
            for k, x, y, w in locations(i):
                ref = refs[k][(i%240)*2//5]
                error = np.abs(shrink(pixels, x, y, w) - ref).mean()
                label = ("split-" if i >= 1200 else "solo-") + NAMES[k]
                scores.setdefault(label, []).append((float(error), i))
        need(not proc.stdout.read(1) and proc.wait() == 0, "unexpected delivery frame count")
    views = {}
    need(set(scores) == {"solo-source", "solo-video", "solo-bloodshot", "split-video", "split-bloodshot"},
         "missing projection")
    for key, series in scores.items():
        peak, frame = max(series)
        mean = sum(value for value, _ in series)/len(series)
        need(len(series) == 240 and peak < 6 and mean < 3, f"check {key} at {frame}: {peak:.3f}, mean {mean:.3f}")
        views[key] = {"frames": len(series), "mean": mean, "peak": peak, "worst_frame": frame}
    aligned = []
    for i in reversed(STILLS):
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
    names += [f"frames/f{i}.png" for i in STILLS]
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

    film = load("film.json")
    audit = load("audit.json")
    label = (folder / "input.sha256").read_text().strip()
    known = (Path(__file__).resolve().parent.parent / "inputs.sha256").read_text().splitlines()
    expected = {960: "Seed-SD.mp4", 1920: "Seed-HD.mp4", 3840: "Seed-4K.mp4"}.get(film["width"])
    named = film["input_sha256"] + "  " + (expected or "")
    generic = film["input_sha256"] + "  source.mp4"
    need((expected and named in known and label == named) or (film["rehearsal"] and label == generic),
         "unexpected master source label")
    need(audit["passed"] is True and audit["source_sha256"] == hashes[master.name] and
         audit["picture"]["passed"] and audit["audio"]["passed"] and
         load("mix.json")["passed"] and load("scene.json")["clean"], "failed audit or wrong master")
    resolution = (1280, 720) if film["rehearsal"] else (film["width"], film["height"])
    need(film["rehearsal"] or include_cover, "missing cover")
    if include_cover:
        meta = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
            "-show_entries", "stream=codec_name,width,height", "-of", "json", folder/"cover.png"]))
        need(meta["streams"] == [{"codec_name": "png", "width": resolution[0], "height": resolution[1]}],
             "cover dimensions changed")
        need(still(folder/"cover.png").std() > 5, "blank cover")
    proof = {"schema": "two-renders.delivery.v1", "master_sha256": hashes[master.name],
             "pair_manifest_sha256": digest(pair / "SHA256SUMS"), "resolution": resolution,
             "frames": clock(master, resolution), "audio": sound(master, effects, not film["rehearsal"]),
             "picture": pictures(pair, master, folder),
             "flash_warnings": audit["picture"]["flash_warnings"]}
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
