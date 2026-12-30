"""Link inspected MP4 bytes to the trial receipts and make a portable report."""
import argparse
import csv
import hashlib
import io
import json
import re
import statistics
import zipfile
from pathlib import Path


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def index(folder):
    path = folder / "Verification"

    def read(name):
        return json.loads((path / f"{name}.json").read_bytes())

    table, panels, attempts = (read(k) for k in ("comparison", "panels", "runs"))
    need(panels["passed"] and panels["feature"]["passed"], "panel mismatch")
    tracks = {}
    for k in ("video", "cels"):
        group = [attempts[f"{k}-{j}"] for j in range(1, 5)]
        report = table["runs"][k]
        need(report["median_s"] == statistics.median(row["elapsed_s"] for row in group), "incorrect median")
        need(all(row["picture_sha256"] == report["sha256"] for row in group), "different output hashes")
        need(panels["panels"][k]["sha256"] == report["sha256"], "proof input changed")
        scores = read(f"{k}-frames")
        need([d["frame"] for d in scores] == list(range(766)), "incorrect score count")
        tracks[k] = scores

    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("frame", "stock_mae", "cels_mae", "stock_ssim_yuv", "cels_ssim_yuv"))
    for i, (a, b) in enumerate(zip(tracks["video"], tracks["cels"], strict=True)):
        writer.writerow((i, a["mae"], b["mae"], a["ssim_yuv"], b["ssim_yuv"]))

    verify = {
        "The-Jump-Test-4K": (1860, panels["feature"]["sha256"]),
        "The-Jump-Test-1080p": (1860, None),
        "Uncut-Comparison-4K": (766, panels["proof_sha256"]),
        "Rea-Bloodshot-Cels-4K": (766, None),
    }
    if "short" in panels:
        need(panels["short"]["passed"], "phone panel mismatch")
        verify["The-Jump-Test-Vertical"] = (720, panels["short"]["sha256"])
    files = {}
    for name, (count, expected) in verify.items():
        media = folder / (name + ".mp4")
        audit = read(name + ".audit")
        picture, sound = audit["picture"], audit["audio"]
        checksum = sha(media)
        need(checksum == audit["source_sha256"] and (not expected or checksum == expected), "unverified bytes")
        need(audit["passed"] and picture["frames"] == count and sound["passed"] and
             not sound["clipped_samples"] and not sound["click_count"], "bad video or audio")
        files[media.name] = dict(sha256=checksum, bytes=media.stat().st_size,
                                 width=picture["width"], height=picture["height"], fps=picture["fps"],
                                 frames=count, duration_s=count / picture["fps"], flash_warnings=picture["flash_warnings"],
                                 flash_violations=picture["flash_violations"], lufs=sound["integrated_lufs"],
                                 true_peak_dbtp=sound["true_peak_dbtp"], clicks=sound["click_count"],
                                 clipped=sound["clipped_samples"])
    for name in ("Cover.png", "Results.png", "Flight.svg", "First-Renders.zip", "Cels-Project.zip", "Compare.html"):
        files[name] = dict(sha256=sha(folder / name), bytes=(folder / name).stat().st_size)
    data = {k: table[k] for k in ("input_sha256", "harness", "engine", "stock", "speed_ratio")}
    data["files"] = files
    return data, output.getvalue().encode()


def build(folder):
    data, scores = index(folder)
    checks = folder / "Verification"
    (checks / "delivery.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    contents = {file.name: file.read_bytes() for file in sorted(checks.glob("*.json"))}
    contents["frames.csv"] = scores
    for name, buf in contents.items():
        need(not re.search(rb"/(home|tmp|mnt|Users)/", buf), f"local path in {name}")
    contents["SHA256SUMS"] = "".join(f"{hashlib.sha256(v).hexdigest()}  {k}\n"
                                    for k, v in contents.items()).encode()
    dest = folder / "Verification.zip"
    with zipfile.ZipFile(dest, "x") as out:
        for key, buf in contents.items():
            out.writestr(zipfile.ZipInfo(key), buf, zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest) as check:
        need(all(check.read(k) == v for k, v in contents.items()), "report archive mismatch")
    print(f"Verified {len(data['files'])} deliverables, 766 scores per tool and the report archive")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("delivery", type=Path)
    build(parser.parse_args().delivery)
