"""Verify the moving roll and an isolated recolor against independent source geometry."""

import json
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
REA = ROOT / "rea"
W, H = 480, 270
PINK = 0xAF2C82


def decode(path, w=W, h=H):
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-i",
            path,
            "-map",
            "0:v:0",
            "-pix_fmt",
            "rgba",
            "-threads:v",
            "1",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return np.frombuffer(data, dtype=np.uint8).reshape(-1, h, w, 4)


def geometry(i):
    image = Image.new("L", (W, H))
    pen = ImageDraw.Draw(image)
    x = 36 + int(i * 3.4)
    pen.ellipse((x - 29, 72, x + 29, 130), fill=1)
    for left in (133, 304):
        pen.rectangle((left, 16, left + 15, 219), fill=0)
    return np.asarray(image).astype(bool)


def check(take, source):
    config = json.loads((take / "scene.json").read_text())
    evidence = json.loads((take / "breakdown.json").read_text())
    assert config["cuts"] == [0, 40, 80] and len(config["pieces"]) == 12
    assert len(evidence["frames"]) == 120 and all(
        f["changed_pixels"] == 0 and f["detail_bytes"] == 0 for f in evidence["frames"]
    )
    assert not list((take / "detail").glob("*.zst"))
    assert json.loads((take / "verification.json").read_text())["exact"]
    assert np.array_equal(decode(take / "master.mov"), decode(source))
    pieces = [p for p in config["pieces"] if p["stencil"]]
    assert [p["start"] for p in pieces] == [0, 40, 80]
    shots = json.loads((take / "production.json").read_text())["shots"]
    assert all("covered and uncovered" in " ".join(x["review"]) for x in shots)
    assert "were estimated" in " ".join(shots[-1]["review"])
    middle = shots[1]["camera"]
    assert middle["measured"] == middle["intervals"] == 39 and middle["unknown"] == 0
    assert middle["travel_px"] == 117 and middle["turn_count"] == 1
    assert middle["turns"] == [
        dict(frame=60, time_ns=evidence["frames"][60]["time_ns"], axis="x", toward="right")
    ]
    assert all(x["camera"]["turn_count"] == 0 for x in (shots[0], shots[2]))
    assert "right at f60" in evidence["shots"][1]["motion"]
    assert "right at frame 60" in " ".join(shots[1]["review"])
    masks = np.stack([geometry(i) for i in range(120)])
    assert len({p["roll"] for p in pieces}) == 1
    roll = pieces[0]["roll"]
    stock = config["rolls"][roll]
    samples = decode(take / f"frames/art-{roll}.mov", stock["width"], stock["height"])
    assert len(samples) == 3
    reference = Image.new("L", (59, 59))
    ImageDraw.Draw(reference).ellipse((0, 0, 58, 58), fill=1)
    mark = np.asarray(reference).astype(bool)
    expected = np.zeros_like(samples[0])
    expected[:59, :59][mark] = [255, 249, 120, 204]
    hidden = 0
    for p in pieces:
        s = p["stencil"]
        paint = s["paint"]
        assert paint["alpha"] == 204 and paint["rgb"] == 0xFFF978 and paint["witnesses"] >= 32
        assert (paint["inferred"] > 0) == (p["start"] == 80)
        assert p["width"] == 59 and p["height"] == 59
        assert np.array_equal(samples[p["index"]], expected)
        assert np.array_equal(
            np.asarray(Image.open(take / f"frames/{config['pieces'].index(p)}-art.png").convert("RGBA")),
            expected,
        )
        assert [dict(x=7 + int(i * 3.4), y=72) for i in range(p["start"], p["end"])] == s["path"]
        hidden += s["hidden"]
        paint["rgb"] = PINK
    assert hidden == 120 * int(mark.sum()) - int(masks.sum()) and hidden > 0
    print(f"Recovered three full outlines on 120 poses. Checked {hidden} occluded samples.", flush=True)
    print(
        "Matched all",
        int(masks.sum()),
        "visible layer samples, including the two partial occlusions",
        flush=True,
    )
    work = take.parent / "repaint"
    shutil.copytree(take, work)
    (work / "scene.json").write_text(json.dumps(config))
    out = work.parent / "edit.mov"
    subprocess.run([REA, "render", work, "--edit", "-o", out], check=True, stdout=subprocess.DEVNULL)
    result = decode(out)
    initial = decode(source)
    assert np.array_equal(np.any(initial != result, axis=3), masks)
    # Both pigments have the same fractional residue after scaling by 4/5
    # when their channels differ by a multiple of five.
    red = PINK >> 16
    green = (PINK >> 8) & 255
    blue = PINK & 255
    delta = np.array([red - 255, green - 249, blue - 120, 0])
    assert not (delta % 5).any()
    assert np.array_equal(result[masks], initial[masks] + (delta * 4 // 5))
    print("Verified all", W * H * 120, "positions after changing the paint color")
    # The workbench uses a linear GPU composite. Check its edit mask
    # separately to catch draw reordering across pre-composition layers.
    for i in (5, 30, 40, 80):
        views = []
        for folder in (take, work):
            still = folder / f"view-{i}.png"
            subprocess.run([REA, "stage", folder, "--still", still, "--at", f"f{i}"], check=True)
            views.append(np.asarray(Image.open(still).convert("RGB")))
        assert np.array_equal(np.any(views[0] != views[1], axis=2), masks[i])
    print("Verified workbench changes before and during both crossings")


# A separate camera turn, a nonconvex subject and a different alpha.
# This scene uses integer arithmetic independent of Pillow's compositor.
TEST_W, TEST_H = 224, 128
LENGTH = 29
COLD = (45, 118, 227)
WARM = (246, 74, 35)


def diagonal(rgb=COLD, dx=0, dy=0):
    w, h = TEST_W, TEST_H
    rng = np.random.default_rng(81345)
    field = rng.integers(0, 256, (h + 14, w + 28, 3), dtype=np.uint8)
    pen = np.zeros((27, 31), dtype=bool)
    pen[:, :10] = True
    pen[-9:, :] = True
    pen[:8, 15:] = True
    pen[3:22, 22:28] = True
    for i in range(LENGTH):
        step = abs(i - 14)
        base = field[step : step + h, 2 * step : 2 * step + w].copy()
        x = 166 - 4 * i + dx
        y = 38 + abs(i - 11) + dy
        region = base[y : y + 27, x : x + 31]
        region[pen] = (region[pen].astype(int) * 102 + np.array(rgb) * 153 + 127) // 255
        base[15:112, 104:114] = [14, 24, 50]
        yield base


def make_diagonal(source):
    raw = np.stack(list(diagonal()))
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-n",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            f"{TEST_W}x{TEST_H}",
            "-framerate",
            "25",
            "-i",
            "-",
            "-filter_threads",
            "1",
            "-threads:v",
            "1",
            "-c:v",
            "ffv1",
            "-pix_fmt",
            "bgr0",
            source,
        ],
        input=raw.tobytes(),
        check=True,
    )
    return raw


