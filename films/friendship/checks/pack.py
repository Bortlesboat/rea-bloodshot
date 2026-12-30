"""Build a self-contained screening folder with a locally playable film and receipt tables."""
import argparse
import csv
import hashlib
import html
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
report = runpy.run_path(str(HERE / "results.py"))
read = report["read"]
fixed = report["fixed"]
facts = report["facts"]
need = facts["require"]
starts = [0, 90, 450, 735, 885, 1125, 1230, 1350, 1470, 1590, 2356, 2506, 2566]
labels = ["The jump", "Two Rex sessions", "Automatic renders", "Import and memory", "Time and accuracy",
          "The missed jump", "Inside the rig", "Rea Video solo", "Bloodshot solo", "Full comparison",
          "Motion results", "Closing mark"]


def sha(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def captions(text=None, frames=2566, count=34):
    bodies = (text or (HERE.parent / "effects.en.srt").read_text()).strip().split("\n\n")
    output = []
    end = 0
    for expected, text in enumerate(bodies, 1):
        number, timing, description = text.splitlines()
        need(int(number) == expected and re.fullmatch(r"\[[\w ,.\-]+\]", description), "invalid caption")

        def seconds(value):
            mm, ss, ms = re.fullmatch(r"00:(\d{2}):(\d{2}),(\d{3})", value).groups()
            return int(mm)*60 + int(ss) + int(ms)/1000

        start, stop = map(seconds, timing.split(" --> "))
        need(end <= start < stop <= frames/30, "caption overlap or out of bounds")
        output.append([start, stop, description])
        end = stop
    need(len(output) == count, "missing sound cues")
    return output


def index(records, full=None):
    if full:
        plan = full["CUTS"]
        cues = captions(full["captions"](), plan[-1], 55)
        takes = [plan[j] for j in full["TAKES"]]
        headings = labels[:7] + ["First projector", "Rea Video", "Second projector", "Rea for Bloodshot",
                                  "Both projectors", "Side by side"] + labels[-2:]
        hint = ("The full takes start at 0:47.13 and 1:14.80. Choose a view to compare the same frame. "
                "Use the slider to pause on a pose or open the inspector to see the reference.")
    else:
        plan, cues, takes, headings = starts, captions(), [], labels
        hint = ("The full side-by-side starts at 0:53. The inspection page opens on the jump. "
                "Drag the divider, switch between the automatic and hand-keyed versions, or follow the lamp at 3×.")
    info = facts["facts"](records)
    film = read(records / "film.json")
    ab = [film[s] for s in report["SIDES"]]
    need(info["original"] == 71 and info["keyed"] == [71, 71], "unexpected movement counts")
    jump = read(records / "jump.json")
    source = [n[1] * 400 >= 864*1440 for n in jump["source"]["changed_pixels"]]
    for side in report["SIDES"]:
        need([n[1] * 400 >= 864*1440 for n in jump["directed_" + side]["changed_pixels"]] == source,
             "change positions do not match")
    chapters = []
    for i, name in zip(plan[:-1], headings, strict=True):
        mm, ss = divmod(i/30, 60)
        clock = f"{int(mm):02d}:{ss:05.2f}".rstrip("0").rstrip(".")
        chapters.append(f'<a data-frame="{i}" href="Premiere.mp4#t={i/30:.6f}"><time>{clock}</time>{name}</a>')

    def table(name, entries):
        lines = [f'<table aria-label="{name}"><thead><tr><th scope="col">{name}</th>' +
                 ''.join(f'<th scope="col">{s}</th>' for s in report["NAMES"]) + '</tr></thead><tbody>']
        for title, values in entries:
            lines.append(f'<tr><th scope="row">{html.escape(title)}</th>' +
                         ''.join(f'<td>{html.escape(v)}</td>' for v in values) + '</tr>')
        return ''.join(lines) + '</tbody></table>'

    automatic = table("Automatic", [
        ("Median total", [fixed(d["median_s"])+" s" for d in ab]),
        ("Import", [fixed(x)+" s" for x in info["stage_s"]]),
        ("Render", [fixed(x)+" s" for x in info["draw_s"]]),
        ("Peak RSS", [fixed(x)+" GiB" for x in info["peak"]]),
        ("MAE", [f"{d['mae']:.4f}" for d in ab]),
        ("SSIM", [f"{d['ssim']:.4f}" for d in ab])])
    def crop(role):
        return [format(sum(jump[f"{role}_{side}"]["sum_abs_luma_difference"])/(864*1440*90), ".4f")
                for side in report["SIDES"]]

    directed = table("Jump", [
        ("Automatic", [f"{x} / 89" for x in info["automatic"]]),
        ("Hand-keyed", [f"{x} / 89" for x in info["keyed"]]),
        ("Auto crop Y MAE", crop("automatic")),
        ("Keyed crop Y MAE", crop("directed")),
        ("Directed MAE", [f"{x:.4f}" for x in info["error"]]),
        ("Directed SSIM", [f"{x:.4f}" for x in info["similarity"]])])
    trials = table("Run", [(str(i+1), [fixed(d["times"][i]) + " s" for d in ab]) for i in range(4)])
    misses = [read(records / f"directed-{s}.json")["worst_frame"] for s in report["SIDES"]]
    split = takes[-1] if full else starts[-4]
    targets = [(231, "Jump")] + [(n, "Largest error") for n in sorted(set(misses))] + [(720, "Afterglow")]
    moments = ''.join(
        f'<a href="Premiere.mp4#t={(split+n+.5)/30:.6f}" data-seek="{split+n}">{n} · {title}</a>'
        for n, title in targets)
    page = (HERE / "screening.html").read_text()
    for key, value in [("CHAPTERS", ''.join(chapters)), ("AUTOMATIC", automatic), ("DIRECTED", directed),
                       ("TRIALS", trials), ("MOMENTS", moments), ("LAST", fixed(ab[0]["times"][-1])),
                       ("CUES", json.dumps(cues, ensure_ascii=True)), ("TAKES", json.dumps(takes)),
                       ("LENGTH", "02:15" if full else "01:25.53"), ("HINT", html.escape(hint))]:
        token = "@@" + key + "@@"
        need(page.count(token) == 1, "missing table")
        page = page.replace(token, value)
    need("@@" not in page, "unexpanded field")
    return page


def store(directory, output):
    names = sorted(d.name for d in directory.iterdir())
    checks = "".join(f"{sha(directory/file)}  {file}\n" for file in names)
    (directory / "SHA256SUMS.txt").write_text(checks)
    names.append("SHA256SUMS.txt")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        path = Path(tmp) / "Review.zip"
        with zipfile.ZipFile(path, "x", compresslevel=5) as package:
            for name in names:
                kind = zipfile.ZIP_STORED if name.endswith((".mp4", ".png")) else zipfile.ZIP_DEFLATED
                package.write(directory / name, "Two Renders/" + name, compress_type=kind)
        with zipfile.ZipFile(path) as package:
            need(package.namelist() == ["Two Renders/" + name for name in names], "missing file")
            for name in names:
                with package.open("Two Renders/" + name) as item:
                    need(hashlib.file_digest(item, "sha256").hexdigest() == sha(directory / name), "bad file")
        output.hardlink_to(path)
    print(output.name, output.stat().st_size, sha(output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("show", "viewer", "movie", "cover", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--board", type=Path, help="optional five-picture 4K result card")
    parser.add_argument("--cinema", action="store_true", help="use the chaptered 135 s 1080p cut")
    a = parser.parse_args()
    full = runpy.run_path(str(HERE / "cinema.py")) if a.cinema else None
    records = a.show / "records"
    need(read(a.show / "plan.json") == starts and not a.output.exists(), "bad chapter plan or output")
    need(read(a.show / "measurements.json") == facts["facts"](records), "scoreboard drift")
    signature = b"\x89PNG\r\n\x1a\n"
    def check_picture(path):
        with path.open("rb") as stream:
            info = stream.read(24)
            need(info[:8] == signature and info[12:16] == b"IHDR" and
                 int.from_bytes(info[16:20], "big") == 3840 and
                 int.from_bytes(info[20:24], "big") == 2160, "expected a 4K PNG")

    check_picture(a.cover)
    movie = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
                                                "-show_streams", "-of", "json", a.movie]))
    if full:
        need(full["verify"](a.movie)["width"] == 1920, "expected the 1080p cinema cut")
    else:
        need(len(movie["streams"]) == 2, "unexpected tracks")
    v, s = movie["streams"][:2]
    frames = full["CUTS"][-1] if full else starts[-1]
    need(v["codec_name"] == "h264" and v["nb_frames"] == str(frames) and v["width"] == 1920 and
         v["height"] == 1080 and v["avg_frame_rate"] == "30/1" and s["codec_name"] == "aac"
         and s["duration_ts"] == frames*1600 and s["sample_rate"] == "48000", "expected a complete 1080p show")
    with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
        folder = Path(tmp)
        page = index(records, full)
        if a.board:
            check_picture(a.board)
            shutil.copyfile(a.board, folder / "Results.png")
            page = page.replace('<a href="Method.txt">', '<a href="Results.png">4K scorecard</a><a href="Method.txt">')
        (folder / "Index.html").write_text(page)
        method = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", report["report"](records))
        method = method.partition("The run receipts")[0].replace("**", "").replace("`", "")
        method = re.sub(r"^#{1,3} ", "", method, flags=re.M)
        (folder / "Method.txt").write_text(method.strip() + "\n")
        for name in ("Friendship-Day-Frame-Review.html", "Friendship-Day-Frames.csv"):
            shutil.copyfile(a.viewer / name, folder / name)
        with (folder / "Friendship-Day-Frames.csv").open() as src:
            rows = list(csv.DictReader(src))
            need(len(rows) == 766 and all(len(row) == 18 and row["frame"] == str(i)
                                               and row["seconds"] == f"{i / 30:.9f}" for i, row in enumerate(rows)),
                 "CSV clock")
            for key, prefix in [("automatic", ""), ("directed", "directed-")]:
                for side in report["SIDES"]:
                    scores = read(records / (prefix + side + "-frames.json"))
                    for row, score in zip(rows, scores, strict=True):
                        for field in ["mae", "ssim_yuv", "max_error", "changed_pixels"]:
                            need(row[f"{key}_{side}_{field}"] == str(score[field]), "bad CSV value")
        shutil.copyfile(a.movie, folder / "Premiere.mp4")
        subtitles = full["captions"]() if full else (HERE.parent / "effects.en.srt").read_text()
        (folder / "Premiere.en.srt").write_text(subtitles)
        shutil.copyfile(a.cover, folder / "Cover.png")
        (folder / "Read me.txt").write_text(
            "Extract the entire folder, then open Index.html in a desktop browser.\n"
            "Select a chapter to start the film there. Open Premiere.mp4 directly to watch the whole edit.\n"
            "Enable English captions in the player for sound descriptions. There is no dialogue.\n"
            + ("Choose a view beneath the player to switch between full takes and the split on the same frame.\n"
               if full else "") +
            "Use the frame inspector to switch between automatic and hand-keyed films.\n"
            "Compare against the reference, drag the divider, and step with the left and right arrow keys.\n"
            "The CSV contains scores computed at 4K. The interactive previews are smaller.\n"
            "This private review package requires no server or network connection.\n")
        store(folder, a.output)


if __name__ == "__main__":
    main()
