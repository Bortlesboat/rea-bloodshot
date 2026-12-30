"""Repackage a complete local review for transfer. Only the thumbnail codec changes."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

name = "Friendship-Day-Frame-Review.html"
csv = "Friendship-Day-Frames.csv"
marker = '<script type="application/json" id="data">'


def convert(root, slot, items, q):
    if len(items) != 766:
        raise ValueError("missing preview frame")
    directory = root / str(slot)
    directory.mkdir()
    for i, data in enumerate(items):
        kind, body = data.split(",", 1)
        if kind != "data:image/jpeg;base64":
            raise ValueError("need the first-generation viewer")
        (directory / f"{i:04d}.jpg").write_bytes(base64.b64decode(body, validate=True))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "1", "-filter_threads",
                    "1", "-framerate", "30", "-i", "%04d.jpg", "-vf", "scale=in_range=pc:out_range=tv,"
                    "format=yuv420p", "-c:v", "libwebp", "-compression_level", "3", "-quality", str(q),
                    "-threads", "1", "-start_number", "0", "%04d.webp"], cwd=directory, check=True)
    for i in range(len(items)):
        data = (directory / f"{i:04d}.webp").read_bytes()
        if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
            raise ValueError("bad preview")
        items[i] = "data:image/webp;base64," + base64.b64encode(data).decode("ascii")
    print("Converted", slot, len(items), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("viewer", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--quality", type=int, default=85, choices=range(65, 96))
    a = parser.parse_args()
    a.output.mkdir(mode=0o700, exist_ok=False)
    head, payload = (a.viewer / name).read_text().split(marker)
    data, tail = payload.split("</script>", 1)
    tabs = json.loads(data)
    if len(tabs) != 2 or tabs[1]["film"]["runs"] != 4 or tabs[1]["film"]["rehearsal"]:
        raise ValueError("release review required")
    with tempfile.TemporaryDirectory(dir=a.output) as work, ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(convert, Path(work), 2*j+i, tab[key], a.quality)
                for j, tab in enumerate(tabs) for i, key in enumerate(["strips", "detail"])]
        for task in jobs:
            task.result()
    data = json.dumps(tabs, ensure_ascii=True, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    (a.output / name).write_text(head + marker + data + "</script>" + tail)
    shutil.copyfile(a.viewer / csv, a.output / csv)
    print("Ready", (a.output / name).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
