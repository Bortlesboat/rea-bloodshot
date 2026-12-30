"""Verify the delivered MP4s and compare timing and packet hashes across files."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import subprocess


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def probe(path, *args):
    return subprocess.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
                                    *args, path], text=True)


def packets(path, track):
    result = probe(path, "-show_packets", "-show_entries", "packet=data_hash", "-show_data_hash",
                   "sha256", "-select_streams", f"{track}:0", "-of", "csv=p=0")
    data = re.findall(r"SHA256:([0-9a-f]{64})", result)
    need(data, f"{path.name} missing track {track}")
    return data


def clocks(path, count, width, sound=True):
    streams = json.loads(probe(path, "-show_streams", "-of", "json"))["streams"]
    need(len(streams) == 1 + int(sound) and all(s["start_pts"] == 0 and
         Fraction(s["time_base"])*s["duration_ts"] == Fraction(count, 30) for s in streams),
         f"{path.name} incorrect time base or extra tracks")
    v = streams[0]
    need(v["width"] == width and v["height"]*16 == width*9 and v["codec_name"] == "h264"
         and v["avg_frame_rate"] == "30/1" and v["pix_fmt"] == "yuv420p" and v["color_space"] == "bt709"
         and v["color_range"] == "tv" and v["color_transfer"] == "bt709" and v["color_primaries"] == "bt709"
         and v["nb_frames"] == str(count), f"{path.name} unexpected video format")
    if sound:
        s = streams[1]
        need(s["codec_name"] == "aac" and s["sample_rate"] == "48000" and s["channels"] == 2
             and s["duration_ts"] == count*1600, f"{path.name} unexpected audio format")
    track = json.loads(probe(path, "-select_streams", "v:0", "-show_packets", "-show_entries",
                             "packet=pts,duration", "-of", "json"))["packets"]
    unit = Fraction(1, 30)/Fraction(v["time_base"])
    need(len(track) == count and sorted(p["pts"] for p in track) == [i*unit for i in range(count)]
         and all(p["duration"] == unit for p in track), f"{path.name} picture presentation order")


def verify(a):
    films = [a.master, a.hd, a.mail]
    widths = [3840, 1920, 1280]
    if a.stream:
        films.append(a.stream)
        widths.append(3840)
    lamps = [a.pair, a.video, a.bloodshot]
    files = films + lamps + [a.automatic]
    need(len(set(p.name for p in files)) == len(files), "duplicate name")
    original = {p: sha(p) for p in files}
    for path, width in zip(films, widths, strict=True):
        clocks(path, 2566, width)
    for path in lamps:
        clocks(path, 766, 3840)
    clocks(a.automatic, 766, 1920, False)
    for group in [films, lamps]:
        stream = packets(group[0], "a")
        need(all(packets(movie, "a") == stream for movie in group[1:]), "different soundtracks")
    need(packets(a.master, "v")[1590:2356] == packets(a.pair, "v"), "the comparison differs from the master")
    for key in ("video", "bloodshot"):
        record = json.loads((a.records / f"directed-{key}.json").read_text())
        need(record["sha256"] == original[getattr(a, key)], "scored a different directed movie")
    for movie, digest in original.items():
        need(sha(movie) == digest, "changed during measurement")
        print(digest + "  " + movie.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("records", "master", "hd", "mail", "pair", "video", "bloodshot", "automatic"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--stream", type=Path, help="optional compact 4K copy with the same effects")
    verify(parser.parse_args())