def independent_case(parent):
    source = parent / "turn.mkv"
    raw = make_diagonal(source)
    take = parent / "turn"
    subprocess.run([REA, "remake", source, "--cuts", "0", "-o", take], check=True, stdout=subprocess.DEVNULL)
    scene = json.loads((take / "scene.json").read_text())
    assert len(scene["pieces"]) == 2
    sprite = scene["pieces"][0]
    assert sprite["stencil"]["paint"]["alpha"] == 153
    assert sprite["stencil"]["paint"]["rgb"] == 0x2D76E3
    assert sprite["stencil"]["paint"]["inferred"] == 0
    assert sprite["stencil"]["path"] == [dict(x=166 - 4 * i, y=38 + abs(i - 11)) for i in range(LENGTH)]
    assert not list((take / "detail").glob("*.zst"))
    assert np.array_equal(raw, decode(take / "master.mov", TEST_W, TEST_H)[:, :, :, :3])
    # Exercise the generated Blood, including a change in which parts of
    # the subject lie behind the post. No re-reading the reference.
    source.unlink()
    (take / "master.mov").unlink()
    script = take / "film.blood"
    code = script.read_text()
    assert code.count("p.recolor(0, 0x2d76e3u32)") == 1
    code = code.replace(
        "p.recolor(0, 0x2d76e3u32)", "p.recolor(0, 0xf64a23u32)\n    p.adjust(0, -17.0, 6.0, 1.0)"
    )
    script.write_text(code)
    output = parent / "turn.mov"
    subprocess.run([REA, "film", take, "--edit", "-o", output], check=True, stdout=subprocess.DEVNULL)
    edited = decode(output, TEST_W, TEST_H)
    expected = np.stack(list(diagonal(rgb=WARM, dx=-17, dy=6)))
    assert np.array_equal(edited[:, :, :, :3], expected)
    assert (edited[:, :, :, 3] == 255).all()
    print(
        f"Rebuilt, moved and recolored the second shape from Blood. Checked {expected.size // 3} positions."
    )


def sampled_disc(parent, source):
    # Integer/half-integer phase changes must preserve geometry. Check the
    # portable timeline as a stand-alone edit with no master.
    take = parent / "discs"
    out = parent / "disc-editor"
    subprocess.run([REA, "decompose", source, "-o", take], stdout=subprocess.DEVNULL, check=True)
    project = json.loads((take / "scene.json").read_text())
    assert len(project["poses"]) == 96 and not project["plates"]
    for i, pose in enumerate(project["poses"]):
        s, post = pose["drawing"]["shapes"]
        assert (
            s["diameter"] == 46 and 2 * s["x"] + s["width"] == 81 + 5 * i and 2 * s["y"] + s["height"] == 181
        )
        assert post["kind"] == "rect" and post["x"] == 150 and post["width"] == 20
    assert not list((take / "detail").glob("*.zst"))
    subprocess.run([REA, "timeline", take, "-o", out], check=True, stdout=subprocess.DEVNULL)
    proof = json.loads((out / "proof.json").read_text())
    assert proof["matched_before_detail"] == 96 and proof["corrected_pixels"] == 0
    layer = out / "layers.json"
    document = json.loads(layer.read_text())
    ids = [
        key
        for key, item in document["media"].items()
        if isinstance(item, dict) and item.get("color") == "#0a64ff"
    ]
    assert len(ids) == 1
    document["media"][ids[0]]["color"] = "#d44126"
    layer.write_text(json.dumps(document))
    output = parent / "recolored.mov"
    subprocess.run([REA, "render", out, "--edit", "-o", output], check=True, stdout=subprocess.DEVNULL)
    draws = decode(output, 320, 180)
    assert len(draws) == 96
    y, x = np.ogrid[:180, :320]
    for i, frame in enumerate(draws):
        independent = np.full((180, 320, 4), 255, dtype=np.uint8)
        independent[(x - 40 - 2.5 * i) ** 2 + (y - 90) ** 2 <= 23**2, :3] = [212, 65, 38]
        independent[:, 150:170, :3] = 64
        assert np.array_equal(frame, independent), i
    print("The edited timeline matches all 5,529,600 pixel positions through the bar crossing")


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
    independent_case(Path(sys.argv[1]).parent)
    sampled_disc(Path(sys.argv[1]).parent, Path(sys.argv[2]).with_name("actor.mkv"))
