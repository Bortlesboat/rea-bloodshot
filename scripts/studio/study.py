"""Produce a local editorial handoff from an existing take or a new source."""

import shutil
import wave
from pathlib import Path
from types import SimpleNamespace

from common import Take, check, decode, directory, inside, load, local, native, save, sha
from editorial import check_book, moments, page, print_book, speech_for, write_index
from plans import make_plan
from lettering import scan
from sound import audio_input, stream, transcribe


def configure(p, cmd):
    p.add_argument("input", metavar="VIDEO_OR_PROJECT", type=Path)
    p.add_argument("-o", "--output", type=Path, required=True)
    audio = p.add_mutually_exclusive_group()
    audio.add_argument("--sound", action="store_true", help="include authorized PCM audio on import")
    audio.add_argument("--copy-aac", action="store_true", help="keep aligned AAC packets and a PCM copy")
    p.add_argument("--srt", type=Path, help="include supplied captions on import")
    boundaries = p.add_mutually_exclusive_group()
    boundaries.add_argument("--review", type=Path, help="boundary decisions for import")
    boundaries.add_argument("--shot-map", type=Path, help="authored timeline from rea direct --shot-map")
    p.add_argument("--reviewed", type=Path, help="apply editorial decisions from a reviewed take")
    size = p.add_mutually_exclusive_group()
    size.add_argument(
        "--without-master", action="store_true", help="retain a recoverable take without rendering a master"
    )
    size.add_argument(
        "--compact", action="store_true", help="keep only the review book, measurements and replay recipe"
    )
    p.add_argument(
        "--from-study",
        type=Path,
        help="restore boundaries, captions and reviews from a study of the same input",
    )
    p.add_argument("--title", default="Shot review")
    p.add_argument("--no-pdf", action="store_true")
    p.add_argument("--font", type=Path, help="optional local fallback font")
    p.add_argument("--dpi", type=int, default=150, help="maximum print resolution")
    choice = p.add_mutually_exclusive_group()
    choice.add_argument(
        "--asr", action="store_true", help="transcribe locally on CPU, requires included audio"
    )
    choice.add_argument("--speech", type=Path, help="speech.json or directory from rea asr PROJECT")
    p.add_argument("--model", default="base.en", help="cached speech model")
    p.add_argument("--language", help="speech language code")
    p.add_argument(
        "--audio-previews",
        action="store_true",
        help="include short excerpts from authorized audio at level rises and script discrepancies",
    )
    p.add_argument(
        "--ocr", metavar="LANG", help="sample the first, key and last pictures with local Tesseract, e.g. eng"
    )
    p.add_argument(
        "--ocr-band", help="follow a single bright, dark-outlined line on every frame in x,y,width,height"
    )
    p.add_argument("--ocr-min", type=float, default=75, help="minimum confidence on a 0–100 scale")
    p.add_argument("--source", type=Path, help="original media when scanning a band on an existing take")
    p.add_argument("--tessdata", type=Path, help="folder of local traineddata files for --ocr")


def excerpt_points(shot, lines):
    # A repeated word can produce two estimates in different segments.
    # Keep the surrounding utterance in one short clip, linked from both.
    events = [(ns, "attack", []) for ns in shot["onset_ns"]]
    points = sorted(
        {word["start_ns"] for line in lines for word in line.get("words", []) if word["check_script"]}
    )
    group = []
    for point in points:
        if not group or point - group[0] > 600_000_000:
            group = []
            events.append((point, "script", group))
        group.append(point)
    return sorted(events)


def excerpts(take, book, extra, verified, speech):
    # Copy the analyzed signal, never present a transient as an isolated effect.
    path, metadata = verified
    rate, channels, _ = stream(path)
    root = book / "packaging/audio"
    root.mkdir()
    events = []
    for sid, row in take.shots.items():
        for ns, kind, points in excerpt_points(row, speech.get(sid, [])):
            center = round((ns - metadata["audio_start_ns"]) * rate / 1e9)
            before, after = (0.25, 1.1) if kind == "script" else (0.08, 0.32)
            start = max(0, center - round(before * rate))
            end = center + round(after * rate)
            if end <= start:
                continue
            # Sample-accurate, local PCM seeks. Bound memory to a single excerpt.
            data = decode(
                "-ss",
                f"{start / rate:.12f}",
                "-i",
                path,
                "-map",
                "0:a:0",
                "-af",
                f"atrim=end_sample={end - start}",
                "-c:a",
                "pcm_s24le",
                "-f",
                "s24le",
                "-",
            )
            size = len(data) // (3 * channels)
            # ASR can mark the endpoint itself. Do not fabricate sound there.
            if kind == "script" and center == start + size:
                continue
            check(start <= center < start + size and size <= end - start, "Event outside stored sound")
            file = f"packaging/audio/a{len(events) + 1:04}.wav"
            with wave.open(str(book / file), "wb") as audio:
                audio.setparams((channels, 3, rate, size, "NONE", ""))
                audio.writeframes(data)
            excerpt = dict(
                id=sid,
                kind=kind,
                time_ns=ns,
                word_onsets=points,
                first_sample=start,
                samples=size,
                file=file,
                sha256=sha(book / file),
            )
            events.append(excerpt)
            extra[sid]["previews"].append(excerpt)
    save(
        book / "packaging/audio.json",
        {
            **metadata,
            "rate": rate,
            "channels": channels,
            "events": events,
            "description": "Short excerpts from the included mix. May include speech.",
        },
    )
    return len(events)


