"""Versioned review and evidence exchange. Decisions never change the original take."""

import bisect
import html
import json
import tempfile
from pathlib import Path

from common import (
    TOOLS,
    Take,
    arguments,
    check,
    directory,
    inside,
    integer,
    load,
    native,
    run,
    save,
)
from performance import extract
from sound import tokens, validate_speech


def configure(p, cmd):
    arguments(p, review=True, output=cmd != "videomd")
    if cmd in ("review", "apply-review", "correct", "moments"):
        p.add_argument("--speech", type=Path, help="source-bound speech.json from rea asr PROJECT")
    if cmd == "videomd":
        p.add_argument("-o", "--output", type=Path)
        p.add_argument("--check", action="store_true", help="validate the existing or regenerated package")
    if cmd in ("correct", "apply-review"):
        p.add_argument("--by", default="editor")
    if cmd == "correct":
        p.add_argument("shot")
        p.add_argument("--set", action="append", required=True, metavar="FIELD=VALUE")
    if cmd == "apply-review":
        p.add_argument("answers", nargs="+", type=Path)
    if cmd == "review":
        p.add_argument("--workspace", type=Path)
        p.add_argument("--title")
        p.add_argument("--reader", choices=("text", "pictures", "video"))
    if cmd == "moments":
        p.add_argument("--pictures", action="store_true")


def safe_text(value, limit=512):
    check(
        isinstance(value, str)
        and len(value.encode()) <= limit
        and all(ord(c) >= 32 or c in "\r\n\t" for c in value),
        f"Expected text up to {limit} bytes",
    )
    return value.strip()


def speech_for(take, path):
    if not path:
        return {}
    doc = load(inside(path, "speech.json") if path.is_dir() else path)
    validate_speech(take, doc)
    lines = {sid: [] for sid in take.shots}
    starts = [s["start_ns"] for s in take.shots.values()]
    ids = list(take.shots)

    def owner(t):
        return ids[max(0, bisect.bisect_right(starts, t) - 1)]

    # Attribute a recognized word once, at its onset. A model segment can
    # span several cuts. Keep unaligned segments explicitly marked as such.
    sep = "" if doc["language"] in {"zh", "ja", "yue"} else " "
    grouped = [[] for _ in doc["segments"]]
    for word in doc["words"]:
        a, b = word["start_ns"], word["end_ns"]
        check(
            type(a) is int and type(b) is int and a <= b and (a == b) == word.get("anchor_only", False),
            "Invalid word timing",
        )
        segment = integer(word["segment"], 0, len(grouped) - 1, "word segment")
        grouped[segment].append(word["text"])
    unaligned = set()
    for i, (seg, parts) in enumerate(zip(doc["segments"], grouped)):
        if not parts or tokens(sep.join(parts)) != tokens(seg["text"]):
            unaligned.add(i)
            if seg["end_ns"] > 0 and seg["start_ns"] < take.times[-1]:
                lines[owner(seg["start_ns"])].append(dict(seg, kind="unaligned segment", segment=i))
    for word in doc["words"]:
        a, b = word["start_ns"], word["end_ns"]
        segment = word["segment"]
        if segment in unaligned or (b <= 0 and a < 0) or a >= take.times[-1]:
            continue
        items = lines[owner(a)]
        if (
            not items
            or items[-1]["segment"] != segment
            or items[-1]["speaker"] != word.get("speaker")
            or a - items[-1]["end_ns"] >= 240000000
        ):
            items.append(
                dict(
                    start_ns=a,
                    end_ns=b,
                    segment=segment,
                    words=[],
                    speaker=word.get("speaker"),
                    kind="speech estimate",
                    text="",
                )
            )
        row = items[-1]
        row["words"].append(
            dict(
                start_ns=a,
                end_ns=b,
                text=word["text"],
                probability=word.get("probability"),
                check_script=word.get("check_script") is True,
                anchor_only=a == b,
                frame=max(0, bisect.bisect_right(take.times, a) - 1),
            )
        )
        row["end_ns"] = max(row["end_ns"], b)
        row["text"] = (row["text"] + sep + word["text"]).strip()
        row["anchors"] = row.get("anchors", 0) + int(a == b)
        if word.get("check_script") is True:
            row.setdefault("check_script", []).append(word["text"])
    for pause in doc["pauses"]:
        a, b = pause["start_ns"], pause["end_ns"]
        if b > 0 and a < take.times[-1]:
            lines[owner(a)].append(dict(start_ns=a, end_ns=b, kind="speech gap", duration_ns=b - max(a, 0)))
    return lines


