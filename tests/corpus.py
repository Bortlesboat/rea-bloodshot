"""Build controlled signals for the independent benchmark and other detectors."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "target/native/host/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
NOAA = "e25df6d8186b8f332c134e981ae00a08746964f31edf9b422318a654625c4cbe"
W, H = 480, 270


def encoded(path, frames, rate=24, size=(W, H)):
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-n",
            "-f",
            "rawvideo",
            "-video_size",
            f"{size[0]}x{size[1]}",
            "-pixel_format",
            "rgb24",
            "-framerate",
            str(rate),
            "-i",
            "pipe:0",
            "-threads:v",
            "1",
            "-fflags",
            "+bitexact",
            "-flags:v",
            "+bitexact",
            "-c:v",
            "ffv1",
            "-pix_fmt",
            "bgr0",
            path,
        ],
        stdin=subprocess.PIPE,
    ) as writer:
        for image in frames:
            assert image.size == size
            writer.stdin.write(image.convert("RGB").tobytes())
        writer.stdin.close()
        if writer.wait():
            sys.exit("Could not encode test signal")


def scroll():
    # Content slides under a stationary toolbar. There are no edits.
    page = Image.new("RGB", (W, 520), "#f1f5fc")
    ink = ImageDraw.Draw(page)
    for i in range(14):
        y = 10 + i * 36
        ink.rounded_rectangle((16, y, 460, y + 32), 6, fill="white")
        ink.text(
            (29, y + 4),
            f"Chapter {i + 1:02}     /     Practice set",
            font=ImageFont.truetype(FONT, 15),
            fill="#11203b",
        )
        ink.rectangle((300, y + 12, 442, y + 18), fill="#ccd8ed")
        ink.rectangle((300, y + 12, 305 + (i * 37) % 137, y + 18), fill="#1743bd")
    for i in range(120):
        image = page.crop((0, 2 * i, W, H + 2 * i))
        top = ImageDraw.Draw(image)
        top.rectangle((0, 0, W, 39), fill="#182c51")
        top.text((22, 6), "Library", font=ImageFont.truetype(FONT, 18), fill="white")
        yield image


def camera():
    # One integer pan with a direction reversal. The whole field stays in focus.
    y, x = np.ogrid[:H, : W + 192]
    field = np.empty((H, W + 192, 3), dtype=np.uint8)
    field[..., 0] = (x // 9 * 17 + y // 45 * 73) % 256
    field[..., 1] = (x * 5 + y * 3) % 256
    field[..., 2] = (y // 28 * 22 + x // 50 * 127) % 256
    for i in range(120):
        origin = (60 - abs(i - 60)) * 3
        yield Image.fromarray(field[:, origin : origin + W])


def composited():
    # Continuous camera plus a translucent moving subject, two fixed occluders
    # and a type strip. The two real switches are unrelated to the actor.
    for i, plate in enumerate(camera()):
        if 40 <= i < 80:
            plate = Image.fromarray(255 - np.asarray(plate))
        overlay = Image.new("RGBA", plate.size)
        layer = ImageDraw.Draw(overlay)
        x = 36 + int(i * 3.4)
        layer.ellipse((x - 29, 72, x + 29, 130), fill=(255, 249, 120, 204))
        img = Image.alpha_composite(plate.convert("RGBA"), overlay).convert("RGB")
        occlusion = ImageDraw.Draw(img)
        for x in (133, 304):
            occlusion.rectangle((x, 16, x + 15, 219), fill="#1a2948")
        occlusion.rectangle((0, 218, W, H), fill="#101421")
        occlusion.text(
            (16, 227), "Two posts     /     One path", fill="white", font=ImageFont.truetype(FONT, 19)
        )
        yield img


def titles():
    for index, (bg, fg, text) in enumerate(
        [
            ("#142342", "#ffffff", "What changes?"),
            ("#ffe184", "#121a23", "Look again."),
            ("#0d493e", "#fafbfd", "Keep the word."),
            ("#f1effc", "#16002b", "Now recall it."),
        ]
    ):
        frame = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(frame)
        for k in range(5):
            d.text(
                (22, 12 + 24 * k),
                f"{index + 1}.{k + 1}     /    Read the next line",
                font=ImageFont.truetype(FONT, 15),
                fill=fg,
            )
        d.text((20, 168), text, font=ImageFont.truetype(FONT, 39), fill=fg)
        for _ in range(30):
            yield frame


def chart(path, source):
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-n",
            "-f",
            "lavfi",
            "-i",
            source,
            "-pix_fmt",
            "yuv420p",
            "-threads:v",
            "1",
            "-fflags",
            "+bitexact",
            "-flags:v",
            "+bitexact",
            "-c:v",
            "ffv1",
            path,
        ],
        check=True,
    )


def actors():
    # The path remains defined while the bar hides the center of the disc.
    y, x = np.ogrid[:180, :320]
    for i in range(96):
        frame = np.full((180, 320, 3), 255, dtype=np.uint8)
        frame[(x - 40 - 2.5 * i) ** 2 + (y - 90) ** 2 <= 23**2] = (10, 100, 255)
        frame[:, 150:170] = 64
        yield Image.fromarray(frame)


def small_fixtures(case, cases):
    chart(
        case("ref", "stills", 96, [24, 48, 72], "fixtures"),
        "color=white:s=320x180:r=24:d=4,"
        "drawbox=x=30:y=40:w=60:h=55:c=blue:t=fill:enable='lt(n,24)',"
        "drawbox=x=230:y=40:w=60:h=55:c=red:t=fill:enable='between(n,24,47)',"
        "drawbox=c=black:t=fill:enable='between(n,48,71)',drawbox=c=green:t=fill:enable='gte(n,72)'",
    )
    cases[-1]["truth"].update(
        min_base_exact=96,
        categories=[dict(frame=i, field="medium_hint", value="still") for i in range(0, 96, 24)],
    )
    encoded(case("actor", "occlusion", 96, [], "fixtures"), actors(), size=(320, 180))
    cases[-1]["truth"].update(
        categories=[dict(frame=0, field="medium_hint", value="flat graphics")],
        tracks=[
            dict(
                kind="circle",
                ink="0a64ff",
                tolerance_px=2.0,
                samples=[dict(frame=i, cx=40.5 + 2.5 * i, cy=90.5) for i in range(96)],
            ),
            dict(kind="rect", ink="404040", samples=[dict(frame=i, cx=160, cy=90) for i in range(96)]),
        ],
    )
    chart(case("motion", "moving-texture", 96, [], "fixtures"), "testsrc2=s=320x180:r=24:d=4")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-o", "--output", type=Path, required=True)
    p.add_argument("--live", type=Path, help="local copy described in docs/verification.md")
    args = p.parse_args()
    if args.live and hashlib.sha256(args.live.read_bytes()).hexdigest() != NOAA:
        sys.exit("Wrong live-action input")
    out = args.output
    out.mkdir(parents=True)
    cases = []

    def case(name, kind, frames, cuts, source="signals"):
        file = name + ".mkv"
        cases.append(
            dict(
                id=name,
                source=file,
                split="heldout" if source == "NOAA" else "development",
                creator=source,
                template=name,
                family=kind,
                truth=dict(frames=frames, cuts=cuts),
            )
        )
        if name in ("scroll", "pan", "cards", "layers", "actor"):
            cases[-1]["truth"]["min_base_exact"] = frames
        return out / file

    encoded(case("scroll", "screen", 120, []), scroll())
    encoded(case("pan", "camera", 120, []), camera())
    encoded(case("layers", "composite", 120, [40, 80]), composited())
    encoded(case("cards", "typography", 120, [30, 60, 90]), titles())
    if args.live:
        # Exclude the dissolve at the end. For a second case replace the
        # middle four seconds with a held title card at known indices.
        frames = subprocess.check_output(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-xerror",
                "-filter_threads",
                "1",
                "-protocol_whitelist",
                "file",
                "-i",
                args.live,
                "-an",
                "-vf",
                f"scale={W}:{H}:flags=lanczos",
                "-frames:v",
                "240",
                "-fps_mode",
                "passthrough",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ]
        )
        assert len(frames) == 240 * W * H * 3
        live = [
            Image.frombytes("RGB", (W, H), frames[i : i + W * H * 3])
            for i in range(0, len(frames), W * H * 3)
        ]
        encoded(case("fish", "camera-footage", 240, [], "NOAA"), live, "24000/1001")
        slate = Image.new("RGB", (W, H), "#10244d")
        ImageDraw.Draw(slate).text(
            (20, 104), "What did you see?", font=ImageFont.truetype(FONT, 36), fill="white"
        )
        encoded(
            case("insert", "live-with-insert", 240, [72, 168], "NOAA"),
            live[:72] + [slate] * 96 + live[168:],
            "24000/1001",
        )
    small_fixtures(case, cases)
    (out / "cases.json").write_text(json.dumps(dict(version=1, cases=cases), indent=2) + "\n")
    print(out / "cases.json")


if __name__ == "__main__":
    main()