def prepare(take, out, args):
    from sound import subtitle

    pack = out / "packaging"
    pack.mkdir()
    extra = {sid: dict(reading=[], previews=[]) for sid in take.shots}
    details = {}
    if take.b["cues"]:
        for ext in ("srt", "ass"):
            name = "captions." + ext
            shutil.copyfile(inside(take.root, name), pack / name)
        check(native("cues", pack / "captions.srt") == take.b["cues"], "Original captions changed")
    verified = audio_input(take.root) if args.asr or args.audio_previews else None
    if args.asr:
        folder = out / "speech"
        folder.mkdir()
        options = SimpleNamespace(
            model=args.model,
            language=args.language,
            pause=0.24,
            threads=2,
            turns=None,
            speakers=None,
            align=pack / "captions.srt" if take.b["cues"] else None,
        )
        details["asr"] = transcribe(verified[0], dict(verified[1]), options, folder)
        args.speech = folder
    speech = speech_for(take, args.speech)
    if args.speech and not args.asr:
        path = args.speech / "speech.json" if args.speech.is_dir() else args.speech
        folder = out / "speech"
        folder.mkdir()
        shutil.copyfile(local(path), folder / "speech.json")
        subtitle(folder / "speech.srt", load(folder / "speech.json")["segments"])
    if args.audio_previews:
        details["audio_excerpts"] = excerpts(take, out, extra, verified, speech)
    if args.ocr:
        details["ocr"] = scan(take, out, extra, args)
    timeline = []
    for sid, row in take.shots.items():
        timeline.append(
            dict(
                id=sid,
                start_ns=row["start_ns"],
                end_ns=row["end_ns"],
                cues=row["captions"],
                onset_ns=row["onset_ns"],
                tracks=[t["id"] for t in row["tracks"]],
            )
        )
    save(pack / "timeline.json", take.record(captions=take.b["cues"], shots=timeline))
    details["captions"] = len(take.b["cues"])
    details["review"] = page(take, out, args, speech, False, extra)
    details["events"] = moments(
        take, SimpleNamespace(speech=args.speech, output=out / "story", pictures=False)
    )["events"]
    if not args.no_pdf:
        details["book"] = print_book(
            take, SimpleNamespace(**{**vars(args), "output": out / "shotbook.pdf"}), out
        )
    make_plan(
        take,
        SimpleNamespace(
            output=out / "plan", workspace=None, mode="exact", patch=None, burn_captions=False, silent=False
        ),
    )
    native("clean-paths", take.root, "-o", out / "proof")
    return details


def execute(command, args):
    is_take = args.input.is_dir()
    audio_mode = "aac" if args.copy_aac else "pcm" if args.sound else "off"
    check(not (args.tessdata or args.ocr_band) or args.ocr, "--tessdata and --ocr-band need --ocr")
    check(not args.source or (is_take and args.ocr_band), "--source requires an existing take and --ocr-band")
    check(
        not is_take
        or not (
            args.srt
            or audio_mode != "off"
            or args.review
            or args.shot_map
            or args.without_master
            or args.from_study
        ),
        "An existing take already fixes its audio, captions and import settings",
    )
    prior = None
    if args.from_study:
        prior = load(inside(args.from_study, "study.json"))
        check(
            not (args.review or args.shot_map or args.reviewed or args.srt),
            "A previous study sets the boundaries, captions and decisions",
        )
        check(sha(args.input) == prior["source_sha256"], "Study belongs to different source media")
        args.review = inside(args.from_study, "import.json")
        args.reviewed = inside(args.from_study, "decisions.json")
        if prior["captions"]:
            args.srt = inside(args.from_study, "packaging/captions.srt")
        previous = prior.get("audio_mode", "pcm" if prior["audio"] else "off")
        check(previous == audio_mode, "Keep the original study's --sound or --copy-aac setting for a replay")
        if not args.asr and not args.speech and prior["transcript"]:
            args.speech = inside(args.from_study, "speech/speech.json")
    check(
        is_take or not (args.audio_previews or args.asr or args.speech) or audio_mode != "off",
        "Include authorized audio with --sound or --copy-aac to analyze speech or audio events",
    )
    with directory(args.output) as out:
        record = {}
        path = args.input
        if not is_take:
            path = out / "take"
            flags = ["--copy-aac"] if args.copy_aac else ["--sound"] if args.sound else []
            if args.srt:
                flags += ["--srt", local(args.srt)]
            if args.review:
                flags += ["--review", local(args.review)]
            if args.shot_map:
                flags += ["--shot-map", local(args.shot_map)]
            if args.compact:
                flags.append("--measure-only")
            mode = "decompose" if args.without_master or args.compact else "remake"
            record["import"] = native(mode, local(args.input), "-o", path, *flags)
        take = Take(path, args.reviewed)
        if prior:
            take.validate(prior)
        save(out / "import.json", take.b["review"])
        record.update(
            audio=take.b["audio_included"],
            audio_mode=("aac" if take.b.get("aac") else "pcm" if take.b["audio_included"] else "off")
            if is_take
            else audio_mode,
            transcript=bool(args.asr or args.speech),
            retained_take=not (is_take or args.compact),
            master=not (is_take or args.compact or args.without_master),
        )
        if record["master"] and record["audio"]:
            check_flag = "--aac" if args.copy_aac else "--sound"
            record["delivery"] = native("verify", path, path / "master.mov", check_flag)
            check(record["delivery"]["audio_matches"], "Review master did not preserve sound")
        write_index(take, out)
        record.update(prepare(take, out, args))
        record["validation"] = check_book(out)
        record.update(frames=take.n, shots=len(take.shots), input="existing take" if is_take else "media")
        if not is_take and args.compact:
            # Only discard the private temporary take created in this command.
            shutil.rmtree(out / "take")
        save(out / "study.json", take.record(**record))
    return record
