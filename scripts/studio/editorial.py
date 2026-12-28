"""Versioned review and evidence exchange. Decisions never change the original take."""

import bisect
import html
import json
import re
import shutil
import tempfile
from pathlib import Path

from common import (
    ROOT,
    TOOLS,
    Take,
    arguments,
    check,
    digest,
    directory,
    inside,
    integer,
    load,
    local,
    native,
    probe,
    run,
    save,
    sha,
    single,
)
from performance import extract
from sound import tokens, validate_speech

TEXT = (
    "label",
    "role",
    "action",
    "spoken",
    "pose",
    "gaze",
    "contact",
    "occlusion",
    "camera",
    "transition",
    "medium",
    "origin",
    "alternative",
    "reason",
    "note",
)
ROUTES = ("shapes", "layers", "tracked plate", "plate", "Baku", "typography", "manual")
CERTAINTY = ("unknown", "possible", "likely", "confirmed")
FIELDS = (*TEXT, "key", "cast", "route", "certainty", "moments")
PREFERENCES = {
    "reader": ("text", "pictures", "video"),
    "route": ROUTES,
    "sound": ("silent", "included"),
    "captions": ("sidecar", "burn"),
    "reviewer": (),
    "note": (),
}


def configure(p, cmd):
    if cmd == "prefs":
        p.add_argument("--workspace", type=Path, required=True, help="private production workspace")
        p.add_argument("key", choices=tuple(PREFERENCES), nargs="?")
        p.add_argument("value", nargs="?")
        p.add_argument("--unset", action="store_true")
    elif cmd == "sight":
        p.add_argument("-o", "--output", required=True, type=Path)
        p.add_argument("--test", type=Path, help="score a challenge created earlier")
        p.add_argument("--order", help="visual sequence, e.g. circle,square,line")
        p.add_argument("--beeps", type=int)
    elif cmd == "provenance":
        p.add_argument("source", type=Path)
        p.add_argument("-o", "--output", type=Path)
    else:
        arguments(p, review=cmd != "clean-paths", output=cmd not in ("videomd", "memory"))
        if cmd in ("review", "apply-review", "correct", "moments", "pdf"):
            p.add_argument("--speech", type=Path, help="source-bound speech.json from rea asr PROJECT")
        if cmd in ("videomd", "memory"):
            p.add_argument("-o", "--output", type=Path)
        if cmd == "videomd":
            p.add_argument(
                "--check", action="store_true", help="validate the existing or regenerated package"
            )
        if cmd in ("correct", "apply-review"):
            p.add_argument("--by", default="editor")
        if cmd == "correct":
            p.add_argument("shot")
            p.add_argument("--set", action="append", required=True, metavar="FIELD=VALUE")
        if cmd == "apply-review":
            p.add_argument("answers", nargs="+", type=Path)
        if cmd == "review":
            p.add_argument("--workspace", type=Path)
            p.add_argument("--reader", choices=PREFERENCES["reader"])
        if cmd == "pdf":
            p.add_argument("--title", default="Shot review", help="short title for the printed book")
            p.add_argument("--font", type=Path, help="optional local fallback font for additional scripts")
            p.add_argument(
                "--dpi", type=int, default=192, help="maximum embedded picture resolution, 72 to 600 dpi"
            )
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


def validate_changes(shot, changes):
    check(isinstance(changes, dict) and changes.keys() <= set(FIELDS), "Unknown decision field")
    for field, value in changes.items():
        if field == "key":
            integer(value, shot["start"], shot["end"] - 1, "key frame")
        elif field == "cast":
            tracks = {t["id"] for t in shot["tracks"]}
            check(isinstance(value, dict) and value.keys() <= tracks, "Cast references another shot")
            for name in value.values():
                check(safe_text(name, 128), "Use a nonempty cast name")
        elif field == "moments":
            check(isinstance(value, list), "Expected a list of editorial moments")
            for m in value:
                check(
                    type(m) is dict and set(m) == {"frame", "action"} and safe_text(m["action"]),
                    "Moments need a frame and action",
                )
                integer(m["frame"], shot["start"], shot["end"] - 1, "moment")
        elif field == "certainty":
            check(value in CERTAINTY, "Invalid certainty")
        elif field == "route":
            check(value in ROUTES, "Invalid reconstruction route")
        else:
            safe_text(value, 4096 if field == "note" else 512)


