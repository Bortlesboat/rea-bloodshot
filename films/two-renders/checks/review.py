"""Make a self-contained inspection sheet from one verified comparison."""
import argparse
import base64
import json
import math
import os
import runpy
import subprocess
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
check = runpy.run_path(str(here / "check_pair.py"))
need = check["need"]


def dimensions(width, height):
    # Fit any aspect into the original inspection budget. Keep tiny sources
    # at native size and align both axes to the encoder's two-pixel grid.
    scale = min(1, 640 / max(width, height), math.sqrt(640 * 360 / (width * height)))
    return [max(2, round(edge * scale / 2) * 2) for edge in (width, height)]


def strips(directory, tmp, count, width, height, aperture=None):
    # One image for an ordinal keeps the three views inseparable on slow
    # machines and makes a reverse seek independent of browser video timing.
    directory, tmp = directory.resolve(strict=True), tmp.resolve(strict=True)
    cmd = ["ffmpeg", "-nostdin", "-n", "-v", "error", "-xerror", "-filter_complex_threads", "1"]
    for name in ["source", "video", "bloodshot"]:
        cmd += ["-protocol_whitelist", "file", "-threads", "2", "-i", directory / (name + ".mp4")]
    scale = f"scale={width}:{height}:flags=lanczos:out_range=pc:out_color_matrix=bt601,setsar=1,format=yuvj444p"
    extra = [""] * 3
    if aperture is not None:
        w, h, coords, fps = aperture
        need(len(coords) == count and all(type(x) is int and x > 0 for x in (w, h, fps)), "bad crop list")
        for i in range(3):
            # Each decoder has its own target. Trigger a quarter period early
            # so the conversion to AV_TIME_BASE cannot slip an exact cut.
            target = f"crop@pane{i}"
            lines = []
            for n, (x, y) in enumerate(coords):
                need(all(type(u) is int and u >= 0 and u % 2 == 0 for u in (x, y)), "unaligned crop")
                lines.append(f"{max(0, n-0.25)/fps:.9f} {target} x {x}, {target} y {y};")
            (tmp / f"follow{i}").write_text("\n".join(lines))
            extra[i] = f"sendcmd=f=follow{i},{target}={w}:{h}:0:0,"
    graph = ";".join(f"[{i}:v]setpts=PTS-STARTPTS,{extra[i]}{scale}[c{i}]" for i in range(3))
    cmd += ["-filter_complex", graph + ";[c0][c1][c2]hstack=inputs=3[rows]",
            "-map", "[rows]", "-an", "-threads:v", "1", "-fps_mode", "passthrough",
            "-c:v", "mjpeg", "-q:v", "3", "-start_number", "0", tmp / "%04d.jpg"]
    subprocess.run(cmd, check=True, cwd=tmp)
    files = [tmp / f"{i:04d}.jpg" for i in range(count)]
    need(len(list(tmp.glob("*.jpg"))) == count and all(p.is_file() for p in files), "incomplete image set")
    return ["data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode("ascii") for p in files]


def report_fields(pair, film):
    data = {}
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
    return data


def read_pair(pair, parent, clock=None):
    check["verify"](pair, True)
    film = json.loads((pair / "film.json").read_text())
    need(clock is None or (film["frames"], film["rate"]) == clock,
         "all recordings in a single viewer need the same frame count and rate")
    size = dimensions(film["width"], film["height"])
    with tempfile.TemporaryDirectory(dir=parent) as temp:
        tmp = Path(temp)
        data = {"film": film, "size": size, "strips": strips(pair, tmp, film["frames"], *size)}
        data.update(report_fields(pair, film))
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
    clock = None
    for title, folder in selected:
        data = read_pair(folder, output.parent, clock)
        clock = (data["film"]["frames"], data["film"]["rate"])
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
    print(f"Verified {sum(len(d['strips']) for d in items)} synchronized inspection rows, {output.stat().st_size:,} bytes")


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
