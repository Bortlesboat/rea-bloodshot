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


def export(pair, output):
    need(output.suffix.lower() == ".html" and not output.is_symlink() and not output.exists(),
         "choose an unused .html file in an existing directory")
    check["verify"](pair, True)
    film = json.loads((pair / "film.json").read_text())
    need(film["frames"] == 96 and film["rate"] == "24" and film["width"] * 9 == film["height"] * 16,
         "the inspection sheet requires a four-second 16:9 run at 24 fps")
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        tmp = Path(temp)
        data = {"film": film, "strips": strips(pair, tmp, film["frames"])}
        runs = json.loads((pair / "runs.json").read_text())
        data["probe_s"] = runs["auto-video"]["elapsed_s"]
        data["steps"] = {
            side: [{r["stage"]: r["elapsed_s"] for r in runs[f"{side}-{i+1}"]["steps"]}
                   for i in range(film["runs"])]
            for side in check["sides"]}
        page = (here / "review.html").read_text()
        need(page.count("@@REVIEW_DATA@@") == 1, "incomplete review template")
        packed = json.dumps(data, separators=(",", ":"), ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
        html = tmp / "review.html"
        html.write_text(page.replace("@@REVIEW_DATA@@", packed))
        check["verify"](pair, False)
        os.link(html, output)
    print(f"Verified 96 synchronized inspection rows, {output.stat().st_size:,} bytes")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pair", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    try:
        export(args.pair.resolve(strict=True), args.output)
    except (ValueError, OSError, KeyError, IndexError, TypeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Cannot export review: {exc}") from exc
