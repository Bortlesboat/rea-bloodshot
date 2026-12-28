"""Apply optional editorial decisions to native Blood job planning."""

import importlib.util
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from common import ROOT, Take, arguments, native, save, sha
from editorial import read_prefs

MODES = ("exact", "edit", "base")


def configure(p, cmd):
    if cmd == "models":
        p.add_argument(
            "--fetch-speech",
            choices=("tiny.en", "base.en", "small.en", "base", "small", "medium"),
            help="explicitly download optional speech weights, never uploads media",
        )
        return
    if cmd in ("remake-plan", "plan"):
        arguments(p, review=True)
        p.add_argument("--mode", choices=MODES, default="exact")
        p.add_argument("--workspace", type=Path)
        p.add_argument("--burn-captions", action="store_true")
        p.add_argument("--silent", action="store_true")
        p.add_argument("--patch", type=Path)
    else:
        arguments(p, review=True)
        p.add_argument("--keep-source-text", action="store_true")
        if cmd == "capsule-draft":
            p.add_argument("--name", default="rea-bloodshot")


def models(args):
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


def make_plan(take, args):
    prefs = read_prefs(args.workspace)
    flags = ["--mode", args.mode, "-o", args.output]
    if args.patch:
        flags.extend(["--patch", args.patch])
    if args.burn_captions or prefs.get("captions") == "burn":
        flags.append("--burn-captions")
    if args.silent or prefs.get("sound") == "silent":
        flags.append("--silent")
    if not take.decisions and "route" not in prefs:
        return native("plan", take.root, *flags)
    # History replay and preference validation belong to the review tool.
    # The native planner accepts only the choices relevant to the shot list.
    shots = {
        sid: {
            "route": edit.get("route"),
            "title": edit.get("label"),
            "action": edit.get("action"),
            "cast": edit.get("cast", {}),
        }
        for sid, edit in take.decisions.items()
    }
    with tempfile.TemporaryDirectory() as tmp:
        directions = Path(tmp) / "choices.json"
        save(directions, take.record(preferred_route=prefs.get("route"), shots=shots))
        return native("plan", take.root, *flags, "--directions", directions)


def execute(command, args):
    if command == "models":
        return models(args)
    take = Take(args.take, args.reviewed)
    if command in ("plan", "remake-plan"):
        return make_plan(take, args)
    from capsule import export

    return export(take, args, command == "capsule-draft")