def revision(take, sid):
    s = take.shot(sid)
    return digest([take.ids, s, [take.b["cues"][k] for k in s["captions"]], take.decisions.get(sid, {})])


def record_change(take, item, by):
    sid, expected, changes = item["id"], item["revision"], item["changes"]
    shot = take.shot(sid)
    check(expected == revision(take, sid), f"Stale review for {sid}. Reload the latest reviewed package")
    validate_changes(shot, changes)
    check(safe_text(by, 128), "Name this review")
    if not changes:
        return
    prior = take.decisions.get(sid, {})
    merged = prior | changes
    if merged != prior:
        take.decisions[sid] = merged
        take.history.append(
            {"id": sid, "revision": expected, "changes": changes, "by": by, "after": revision(take, sid)}
        )


def import_decisions(take, path):
    path = Path(path)
    doc = load(inside(path, "decisions.json") if path.is_dir() else path)
    take.validate(doc)
    for item in doc["history"]:
        record_change(take, item, item["by"])
    check(
        doc["history"] == take.history and doc["decisions"] == take.decisions,
        "Review history does not reproduce those decisions. Use apply-review for new edits",
    )


def apply(take, args, command):
    if command == "correct":
        row = {}
        for item in args.set:
            field, sep, value = item.partition("=")
            check(sep and field in FIELDS and field not in row, f"Invalid or duplicate field {field!r}")
            row[field] = json.loads(value) if field in ("cast", "moments", "key") else value
        record_change(take, dict(id=args.shot, revision=revision(take, args.shot), changes=row), args.by)
        return
    merged = {}
    for filename in args.answers:
        doc = load(filename)
        take.validate(doc)
        check(set(doc) == {"version", "source_sha256", "clock_sha256", "answers"}, "Unexpected answer fields")
        for item in doc["answers"]:
            check(set(item) == {"id", "revision", "changes"}, "Expected shot ID, revision and changes")
            sid = item["id"]
            take.shot(sid)
            if not item["changes"]:
                continue
            check(item["revision"] == revision(take, sid), f"Stale review for {sid}")
            validate_changes(take.shot(sid), item["changes"])
            fields = merged.setdefault(sid, {})
            for key, value in item["changes"].items():
                check(key not in fields or fields[key] == value, f"Conflicting reviews of {sid} / {key}")
                fields[key] = value
    check(merged, "No decisions in the submitted answers")
    for sid, changes in merged.items():
        record_change(take, dict(id=sid, revision=revision(take, sid), changes=changes), args.by)


def read_prefs(path):
    if not path:
        return {}
    file = Path(path).resolve() / "preferences.json"
    if not file.exists():
        return {}
    check(not file.is_symlink(), "Preferences must be local to this workspace")
    doc = load(file)
    check(doc.get("version") == 1 and set(doc["preferences"]) <= PREFERENCES.keys(), "Invalid preferences")
    for key, value in doc["preferences"].items():
        check(
            safe_text(value) and (not PREFERENCES[key] or value in PREFERENCES[key]), f"Bad setting for {key}"
        )
    return doc["preferences"]


