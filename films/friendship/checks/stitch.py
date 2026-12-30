"""Join two complete Bloodshot ranges with matching clocks and no recode.

Only accept a split screening or the 240-picture solo edit. Before committing
a reel we also compare the decoded content with the specified source draws.
"""
import argparse
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
reader = runpy.run_path(str(HERE / "edition.py"))
need, probe, sha, packets, clocks = (reader[k] for k in ("need", "probe", "sha", "packets", "clocks"))


def solos(movie, folder):
    """Compare the full image inside each 1512 x 850.5 unit aperture."""
    report = {}
    for j, (name, start) in enumerate((("video", 25), ("bloodshot", 357))):
        ref = folder / f"directed-{name}.mp4"
        graph = (f"[0:v:0]trim=start_frame={start}:end_frame={start+120},extractplanes=y,"
                 f"scale=3024:1701:flags=lanczos,settb=1/30,setpts=N[a];[1:v:0]trim=start_frame={120*j}:end_frame={120*(j+1)},"
                 "extractplanes=y,crop=3024:1701:408:228,settb=1/30,setpts=N[b];"
                 "[a][b]ssim=stats_file=-:shortest=1[v]")
        data = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-filter_complex_threads",
            "2", "-protocol_whitelist", "file", "-threads", "2", "-i", ref, "-protocol_whitelist", "file",
            "-threads", "2", "-i", movie, "-filter_complex", graph, "-map", "[v]", "-an",
            "-fps_mode", "passthrough", "-threads:v", "1", "-f", "null", "-"], text=True)
        rows = re.findall(r"^n:(\d+) .*?\bAll:([0-9.\-]+)", data, re.M)
        values = [float(x) for _, x in rows]
        need([int(n) for n, _ in rows] == list(range(1, 121)) and min(values) >= .994,
             f"check {name} solo timing")
        report[name] = dict(first=start, last=start+119, frames=len(values), mean_luma_ssim=sum(values)/120,
                            minimum=min(values), worst_ordinal=start+values.index(min(values)))
    return report


def join(kind, pieces, gate, output):
    target = 766 if kind == "paired" else 240
    source = [pieces / f"{kind}-{side}.mp4" for side in ("first", "last")]
    need(not output.exists() and not output.is_symlink(), "movie exists")
    checks = "".join(f"{sha(path)}  {path.name}\n" for path in source)
    need((pieces / f"{kind}.sha256").read_text() == checks, "changed input files")
    configs, lengths, pictures = [], [], []
    for path in source:
        stream = json.loads(probe(path, "-show_streams", "-show_data_hash", "sha256", "-of", "json"))["streams"][0]
        n = int(stream["nb_frames"])
        clocks(path, n, 3840, False)
        lengths.append(n)
        configs.append((stream["extradata_hash"], stream["time_base"]))
        pictures.extend(packets(path, "v"))
    need(sum(lengths) == len(pictures) == target and min(lengths) > 0 and configs[0] == configs[1],
         "incompatible clock, length or H.264 settings")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        result = Path(tmp, "combined.mp4")
        # The demuxer resolves the two fixed basenames inside the given directory.
        manifest = "".join(f"file '{p.name}'\n" for p in source)
        with tempfile.NamedTemporaryFile("w", dir=pieces) as listing:
            listing.write(manifest)
            listing.flush()
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
                "-f", "concat", "-safe", "1", "-auto_convert", "0", "-i", listing.name, "-map", "0:v:0",
                "-map_metadata", "-1", "-c", "copy", "-movflags", "+faststart", "-movie_timescale", "48000",
                result], check=True)
        clocks(result, target, 3840, False)
        need(packets(result, "v") == pictures, "altered video packets")
        if kind == "paired":
            detail = json.loads(subprocess.check_output([sys.executable, "-IB", HERE / "panels.py", result,
                gate / "directed-video.mp4", gate / "source.mp4", gate / "directed-bloodshot.mp4",
                gate / "poses.json"], text=True))
        else:
            detail = solos(result, gate)
        need(checks == "".join(f"{sha(path)}  {path.name}\n" for path in source), "inputs changed")
        output.hardlink_to(result)
    print(json.dumps(dict(reel=kind, lengths=lengths, preserved_packets=len(pictures),
                          sha256=sha(output), projection=detail), allow_nan=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind", choices=["paired", "solo"])
    for field in ("pieces", "gate", "output"):
        p.add_argument(field, type=Path)
    opts = p.parse_args()
    join(opts.kind, opts.pieces.resolve(strict=True), opts.gate.resolve(strict=True), opts.output.absolute())
