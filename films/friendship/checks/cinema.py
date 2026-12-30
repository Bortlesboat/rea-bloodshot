"""Add navigable chapters and optional sound descriptions to the 135 s cut.

The extended master carries the original encoded pictures from all three
766-frame reels. A delivery transcode can carry the same navigation and sound.
"""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
edition = runpy.run_path(str(HERE / "edition.py"))
base = runpy.run_path(str(HERE / "pack.py"))
need, packets, probe = (edition[k] for k in ("need", "packets", "probe"))
CUTS = [0, 90, 450, 735, 885, 1125, 1230, 1350, 1414, 2180, 2244, 3010, 3074, 3840, 3990, 4050]
TITLES = [
    "Can code capture this jump?", "Two Rex sessions", "From the reference to automatic drafts",
    "Import, drawing and memory", "Time to MP4 and image error", "The missing jump", "Inside the rig",
    "Take 1 | OpenCV", "Rea Video", "Take 2 | Blood and Baku", "Rea for Bloodshot",
    "Two projectors", "Side by side", "Did they keep the jump?", "Two Renders",
]
TAKES = (8, 10, 12)


def metadata():
    parts = [";FFMETADATA1"]
    for start, end, title in zip(CUTS[:-1], CUTS[1:], TITLES, strict=True):
        parts.append(f"[CHAPTER]\nTIMEBASE=1/30\nSTART={start}\nEND={end}\ntitle={title}")
    return "\n".join(parts) + "\n"


def captions():
    """Retain the unchanged head and tail. Time the repeated effects from each iris."""
    common = base["captions"]()
    cues = common[:17]
    for i in TAKES:
        t = CUTS[i-1]/30
        cues += [[t-.105, t+1.35, "[A ratchet clicks and lands with a wooden knock.]"],
                 [t+1.595, t+2.50, "[Blades slide shut. A switch clicks.]"]]
        offset = CUTS[i]/30 - 53
        cues += [[a+offset, b+offset, s] for a, b, s in common[22:32]]
    offset = (CUTS[-3] - base["starts"][-3])/30
    cues += [[a+offset, b+offset, s] for a, b, s in common[-2:]]
    need(len(cues) == 55, "missing sound descriptions")

    def stamp(ms):
        minutes, ms = divmod(ms, 60000)
        seconds, ms = divmod(ms, 1000)
        return f"00:{minutes:02d}:{seconds:02d},{ms:03d}"

    lines = []
    previous = 0
    for i, (begin, stop, cue) in enumerate(cues, 1):
        a, b = round(begin*1000), round(stop*1000)
        need(previous <= a < b <= 135000, f"invalid caption {i}")
        lines.append(f"{i}\n{stamp(a)} --> {stamp(b)}\n{cue}\n")
        previous = b
    return "\n".join(lines)


def optional_subtitles(path):
    """FFmpeg enables a sole subtitle track even with -disposition:s:0 0.

    Clear only the track-enabled bit of the freshly muxed sbtl header.
    The title index is a separate text track and stays untouched.
    """
    with path.open("r+b") as f:
        def boxes(start, stop, kind):
            while start < stop:
                f.seek(start)
                size = int.from_bytes(f.read(4), "big")
                tag = f.read(4)
                need(8 <= size <= stop-start, "unexpected MP4 box size")
                if tag == kind:
                    yield start + 8, start + size
                start += size

        moov, = boxes(0, path.stat().st_size, b"moov")
        changed = 0
        for track in boxes(*moov, b"trak"):
            media, = boxes(*track, b"mdia")
            handler, = boxes(*media, b"hdlr")
            f.seek(handler[0]+8)
            if f.read(4) != b"sbtl":
                continue
            header, = boxes(*track, b"tkhd")
            need(header[1]-header[0] >= 84, "bad track header")
            f.seek(header[0]+3)
            need(f.read(1) in (b"\x02", b"\x03"), "unexpected track flags")
            f.seek(header[0]+3)
            f.write(b"\x02")
            changed += 1
        need(changed == 1, "expected exactly one subtitle track")


