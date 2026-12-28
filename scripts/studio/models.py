"""Inspect installed engines, optional modules and speech weights."""

import importlib.util
import os
import shutil
import subprocess
from pathlib import Path

from common import ROOT, sha


def configure(p, cmd):
    p.add_argument(
        "--fetch-speech",
        choices=("tiny.en", "base.en", "small.en", "base", "small", "medium"),
        help="explicitly download optional speech weights, never uploads media",
    )


def execute(command, args):
    if args.fetch_speech:
        from faster_whisper.utils import download_model

        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
        d = Path(download_model(args.fetch_speech))
        return {"model": args.fetch_speech, "sha256": sha(d / "model.bin")}
    data = {"native": {}, "optional": {}, "automatic_uploads": False}
    for name, file in (
        ("Blood", "scripts/BLOOD_VERSION"),
        ("Bloodshot", "scripts/BLOODSHOT_REV"),
        ("Baku", "baku/revision"),
    ):
        data["native"][name] = (ROOT / file).read_text().strip()
    data["native"]["verified"] = (
        subprocess.run([ROOT / "scripts/verify-stack"], capture_output=True).returncode == 0
    )
    for package in ("faster_whisper", "numpy", "cv2", "videomd", "fpdf", "yaml"):
        data["optional"][package] = importlib.util.find_spec(package) is not None
    data["optional"]["ocr"] = bool(os.environ.get("REA_TESSERACT") or shutil.which("tesseract"))
    data["optional"]["speech_cache"] = []
    if data["optional"]["faster_whisper"]:
        os.environ["HF_HUB_OFFLINE"] = "1"
        from faster_whisper.utils import download_model

        for key in ("tiny.en", "base.en", "small.en", "base", "small", "medium"):
            try:
                d = Path(download_model(key, local_files_only=True))
                if all((d / f).is_file() for f in ("model.bin", "config.json", "tokenizer.json")):
                    data["optional"]["speech_cache"].append(key)
            except (ValueError, OSError, RuntimeError):
                pass
    return data
