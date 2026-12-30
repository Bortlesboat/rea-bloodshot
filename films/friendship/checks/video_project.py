"""Stage a separate editable Rea Video project from a completed automatic take.

The upstream command rewrites render.py on --reset. Work only on an independent
copy, keep the generated renderer and its frame/encoding loop, and insert our
custom scene handler into that copy. Never edit the measured take or checkout.
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path


REDRAW = "87ae1fccf120d6b6a93cb35c3192f01b3a1d3b3c53c6eff53ad6f852ce30553f"


def stage(take, art, output, size):
    src = take / "code"
    script = (src / "render.py").read_bytes()
    if hashlib.sha256(script).hexdigest() != REDRAW:
        raise ValueError("the generated renderer changed, check adapter compatibility")
    spec = json.loads((src / "spec.json").read_text())
    if (spec["size"] != [3840, 2160] or spec["fps"] != 30 or
            round(spec["duration"] * spec["fps"]) != 766):
        raise ValueError("unexpected source clock")
    if any(sc["draw"] != "cutout" for sc in spec["scenes"]):
        raise ValueError("expected an untouched automatic take")
    output.mkdir(mode=0o700)
    text = script.decode()
    old = "        self.W, self.H = self.spec[\"size\"]\n"
    setup = """        if self.spec.get("artwork") == "joints":
            import runpy
            renderer = runpy.run_path(str(self.base / "joints.py"))
            self.performance = renderer["Drawing"](self.base, self.spec)
            return
"""
    hook = "    def frame(self, t: float) -> np.ndarray:\n"
    call = """        if self.spec.get("artwork") == "joints":
            return self.performance.frame(round(t * self.spec["fps"]))
"""
    if text.count(old) != 1 or text.count(hook) != 1:
        raise ValueError("unsupported editable project")
    # Only the directed copy gets a mastering profile. Preserve the template's
    # draw loop and pipe, but request an explicit BT.709 matrix on RGB input.
    original = '"-pix_fmt", "yuv420p", "-crf", "18"'
    profile = ('"-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", '
               '"-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", '
               '"-color_trc", "bt709", "-color_range", "tv", "-crf", "13", '
               '"-movie_timescale", "48000", "-movflags", "+faststart"')
    if text.count(original) != 1:
        raise ValueError("unsupported output profile")
    edited = text.replace(old, old + setup).replace(hook, hook + call)
    (output / "render.py").write_text(edited.replace(original, profile))
    shutil.copyfile(Path(__file__).with_name("joints.py"), output / "joints.py")
    for name in ("set", "paths", "poses"):
        shutil.copyfile(art / f"{name}.json", output / f"{name}.json")
    # Keep the shot and background decisions but remove every old texture
    # reference. Only scalar motion measurements and geometry are staged.
    spec["scenes"] = [{k: scene[k] for k in ("id", "start", "end", "ground", "shot")} | {"draw": "joints"}
                      for scene in spec["scenes"]]
    spec.update(artwork="joints", size=[size, size * 9 // 16], text=None)
    (output / "spec.json").write_text(json.dumps(spec, indent=2) + "\n")
    print("staged independently", output, spec["size"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("take", type=Path)
    p.add_argument("art", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--size", type=int, choices=(3840, 1920, 1280), default=3840)
    a = p.parse_args()
    stage(a.take, a.art, a.output, a.size)
