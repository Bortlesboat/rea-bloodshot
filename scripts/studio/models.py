"""Explicit download for the optional local speech engine."""

import os
from pathlib import Path

from common import sha


def configure(p, cmd):
    p.add_argument(
        "--fetch-speech",
        choices=("tiny.en", "base.en", "small.en", "base", "small", "medium"),
        required=True,
        help="download optional speech weights without uploading media",
    )


def execute(command, args):
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    from faster_whisper.utils import download_model

    folder = Path(download_model(args.fetch_speech))
    return {"model": args.fetch_speech, "sha256": sha(folder / "model.bin")}