def verify(path, reels=None):
    details = json.loads(probe(path, "-show_streams", "-show_chapters", "-of", "json"))
    tracks = details["streams"]
    need(len(tracks) in (3, 4) and (len(tracks) == 3 or tracks[3]["codec_type"] == "data"),
         "unexpected number of tracks")
    v, a, s = tracks[:3]
    need(v["codec_name"] == "h264" and v["width"] in (1280, 1920, 3840) and v["width"]*9 == v["height"]*16
         and v["avg_frame_rate"] == "30/1" and v["nb_frames"] == "4050" and v["pix_fmt"] == "yuv420p"
         and v.get("color_space") == v.get("color_transfer") == v.get("color_primaries") == "bt709"
         and v["color_range"] == "tv", "unexpected master")
    need(a["codec_name"] == "aac" and a["channels"] == 2 and a["sample_rate"] == "48000" and
         a["duration_ts"] == 6480000, "missing stereo effects")
    for track in (v, a):
        need(track["start_pts"] == 0 and Fraction(track["time_base"])*track["duration_ts"] == 135,
             "altered duration")
    pts = json.loads(probe(path, "-select_streams", "v:0", "-show_packets", "-show_entries",
                           "packet=pts,duration", "-of", "json"))["packets"]
    dt = Fraction(1, 30)/Fraction(v["time_base"])
    need(len(pts) == CUTS[-1] and sorted(p["pts"] for p in pts) == [i*dt for i in range(CUTS[-1])]
         and all(p["duration"] == dt for p in pts), "presentation time mismatch")
    need(s["codec_name"] == "mov_text" and s["tags"]["language"] == "eng" and
         not s["disposition"]["default"] and not s["disposition"]["forced"], "expected optional captions")
    decoded = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist",
                                       "file", "-i", path, "-map", "0:s:0", "-f", "srt", "-"], text=True)
    need(decoded.strip() == captions().strip(), "out-of-sync sound descriptions")
    for item, begin, end, title in zip(details["chapters"], CUTS[:-1], CUTS[1:], TITLES, strict=True):
        need(item["tags"]["title"] == title and abs(float(item["start_time"])-begin/30) <= .001
             and abs(float(item["end_time"])-end/30) <= .001, f"wrong chapter {title}")
    if reels:
        need(v["width"] == 3840, "only the full master can be matched to the 4K reels")
        pictures = packets(path, "v")
        for reel, j in zip(reels, TAKES, strict=True):
            need(pictures[CUTS[j]:CUTS[j+1]] == packets(reel, "v"), f"picture mismatch for {reel.name}")
    return dict(width=v["width"], frames=len(pts), chapters=len(TITLES), captions=55,
                matched_reel_frames=766*len(reels or []), samples=a["duration_ts"])


def build(src, plan, movie, srt, reels):
    need(json.loads(plan.read_text()) == CUTS, "different Blood edit plan")
    need(not any(x.exists() or x.is_symlink() for x in (movie, srt)) and srt != movie, "target exists")
    need(movie.parent.resolve() == srt.parent.resolve(), "write both outputs to the same directory")
    with tempfile.TemporaryDirectory(dir=movie.parent) as tmp:
        track, meta, result = [Path(tmp, f) for f in ("film.srt", "chapters.txt", "film.mp4")]
        track.write_text(captions())
        meta.write_text(metadata())
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
                        "-i", src, "-f", "ffmetadata", "-i", meta, "-i", track, "-map", "0:v:0",
                        "-map", "0:a:0", "-map", "2:s:0", "-map_chapters", "1",
                        "-metadata", "title=Two Renders | Friendship Day", "-metadata", "artist=Bloop Labs",
                        "-metadata:s:s:0", "language=eng", "-metadata:s:s:0", "handler_name=Sound descriptions",
                        "-disposition:s:0", "0", "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
                        "-movflags", "+faststart", "-movie_timescale", "48000", result], check=True)
        optional_subtitles(result)
        report = verify(result, reels)
        for kind in ("v", "a"):
            need(packets(src, kind) == packets(result, kind), f"{kind} packets changed during captioning")
        movie.hardlink_to(result)
        srt.hardlink_to(track)
        return report


def family(path, premiere, copies):
    """Prove the two editions share the head, comparison and full closing."""
    edition["clocks"](premiere, base["starts"][-1], 3840)
    old, new = packets(premiere, "v"), packets(path, "v")
    head = CUTS[7]
    tail = CUTS[-4]
    need(len(old) == 2566 and len(new) == 4050 and old[:head] == new[:head] and
         old[base["starts"][-4]:] == new[tail:], "the two cuts have different shared pictures")
    effects = packets(path, "a")
    for movie in copies:
        verify(movie)
        need(effects == packets(movie, "a"), f"different effects in {movie.name}")
    return dict(shared_pictures=head+len(new)-tail, audio_packets=len(effects),
                copies={movie.name: edition["sha"](movie) for movie in copies})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path, help="new film to make, or an existing one to verify")
    parser.add_argument("--build", type=Path, nargs=3, metavar=("ASSEMBLY", "PLAN", "SRT"))
    parser.add_argument("--reels", type=Path, nargs=3, metavar=("VIDEO", "BLOODSHOT", "SPLIT"))
    parser.add_argument("--premiere", type=Path, help="check all pictures shared with the shorter 4K film")
    parser.add_argument("--copies", nargs="+", type=Path, help="check chaptered encodes against the 4K film")
    opts = parser.parse_args()
    if opts.copies and not opts.premiere:
        parser.error("--copies requires --premiere")
    if opts.premiere and opts.build:
        parser.error("--premiere verifies a finished family of movies")
    if opts.build:
        src, plan, sidecar = opts.build
        output = build(src, plan, opts.movie, sidecar, opts.reels)
    else:
        output = verify(opts.movie, opts.reels)
    if opts.premiere:
        need(output["width"] == 3840, "compare 4K masters")
        output.update(family(opts.movie, opts.premiere, opts.copies or []))
    print(json.dumps(dict(**output, sha256=edition["sha"](opts.movie))))
