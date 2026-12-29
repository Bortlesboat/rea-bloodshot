"""Make a self-contained inspection sheet from one verified comparison."""
import argparse
import base64
import json
import os
import runpy
import subprocess
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
check = runpy.run_path(str(here / "check_pair.py"))
need = check["need"]


def strips(directory, tmp, count):
    # One image for an ordinal keeps the three views inseparable on slow
    # machines and makes a reverse seek independent of browser video timing.
    cmd = ["ffmpeg", "-nostdin", "-n", "-v", "error", "-xerror", "-filter_complex_threads", "1"]
    for name in ["source", "video", "bloodshot"]:
        cmd += ["-protocol_whitelist", "file", "-threads", "2", "-i", directory / (name + ".mp4")]
    scale = "scale=640:360:flags=lanczos:out_range=pc:out_color_matrix=bt601,setsar=1,format=yuvj444p"
    graph = ";".join(f"[{i}:v]setpts=PTS-STARTPTS,{scale}[c{i}]" for i in range(3))
    cmd += ["-filter_complex", graph + ";[c0][c1][c2]hstack=inputs=3[rows]",
            "-map", "[rows]", "-an", "-threads:v", "1", "-fps_mode", "passthrough",
            "-c:v", "mjpeg", "-q:v", "3", "-start_number", "0", tmp / "%04d.jpg"]
    subprocess.run(cmd, check=True)
    files = sorted(tmp.glob("*.jpg"))
    need([p.name for p in files] == [f"{i:04d}.jpg" for i in range(count)], "incomplete image set")
    return ["data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode("ascii") for p in files]


def read_pair(pair, parent):
    check["verify"](pair, True)
    film = json.loads((pair / "film.json").read_text())
    need(film["frames"] == 96 and film["rate"] == "24" and film["width"] * 9 == film["height"] * 16,
         "the inspection sheet requires a four-second 16:9 run at 24 fps")
    with tempfile.TemporaryDirectory(dir=parent) as temp:
        tmp = Path(temp)
        data = {"film": film, "strips": strips(pair, tmp, film["frames"])}
        runs = json.loads((pair / "runs.json").read_text())
        data["probe_s"] = runs["auto-video"]["elapsed_s"]
        clocks = json.loads((pair / "clocks.json").read_text())
        fields = ("color_primaries", "color_transfer", "color_space", "color_range")
        data["tags"] = [
            [clocks[name]["streams"][0].get(k) for k in fields] for name in ("source", *check["sides"])
        ]
        data["steps"] = {
            side: [{r["stage"]: r["elapsed_s"] for r in runs[f"{side}-{i+1}"]["steps"]}
                   for i in range(film["runs"])]
            for side in check["sides"]}
        check["verify"](pair, False)
        return data


def export(pair, output, label=None, extra=()):
    need(output.suffix.lower() == ".html" and not output.is_symlink() and not output.exists(),
         "choose an unused .html file in an existing directory")
    selected = [(label if label is not None else "Input 1", pair), *extra]
    names = set()
    for title, _ in selected:
        key = title.strip().casefold()
        need(key and key not in names and title.isprintable() and "/" not in title and "\\" not in title,
             "use distinct, nonempty display names without paths")
        names.add(key)
    items = []
    for title, folder in selected:
        data = read_pair(folder, output.parent)
        if len(selected) > 1 or label is not None:
            data["label"] = title.strip()
        items.append(data)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        tmp = Path(temp)
        page = (here / "review.html").read_text()
        need(page.count("@@REVIEW_DATA@@") == 1, "incomplete review template")
        packed = json.dumps(items if len(items) > 1 else items[0], separators=(",", ":"), ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
        html = tmp / "review.html"
        html.write_text(page.replace("@@REVIEW_DATA@@", packed))
        os.link(html, output)
    print(f"Verified {96 * len(items)} synchronized inspection rows, {output.stat().st_size:,} bytes")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pair", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--label", help="first recording's display name")
    ap.add_argument("--add", nargs=2, action="append", default=[], metavar=("LABEL", "PAIR"),
                    help="add a checked comparison at the same frame rate and length")
    args = ap.parse_args()
    try:
        extra = [(title, Path(p).resolve(strict=True)) for title, p in args.add]
        export(args.pair.resolve(strict=True), args.output, args.label, extra)
    except (ValueError, OSError, KeyError, IndexError, TypeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Cannot export review: {exc}") from exc
