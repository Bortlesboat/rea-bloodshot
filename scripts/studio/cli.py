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
        "moments",
        "sight",
        "pdf",
        "videomd",
    ],
    "sound": ["asr", "stems"],
    "plans": [
        "models",
        "capsule",
        "capsule-draft",
    ],
    "quality": ["eval", "diagnose", "benchmark"],
}


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    parser = argparse.ArgumentParser(prog=f"rea {command}", allow_abbrev=False)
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
