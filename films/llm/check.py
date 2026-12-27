"""Check the editable Bloop short against its frame clock and embedded experiment.

Run 'uv run --no-project python check.py' from the extracted source folder.
Pass a delivered MP4 to also check the media clock and the corresponding review.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import subprocess
import wave

ROOT = Path(__file__).resolve().parent
MAIN = (ROOT / "source/main.blood").read_text()
N = int(re.search(r"pub const FRAMES: u64 = (\d+)", MAIN).group(1))
FPS = 60
SR = 48000
SRT = ROOT / "How-Does-an-LLM-Work.en.srt"


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_captions():
    cues = []
    last = 0
    source = (ROOT / "source/subtitles.blood").read_text()
    for end, raw in re.findall(r'if f<(\d+) \{return (".*?")\}', source):
        end = int(end)
        text = json.loads(raw)
        require(last < end <= N, f"invalid cue boundary {end}")
        if text:
            cues.append((last, end, text))
        last = end
    def time(frame):
        # Every boundary is within half a millisecond of the Bloodshot frame.
        seconds, ms = divmod(round(Fraction(frame * 1000, FPS)), 1000)
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"
    entries = [f"{i}\n{time(start)} --> {time(end)}\n{text}" for i, (start, end, text) in enumerate(cues, 1)]
    require(SRT.read_text().strip().split("\n\n") == entries, "sidecar and painted captions disagree")
    words = sum(len(text.split()) for _, _, text in cues)
    return dict(cues=len(cues), words=words, wpm=round(60 * FPS * words / N, 2))


def check_measurements():
    data = json.loads((ROOT / "experiment/result.json").read_text())
    a, b = data["stadium"], data["cave"]
    require(a["ids"][:4] + a["ids"][5:] == b["ids"][:4] + b["ids"][5:] and
            a["ids"][4] != b["ids"][4], "prompt changes more than one token")
    require(a["features"][0] == b["features"][0] and a["features"][-1] != b["features"][-1],
            "the two traces do not support the comparison")
    require(all(len(v) == data["width"] == 960 for c in (a, b) for v in c["features"]), "vector size")
    require((data["vocabulary"], data["layers"]) == (49152, 32), "model specification")
    require((b["focus"]["layer"], b["focus"]["head"]) == (8, 1), "wrong attention head")
    require([f'{v["p_flew"]:.2%}' for v in (a, b)] == ["0.60%", "9.91%"] and
            f'{b["p_flew"]/a["p_flew"]:.1f}' == "16.6", "gauge reading")
    require((b["top8"][0]["token"], f'{b["top8"][0]["probability"]:.2%}', b["rank"]) ==
            (" was", "26.68%", 2), "wrong podium")
    return data["model"]


def check_source():
    review = json.loads((ROOT / "design/beats.json").read_text())
    labels = re.findall(r'seq.beat\("([^"]+)"\)', MAIN)
    starts = [0] + [int(x) for x in re.findall(r'seq.seek\(stamp\((\d+)\)\)', MAIN)]
    require(len(labels) == len(starts) == len(review), "beat count changed")
    for row, label, start, end in zip(review, labels, starts, starts[1:] + [N], strict=True):
        require((row["label"], row["start"]) == (label, start) and start <= row["key"] < end,
                f"invalid review mark for {label}")
    for name in ("narration", "master"):
        with wave.open(str(ROOT / "audio" / f"{name}.wav"), "rb") as wav:
            require((wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes()) ==
                    (SR, 2, 3, N * SR // FPS), f"{name} must be a stereo PCM24 mix on the picture clock")
    return review


def check_print(path, beats):
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_frames",
        "-show_entries", "stream=width,height,codec_type,codec_name,avg_frame_rate,nb_frames,time_base,"
        "duration_ts,sample_rate,channels,start_pts,pix_fmt,color_range,color_space,color_transfer,"
        "color_primaries:frame=media_type,pts,duration,nb_samples", "-of", "json", path]))
    video, = [s for s in info["streams"] if s["codec_type"] == "video"]
    audio, = [s for s in info["streams"] if s["codec_type"] == "audio"]
    require(Fraction(video["avg_frame_rate"]) == FPS and int(video["nb_frames"]) == N, "frame rate or count")
    require((video["width"], video["height"]) in ((432, 768), (1080, 1920), (2160, 3840)), "wrong field of view")
    require(video["codec_name"] == "h264" and audio["codec_name"] == "aac", "unexpected codec")
    require((video["pix_fmt"], video["color_range"], video["color_space"],
             video["color_transfer"], video["color_primaries"]) ==
            ("yuv420p", "tv", "bt709", "bt709", "bt709"), "unexpected SDR color signaling")
    require(video["start_pts"] == audio["start_pts"] == 0, "picture and sound must start at zero")
    require(Fraction(video["time_base"]) * video["duration_ts"] == Fraction(N, FPS), "picture duration")
    require(int(audio["sample_rate"]) == SR and audio["channels"] == 2, "audio format")
    require(abs(Fraction(audio["time_base"]) * audio["duration_ts"] - Fraction(N, FPS)) <= Fraction(1, 1000),
            "audio duration or trim")
    frames = [frame for frame in info["frames"] if frame["media_type"] == "video"]
    require(len(frames) == N, "short decode")
    tick = Fraction(video["time_base"])
    for i, frame in enumerate(frames):
        require(frame["pts"] * tick == Fraction(i, FPS) and frame["duration"] * tick == Fraction(1, FPS),
                f"picture time or duration error at {i}")
    # The MP4 movie header uses millisecond ticks. Check the individual
    # decoded AAC frames in sample time and exclude final encoder padding.
    sounds = [frame for frame in info["frames"] if frame["media_type"] == "audio"]
    sample = 0
    for i, frame in enumerate(sounds):
        require(frame["pts"] * Fraction(audio["time_base"]) * SR == sample,
                f"discontinuous audio at packet {i}")
        length = frame["duration"] * Fraction(audio["time_base"]) * SR
        require(length.denominator == 1 and 0 < length <= frame["nb_samples"], f"audio length at packet {i}")
        require(i == len(sounds) - 1 or length == frame["nb_samples"], f"early trim at packet {i}")
        sample += int(length)
    require(sample == SR * N // FPS, "audio and picture clocks do not end together")
    sha = checksum(path)
    for filename in (ROOT / "design").glob("film*.review.json"):
        review = json.loads(filename.read_text())
        if review["source_sha256"] == sha:
            require(review["shots"] == beats, "wrong beat list")
            return dict(size=[video["width"], video["height"]], sha256=sha, review=filename.name,
                        checked_audio_frames=len(sounds), sound_samples_per_channel=sample)
    raise ValueError("print differs from the supplied review hashes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("print", type=Path, nargs="?")
    args = parser.parse_args()
    marks = check_source()
    summary = dict(frames=N, fps=FPS, beats=len(marks), **check_captions(), model=check_measurements())
    if args.print:
        summary.update(check_print(args.print, marks))
    print(json.dumps(summary, indent=2))
