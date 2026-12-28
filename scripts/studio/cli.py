"""Host command dispatcher. Scene code and movie output belong to Bloodshot."""

import argparse
import importlib
import json
import sys
from pathlib import Path

# Called by uv in isolated mode. Load our modules from this checkout, never CWD.
sys.path.insert(0, str(Path(__file__).resolve().parent))

MODULES = {
    "study": ["study"],
    "performance": [
        "face-clip",
    ],
    "editorial": [
        "review",
        "apply-review",
        "correct",
        "prefs",
        "memory",
        "moments",
        "sight",
        "pdf",
        "clean-paths",
        "videomd",
        "provenance",
    ],
    "sound": ["asr", "stems"],
    "plans": [
        "plan",
        "models",
        "remake-plan",
        "remake-run",
        "assemble",
        "capsule",
        "capsule-draft",
    ],
    "quality": ["eval", "diagnose", "benchmark"],
}


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    parser = argparse.ArgumentParser(prog=f"rea {command}", allow_abbrev=False)
    if command == "drive":
        # Only names need the editorial history. Once a reviewed name
        # resolves to stable track IDs, use the same native actor runner.
        from common import ENGINE, Take, check
        import os

        parser.add_argument("take", type=Path)
        parser.add_argument("--actor")
        parser.add_argument("--reviewed", type=Path, required=True)
        known, extra = parser.parse_known_args(sys.argv[2:])
        take = Take(known.take, known.reviewed)
        if known.actor:
            check("--track" not in extra and "--path" not in extra, "Choose one actor selector")
            selected = [
                tid
                for d in take.decisions.values()
                for tid, actor in d.get("cast", {}).items()
                if actor == known.actor
            ]
            check(
                selected and len(selected) == len(set(selected)),
                "Select distinct tracks for exactly one performance",
            )
            for tid in selected:
                extra += ["--track", tid]
        os.execv(ENGINE, [str(ENGINE), "drive", str(take.root), *extra])
    for module, verbs in MODULES.items():
        if command in verbs:
            feature = importlib.import_module(module)
            feature.configure(parser, command)
            result = feature.execute(command, parser.parse_args(sys.argv[2:]))
            if result is not None:
                print(json.dumps(result, ensure_ascii=False, allow_nan=False))
            return
    parser.error("Unknown command")


if __name__ == "__main__":
    try:
        main()
    except ModuleNotFoundError as exc:
        sys.exit(f"rea: {exc}. Run ./rea setup-tools to install the optional local adapters.")
    except (ValueError, KeyError, TypeError, IndexError, OSError, RuntimeError) as exc:
        sys.exit(f"rea: {exc}")
    except KeyboardInterrupt:
        sys.exit(130)
