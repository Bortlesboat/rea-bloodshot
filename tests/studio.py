"""Production acceptance suite. Source truth comes from the generator, never the importer."""

from contextlib import chdir
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
W, H, N = 320, 180, 96
BLUE = (10, 100, 255)
SRT = "1\n00:00:01,050 --> 00:00:01,690\nSecond shot\n\n"


def read(name):
    return json.loads(Path(name).read_bytes())


def save(path, value):
    Path(path).write_text(json.dumps(value))
    return Path(path)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(*command, data=None, reject=None):
    result = subprocess.run(
        list(map(str, command)), input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    text = result.stderr.decode(errors="replace")
    if reject:
        assert result.returncode != 0 and reject.lower() in text.lower() and "Traceback" not in text, (
            command,
            reject,
            text[-1200:],
        )
    elif result.returncode:
        raise AssertionError((command, result.returncode, text[-1400:], result.stdout[-500:]))
    return result.stdout


def rea(*args, reject=None):
    data = run(ROOT / "rea", *args, reject=reject)
    if not reject and data.strip():
        return json.loads(data.strip().splitlines()[-1])


def ff(*args, data=None):
    return run("ffmpeg", "-v", "error", "-nostdin", "-n", "-filter_threads", 1, *args, data=data)


def encode(path, frames, audio=False, fps=24):
    h, w, channels = frames.shape[1:]
    kind = "rgb24" if channels == 3 else "rgba"
    sound = (
        ["-f", "lavfi", "-i", "sine=frequency=721:sample_rate=48000:duration=4", "-c:a", "pcm_s16le"]
        if audio
        else []
    )
    opts = (
        ["-c:v", "ffv1", "-pix_fmt", "bgr0"]
        if str(path).endswith("mkv")
        else ["-c:v", "qtrle", "-pix_fmt", "argb" if channels == 4 else "rgb24"]
    )
    ff(
        "-f",
        "rawvideo",
        "-video_size",
        f"{w}x{h}",
        "-pixel_format",
        kind,
        "-framerate",
        fps,
        "-i",
        "pipe:0",
        *sound,
        *opts,
        path,
        data=frames.tobytes(),
    )


def rgb(path, w=W, h=H):
    buf = ff("-i", path, "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "-")
    return np.frombuffer(buf, dtype=np.uint8).reshape(-1, h, w, 3)


def disc():
    y, x = np.ogrid[:H, :W]
    return np.array([(x - 40 - 2.5 * i) ** 2 + (y - 90) ** 2 <= 23**2 for i in range(N)])


def actor_signal():
    pixels = np.full((N, H, W, 3), 255, np.uint8)
    pixels[disc()] = BLUE
    pixels[:, :, 150:170] = 64
    return pixels


def fixtures():
    encode("actor.mkv", actor_signal(), audio=True)
    stills = np.full((N, H, W, 3), 255, np.uint8)
    stills[:24, 40:95, 30:90] = (0, 0, 255)
    stills[24:48, 40:95, 230:290] = (255, 0, 0)
    stills[48:72] = 0
    stills[72:] = (0, 128, 0)
    encode("stills.mkv", stills)
    Path("titles.srt").write_text(SRT)
    for stem, flags in [("actor", ["--sound"]), ("stills", ["--srt", "titles.srt"])]:
        verdict = rea("remake", stem + ".mkv", "-o", stem, "--native", *flags)
        assert verdict["exact"], verdict
        if stem == "actor":
            assert verdict["audio_matches"]
        assert rea(
            "verify",
            stem + ".mkv",
            stem + "/master.mov",
            "--native",
            *(["--sound"] if stem == "actor" else []),
        )["exact"]
    shots = read("stills/production.json")["shots"]
    assert [s["start"] for s in shots] == [0, 24, 48, 72]
    tracks = read("actor/production.json")["shots"][0]["tracks"]
    assert [s["id"] for s in tracks] == ["f0-l0", "f0-l1"]
    assert all(len(t["samples"]) == N for t in tracks)
    # Matroska's 1 ms ticks alternate between 41 and 42 ms at nominal 24 fps.
    assert len(set(np.diff(read("actor/scene.json")["clock"]["pts"]))) > 1
    assert np.array_equal(rgb("actor/master.mov"), actor_signal())


def helpers():
    sys.path.insert(0, str(ROOT / "scripts/studio"))
    from sound import align
    from common import Invalid, parse

    # Restoring cue B overlaps A. A must then revert too.
    cues = [dict(text=letter, start_ns=i * 100, end_ns=(i + 1) * 100) for i, letter in enumerate("abc")]
    speech = [dict(text="a", start_ns=20, end_ns=120), dict(text="b", start_ns=130, end_ns=235)]
    result = align(cues, speech)
    assert result["matched"] == 2 and not any(c["proposed"] for c in result["cues"])
    result = align(cues[:1], [dict(text="a", start_ns=22, end_ns=22, anchor_only=True)])
    assert (result["matched"], result["timed_matches"], result["cues"][0]["proposed"]) == (1, 0, False)
    # Full coverage is possible despite extra recognized dialogue. Keep
    # repetitions visible and withhold proposed times inside the mismatch.
    extra = [*speech[:1], dict(text="a!", start_ns=120, end_ns=125), speech[1]]
    result = align(cues[:2], extra)
    (mismatch,) = result["differences"]
    assert result["coverage"] == 1 and mismatch["kind"] == "extra speech"
    assert len(mismatch["word_indices"]) == 1 and mismatch["cue_indices"] == [0]
    assert mismatch["review_indices"] == [0, 1] and mismatch["end_ns"] == 125
    assert not result["cues"][0]["proposed"] and result["cues"][0]["start_ns"] == 0
    middle = align(
        [dict(text="a b", start_ns=0, end_ns=240)], [speech[0], dict(extra[1], text="or"), speech[1]]
    )
    assert not middle["cues"][0]["proposed"] and middle["differences"][0]["speech"] == ["or"]
    (omitted,) = align(cues, speech)["differences"]
    assert omitted["kind"] == "script only" and omitted["clock"] == "script" and omitted["cue_indices"] == [2]
    (substitution,) = align(cues[:1], [speech[1]])["differences"]
    assert substitution["kind"] == "different words" and substitution["script"] == ["a"]
    assert align(cues[:2], speech)["differences"] == []
    for raw in ('{"id":1,"id":2}', '{"time":NaN}'):
        try:
            parse(raw)
            raise AssertionError("Accepted ambiguous input")
        except Invalid:
            pass


def performance():
    original = actor_signal()
    subject = (original == BLUE).all(axis=3)
    recolored = original.copy()
    recolored[subject] = [255, 230, 0]
    result = rea("drive", "actor", "--track", "f0-l0", "--paint", "ffe600", "--strict", "-o", "dye")
    assert result["audio_matches"] and result["proof"]["changed_pixels"] == subject.sum()
    assert np.array_equal(rgb("dye/master.mov"), recolored)
    assert rea("drive", "actor", "--track", "f0-l0", "--paint", "ffaa00", "--dry-run", "-o", "dry")["dry_run"]
    assert not Path("dry/patch.mov").exists()
    reel = np.zeros((2, 19, 19, 4), dtype=np.uint8)
    reel[0, 1:-1, 1:-1] = [244, 65, 4, 255]
    reel[1, 1:-1, 1:-1] = [16, 211, 40, 255]
    reel[:, 0, 0] = [0, 220, 190, 0]
    encode("poses.mov", reel, fps=1)
    save("keys.json", {"0": 0, "48": 1, "92": 0})
    rea("correct", "actor", "s0", "--set", 'cast={"f0-l0":"Lead"}', "-o", "casting")
    result = rea(
        "drive",
        "actor",
        "--reviewed",
        "casting",
        "--actor",
        "Lead",
        "--art",
        "poses.mov",
        "--poses",
        "keys.json",
        "--scale",
        "1.6",
        "--strict",
        "-o",
        "restage",
    )
    assert result["proof"]["matches_patch"] and result["proof"]["unexpected_outside"] == 0
    assert result["audio_matches"] and result["matte"]["posed"] == N
    output = rgb("restage/master.mov")
    assert not np.any((output == BLUE).all(axis=3))
    assert (output[:, :, 150:170] == 64).all()
    for i, x, j in [(0, 40, 0), (30, 115, 0), (65, 203, 1), (94, 275, 0)]:
        assert np.array_equal(output[i, 90, x], reel[j, 9, 9, :3])
    positions = read("restage/path.json")
    for p in positions["positions"]:
        i = p["frame"]
        allowed = subject[i].copy()
        x, y = p["left"], p["top"]
        allowed[max(0, y) : y + p["h"], max(0, x) : x + p["w"]] = True
        assert np.array_equal(original[i][~allowed], output[i][~allowed])
    positions["positions"][0]["left"] += 4
    save("new-path.json", positions)
    rea("drive", "actor", "--path", "new-path.json", "--art", "poses.mov", "-o", "redirected")
    redirected = rgb("redirected/master.mov")
    assert not np.array_equal(redirected[0], output[0]) and np.array_equal(redirected[1:], output[1:])
    positions["positions"][1]["frame"] = 0
    rea(
        "drive",
        "actor",
        "--path",
        save("backwards.json", positions),
        "--paint",
        "ffddee",
        "-o",
        "bad",
        reject="unordered",
    )
    assert not Path("bad").exists()
    tracked = rea("track", "actor", "--ink", "0a64ff", "--background", "ffffff", "-o", "tracked")
    assert tracked["observations"] == N and tracked["flags"] > 0
    assert read("tracked/verification.json")["exact"]
    assert sum(s["visible_px"] for s in read("tracked/track.json")["positions"]) == subject.sum()
    matte = rgb("tracked/mask.mov")
    assert np.array_equal(matte[..., 0] == 255, subject)
    assert np.all(matte[:, :, 150:170] == 0)
    rea(
        "drive",
        "actor",
        "--path",
        "tracked/track.json",
        "--strict",
        "--paint",
        "ffe600",
        "-o",
        "uncertain",
        reject="uncertain",
    )
    rea("drive", "actor", "--path", "tracked/track.json", "--paint", "ffe600", "-o", "follow")
    assert np.array_equal(rgb("follow/master.mov"), recolored)
    rea(
        "track",
        "actor",
        "--guide",
        "tracked/track.json",
        "--hue-range",
        10,
        "--ink",
        "0a64ff",
        "--background",
        "ffffff",
        "-o",
        "guided",
    )
    rea("drive", "actor", "--path", "guided/track.json", "--hue", "00ff00", "-o", "lime")
    lime = original.copy()
    lime[subject] = [10, 255, 10]
    assert np.array_equal(rgb("lime/master.mov"), lime)
    rea(
        "drive", "actor", "--path", "guided/track.json", "--hue", "333333", "-o", "no-hue", reject="chromatic"
    )
    assert rea("frames", "actor", "--times", "0,0.041,0.042,3.99", "-o", "single")["pictures"] == 3
    assert [s["frame"] for s in read("single/frames.json")["cells"]] == [0, 1, 95]
    assert (
        rea("tiles", "actor", "--at", "0,5,51,95", "--crop", "10,50,140,80", "--columns", 2, "-o", "grid")[
            "sheets"
        ]
        == 1
    )
    assert read("grid/frames.json")["cells"][2]["row"] == 1
    rea("tiles", "actor", "--grid", "--every", "0.1", "--start", "1.2", "--end", "1.6", "-o", "tenths")
    marked = read("tenths/frames.json")
    assert marked["grid_tenths"] and len(marked["cells"]) == 4
    rea("frames", "actor", "--all", "--start", "0.041", "--end", 0.125, "-o", "full-frames")
    assert [s["frame"] for s in read("full-frames/frames.json")["cells"]] == [0, 1, 2]
    slow = rea("track", "stills", "--shot", "s24", "--ink", "ff0000", "--slowdown", 6, "-o", "held")
    assert slow["observations"] == 24
    assert read("held/verification.json")["frame_count"] == 24
    assert len(rgb("held/mask.mov")) == N
    assert (
        abs(
            float(
                run(
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "stream=duration",
                    "-of",
                    "csv=p=0",
                    "held/focus.mov",
                )
            )
            - 6
        )
        < 1e-6
    )
    crop = read("held/crop.json")
    crop["slowdown"] = 0
    rea(
        "reframe",
        "stills",
        "stills/master.mov",
        "--crop",
        save("bad-crop.json", crop),
        "-o",
        "bad-crop.mov",
        reject="crop roll",
    )
    rea("face-clip", "stills", "--shot", "s0", "-o", "empty-face")
    assert read("empty-face/faces.json")["positions"] == [] and not Path("empty-face/focus.mov").exists()


def crossing():
    """Two subjects on a panning backdrop, a hairline occluder and deliberate uneven exposures."""
    n = 52
    y, x = np.ogrid[:H, :W]
    pixels = np.empty((n, H, W, 3), np.uint8)
    grid = np.random.default_rng(19).integers(22, 170, size=(H, W + 2 * n, 3), dtype=np.uint8)
    # Distinct speckles provide texture for an independent background track.
    for i in range(n):
        a = pixels[i]
        a[:] = grid[:, 2 * i : 2 * i + W]
        a[(x - 48 - i * 4) ** 2 + (y - 92) ** 2 <= 21**2] = BLUE
        a[69:117, 239 - 3 * i : 252 - 3 * i] = [224, 55, 14]
        a[:, 160] = [225, 233, 237]
    ff(
        "-f",
        "rawvideo",
        "-video_size",
        "320x180",
        "-pixel_format",
        "rgb24",
        "-framerate",
        "30",
        "-i",
        "-",
        "-vf",
        "settb=1/1000,setpts=50*N+10*mod(N\\,3)",
        "-fps_mode",
        "passthrough",
        "-enc_time_base",
        "1:1000",
        "-c:v",
        "ffv1",
        "-pix_fmt",
        "bgr0",
        "pan.mkv",
        data=pixels.tobytes(),
    )
    rea("remake", "pan.mkv", "-o", "pan", "--cuts", "0", "--bgra")
    assert len(set(np.diff(read("pan/scene.json")["clock"]["pts"]))) == 2
    rea(
        "track",
        "pan",
        "--roi",
        "175,6,65,45",
        "--anchors",
        save("anchors.json", {"30": [115, 6, 65, 45]}),
        "-o",
        "camera",
    )
    motion = read("camera/track.json")
    assert not motion["issues"] and len(motion["positions"]) == n
    assert [s["frame"] for s in motion["positions"] if s["anchor"]] == [0, 30]
    assert max(abs(s["x"] + 2 * s["frame"] - 175) for s in motion["positions"]) <= 2
    # Independent sparse guide. This is a supervised selection, not an inferred path.
    guide = {k: motion[k] for k in ("version", "source_sha256", "clock_sha256")}
    guide["positions"] = [dict(frame=i, x=26 + 4 * i, y=70, width=45, height=45) for i in range(n)]
    result = rea(
        "track",
        "pan",
        "--ink",
        "0a64ff",
        "--background",
        "ffffff",
        "--guide",
        save("guide.json", guide),
        "-o",
        "selected",
    )
    assert result["observations"] == n
    output = rea("drive", "pan", "--path", "selected/track.json", "--tint", "ff5511", "-o", "recast")
    after = rgb("recast/master.mov")
    expected = pixels.copy()
    expected[(pixels == BLUE).all(axis=3)] = [255, 85, 17]
    assert np.array_equal(after, expected) and output["proof"]["unexpected_outside"] == 0
    assert output["reference"]["timing_errors"] == 0
    assert np.array_equal(after[:, :, 160], pixels[:, :, 160])
    badge = np.zeros((1, 9, 17, 4), np.uint8)
    badge[0, 1:-1, 1:-1] = [255, 240, 140, 255]
    encode("badge.mov", badge)
    rea(
        "drive",
        "pan",
        "--path",
        "camera/track.json",
        "--art",
        "badge.mov",
        "-o",
        "unsafe",
        reject="reviewed --mask",
    )
    result = rea(
        "drive",
        "pan",
        "--pin",
        "--path",
        "camera/track.json",
        "--art",
        "badge.mov",
        "--fit",
        "box",
        "--strict",
        "-o",
        "pinned",
    )
    assert result["matte"]["removed"] == 0 and result["matte"]["painted"] > 0
    pinned = rgb("pinned/master.mov")
    assert np.array_equal(pinned[:, 70:], pixels[:, 70:])
    for i in range(n):
        assert np.array_equal(pinned[i, 28, 207 - 2 * i], [255, 240, 140])
    guide["clock_sha256"] = "0" * 64
    rea(
        "track",
        "pan",
        "--ink",
        "0a64ff",
        "--guide",
        save("wrong-guide.json", guide),
        "-o",
        "badguide",
        reject="clock",
    )


def check_sample(folder):
    key = read(folder / "answer-key.json")
    clip = folder / "sample.mp4"
    assert digest(clip) == key["video_sha256"]
    # Read every decoded sample independently. Count foreground coverage to
    # distinguish the disc from the square even when their bounds coincide.
    frames = rgb(clip, 384, 216)
    assert len(frames) == 36
    areas = (frames[:, :, :, 1] > 135).sum(axis=(1, 2)).reshape(3, 12)
    sizes = {"circle": np.pi * 62**2, "square": 124**2, "line": 230 * 18}
    for name, row in zip(key["order"], areas, strict=True):
        assert row[-1] == 0 and np.allclose(row[:-1], sizes[name], rtol=0.01), (name, row)
    pcm = np.frombuffer(ff("-i", clip, "-vn", "-ac", 1, "-ar", 48000, "-f", "f32le", "-"), dtype="<f4")
    assert len(pcm) >= 144000
    # 10 ms windows tolerate AAC ringing. Find separate pulses and their starts.
    level = np.sqrt(np.mean(pcm[:144000].reshape(300, 480) ** 2, axis=1))
    starts = np.flatnonzero(np.diff((level > 0.05).astype(int), prepend=0) == 1)
    assert np.array_equal(starts, np.arange(key["beeps"]) * 70), starts


def editorial():
    assert rea("prefs", "--workspace", "show", "reader", "pictures") == {"reader": "pictures"}
    assert rea("prefs", "--workspace", "other") == {}
    assert rea("review", "stills", "--workspace", "show", "-o", "review")["reader"] == "pictures"
    assert read("review/review_tasks.json")["tasks"][1]["id"] == "s24"
    doc = read("review/review_answers.json")
    doc["answers"][1]["changes"] = {"label": "Red reveal", "action": "Cross the stage", "route": "mesh"}
    save("reply.json", doc)
    doc["answers"][1]["changes"] = {"label": "Conflict"}
    save("conflict.json", doc)
    rea("apply-review", "stills", "reply.json", "conflict.json", "-o", "bad", reject="conflicting")
    rea("apply-review", "stills", "reply.json", "-o", "reviewed")
    rea("apply-review", "stills", "reply.json", "--reviewed", "reviewed", "-o", "bad", reject="stale")
    for shot in range(1, 5):
        file = f"video/shots/{shot:02}.md"
        assert (digest("reviewed/" + file) == digest("stills/" + file)) == (shot != 2)
    assert rea("memory", "stills", "--reviewed", "reviewed")["decisions"]["s24"]["label"] == "Red reveal"
    assert rea("memory", "stills")["history"] == []
    rea(
        "correct",
        "stills",
        "s24",
        "--reviewed",
        "reviewed",
        "--set",
        "key=25",
        "--set",
        "gaze=left",
        "-o",
        "corrected",
    )
    assert len(read("corrected/decisions.json")["history"]) == 2
    assert read("corrected/production.json")["shots"][1]["key"] == 25
    rea("prefs", "--workspace", "show", "route", "manual")
    rea("prefs", "--workspace", "show", "sound", "silent")
    rea("plan", "stills", "--workspace", "show", "--reviewed", "corrected", "-o", "combined")
    choices = read("combined/plan.json")
    assert choices["options"]["silent"]
    first, second = choices["jobs"][:2]
    assert (first["route"], first["route_source"]) == ("manual", "preference")
    assert (second["route"], second["route_source"]) == ("mesh", "review")
    assert (second["title"], second["action"]) == ("Red reveal", "Cross the stage")
    assert rea("remake-run", "stills", "combined", "--dry-run")["render_frames"] == N
    rea("videomd", "corrected", "--check")
    rea("videomd", "stills", "--reviewed", "corrected", "--check", "-o", "regenerated")
    rea("clean-paths", "stills", "-o", "small")
    assert sorted(p.name for p in Path("small").iterdir()) == ["SHA256SUMS", "proof.json"]
    assert all(
        s not in Path("small/proof.json").read_text() for s in ("Second shot", "stills", "Red reveal", "/")
    )
    run(
        "sha256sum",
        "-c",
        "-",
        data=Path("small/SHA256SUMS").read_bytes().replace(b"proof.json", b"small/proof.json"),
    )
    rea("provenance", "stills.mkv", "-o", "capture.json")
    assert read("capture.json")["capture_method"] == "unknown"
    assert rea("pdf", "stills", "--reviewed", "corrected", "-o", "book.pdf")["pages"] == 4
    rea("study", "stills", "--reviewed", "corrected", "--no-pdf", "-o", "directed")
    rea("study", "stills.mkv", "--from-study", "directed", "--no-pdf", "-o", "replayed")
    assert read("replayed/decisions.json") == read("corrected/decisions.json")
    assert Path("book.pdf").read_bytes().startswith(b"%PDF")
    rea("moments", "stills", "--reviewed", "corrected", "--pictures", "-o", "story")
    events = read("story/moments.json")["shots"][1]["events"]
    assert any(e.get("kind") == "caption" and e["text"] == "Second shot" for e in events)
    assert any(e.get("frame") == 25 and e.get("kind") == "key" for e in events)
    rea("capsule-draft", "stills", "--name", "original-test", "-o", "draft")
    assert not list(Path("draft").rglob("*.png"))
    assert not any("Second shot" in file.read_text() for file in Path("draft").rglob("*") if file.is_file())
    rea("capsule", "stills", "--keep-source-text", "-o", "private")
    assert len(read("private")["segments"]) == 4
    rea("capsule-draft", "stills", "--keep-source-text", "-o", "full-draft")
    assert list(Path("full-draft/evidence").rglob("*.png"))
    assert not rea("models")["automatic_uploads"]
    rea("code-remake", "stills", "-o", "editor")
    assert np.array_equal(rgb("editor/base.mov"), rgb("stills/master.mov"))
    # Existing takes can be read without adding a production index in place.
    shutil.copytree("stills", "legacy")
    Path("legacy/production.json").unlink()
    rea("plan", "legacy", "-o", "migrated")
    assert not Path("legacy/production.json").exists()
    rea("sight", "-o", "challenge")
    check_sample(Path("challenge"))
    key = read("challenge/answer-key.json")
    passed = rea(
        "sight",
        "--test",
        "challenge",
        "--order",
        ",".join(key["order"]),
        "--beeps",
        key["beeps"],
        "-o",
        "cap",
    )
    assert passed["visual_order"] and passed["audio_count"]


def diagnosis():
    original = actor_signal()
    subject = (original == BLUE).all(axis=3)

    def inspect(name, frames, track="f0-l0", *extra):
        encode(name + "-raw.mov", frames)
        rea("reframe", "actor", name + "-raw.mov", "--ordinal", "-o", name + ".mov")
        rea(
            "diagnose",
            "actor/master.mov",
            name + ".mov",
            "--project",
            "actor",
            "--track",
            track,
            "--limit",
            3,
            *extra,
            "-o",
            name,
        )
        return read(name + "/diagnosis.json")

    shifted = original.copy()
    shifted[subject] = 255
    shifted[np.roll(subject, 1, axis=2)] = BLUE
    shifted[:, :, 150:170] = 64
    Path("late.srt").write_text(SRT.replace("01,050", "01,133").replace("01,690", "01,773"))
    offset = inspect(
        "offset", shifted, "f0-l0", "--reference-srt", "titles.srt", "--candidate-srt", "late.srt"
    )
    assert offset["median_offset_px"] == [1, 0] and offset["first_region"] == 0
    assert (
        offset["captions"]["differences"]
        and "f0-l0" in offset["ranked"][0]["tracks"]
        and offset["captions"]["differences"][0]["start_delta_ns"] == 83000000
    )
    late = inspect("late", np.concatenate((original[:1], original[:1], original[:-2])))
    assert late["lag_frames"] == 2 and late["first_pixel"] == 1
    behind = original.copy()
    behind[44:52][disc()[44:52]] = BLUE
    order = inspect("order", behind)
    assert order["first_region"] == 44 and ["f0-l0", "f0-l1"] in order["ranked"][0]["possible_occlusion"]
    missing = original.copy()
    missing[43:48, :, 150:170] = 255
    lost = inspect("lost", missing, "f0-l1")
    assert lost["first_region"] == 43 and lost["ink_missing_frames"] == 5
    # Use the same exposures and remove sound. No output from the tracking suite is required.
    ff(
        "-i",
        "actor/master.mov",
        "-vf",
        "crop=160:120",
        "-an",
        "-enc_time_base",
        "demux",
        "-c:v",
        "qtrle",
        "crop.mov",
    )
    rea("diagnose", "actor/master.mov", "crop.mov", "--sound", "-o", "wrong-size")
    assert not read("wrong-size/diagnosis.json")["audio_matches"]
    ff(
        "-i",
        "actor/master.mov",
        "-itsoffset",
        "0.080",
        "-i",
        "actor/master.mov",
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c",
        "copy",
        "-movflags",
        "write_colr",
        "-brand",
        "qt  ",
        "-f",
        "mp4",
        "slip.mov",
    )
    rea("diagnose", "actor/master.mov", "slip.mov", "--sound", "-o", "slip")
    shifted_audio = read("slip/diagnosis.json")
    assert shifted_audio["reference_exact"] and not shifted_audio["audio_matches"]
    assert shifted_audio["sound"]["offset_delta_us"] == 80000
    assert not read("wrong-size/diagnosis.json")["geometry_and_clock"]["dimensions_match"]
    encode("trim.mov", original[:90])
    rea("diagnose", "actor/master.mov", "trim.mov", "-o", "trim")
    assert read("trim/diagnosis.json")["geometry_and_clock"]["candidate_frames"] == 90
    assert len(read("trim/comparison/frames.json")) == 90


def production():
    assert rea("plan", "stills", "-o", "plan")["jobs"] == 4

    def build(plan="plan", *extra, reject=None):
        return rea("remake-run", "stills", plan, "--cache", "store", *extra, reject=reject)

    build("plan", "--dry-run", "--workers", "0", reject="invalid choice")
    assert build("plan", "--dry-run")["render_frames"] == 96
    assert not Path("store").exists()
    assert not build("plan", "--shots", "s0,s48", "-o", "part")["complete"]
    rea("assemble", "stills", "part", "-o", "missing.mov", reject="remaining shots")
    done = build("plan", "--resume", "part", "--workers", 2, "-o", "full")
    assert [s["id"] for s in read("full/assembly.json")["parts"]] == ["s0", "s24", "s48", "s72"]
    assert [j["status"] for j in done["jobs"]] == ["resume", "render", "resume", "render"]
    assert read("full/verification.json")["matched_native_frames"] == N
    assert build("plan", "--dry-run")["render_frames"] == 0
    assert build("plan", "-o", "cached")["master_sha256"] == done["master_sha256"]
    assert rea("assemble", "stills", "full", "-o", "stitched.mov")["exact"]
    assert digest("stitched.mov") == done["master_sha256"]
    # A damaged cache entry regenerates one shot. A damaged build is never joined.
    key = done["jobs"][2]["key"]
    (Path("store") / key[:2] / (key + ".mov")).write_bytes(b"damaged")
    assert build("plan", "--dry-run")["render_frames"] == 24
    assert build("plan", "-o", "repaired")["master_sha256"] == done["master_sha256"]
    Path("cached/parts/s0.mov").write_bytes(b"damaged")
    rea("assemble", "stills", "cached", "-o", "bad.mov", reject="corrupt")
    assert not Path("bad.mov").exists()
    rea("remake-plan", "stills", "--mode", "edit", "-o", "edit")
    plain = build("edit", "-o", "clean-run")
    recipe = read("edit/plan.json")
    graphic = dict(kind="rect", start=25, end=31, x=20, y=12, width=20, height=12, rgb=35000)
    recipe["jobs"][1]["overlays"] = [graphic]
    plus = build(save("plus.json", recipe), "--resume", "clean-run", "-o", "changed")
    assert [j["status"] for j in plus["jobs"]] == ["resume", "render", "resume", "resume"]
    assert read("changed/verification.json")["matched_frames"] == N - 6
    assert np.flatnonzero(
        np.any(rgb("changed/master.mov") != rgb("clean-run/master.mov"), axis=(1, 2, 3))
    ).tolist() == list(range(25, 31))
    graphic["end"] = 50
    build(save("spans.json", recipe), "--dry-run", reject="inside its shot")
    graphic.update(end=31, kind="invalid")
    build(save("bad-plan.json", recipe), "-o", "failed", reject="partial build")
    failed = read("failed/build.json")
    assert failed["failed"] == 1 and not failed["assembled"]
    assert not Path("failed/master.mov").exists()
    fixed = build("edit", "--resume", "failed", "-o", "recovered")
    assert (
        fixed["master_sha256"] == plain["master_sha256"]
        and sum(j["status"] == "resume" for j in fixed["jobs"]) == 3
    )
    # External parts must have the exact time base after normalization.
    Path("results").mkdir()
    encode("results/s24.mov", rgb("stills/master.mov")[24:48], fps=30)
    build("edit", "--results", "results", "-o", "bad-rate", reject="assembly")
    assert not Path("bad-rate/master.mov").exists()
    shutil.copyfile("changed/parts/s24.mov", "results/s24.mov")
    supplied = build("edit", "--results", "results", "--resume", "bad-rate", "-o", "accepted")
    assert supplied["jobs"][1]["status"] == "supplied" and supplied["master_sha256"] == plus["master_sha256"]
    rea("remake-plan", "stills", "--mode", "edit", "--burn-captions", "-o", "burn")
    first = build("burn", "-o", "subtitle1")
    title = Path("stills/captions.srt")
    old = title.read_text()
    try:
        title.write_text(SRT.replace("Second shot", "New title"))
        delta = build("burn", "--resume", "subtitle1", "-o", "subtitle2")
        assert [j["status"] for j in delta["jobs"]] == ["resume", "render", "resume", "resume"]
        assert delta["master_sha256"] != first["master_sha256"]
        rea("assemble", "stills", "subtitle1", "-o", "stale.mov", reject="stale")
    finally:
        title.write_text(old)
    rea("plan", "actor", "-o", "with-audio")
    assert rea("remake-run", "actor", "with-audio", "-o", "joined")["assembled"]
    assert read("joined/verification.json")["audio_matches"]
    assert rea("assemble", "actor", "joined", "--silent", "-o", "mute.mov")["audio_matches"] is None
    assert not run(
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "a",
        "-show_entries",
        "stream=index",
        "-of",
        "csv=p=0",
        "mute.mov",
    ).strip()


def evaluation():
    samples = [dict(frame=i, cx=40.5 + i * 2.5, cy=90.5) for i in range(N)]
    props = [dict(frame=i, cx=160, cy=90) for i in range(N)]
    actor = dict(
        id="subject",
        creator="motion",
        template="pass",
        family="mask",
        split="heldout",
        source="actor.mkv",
        sound=True,
        truth=dict(
            frames=N,
            cuts=[],
            tracks=[
                dict(kind="circle", ink="0a64ff", samples=samples, tolerance_px=2.0),
                dict(kind="rect", ink="404040", samples=props),
            ],
        ),
    )
    stills = dict(
        id="cards",
        creator="panels",
        template="static",
        family="flat",
        split="development",
        source="stills.mkv",
        truth=dict(frames=N, cuts=[24, 48, 72], min_base_exact=N),
    )
    label = dict(version=1, cases=[actor, stills])
    rea("benchmark", save("fresh.json", label), "--strict", "-o", "bench")
    report = read("bench/evaluation.json")
    assert {row["id"] for row in report["cases"]} == {"cards", "subject"}
    html = Path("bench/evaluation.html").read_text()
    assert json.loads(html.split('id="evidence">', 1)[1].split("</script>", 1)[0]) == report
    assert str(Path.cwd()) not in html and "actor.mkv" not in html
    changes = read("actor/breakdown.json")["frames"]
    assert report["cases"][0]["corrections"]["peaks"] == [
        [i, f["changed_pixels"]] for i, f in enumerate(changes)
    ]
    assert not list(Path("bench").rglob("*.mov"))
    actor["take"] = "actor"
    stills["take"] = "stills"
    rea("eval", save("existing.json", label), "--strict", "-o", "measure")
    assert read("measure/evaluation.json")["cases"][0]["delivery"]["audio_matches"]
    stills["truth"]["cuts"][1] += 1
    rea("eval", save("off.json", label), "--strict", "-o", "misses", reject="misses")
    assert read("misses/evaluation.json")["cases"][1]["failures"] == ["boundaries"]
    assert read("misses/evaluation.json")["summary"]["development"]["cut_f1"] == 2 / 3
    rea("eval", "off.json", "--tolerance", 1, "--strict", "-o", "tolerant")
    # A YAML adapter and a supplied transcript use the same scoring path.
    import yaml

    take = read("stills/breakdown.json")
    save(
        "reference.json", dict(source_sha256=take["source_sha256"], segments=[dict(text="Café can’t wait.")])
    )
    spoken = {**stills, "speech": "reference.json", "manual_seconds": 1.0}
    spoken["truth"] = {"frames": N, "speech": "CAFE\u0301 can't wait"}
    one = {"version": 1, "cases": [spoken]}
    Path("labels.yaml").write_text(yaml.safe_dump(one))
    rea("eval", "labels.yaml", "-o", "spoken", "--strict")
    check = read("spoken/evaluation.json")
    assert check["summary"]["development"]["wer"] == 0
    assert check["labels_sha256"] == digest("labels.yaml")
    assert check["cases"][0]["speech"]["reference_words"] == 3
    assert "Café" not in Path("spoken/evaluation.html").read_text()
    spoken["truth"]["speech"] = "Café can't"
    rea("eval", save("wrong.json", one), "-o", "word-count", "--strict", reject="misses")
    assert read("word-count/evaluation.json")["summary"]["development"]["wer"] == 0.5
    save("reference.json", dict(source_sha256="0" * 64, segments=[]))
    rea("eval", "wrong.json", "-o", "mixed-up", reject="different media")
    Path("invalid.yaml").write_text("version: 1\nversion: 1\ncases: []\n")
    rea("eval", "invalid.yaml", "-o", "no-yaml", reject="unique text keys")
    actor["creator"] = stills["creator"]
    rea("eval", save("leak.json", label), "--only", "cards", "-o", "bad-split", reject="leaked")


def study():
    schedule = save(
        "timeline.json",
        dict(
            version=1,
            title="Still",
            fps=24,
            frames=96,
            duration_ns=4000000000,
            cuts=[2000000000],
            beats=[dict(name="Black", at_ns=2000000000), dict(name="Green", at_ns=3000000000)],
        ),
    )
    rea("study", "stills.mkv", "--shot-map", schedule, "--compact", "--no-pdf", "-o", "timed")
    shot = read("timed/import.json")["shots"]
    assert [s["start"] for s in shot] == [0, 48]
    assert shot[1]["label"] == "Black" and shot[1]["note"] == "F48 — Black\nF72 — Green"
    rea("study", "stills", "--shot-map", schedule, "-o", "fixed", reject="already fixes")
    rea(
        "study",
        "stills.mkv",
        "--from-study",
        "timed",
        "--shot-map",
        schedule,
        "-o",
        "prior",
        reject="boundaries",
    )
    compact = rea(
        "study", "stills.mkv", "--srt", "titles.srt", "--compact", "--title", "Color test", "-o", "compact"
    )
    assert not compact["retained_take"] and not compact["master"] and compact["book"]["pages"] == 4
    assert compact["import"]["measure_only"] and not Path("compact/take").exists()
    assert not list(Path("compact").rglob("*.zst")) and not list(Path("compact").rglob("*.mov"))
    assert read("compact/production.json")["shots"] == read("stills/production.json")["shots"]
    assert Path("compact/packaging/captions.ass").stat().st_size
    assert "review_answers.json" in Path("compact/report.html").read_text()
    rea("study", "actor.mkv", "--from-study", "compact", "-o", "wrong-input", reject="different source")
    rea("study", "stills.mkv", "--from-study", "compact", "--no-pdf", "-o", "expanded")
    assert rea("verify", "stills.mkv", "expanded/take/master.mov")["exact"]
    assert read("compact/review_answers.json") == read("expanded/review_answers.json")
    check = rea("decompose", "actor.mkv", "--measure-only", "-o", "only")
    assert check["measure_only"] and check["detail_bytes"] == 0 and check["exact_before_detail"] == N
    assert not list(Path("only/detail").iterdir())
    # A sampled disc no longer needs corrections. Also exercise a changing
    # texture so this checks real compression in the measurement path.
    speckle = actor_signal()[:12]
    speckle[:, 20:59, 18:107] = np.random.default_rng(17).integers(0, 256, (12, 39, 89, 3), dtype=np.uint8)
    encode("texture.mkv", speckle)
    estimate = rea("decompose", "texture.mkv", "--measure-only", "-o", "estimate")
    saved = rea("decompose", "texture.mkv", "-o", "saved")
    assert estimate["measure_only"] and not saved["measure_only"]
    assert estimate["detail_bytes"] == saved["detail_bytes"] > 0
    assert estimate["detail_bytes"] == sum(p.stat().st_size for p in Path("saved/detail").glob("*.zst"))
    assert not list(Path("estimate/detail").iterdir())
    assert read("estimate/production.json") == read("saved/production.json")
    assert read("only/production.json")["shots"] == read("actor/production.json")["shots"]
    rea("render", "only", "-o", "bad.mov", reject="no recovery")
    rea("timeline", "only", "-o", "bad-editor", reject="no recovery")
    rea("render", "only", "--base", "-o", "measure-base.mov")
    rea("remake", "actor.mkv", "--measure-only", "-o", "bad-take", reject="needs decompose")
    rea("study", "actor.mkv", "--audio-previews", "--no-pdf", "-o", "bad-sound", reject="authorized audio")
    data = rea("study", "actor.mkv", "--sound", "--audio-previews", "--no-pdf", "-o", "heard")
    assert data["master"] and data["delivery"]["audio_matches"]
    silent = rea("study", "stills.mkv", "--sound", "--no-pdf", "-o", "silent")
    assert not silent["audio"] and "delivery" not in silent
    ff("-i", "actor.mkv", "-t", "0.5", "-c:v", "libx264", "-threads", 1, "-c:a", "aac", "copy.mp4")
    reduced = rea("study", "copy.mp4", "--copy-aac", "--compact", "--no-pdf", "-o", "packets")
    assert reduced["audio_mode"] == "aac" and not list(Path("packets").rglob("*.m4a"))
    restore = ("study", "copy.mp4", "--from-study", "packets", "--no-pdf", "-o", "complete")
    rea(*restore, "--sound", reject="copy-aac setting")
    loaded = rea(*restore, "--copy-aac")
    assert loaded["delivery"]["aac_packets_match"] and loaded["delivery"]["audio_matches"]
    assert rea("verify", "copy.mp4", "complete/take/master.mov", "--aac")["exact"]
    if os.getenv("REA_TEST_OCR") == "1":
        assert rea("study", "stills", "--ocr", "eng", "--no-pdf", "-o", "read")["ocr"]["sampled"] == 12
        font = ROOT / "target/native/host/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
        # A 200 ms gap interrupts the outlined lettering. The expected end is
        # the boundary before the blank picture, not the subsequent onset.
        line = f"drawtext=fontfile='{font}':fontsize=48:fontcolor=white:borderw=4:bordercolor=black:x=(w-tw)/2:y=87"
        ff(
            "-f",
            "lavfi",
            "-i",
            "color=c=0x245985:size=480x216:duration=2:rate=10",
            "-vf",
            line + ":text='Round':enable='lt(n,8)'," + line + ":text='Three':enable='gte(n,10)'",
            "-c:v",
            "ffv1",
            "-threads:v",
            "1",
            "words.mkv",
        )
        Path("words.srt").write_text("1\n00:00:00,000 --> 00:00:02,000\nRound Three.\n\n")
        result = rea(
            "study",
            "words.mkv",
            "--compact",
            "--no-pdf",
            "--ocr",
            "eng",
            "--ocr-min",
            "70",
            "--ocr-band",
            "40,65,400,88",
            "--srt",
            "words.srt",
            "-o",
            "letters",
        )
        assert result["ocr"]["script_aligned"] == 2, result
        lines = read("letters/packaging/ocr.json")
        assert [(r["frame"], r["end"]) for r in lines["samples"]] == [(0, 8), (10, 20)]
        assert [x["text"] for x in lines["cues"]] == ["Round", "Three"]
        assert [x["text"] for x in lines["script_aligned"]] == ["Round", "Three."]
        assert "Three." in Path("letters/packaging/aligned.srt").read_text()
        assert all(40 <= word["box"][0] < 440 for s in lines["samples"] for word in s["words"])
        # An unchanging label competes with a dark one-line subtitle.
        # Only the key sample contains a cue. Recover all cues, even one
        # occupying only five frames and absent in the sparse sample.
        title = f"drawtext=fontfile='{font}':fontsize=26:fontcolor=black:text='FIXED LABEL':x=34:y=20"
        track = f"drawtext=fontfile='{font}':fontsize=42:fontcolor=0x182c40:x=(w-tw)/2:y=270"
        expected = [(8, 28, "ROUND ONE"), (33, 55, "ROUND TWO"), (59, 64, "LOOK UP")]
        filters = [title, *(f"{track}:text='{text}':enable='between(n,{a},{b-1})'" for a,b,text in expected)]
        ff("-f", "lavfi", "-i", "color=c=0xffffed:s=640x360:d=4:r=24",
           "-vf", ",".join(filters), "-c:v", "ffv1", "-threads:v", "1", "inverse.mkv")
        data = rea("study", "inverse.mkv", "--compact", "--no-pdf", "--ocr", "eng",
                   "--ocr-band", "auto", "-o", "found")
        found = read("found/packaging/ocr.json")
        assert found["discovery"] and found["band"][1] > 150 and data["ocr"]["sampled"] == 96
        assert [(s["frame"], s["end"], " ".join(w["text"] for w in s["words"]))
                for s in found["samples"]] == expected, found


def dialogue():
    # A single ASR segment crosses a cut. One token has an onset but no
    # duration. A second segment lacks a token and must survive intact.
    encode("lines.mkv", rgb("stills/master.mov"), audio=True)
    rea("decompose", "lines.mkv", "--sound", "-o", "lines")
    b = read("lines/breakdown.json")
    cut = b["shots"][1]["start_ns"]
    words = [
        dict(segment=0, text="One.", start_ns=cut - 200000000, end_ns=cut - 20000000),
        dict(segment=0, text="No", start_ns=cut, end_ns=cut, anchor_only=True, check_script=True),
        dict(segment=0, text="maps.", start_ns=cut + 250000000, end_ns=cut + 400000000),
        dict(segment=1, text="Again.", start_ns=cut + 500000000, end_ns=cut + 700000000),
    ]
    doc = dict(
        version=1,
        source_sha256=b["source_sha256"],
        clock_sha256=b["clock_sha256"],
        audio_sha256=b["audio_sha256"],
        audio_start_ns=b["audio_start_us"] * 1000,
        words=words,
        language="en",
        pauses=[],
        segments=[
            dict(start_ns=words[0]["start_ns"], end_ns=words[2]["end_ns"], text="One. No maps."),
            dict(start_ns=words[3]["start_ns"], end_ns=words[3]["end_ns"], text="Try again."),
        ],
    )
    rea("moments", "lines", "--speech", save("lines.json", doc), "-o", "timed")
    a, b, *_ = read("timed/moments.json")["shots"]
    assert [e["text"] for e in a["events"] if "words" in e] == ["One."]
    items = [e for e in b["events"] if "text" in e]
    assert [e["text"] for e in items] == ["No", "maps.", "Try again."]
    assert items[0]["anchors"] == 1 and items[0]["words"][0]["frame"] == 24
    assert items[0]["time_ns"] == items[0]["end_ns"] == cut
    assert items[0]["check_script"] == ["No"] and items[0]["words"][0]["check_script"]
    assert "Check “No” (F24) against the script." in Path("timed/moments.md").read_text()
    rea("study", "lines", "--speech", "lines.json", "--no-pdf", "-o", "no-excerpts")
    assert not Path("no-excerpts/packaging/audio").exists()
    rea("study", "lines", "--speech", "lines.json", "--no-pdf", "--audio-previews", "-o", "excerpts")
    clips = read("excerpts/packaging/audio.json")
    (focus,) = [c for c in clips["events"] if c["kind"] == "script"]
    assert focus["word_onsets"] == [cut] and focus["time_ns"] == cut
    rate = clips["rate"]
    assert focus["first_sample"] == round((cut / 1e9 - 0.25) * rate)
    assert focus["samples"] == round(1.35 * rate)
    pcm = ff("-i", "lines/audio.wav", "-f", "s24le", "-")
    start = focus["first_sample"] * 3 * clips["channels"]
    assert (
        ff("-i", Path("excerpts") / focus["file"], "-f", "s24le", "-")
        == pcm[start : start + focus["samples"] * 3 * clips["channels"]]
    )
    assert items[2]["kind"] == "unaligned segment"
    doc["words"][1]["anchor_only"] = False
    rea("moments", "lines", "--speech", save("bad.json", doc), "-o", "wrong", reject="invalid word timing")
    doc["audio_sha256"] = "0" * 64
    rea("moments", "lines", "--speech", save("wrong.json", doc), "-o", "wrong", reject="take's audio")


def audio():
    rea("asr", "stills", "-o", "nothing", reject="--sound")
    supplied = rea("stems", "actor", "--voice", "actor/audio.wav", "-o", "split")
    assert supplied["peak_sum_error"] == 0 and supplied["samples"] > 190000
    assert rea("stems", "actor", "-o", "estimate")["peak_sum_error"] <= 1e-12
    assert "caveat" in read("estimate/stems.json")
    if os.getenv("REA_TEST_ASR") == "1":
        film = ROOT / "films/llm"
        data = rea(
            "asr",
            film / "audio/narration.wav",
            "--align",
            film / "How-Does-an-LLM-Work.en.srt",
            "--speakers",
            1,
            "-o",
            "speech",
        )
        assert data["words"] > 140 and data["matched_tokens"] > 150
        report = read("speech/alignment.json")
        word_checks = {k for item in report["differences"] for k in item["review_indices"]}
        assert word_checks == {
            i for i, w in enumerate(read("speech/speech.json")["words"]) if w.get("check_script")
        }
        assert report["source_sha256"] == digest(film / "audio/narration.wav")
        cues = report["cues"]
        assert all(a["end_ns"] <= b["start_ns"] for a, b in zip(cues, cues[1:]))


def main():
    tests = [performance, crossing, editorial, diagnosis, production, evaluation, study, dialogue, audio]
    names = set(sys.argv[1:]) or {f.__name__ for f in tests}
    assert names <= {f.__name__ for f in tests}, "Unknown suite"
    with tempfile.TemporaryDirectory(prefix="rea-studio-", dir=ROOT / "target") as tmp:
        # A suite must see the same inputs on its own and in a full release.
        # Copy small fixtures so edits and output names cannot leak across suites.
        seed = Path(tmp) / "fixtures"
        seed.mkdir()
        for case in [helpers, fixtures, *[f for f in tests if f.__name__ in names]]:
            work = seed if case == fixtures else shutil.copytree(seed, Path(tmp) / case.__name__)
            start = time.monotonic()
            with chdir(work):
                case()
            print(f"{case.__name__} passed ({time.monotonic() - start:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
