"""Local VideoMD validation and optional additions to a native review book."""

import json
import tempfile
from pathlib import Path

from common import TOOLS, Take, arguments, check, directory, inside, integer, load, native, run, save


def configure(p, cmd):
    arguments(p, review=True, output=False)
    p.add_argument("-o", "--output", type=Path)
    p.add_argument("--check", action="store_true", help="validate the existing or regenerated package")


def questions(take, speech):
    flags = ["--speech", speech] if speech else []
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch) / "brief"
        native("review", take.root, *take.review_flags, "--reader", "text", *flags, "-o", root)
        return load(root / "review_tasks.json")


def move_book(folder, out):
    for item in folder.iterdir():
        check(not (out / item.name).exists(), f"Conflicting book entry {item.name}")
        item.rename(out / item.name)


def write_index(take, out):
    with tempfile.TemporaryDirectory(dir=out) as scratch:
        native("videomd", take.root, *take.review_flags, "-o", Path(scratch) / "book")
        move_book(Path(scratch) / "book", out)


def check_book(out):
    run(TOOLS / "videomd", "check", out.resolve())
    inventories = [name for name in ("production.json", "survey.json") if (out / name).exists()]
    check(len(inventories) == 1, "Expected one production or survey index")
    data = load(inside(out, inventories[0]))
    if inventories[0] == "survey.json":
        inside(out, "notebook.html")
        if data["audio"] == "included":
            inside(out, "audio.wav")
    rows = load(inside(out, "review.json"))
    check(data["source_sha256"] == rows["source_sha256"], "Review for the wrong source")
    check(len(rows["shots"]) == len(data["shots"]), "Review shot count differs")
    previous = 0
    for j, (shot, mark) in enumerate(zip(data["shots"], rows["shots"]), 1):
        check(shot["key"] == mark["key"] and shot["start"] == mark["start"], "Wrong index key")
        check(shot["start"] == previous and shot["id"] == f"s{previous}", "Wrong shot boundary or ID")
        previous = integer(shot["end"], previous + 1, data["frames"], "exclusive end")
        integer(shot["key"], shot["start"], previous - 1, "key frame")
        for suffix in ("first", "key", "last"):
            inside(out, f"frames/{j}-{suffix}.png")
        inside(out, f"video/shots/{j:02d}.md")
    check(previous == data["frames"], "Last shot does not reach the end of the source")
    return {"conforms": True, "shots": len(data["shots"]), "validator": "videomd 1.2.0"}


def json_script(value):
    # Data stays inert even if OCR or a caption contains HTML delimiters.
    return (
        json.dumps(value, ensure_ascii=True, allow_nan=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def illustrated(out, payload):
    save(out / "review_tasks.json", payload)
    data = (Path(__file__).parent / "review.html").read_text()
    (out / "report.html").write_text(
        data.replace("@@STILLS@@", "[]").replace("@@PAYLOAD@@", json_script(payload))
    )


def page(take, out, args, book, extras):
    rows = book["tasks"]
    for j, row in enumerate(rows, 1):
        row["extras"] = extras[row["id"]]
        row["pictures"] = [f"frames/{j}-{key}.png" for key in ("first", "key", "last")]
    payload = dict(book, reader="pictures", title=args.title or "Shot review")
    illustrated(out, payload)
    save(
        out / "review_answers.json",
        take.record(answers=[dict(id=s["id"], revision=s["revision"], changes={}) for s in rows]),
    )
    return {"shots": len(rows), "reader": "pictures", "reviews": len(take.history)}


def moments(take, args):
    flags = ["--speech", args.speech] if args.speech else []
    if args.pictures:
        flags.append("--pictures")
    return native("moments", take.root, *take.review_flags, *flags, "-o", args.output)


def print_book(take, args):
    flags = ["--title", args.title, "--dpi", str(args.dpi)]
    if args.font:
        flags.extend(["--font", args.font])
    if args.speech:
        flags.extend(["--speech", args.speech])
    return native("pdf", take.root, *take.review_flags, *flags, "-o", args.output)


def execute(command, args):
    if command == "videomd" and not args.output:
        check(args.check and not args.reviewed, "Choose --check or regenerate with -o DIRECTORY")
        return check_book(args.take)
    with directory(args.output) as out:
        write_index(Take(args.take, args.reviewed), out)
        return check_book(out)
