"""How often did the same pixel change in the same direction during the jump?"""
import argparse
import json
import runpy
from pathlib import Path


def measure(film):
    import numpy as np
    jump = runpy.run_path(str(Path(__file__).resolve().parents[2] / "friendship/checks/jump.py"))
    motion = json.loads((film / "motion.json").read_bytes())
    table = json.loads((film / "comparison.json").read_bytes())
    limits = jump["THRESHOLDS"]
    result = {}
    for name in ("source", "video", "cels"):
        sha = table["input_sha256"] if name == "source" else table["runs"][name]["sha256"]
        frames = []
        data = jump["read"](film / (name + ".mp4"), sha, frames, reference=True)
        if sha != motion[name]["sha256"] or data["changed_pixels"] != motion[name]["changed_pixels"]:
            raise ValueError("different pixels from the movement test")
        if name == "source":
            original = frames
            continue
        # Sum over all pixels and all 89 transitions, including change below
        # the 0.25% area cutoff. The two frames must get brighter or darker
        # together at the same location. No spatial or temporal tolerance.
        rows = []
        for i in range(1, len(frames)):
            src = np.subtract(original[i], original[i-1], dtype=np.int16)
            dst = np.subtract(frames[i], frames[i-1], dtype=np.int16)
            common = np.maximum(np.minimum(src, dst), np.minimum(-src, -dst))
            rows.append([int(np.count_nonzero(common >= level)) for level in limits])
        result[name] = {"sha256": sha, "matched_pixels": rows}
    return {"source": table["input_sha256"], "thresholds": list(limits), "runs": result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film", type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(args.film), separators=(",", ":")))
