"""Negative cases for the published measurement checker. No private footage required."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import runpy
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
VERIFY = runpy.run_path(str(HERE / "receipts.py"))["verify"]
CASES = (
    ("comparison", "speed_ratio", 0),
    ("comparison", "runs.cels.ssim", 1.0),
    ("comparison", "runs.cels.median_s", 0.01),
    ("comparison", "runs.video.peak_rss_kib", 1),
    ("comparison", "jump.matched_transitions.1", 1),
    ("comparison", "held_tile_pct_after_first", 100),
    ("runs", "cels-2.clean", False),
    ("runs", "cels-1.steps.1.argv.1", "recover"),
    ("runs", "video-1.steps.1.elapsed_s", 999),
    ("runs", "video-3.input_sha256", "0"*64),
    ("runs", "video-4.code_label", True),
    ("runs", "video-4.picture_sha256", "f"*64),
    ("runs", "warm-cels.cpus", "1-6"),
    ("motion", "cels.changed_pixels.45.1", 0),
    ("motion", "source.sha256", "e"*64),
    ("control", "video.status", "failed"),
    ("control", "video.end_ns", "0"),
    ("control", "bloodshot.max_rss_kib", 0),
    ("control", "bloodshot.steps.0.user_s", -1),
    ("runs", "video-2.steps.1.sys_s", -1),
    ("runs", "cels-1.steps.0.max_rss_kib", 0),
    ("control", "bloodshot.code_label", True),
    ("control", "bloodshot.engine", "a"*40),
    ("control", "video.revision", "c"*40),
    ("control", "video.rea_binary", "5"*64),
)


def try_change(source, name, field, value):
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        for path in source.iterdir():
            if path.is_file() and path.suffix in (".json", ".csv"):
                shutil.copyfile(path, folder / path.name)
        data = folder / f"{name}.json"
        obj = json.loads(data.read_bytes())
        keys = [int(k) if k.isnumeric() else k for k in field.split(".")]
        cursor = obj
        for key in keys[:-1]:
            cursor = cursor[key]
        if cursor[keys[-1]] == value:
            if name != "motion":
                raise ValueError(f"mutation unchanged {name}.{field}")
            value = 1_200_000
        cursor[keys[-1]] = value
        data.write_text(json.dumps(obj))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                VERIFY(folder)
        except ValueError:
            return
        raise AssertionError(f"accepted altered measurement {name}.{field}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=HERE.parent / "evidence")
    args = parser.parse_args()
    VERIFY(args.folder)
    tests = list(CASES)
    if (args.folder / "upstream.json").exists():
        tests.extend((("upstream", "runs.video.picture_sha256", "0"*64),
                      ("upstream", "runs.cels.evidence.edits", 2),
                      ("upstream", "runs.video.code_label", True)))
    if (args.folder / "overlap.json").exists():
        tests.extend((("overlap", "thresholds.1", 11), ("overlap", "runs.video.sha256", "1"*64),
                      ("overlap", "runs.cels.matched_pixels.40.1", 2_000_000)))
    if (args.folder / "replay.json").exists():
        tests.extend((("replay", "network", True), ("replay", "picture_sha256", "f"*64),
                      ("replay", "source_movie", True), ("replay", "project_files", 3)))
    for case in tests:
        try_change(args.folder, *case)
    print(f"PASS  Rejected {len(tests)} altered measurements")