def preferences(args):
    import fcntl

    root = args.workspace.resolve()
    root.mkdir(parents=True, exist_ok=True)
    check(args.key or not args.unset, "--unset requires a key")
    if args.value is None and not args.unset:
        values = read_prefs(root)
        return {args.key: values.get(args.key)} if args.key else values
    check(args.key and (not args.unset or args.value is None), "Use KEY VALUE or KEY --unset")
    with (root / ".preferences.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        values = read_prefs(root)
        if args.unset:
            values.pop(args.key, None)
        else:
            value = safe_text(args.value)
            options = PREFERENCES[args.key]
            check(value and (not options or value in options), f"Allowed values for {args.key} are {options}")
            values[args.key] = value
        with tempfile.TemporaryDirectory(dir=root) as scratch:
            temp = Path(scratch) / "preferences.json"
            save(temp, {"version": 1, "preferences": values})
            temp.replace(root / temp.name)
    return values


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
    sid = shot["id"]
    notes = take.decisions.get(sid, {})
    start, end = shot["start"], shot["end"]
    key = notes.get("key", shot["key"])
    marks = [{"kind": "start", **take.moment(start)}, {"kind": "key", **take.moment(key)}]
    if shot["peak_change"] > 0:
        peak = shot["peak"]
        marks.append(
            dict(
                kind="visual change",
                before=peak - 1,
                after=min(end - 1, peak + 1),
                score=shot["peak_change"],
                **take.moment(peak),
            )
        )
    for t in shot["onset_ns"]:
        marks.append(dict(kind="sound attack", frame=bisect.bisect_right(take.times, t) - 1, time_ns=t))
    for m in notes.get("moments", []):
        marks.append(dict(kind="reviewed", action=m["action"], **take.moment(m["frame"])))
    for i in range(start + 1, end):
        if take.frames[i - 1]["source_sha256"] == take.frames[i]["source_sha256"]:
            if i == start + 1 or take.frames[i - 2]["source_sha256"] != take.frames[i]["source_sha256"]:
                hold_start = i - 1
            if i + 1 == end or take.frames[i]["source_sha256"] != take.frames[i + 1]["source_sha256"]:
                marks.append(
                    dict(
                        kind="hold",
                        end=i + 1,
                        duration_ns=take.times[i + 1] - take.times[hold_start],
                        **take.moment(hold_start),
                    )
                )
    captions = [dict(take.b["cues"][k], kind="caption") for k in shot["captions"]]
    for cue in captions + speech.get(sid, []):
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
    marks.append(dict(kind="close", **take.moment(end - 1)))
    return sorted(marks, key=lambda row: row["time_ns"])


def tasks(take, speech):
    for s, base in zip(take.shots.values(), take.b["shots"]):
        sid = s["id"]
        decisions = take.decisions.get(sid, {})
        indexed = {
            key: s[key]
            for key in (
                "id",
                "start",
                "end",
                "start_ns",
                "end_ns",
                "peak",
                "role_hint",
                "medium_hint",
                "route",
                "boundary_hint",
                "review",
                "holds",
                "tracking",
                "base_exact",
                "changed_fraction",
                "detail_bytes",
            )
        }
        indexed.update(
            key=decisions.get("key", s["key"]),
            revision=revision(take, sid),
            decisions=decisions,
            events=citations(take, s, speech),
            evidence=base["evidence"],
            motion=base["motion"],
            lighting=base["lighting"],
            color=base["color"],
            alternative="unknown capture method",
            tracks=[{key: value for key, value in t.items() if key != "samples"} for t in s["tracks"]],
        )
        yield indexed


def marks(take):
    rows = []
    for shot, base in zip(take.shots.values(), take.b["shots"]):
        values = take.decisions.get(shot["id"], {})
        notes = [values.get("note", base["note"])]
        for field in (
            "role",
            "action",
            "spoken",
            "pose",
            "gaze",
            "contact",
            "occlusion",
            "camera",
            "transition",
            "medium",
            "origin",
            "alternative",
            "certainty",
            "reason",
            "route",
        ):
            if values.get(field):
                notes.append(f"{field.title()} — {values[field]}")
        for tid, name in values.get("cast", {}).items():
            notes.append(f"{tid} — {name}")
        for m in values.get("moments", []):
            notes.append(f"Frame {m['frame']} — {m['action']}")
        rows.append(
            dict(
                start=shot["start"],
                key=values.get("key", shot["key"]),
                label=values.get("label", base["label"]),
                note="\n".join(filter(None, notes)),
            )
        )
    return {"version": 1, "source_sha256": take.ids["source_sha256"], "shots": rows}


def write_index(take, out):
    # The native exporter also reads older projects. Keep picture paths valid
    # even if an editor chooses a new representative frame.
    review = marks(take)
    with tempfile.TemporaryDirectory(dir=out) as scratch:
        index, source = Path(scratch) / "book", Path(scratch) / "marks.json"
        save(source, review)
        native("index", take.root, "-o", index, "--review", source)
        for item in index.iterdir():
            item.rename(out / item.name)
    save(out / "decisions.json", take.record(decisions=take.decisions, history=take.history))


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


def page(take, out, args, speech, editing, extras=None):
    rows = list(tasks(take, speech))
    if extras:
        for row in rows:
            row["extras"] = extras[row["id"]]
    prefs = read_prefs(getattr(args, "workspace", None))
    reader = getattr(args, "reader", None) or prefs.get("reader", "pictures")
    if editing:
        (out / "frames").mkdir()
        source = None
        if reader != "text":
            picks = {i for s in rows for i in [s["start"], s["key"], s["end"] - 1]}
            if (take.root / "master.mov").exists():
                with tempfile.TemporaryDirectory(dir=out) as scratch:
                    source = take.master()
                    extract(source, Path(scratch), picks, edge=800)
                    for j, s in enumerate(rows, 1):
                        for name, i in [("first", s["start"]), ("key", s["key"]), ("last", s["end"] - 1)]:
                            shutil.copyfile(Path(scratch) / f"f{i}.png", out / f"frames/{j}-{name}.png")
            else:
                for j, (s, base) in enumerate(zip(rows, take.b["shots"]), 1):
                    for name in ("first", "key", "last"):
                        path = f"frames/{j}-{name}.png"
                        if name == "key" and base["key"] != s["key"]:
                            native("frame", take.root, s["key"], "-o", out / path)
                        else:
                            shutil.copyfile(inside(take.root, path), out / path)
        if reader == "video":
            from common import decode

            check((take.root / "master.mov").exists(), "Video review requires a verified master")
            decode(
                "-i",
                source,
                "-map",
                "0:v:0",
                "-map",
                "0:a:0?",
                "-map_metadata",
                "-1",
                "-vf",
                "scale=w=960:h=960:force_original_aspect_ratio=decrease:force_divisible_by=2",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-preset",
                "veryfast",
                "-crf",
                "18",
                "-fps_mode",
                "passthrough",
                "-c:a",
                "aac",
                "-movflags",
                "+faststart",
                "-n",
                out / "review.mp4",
            )
    for j, s in enumerate(rows, 1):
        s["pictures"] = (
            [] if reader == "text" else [f"frames/{j}-{key}.png" for key in ("first", "key", "last")]
        )
    payload = take.record(
        reader=reader,
        tasks=rows,
        fields=list(TEXT),
        routes=ROUTES,
        certainty=CERTAINTY,
        title=getattr(args, "title", "") or "Shot review",
    )
    save(out / "review_tasks.json", payload)
    answers = take.record(answers=[dict(id=s["id"], revision=s["revision"], changes={}) for s in rows])
    save(out / "review_answers.json", answers)
    data = (Path(__file__).parent / "review.html").read_text()
    (out / "report.html").write_text(data.replace("@@PAYLOAD@@", json_script(payload)))
    return {"shots": len(rows), "reader": reader, "reviews": len(take.history)}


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


def provenance(source):
    path = local(source)
    data = probe(
        path,
        "format=format_name,duration:format_tags:stream=codec_type,codec_name,pix_fmt,avg_frame_rate,r_frame_rate,width,height,channels,sample_rate:stream_tags",
    )
    hints, tags = [], {}
    for i, item in enumerate([data["format"], *data["streams"]]):
        for name, value in item.pop("tags", {}).items():
            key = name.lower()
            if key in (
                "encoder",
                "writing_application",
                "software",
                "make",
                "model",
                "com.apple.quicktime.make",
                "com.apple.quicktime.model",
                "com.apple.quicktime.software",
            ):
                tags[f"{i}.{key}"] = re.sub(r"(\S*[/\\]\S*)", "[path]", value)[:160]
            for marker in ("c2pa", "content credentials", "aigc", "ai_generated", "digitalSourceType"):
                if marker.lower() in f"{name} {value}".lower():
                    hints.append(marker)
    return dict(
        version=1,
        sha256=sha(path),
        container=data["format"],
        streams=data["streams"],
        metadata=tags,
        tag_hints=sorted(set(hints)),
        capture_method="unknown",
        note="Container tags can be rewritten. No provenance signature was verified.",
    )


def redacted(take, output):
    # Explicit whitelist. Never walk an arbitrary project tree or copy private pixels.
    data = take.record(
        frames=take.n,
        width=take.w,
        height=take.h,
        duration_ns=take.times[-1],
        audio_included=take.b["audio_included"],
        shots=[],
    )
    for s in take.shots.values():
        data["shots"].append(
            {
                k: s[k]
                for k in (
                    "id",
                    "start",
                    "end",
                    "key",
                    "start_ns",
                    "end_ns",
                    "base_exact",
                    "detail_bytes",
                    "changed_fraction",
                    "holds",
                )
            }
        )
    with directory(output) as out:
        save(out / "proof.json", data)
        (out / "SHA256SUMS").write_text(sha(out / "proof.json") + "  proof.json\n")
    return {"shots": len(data["shots"]), "media": False, "text": False}


def sight(args):
    import secrets
    from common import decode

    with directory(args.output) as out:
        if args.test:
            key = load(inside(args.test, "answer-key.json"))
            check(sha(inside(args.test, "sample.mp4")) == key["video_sha256"], "Challenge movie changed")
            order = [value.strip().lower() for value in (args.order or "").split(",")]
            correct = key["order"] == order
            receipt = dict(
                visual_order=correct,
                audio_count=args.beeps == key["beeps"],
                reader="video" if correct else "pictures",
                scope="one local challenge",
            )
            save(out / "capability.json", receipt)
            return receipt
        check(not args.order and args.beeps is None, "Score a previous clip with --test DIRECTORY")
        rng = secrets.SystemRandom()
        order = rng.sample(["circle", "square", "line"], 3)
        beeps = rng.randrange(1, 5)
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            base = Path(tmp)
            # Test pulses are one fixed-frequency diagnostic signal with silent gaps.
            tone = f"sine=frequency=740:sample_rate=48000:duration=3,volume='if(lt(mod(t,0.7),0.12)*lt(t,{beeps * 0.7}),0.5,0)':eval=frame"
            decode(
                "-f",
                "lavfi",
                "-i",
                "color=c=0x111d32:s=384x216:r=12:d=3",
                "-f",
                "lavfi",
                "-i",
                tone,
                "-c:a",
                "pcm_s16le",
                "-c:v",
                "ffv1",
                base / "blank.mkv",
            )
            take = base / "sample"
            native("decompose", base / "blank.mkv", "-o", take, "--sound", "--bgra")
            scene = load(take / "scene.json")
            for j, value in enumerate(order):
                w, h = (230, 18) if value == "line" else (124, 124)
                scene["overlays"].append(
                    dict(
                        kind="circle" if value == "circle" else "rect",
                        start=j * 12,
                        end=j * 12 + 11,
                        width=w,
                        height=h,
                        x=(384 - w) / 2,
                        y=(216 - h) / 2,
                        rgb=0x8FEDDB,
                    )
                )
            save(take / "scene.json", scene)
            native("render", take, "--edit", "-o", base / "challenge.mov")
            decode(
                "-i",
                base / "challenge.mov",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "15",
                "-c:a",
                "aac",
                "-n",
                out / "sample.mp4",
            )
        save(out / "answer-key.json", dict(order=order, beeps=beeps, video_sha256=sha(out / "sample.mp4")))
        return {"prompt": "Give the reader only sample.mp4. Ask for shape order and pulse count."}


def print_book(take, args, prepared=None):
    from fpdf import FPDF

    fonts = ROOT / "target/native/host/usr/share/fonts/truetype/noto"
    check(fonts.is_dir(), "Install the pinned native fonts with ./rea setup")
    title = " ".join(safe_text(args.title, 180).split())
    navy = (21, 33, 57)
    muted = (74, 95, 120)
    blue = (24, 81, 193)
    peach = (161, 64, 16)
    light = (229, 236, 248)

    class Book(FPDF):
        def at(self, x, y, w, h, value, size=9, bold=False, color=navy, align="L"):
            self.set_xy(x, y)
            self.set_text_color(*color)
            style = "B" if bold else ""
            self.set_font("Noto", style, size)
            if self.get_string_width(value) > w - 1:
                self.set_font("Noto", style, max(6, size * (w - 1) / self.get_string_width(value)))
                while value and self.get_string_width(value) > w - 1:
                    value = value[:-2] + "…"
            self.cell(w, h, value, align=align)

        def header(self):
            self.set_fill_color(*blue)
            self.rect(15, 11, 3, 4, "F")
            self.at(20, 9.9, 48, 6, "REA  /  BLOODSHOT", 9, True, blue)
            self.at(68, 9.9, 76, 6, title, 9, True, navy, "C")
            self.at(144, 9.9, 51, 6, f"SHOT   {self.shot:02}   /   {len(take.shots):02}", 9, True, blue, "R")
            self.set_draw_color(*light)
            self.set_line_width(0.35)
            self.line(15, 19, 195, 19)
            self.set_xy(15, 22)

        def footer(self):
            self.set_draw_color(*light)
            self.line(15, 279, 195, 279)
            self.at(15, 281, 68, 6, f"Source   {take.ids['source_sha256'][:12]}", 8, True, muted)
            self.at(
                83,
                281,
                88,
                6,
                "Frame numbers start at zero. Times use the source clock.",
                8,
                False,
                muted,
                "C",
            )
            self.at(171, 281, 24, 6, f"{self.page_no():02}", 9, True, blue, "R")

    pdf = Book()
    pdf.c_margin = 0
    pdf.set_margins(15, 22, 15)
    pdf.set_auto_page_break(True, 22)
    pdf.oversized_images = "DOWNSCALE"
    pdf.oversized_images_ratio = integer(args.dpi, 72, 600, "review resolution") / 72
    pdf.set_title(title)
    pdf.set_creator("Rea Bloodshot")
    for name, style in (("Regular", ""), ("Bold", "B")):
        pdf.add_font("Noto", style, str(fonts / f"NotoSans-{name}.ttf"))
    if args.font:
        pdf.add_font("Fallback", "", str(local(args.font)))
        pdf.set_fallback_fonts(["Fallback"], exact_match=False)
    speech = speech_for(take, args.speech)

    def paragraph(value, face=9.5, color=navy, weight="", height=4.9):
        pdf.set_text_color(*color)
        pdf.set_font("Noto", weight, face)
        pdf.set_x(15)
        pdf.multi_cell(180, height, " ".join(str(value).split()), new_x="LMARGIN", new_y="NEXT")

    def evidence(event):
        kind = event["kind"]
        detail = event.get("text") or event.get("action")
        if kind == "visual change":
            return "Picture", "Largest measured change inside the shot", muted
        if kind == "sound attack":
            return "Audio", "Level rose sharply", muted
        if kind in {"hold", "speech gap"}:
            return kind.capitalize(), f"{event['duration_ns'] / 1e9:.3f} s", muted
        if kind == "caption":
            return "Caption", detail + ("   ·   continues" if event["continues"] else ""), navy
        if kind == "speech estimate":
            if event.get("anchors"):
                detail += "   ·   Onset only for " + " / ".join(
                    w["text"] for w in event["words"] if w["anchor_only"]
                )
            if event.get("check_script"):
                detail += "   ·   " + event["script_note"]
            return (
                "ASR estimate",
                detail,
                peach if event.get("anchors") or event.get("check_script") else muted,
            )
        if kind == "unaligned segment":
            return "Untimed words", detail, peach
        if kind == "reviewed":
            return "Review", detail, blue

    def table_header():
        y = pdf.get_y() + 2
        pdf.set_fill_color(*navy)
        pdf.rect(15, y, 180, 7, "F")
        for x, w, label in [
            (18, 20, "TIME"),
            (39, 17, "FRAME"),
            (58, 27, "SOURCE"),
            (87, 105, "OBSERVATION"),
        ]:
            pdf.at(x, y, w, 7, label, 7.5, True, (255, 255, 255))
        pdf.set_xy(15, y + 8)

    def table(events):
        items = [(event, desc) for event in events if (desc := evidence(event))]
        if not items:
            return
        if pdf.will_page_break(16):
            pdf.add_page()
        table_header()
        for event, (name, body, color) in items:
            if pdf.will_page_break(5.4):
                pdf.add_page()
                table_header()
            y = pdf.get_y()
            pdf.at(18, y, 20, 4.65, f"{event['time_ns'] / 1e9:.3f} s", 8.2, False, muted)
            pdf.at(39, y, 17, 4.65, f"F{event['frame']}", 8.2, True, navy)
            pdf.at(58, y, 27, 4.65, name, 8.2, True, color)
            pdf.set_text_color(*color)
            pdf.set_font("Noto", "", 8.5)
            pdf.set_xy(87, y)
            pdf.multi_cell(106, 4.65, " ".join(body.split()), new_x="LMARGIN", new_y="NEXT")
            pdf.set_y(pdf.get_y() + 0.55)

    with single(args.output) as destination, tempfile.TemporaryDirectory() as tmp:
        book = prepared or Path(tmp)
        if not prepared:
            write_index(take, book)
        for i, row in enumerate(tasks(take, speech), 1):
            pdf.shot = i
            pdf.add_page()
            decision = row["decisions"]
            label = decision.get("label") or row["role_hint"].capitalize()
            role = decision.get("role") or "Suggested role · " + row["role_hint"]
            pdf.at(15, 21.5, 125, 10, " ".join(label.split()), 19, True)
            pdf.at(141, 22, 54, 9, role.upper(), 9, True, blue, "R")
            frames = row["end"] - row["start"]
            span = (row["end_ns"] - row["start_ns"]) / 1e9
            pdf.at(
                15,
                32,
                121,
                5,
                f"{row['start_ns'] / 1e9:.3f} – {row['end_ns'] / 1e9:.3f} s     /     {span:.3f} s     /     {frames} frames",
                9,
                True,
                muted,
            )
            pdf.at(136, 32, 59, 5, f"{take.w} × {take.h}   ·   {row['id']}", 9, True, muted, "R")
            y = 41
            h = min(87, max(34, 57 * take.h / take.w))
            for j, (name, frame) in enumerate(
                zip(("first", "key", "last"), (row["start"], row["key"], row["end"] - 1))
            ):
                x = 15 + j * 61.5
                pdf.set_fill_color(242, 246, 252)
                pdf.rect(x, y, 57, h, "F")
                pdf.image(str(book / f"frames/{i}-{name}.png"), x, y, w=57, h=h, keep_aspect_ratio=True)
                pdf.at(
                    x,
                    y + h,
                    57,
                    8.5,
                    f"{name.upper()}   /   F{frame}",
                    8,
                    True,
                    blue if j == 1 else muted,
                    "C",
                )
            pdf.set_xy(15, y + h + 11)
            paragraph(decision.get("action") or row["evidence"], 10.5, navy, "B", 5.4)
            for field in TEXT:
                if field in ("role", "action", "label", "origin", "reason"):
                    continue
                if decision.get(field):
                    paragraph(f"{field.title()}   /   {decision[field]}", 9.4, muted)
            if decision.get("origin"):
                paragraph(
                    f"Origin   /   {decision['origin']}   ·   {decision.get('certainty', 'unknown')}", 9, blue
                )
            if decision.get("reason") and not decision.get("origin"):
                paragraph(decision["reason"], 9, muted)
            pdf.set_y(pdf.get_y() + 2)
            paragraph(
                f"Rebuild   /   {decision.get('route', row['route'])}    ·    {row['base_exact']} of {frames} exact before recovery    ·    {100 * row['changed_fraction']:.2f}% need correction",
                8.7,
                muted,
                "B",
            )
            paragraph(row["motion"], 8.7, muted)
            table(row["events"])
        pdf.output(str(destination))
    return {"pages": pdf.page_no(), "sha256": sha(args.output)}


def execute(command, args):
    if command == "sight":
        return sight(args)
    if command == "prefs":
        return preferences(args)
    if command == "provenance":
        result = provenance(args.source)
        if args.output:
            with single(args.output) as out:
                save(out, result)
        return result
    if command == "videomd" and not args.output:
        check(args.check and not args.reviewed, "Choose --check or regenerate with -o DIRECTORY")
        return check_book(args.take)
    take = Take(args.take, getattr(args, "reviewed", None))
    if command == "pdf":
        return print_book(take, args)
    if command == "moments":
        return moments(take, args)
    if command == "clean-paths":
        return redacted(take, args.output)
    if command == "memory":
        result = take.record(decisions=take.decisions, history=take.history)
        if args.output:
            with single(args.output) as out:
                save(out, result)
        return result
    with directory(args.output) as out:
        if command == "review":
            return page(take, out, args, speech_for(take, args.speech), True)
        if command in ("correct", "apply-review"):
            apply(take, args, command)
        write_index(take, out)
        if command == "videomd":
            return check_book(out) if args.check else {"shots": len(take.shots)}
        result = page(take, out, args, speech_for(take, args.speech), False)
        return {**result, **check_book(out)}