def citations(take, shot, speech):
    # Native events use the same clock, shot boundaries and revisions in
    # both the standalone executable and optional speech/PDF work.
    marks = [{k: v for k, v in event.items() if v is not None} for event in shot["events"]]
    for cue in speech.get(shot["id"], []):
        if (cue["end_ns"] <= shot["start_ns"] and cue["start_ns"] < shot["start_ns"]) or cue[
            "start_ns"
        ] >= shot["end_ns"]:
            continue
        t = max(shot["start_ns"], cue["start_ns"])
        evidence = {
            k: cue[k]
            for k in ("kind", "text", "words", "speaker", "duration_ns", "anchors", "check_script")
            if k in cue
        }
        if cue.get("check_script"):
            words = [w for w in cue["words"] if w["check_script"]]
            labels = [f"“{w['text'].rstrip('.,!?')}” (F{w['frame']})" for w in words]
            evidence["script_note"] = "Check " + ", ".join(labels) + " against the script."
        marks.append(
            dict(
                **evidence,
                frame=bisect.bisect_right(take.times, t) - 1,
                time_ns=t,
                end_ns=min(shot["end_ns"], cue["end_ns"]),
                continues=cue["end_ns"] > shot["end_ns"],
            )
        )
    return sorted(marks, key=lambda row: row["time_ns"])


def questions(take):
    if not hasattr(take, "_questions"):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch) / "brief"
            native("review", take.root, *take.review_flags, "--reader", "text", "-o", root)
            take._questions = load(root / "review_tasks.json")
    return take._questions


def tasks(take, speech):
    for shot in questions(take)["tasks"]:
        yield {**shot, "events": citations(take, shot, speech)}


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


def page(take, out, args, speech, extras):
    rows = list(tasks(take, speech))
    for j, row in enumerate(rows, 1):
        row["extras"] = extras[row["id"]]
        row["pictures"] = [f"frames/{j}-{key}.png" for key in ("first", "key", "last")]
    payload = dict(questions(take), tasks=rows, reader="pictures", title=args.title or "Shot review")
    illustrated(out, payload)
    save(
        out / "review_answers.json",
        take.record(answers=[dict(id=s["id"], revision=s["revision"], changes={}) for s in rows]),
    )
    return {"shots": len(rows), "reader": "pictures", "reviews": len(take.history)}


def moments(take, args):
    speech = speech_for(take, args.speech)
    rows = []
    pictures = set()
    for shot in tasks(take, speech):
        sid = shot["id"]
        decisions = shot["decisions"]
        events = shot["events"]
        pictures.update(event["frame"] for event in events)
        for event in events:
            if event["kind"] == "visual change":
                pictures.update((event["before"], event["after"]))
        rows.append(
            dict(
                id=sid,
                title=decisions.get("label"),
                role=decisions.get("role", shot["role_hint"]),
                interpretation="reviewed" if "role" in decisions else "candidate",
                action=decisions.get("action"),
                events=events,
            )
        )
    with directory(args.output) as out:
        save(out / "moments.json", take.record(shots=rows))
        if args.pictures:
            extract(take.master(), out / "frames", pictures, edge=640)
        lines = [
            "# Story review",
            "",
            "Times use the take clock. Structural hints need editorial review.",
            "",
        ]
        for row in rows:
            lines.append(
                f"## {row['id']} · {html.escape(row['title'] or row['role'])} ({row['interpretation']})\n"
            )
            if row["action"]:
                lines.append(html.escape(row["action"]) + "\n")
            for event in row["events"]:
                label = f"F{event['frame']} · {event['time_ns'] / 1e9:.3f}s"
                if args.pictures:
                    label = f"[{label}](frames/f{event['frame']}.png)"
                value = event.get("text", event.get("action", ""))
                if event.get("anchors"):
                    value += f" · {event['anchors']} word(s) with onset only"
                if event.get("check_script"):
                    value += " · " + event["script_note"]
                if "duration_ns" in event:
                    value = f"{event['duration_ns'] / 1e9:.3f}s"
                lines.append(f"- {label} · {event['kind']} {html.escape(value)}")
            lines.append("")
        (out / "moments.md").write_text("\n".join(lines))
    return {"events": sum(len(s["events"]) for s in rows), "frames": len(pictures) if args.pictures else 0}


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
    take = Take(args.take, getattr(args, "reviewed", None))
    if command == "moments":
        return moments(take, args)
    with directory(args.output) as out:
        if command == "videomd":
            write_index(take, out)
            return check_book(out)
        speech = speech_for(take, args.speech)
        flags = [*take.review_flags]
        if command == "review":
            if args.title is not None:
                flags += ["--title", args.title]
            if args.reader:
                flags += ["--reader", args.reader]
            if args.workspace:
                flags += ["--workspace", args.workspace]
        else:
            flags += ["--by", args.by]
            if command == "correct":
                flags.append(args.shot)
                for entry in args.set:
                    flags.extend(["--set", entry])
            else:
                flags.extend(args.answers)
        with tempfile.TemporaryDirectory(dir=out) as scratch:
            folder = Path(scratch) / "review"
            result = native(command, take.root, *flags, "-o", folder)
            move_book(folder, out)
        payload = load(out / "review_tasks.json")
        for row in payload["tasks"]:
            row["events"] = citations(take, row, speech)
        illustrated(out, payload)
        if command != "review":
            result.update(check_book(out))
        return result
