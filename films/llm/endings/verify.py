"""Verify the two Bloodshot invitations, the retained film and their join.

Run with uv run --no-project python and one of prepare, verify or inspect.
All times in this file derive from the 60 fps clock of the original scene.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import wave

ROOT = Path(__file__).resolve().parents[1]
BODY = 4693
TAIL = 203
COUNT = BODY + TAIL
FPS = 60
TICK = 1000
SPF = 800
SIZES = {"1080p": (1080, 1920), "4K": (2160, 3840)}
LINES = {"youtube": "Subscribe for more", "instagram": "Follow for more"}
FINAL = "science you can see."


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def timestamp(frame):
    seconds, ms = divmod(round(Fraction(1000 * frame, FPS)), 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


def captions(channel):
    text = (ROOT / "How-Does-an-LLM-Work.en.srt").read_text()
    cues = text.strip().split("\n\n")
    require(len(cues) == 98 and cues[-1].endswith('"Was."'), "Changed original captions")
    for start, end, line in [(19, 84, LINES[channel]), (84, 194, FINAL)]:
        cues.append(f"{len(cues)+1}\n{timestamp(BODY+start)} --> {timestamp(BODY+end)}\n{line}")
    require(sum(len(c.split("\n")[2].split()) for c in cues) == 208, "Spoken word count")
    result = "\n\n".join(cues) + "\n\n"
    require(result.startswith(text), "Subtitle prefix changed")
    return result


def read_pcm(path, frames):
    with wave.open(str(path)) as f:
        require((f.getnframes(), f.getsampwidth(), f.getframerate(), f.getnchannels()) ==
                (frames * SPF, 3, 48000, 2), f"PCM format in {path.name}")
        data = f.readframes(frames * SPF)
    require(len(data) == 6 * frames * SPF, "Truncated mix")
    return data


def stage_info(folder):
    channel = (folder / "platform").read_text().strip()
    require(channel in LINES, "Unknown channel")
    flag = ("true" if channel == "instagram" else "false")
    require("pub const FOLLOW: bool = " + flag in (folder / "source/main.blood").read_text(), "Wrong verb")
    for filename in ("driver.blood", "finale.blood", "invitations.wav"):
        subdir = "audio" if filename.endswith(".wav") else "source"
        require(sha(folder / subdir / filename) == sha(ROOT / "endings" / filename), "Stale " + filename)
    master = ROOT / "audio/master.wav"
    audio = folder / "audio"
    require(sha(master) == sha(audio / "base.wav"), "Wrong base recording")
    a = read_pcm(master, BODY)
    b = read_pcm(audio / "tail.wav", TAIL)
    v = read_pcm(audio / "release.wav", COUNT)
    require(v == a + b, "PCM changes or sample slip at join")
    mix = json.loads((folder / "mix.json").read_text())
    lint = json.loads((folder / "scene.json").read_text())
    require(mix["passed"] and mix["frames"] == COUNT * SPF and not mix["clipped_samples"] and
            not mix["click_count"] and mix["true_peak_dbtp"] < 0, "Audio gate")
    require(lint["clean"] and lint["frames"] == TAIL and lint["audio_qa"]["passed"]
            and not lint["findings"]["total"], "Invitation preflight")
    return channel


def probe(path, *parts):
    run = subprocess.run(["ffprobe", "-v", "error", *parts, "-of", "json", path],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    require(not run.stderr, run.stderr.decode(errors="replace")[-300:])
    return json.loads(run.stdout)


def streams(path, n, size):
    data = probe(path, "-show_packets", "-show_streams", "-show_data_hash", "sha256",
                 "-show_entries", "packet=stream_index,pts,dts,duration,size,flags,data_hash:"
                 "stream=codec_type,codec_name,profile,width,height,avg_frame_rate,r_frame_rate,nb_frames,"
                 "pix_fmt,time_base,sample_rate,channels,start_pts,duration_ts,extradata_hash,color_space,"
                 "color_transfer,color_range,color_primaries,bit_rate")
    video, sound = data["streams"]
    require((video["codec_name"], video["profile"], video["width"], video["height"],
             video["time_base"], int(video["nb_frames"]), video["avg_frame_rate"], video["r_frame_rate"],
             video["start_pts"], video["duration_ts"]) ==
            ("h264", "High", *SIZES[size], "1/60000", n, "60/1", "60/1", 0, TICK*n), "Picture clock or codec")
    require((video["pix_fmt"], video["color_range"], video["color_space"], video["color_transfer"],
             video["color_primaries"]) == ("yuv420p", "tv", "bt709", "bt709", "bt709"), "Color signalling")
    require((sound["codec_name"], sound["profile"], sound["sample_rate"], sound["channels"],
             sound["time_base"], sound["start_pts"]) == ("aac", "LC", "48000", 2, "1/48000", 0), "Sound format")
    packets = data["packets"]
    require(all(int(p["size"]) > 0 and "C" not in p["flags"] and p["data_hash"].startswith("SHA256:")
                for p in packets), "Corrupt or missing packet")
    picture = [p for p in packets if p["stream_index"] == 0]
    audio = [p for p in packets if p["stream_index"] == 1]
    require(len(picture) == n and "K" in picture[0]["flags"], "Missing opening keyframe")
    require(sorted(p["pts"] for p in picture) == list(range(0, n*TICK, TICK)), "Missing or repeated picture")
    require(all(p["dts"] == (i-2)*TICK and p["duration"] == TICK for i, p in enumerate(picture)), "Video DTS")
    require(all(a["dts"] == a["pts"] == (i-1)*1024 and a["duration"] == 1024
                for i, a in enumerate(audio[:-1])), "Audio discontinuity")
    require(audio[-1]["pts"] == audio[-1]["dts"] == (len(audio)-2)*1024 and
            0 < audio[-1]["duration"] <= 1024 and
            audio[-1]["pts"] + audio[-1]["duration"] == n*SPF, "AAC sample count")
    if n == COUNT:
        require(sound["duration_ts"] == n*SPF and len(audio) == 3826, "Final AAC track length")
    return video, sound, picture, audio


def prepare(folder, size):
    channel = stage_info(folder)
    destination = folder / size
    film, _, _, _ = streams(destination / "body.mp4", BODY, size)
    card, _, _, _ = streams(destination / "tail.mp4", TAIL, size)
    require(film["extradata_hash"] == card["extradata_hash"], "Incompatible H.264 codec headers")
    with (destination / "list.ffconcat").open("x") as output:
        output.write("ffconcat version 1.0\nfile body.mp4\nduration 78.216667\nfile tail.mp4\nduration 3.383333\n")
    with (destination / "release.en.srt").open("x") as output:
        output.write(captions(channel))
    return dict(channel=channel, size=size, compatible_extradata=film["extradata_hash"])


def fast_start(path):
    kinds = []
    length = path.stat().st_size
    with path.open("rb") as stream:
        while stream.tell() < length:
            start = stream.tell()
            size, typ = struct.unpack(">I4s", stream.read(8))
            if size == 1:
                size = struct.unpack(">Q", stream.read(8))[0]
            if size == 0:
                size = length - start
            require(stream.tell()-start <= size <= length-start, "Invalid MP4 box")
            kinds.append(typ)
            stream.seek(start+size)
    require(kinds[0] == b"ftyp" and kinds.count(b"moov") == kinds.count(b"mdat") == 1
            and kinds.index(b"moov") < kinds.index(b"mdat"), "Fast start metadata missing")


def digest_packets(track):
    return hashlib.sha256(b"".join(bytes.fromhex(p["data_hash"][7:]) for p in track)).hexdigest()


def decode(movie):
    data = probe(movie, "-threads", "2", "-show_frames", "-show_entries",
                 "frame=media_type,pts,duration,nb_samples")
    n = sample = 0
    for f in data["frames"]:
        if f["media_type"] == "video":
            require(f["pts"] == n*TICK and f["duration"] == TICK, f"Frame timing at {n}")
            n += 1
        else:
            require(f["media_type"] == "audio" and f["pts"] == sample and
                    f["duration"] == f["nb_samples"] == 1024, f"Decoded audio at {sample}")
            sample += f["nb_samples"]
    require((n, sample) == (COUNT, COUNT*SPF), "Decoded length")
    return sample


def inspect(channel, size, movie, srt):
    fast_start(movie)
    require(srt.read_text() == captions(channel), "Wrong subtitle file")
    header, sound, video, audio = streams(movie, COUNT, size)
    require("K" in video[BODY]["flags"], "Transition keyframe missing")
    samples = decode(movie)
    return dict(channel=channel, ending=LINES[channel]+" "+FINAL, sha256=sha(movie), bytes=movie.stat().st_size,
                size=list(SIZES[size]), fps=FPS, seconds=COUNT/FPS, frames=len(video),
                words=208, wpm=round(208*60*FPS/COUNT, 2), cues=100, srt_sha256=sha(srt),
                samples_per_channel=samples, h264_bps=int(header["bit_rate"]), aac_bps=int(sound["bit_rate"]),
                h264_extradata_sha256=header["extradata_hash"][7:],
                ordered_video_hashes_sha256=digest_packets(video),
                ordered_audio_hashes_sha256=digest_packets(audio), fast_start=True)


def verify(folder, size):
    channel = stage_info(folder)
    place = folder / size
    movie = place / "release.mp4"
    body = place / "body.mp4"
    tail = place / "tail.mp4"
    info = inspect(channel, size, movie, place / "release.en.srt")
    header, _, video, _ = streams(movie, COUNT, size)
    for offset, path, length in ((0, body, BODY), (BODY, tail, TAIL)):
        source, _, packets, _ = streams(path, length, size)
        require(header["extradata_hash"] == source["extradata_hash"], "Changed sequence header")
        for i, p in enumerate(packets):
            q = video[i+offset]
            require(all(q[k] == p[k] for k in ("flags", "size", "data_hash", "duration"))
                    and p["pts"]+offset*TICK == q["pts"] and p["dts"]+offset*TICK == q["dts"],
                    f"Change at packet {i+offset}")
    info.update(body_sha256=sha(body), tail_sha256=sha(tail), unchanged_body_packets=BODY,
                unchanged_tail_packets=TAIL, unaltered_pcm_samples=BODY*SPF,
                pcm_sha256=sha(folder / "audio/release.wav"), mix_unchanged_at_join=True)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="step", required=True)
    for verb in ("prepare", "verify", "inspect"):
        p = sub.add_parser(verb)
        p.add_argument("size", choices=SIZES)
        if verb == "inspect":
            p.add_argument("channel", choices=LINES)
            p.add_argument("movie", type=Path)
            p.add_argument("srt", type=Path)
        else:
            p.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.step == "inspect":
        result = inspect(args.channel, args.size, args.movie, args.srt)
    elif args.step == "verify":
        result = verify(args.folder, args.size)
    else:
        result = prepare(args.folder, args.size)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
