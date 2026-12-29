"""Negative checks using an actual, previously accepted production folder."""
import copy
import json
import runpy
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[3]
verify = runpy.run_path(str(root / "films/two-renders/checks/check_pair.py"))
validate = verify["reader"]["validate"]
folder = Path(sys.argv[1])
same_probe = verify["same_probe"]
current = json.loads((folder / "clocks.json").read_text())["source"]
old = {k: v for k, v in current.items() if k != "stream_groups"}
new = {**old, "stream_groups": []}
if not same_probe(old, new) or not same_probe(new, old):
    raise SystemExit("an omitted empty group list is equivalent")
for section in ("frames", "streams", "stream_groups"):
    changed = copy.deepcopy(new)
    if section == "frames":
        changed[section][0]["pts"] += 1
    elif section == "streams":
        changed[section][0]["color_space"] = "different"
    else:
        changed[section].append({"id": 1})
    if same_probe(old, changed) or same_probe(changed, new):
        raise SystemExit("accepted altered " + section)
print("PASS  FFprobe groups, exposure times and stream tags")

records = json.loads((folder / "runs.json").read_text())
film = json.loads((folder / "film.json").read_text())
sha = film["input_sha256"]
validate(records, sha, False)
mutations = {
    "incorrect tool": ("tool", "video"),
    "overlap": ("begin_ns", records["video-1"]["begin_ns"]),
    "changed input": ("input_sha256", "f" * 64),
    "dirty checkout": ("clean", False),
    "different CPU set": ("cpus", "1337"),
    "unexpected assistance": ("code_label", True),
    "changed output": ("picture_sha256", "f" * 64),
    "inconsistent duration": ("elapsed_s", 0),
    "lost process": ("steps", []),
    "wrong directory": ("picture", "../untrusted.mp4"),
    "incomplete": ("status", "failed"),
    "mixed checkouts": ("harness", "0" * 40),
}
for test, (field, value) in mutations.items():
    changed = copy.deepcopy(records)
    changed["bloodshot-1"][field] = value
    try:
        validate(changed, sha, False)
    except ValueError:
        continue
    raise SystemExit("accepted " + test)
if records["auto-video"]["schema"] == "paired.v3":
    for name in ("auto-video", "video-1", "bloodshot-1"):
        for i in range(len(records[name]["steps"])):
            changed = copy.deepcopy(records)
            changed[name]["steps"][i]["argv"].append("--unrecorded-option")
            try:
                validate(changed, sha, False)
            except ValueError as exc:
                if "command changed" not in str(exc):
                    raise
            else:
                raise SystemExit(f"accepted changed command for {name}")
    print("PASS  changed import, routing and export arguments rejected")
# A wholesale switch of versions is consistent across runs but belongs to
# a different experiment. Enforce the recorded reference before scoring.
other = copy.deepcopy(records)
for entry in other.values():
    if entry["tool"] == "video":
        entry["revision"] = "a" * 40
try:
    validate(other, sha, False)
except ValueError as e:
    if "unexpected Rea Video revision" not in str(e):
        raise
else:
    raise SystemExit("accepted an unpinned Rea Video checkout")
print(f"PASS  all {len(mutations)} inconsistent run sets and one reference substitution rejected")
series = {s: json.loads((folder / (s + "-frames.json")).read_text()) for s in verify["sides"]}
claims = {
    "median": ("median_s", -1),
    "mean error": ("mae", -1),
    "similarity": ("ssim", 2),
    "run list": ("times", []),
    "selected frame": ("worst_frame", -1),
    "revision": ("revision", "broken"),
    "shot evidence": ("evidence", {}),
    "picture": ("sha256", "broken"),
    "graph": ("errors", []),
    "exact": ("exact_after_encode", -1),
}
verify["check_receipts"](film, records, series)
for test, (field, value) in claims.items():
    changed = copy.deepcopy(film)
    changed["video"][field] = value
    try:
        verify["check_receipts"](changed, records, series)
    except ValueError:
        continue
    raise SystemExit("accepted incorrect " + test)
print(f"PASS  all {len(claims)} incorrect on-screen measurements rejected")
