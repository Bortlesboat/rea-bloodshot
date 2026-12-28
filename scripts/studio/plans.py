"""Prepare local Bloodshot jobs and assemble verified content-addressed shot renders."""

from concurrent.futures import ThreadPoolExecutor
import fcntl
import importlib.util
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from common import (
    ENGINE,
    ROOT,
    Take,
    arguments,
    check,
    digest,
    directory,
    inside,
    load,
    local,
    native,
    run,
    save,
    sha,
)
from editorial import ROUTES, read_prefs

MODES = ("exact", "edit", "base")
HEADER = {"id", "start", "end"}


def configure(p, cmd):
    if cmd == "models":
        p.add_argument(
            "--fetch-speech",
            choices=("tiny.en", "base.en", "small.en", "base", "small", "medium"),
            help="explicitly download optional speech weights, never uploads media",
        )
        return
    if cmd in ("remake-plan", "plan"):
        arguments(p, review=True)
        p.add_argument("--mode", choices=MODES, default="exact")
        p.add_argument("--workspace", type=Path)
        p.add_argument("--burn-captions", action="store_true")
        p.add_argument("--silent", action="store_true")
        p.add_argument("--patch", type=Path)
    elif cmd == "remake-run":
        arguments(p, output=False)
        p.add_argument("plan", type=Path)
        p.add_argument("-o", "--output", type=Path)
        p.add_argument(
            "--workers",
            type=int,
            default=1,
            choices=range(1, 9),
            help="concurrent native shot renders, default 1",
        )
        p.add_argument("--cache", type=Path, help="persistent shot cache. Off by default")
        p.add_argument("--resume", type=Path, help="reuse completed parts from an earlier build")
        p.add_argument("--patch", type=Path)
        p.add_argument("--shots", help="comma-separated IDs to render. Other shots may be reused")
        p.add_argument("--results", type=Path, help="directory of approved silent sFRAME.mov replacements")
        p.add_argument("--dry-run", action="store_true")
        p.add_argument("--no-assemble", action="store_true")
    elif cmd == "assemble":
        arguments(p)
        p.add_argument("build", type=Path)
        p.add_argument("--silent", action="store_true")
    else:
        arguments(p, review=True)
        p.add_argument("--keep-source-text", action="store_true")
        if cmd == "capsule-draft":
            p.add_argument("--name", default="rea-bloodshot")


def models(args):
    if args.fetch_speech:
        from faster_whisper.utils import download_model

        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
        d = Path(download_model(args.fetch_speech))
        return {"model": args.fetch_speech, "sha256": sha(d / "model.bin")}
    data = {"native": {}, "optional": {}, "automatic_uploads": False}
    for name, file in (
        ("Blood", "scripts/BLOOD_VERSION"),
        ("Bloodshot", "scripts/BLOODSHOT_REV"),
        ("Baku", "baku/revision"),
    ):
        data["native"][name] = (ROOT / file).read_text().strip()
    data["native"]["verified"] = (
        subprocess.run([ROOT / "scripts/verify-stack"], capture_output=True).returncode == 0
    )
    for package in ("faster_whisper", "numpy", "cv2", "videomd", "fpdf", "yaml"):
        data["optional"][package] = importlib.util.find_spec(package) is not None
    data["optional"]["ocr"] = bool(os.environ.get("REA_TESSERACT") or shutil.which("tesseract"))
    data["optional"]["speech_cache"] = []
    if data["optional"]["faster_whisper"]:
        os.environ["HF_HUB_OFFLINE"] = "1"
        from faster_whisper.utils import download_model

        for key in ("tiny.en", "base.en", "small.en", "base", "small", "medium"):
            try:
                d = Path(download_model(key, local_files_only=True))
                if all((d / f).is_file() for f in ("model.bin", "config.json", "tokenizer.json")):
                    data["optional"]["speech_cache"].append(key)
            except (ValueError, OSError, RuntimeError):
                pass
    return data


def overlapping(values, start, end):
    return [v for v in values if v["start"] < end and v["end"] > start]


def requirements(take, s):
    start, end = s["start"], s["end"]
    scene = take.scene
    poses = scene["poses"][start:end]
    layers = overlapping(scene.get("pieces", []), start, end)
    rolls = sorted({item["roll"] for item in layers})
    plates = sorted({p["plate"] for p in poses if p.get("plate") is not None})
    return poses, layers, rolls, plates


def make_plan(take, args):
    prefs = read_prefs(args.workspace)
    mode = args.mode
    burn = args.burn_captions or prefs.get("captions") == "burn"
    silent = args.silent or prefs.get("sound") == "silent"
    check(mode == "edit" or not (burn or args.patch), "Use --mode edit for patches or burned captions")
    if burn:
        native("cues", inside(take.root, "captions.srt"))
    jobs = []
    for s in take.shots.values():
        sid = s["id"]
        reviewed = take.decisions.get(sid, {})
        _, layers, rolls, plates = requirements(take, s)
        jobs.append(
            dict(
                id=sid,
                start=s["start"],
                end=s["end"],
                in_ns=s["start_ns"],
                out_ns=s["end_ns"],
                route=reviewed.get("route", prefs.get("route", s["route"])),
                route_source="review"
                if "route" in reviewed
                else "preference"
                if "route" in prefs
                else "inferred",
                title=reviewed.get("label"),
                action=reviewed.get("action"),
                cast=reviewed.get("cast", {}),
                tracks=[t["id"] for t in s["tracks"]],
                plate_indices=plates,
                roll_indices=rolls,
                regions=len(layers),
                caption_ids=s["captions"],
                onset_ns=s["onset_ns"],
                approval_notes=s["review"],
                changed_fraction=s["changed_fraction"],
                base_exact=s["base_exact"],
                overlays=[],
            )
        )
    options = dict(
        mode=mode, burn_captions=burn, silent=silent, patch_sha256=sha(args.patch) if args.patch else None
    )
    recipe = take.record(options=options, jobs=jobs)
    with directory(args.output) as out:
        save(out / "plan.json", recipe)
        text = [
            "# Shot plan",
            "",
            f"{take.n} pictures across {len(jobs)} shots · {mode} · local execution",
            "",
            "Every job renders the current Bloodshot scene. The route records the proposed craft. Supply an approved part for a separately authored Baku or manual shot.",
            "",
            "| ID | Frames | Suggested route | Objects | Base match | Corrected area |",
            "| --- | --- | --- | ---: | ---: | ---: |",
        ]
        for j in jobs:
            text.append(
                f"| {j['id']} | {j['start']}–{j['end'] - 1} | {j['route']} | {len(j['tracks'])} | {j['base_exact']} | {j['changed_fraction']:.3%} |"
            )
        (out / "plan.md").write_text("\n".join(text) + "\n")
    return {"mode": mode, "jobs": len(jobs), "duration_ns": take.times[-1]}


def verify_plan(take, plan):
    take.validate(plan)
    check(set(plan) == {"version", "source_sha256", "clock_sha256", "jobs", "options"}, "Unknown plan fields")
    opts = plan["options"]
    check(
        set(opts) == {"mode", "burn_captions", "silent", "patch_sha256"}
        and opts["mode"] in MODES
        and type(opts["silent"]) is bool
        and type(opts["burn_captions"]) is bool,
        "Invalid plan settings",
    )
    if opts["patch_sha256"] is not None:
        check(re.fullmatch("[0-9a-f]{64}", opts["patch_sha256"]), "Expected patch SHA-256")
    check(len(plan["jobs"]) == len(take.shots), "Incomplete plan")
    for job, s in zip(plan["jobs"], take.shots.values()):
        check(
            all(job[k] == s[k] for k in HEADER)
            and job["in_ns"] == s["start_ns"]
            and job["out_ns"] == s["end_ns"],
            "Plan shot IDs, order or interval changed",
        )
        check(job["route"] in ROUTES, "Unknown route")
        check(
            opts["mode"] == "edit" or not (opts["burn_captions"] or opts["patch_sha256"] or job["overlays"]),
            "Non-edit plan cannot add overlays, captions or patches",
        )
        check(isinstance(job["overlays"], list), "Expected a list of overlays")
        for overlay in job["overlays"]:
            check(
                isinstance(overlay, dict)
                and type(overlay.get("start")) is int
                and type(overlay.get("end")) is int
                and s["start"] <= overlay["start"] < overlay["end"] <= s["end"],
                "Overlay must stay inside its shot",
            )
    return opts


def load_plan(take, location):
    plan = load(inside(location, "plan.json") if location.is_dir() else location)
    verify_plan(take, plan)
    return plan


class Inputs:
    """Key the dependencies actually consumed in an interval, including binary assets."""

    def __init__(self, take, plan):
        self.take = take
        self.cache = {}
        self.plan = plan
        self.opts = verify_plan(take, plan)
        self.cues = native("cues", inside(take.root, "captions.srt")) if self.opts["burn_captions"] else []
        self.engine = digest(
            dict(
                renderer=sha(ENGINE),
                platform=run("ffmpeg", "-version").decode().splitlines()[0],
                bloodshot=(ROOT / "scripts/BLOODSHOT_REV").read_text().strip(),
                baku=(ROOT / "baku/revision").read_text().strip(),
            )
        )

    def file(self, relative):
        if relative not in self.cache:
            self.cache[relative] = sha(inside(self.take.root, relative))
        return self.cache[relative]

    def key(self, job, external=None):
        t, scene = self.take, self.take.scene
        s = t.shot(job["id"])
        start, end = s["start"], s["end"]
        selections = {
            "clock": t.ids,
            "span": [start, end],
            "engine": self.engine,
            "mode": self.opts["mode"],
            "patch": self.opts["patch_sha256"],
        }
        if external is not None:
            check(
                self.opts["mode"] == "edit"
                and not job["overlays"]
                and not self.opts["patch_sha256"]
                and not self.opts["burn_captions"],
                "An external part must be a complete, explicitly edited shot",
            )
            return digest(dict(selections, replacement=external))
        poses, layers, rolls, plates = requirements(t, s)
        selections.update(
            poses=poses,
            layers=layers,
            overlays=overlapping(scene.get("overlays", []), start, end) + job["overlays"],
            frames=[(f["source_sha256"], f["base_sha256"]) for f in t.frames[start:end]],
            captions=[
                cue for cue in self.cues if cue["start_ns"] < s["end_ns"] and cue["end_ns"] > s["start_ns"]
            ],
        )
        if plates:
            selections["plates"] = [scene["plates"], scene.get("panorama"), self.file("plates.mov")]
        if rolls:
            selections["rolls"] = [(k, scene["rolls"][k], self.file(f"frames/art-{k}.mov")) for k in rolls]
        if self.opts["mode"] != "base":
            selections["detail"] = [
                (i, self.file(f"detail/{i}.zst")) for i in range(start, end) if t.frames[i]["detail_bytes"]
            ]
        return digest(selections)


def build_view(take, plan, path):
    # One private scene for the build. Job-specific overlays are confined to
    # their own shot, so no extra per-shot take or source movie is required.
    scene = dict(take.scene)
    extras = [o for j in plan["jobs"] for o in j["overlays"]]
    if not extras:
        return take.root
    path.mkdir()
    scene["overlays"] = list(scene.get("overlays", [])) + extras
    save(path / "scene.json", scene)
    for name in ("breakdown.json", "captions.srt", "plates.mov", "frames", "detail"):
        child = take.root / name
        if child.exists():
            check(not child.is_symlink(), "Take inputs may not redirect the build")
            (path / name).symlink_to(child)
    return path


def build_part(scene, job, opts, patch, destination):
    flags = []
    if opts["mode"] != "exact":
        flags.append("--" + opts["mode"])
    if opts["burn_captions"]:
        flags.append("--burn-captions")
    if patch:
        flags += ["--patch", patch]
    return native("section", scene, job["start"], job["end"], "-o", destination, *flags)


def valid_entry(root, key):
    try:
        receipt = load(inside(root, key + ".json"))
        path = inside(root, key + ".mov")
        if receipt["key"] == key and sha(path) == receipt["sha256"]:
            return path
    except (ValueError, KeyError, OSError, TypeError):
        pass
    return None


def cache_render(cache, key, destination, create):
    if cache is None:
        create(destination)
        return "render"
    cache.mkdir(parents=True, exist_ok=True)
    folder = cache.resolve() / key[:2]
    check(not folder.is_symlink(), "Invalid cache shard")
    folder.mkdir(exist_ok=True)
    with (folder / (key + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = valid_entry(folder, key)
        status = "cached"
        if not current:
            status = "render"
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                item = Path(tmp) / (key + ".mov")
                create(item)
                record = item.with_suffix(".json")
                save(record, {"key": key, "sha256": sha(item)})
                item.replace(folder / item.name)
                record.replace(folder / record.name)
            current = valid_entry(folder, key)
        check(current, "Cache entry failed verification")
        shutil.copyfile(current, destination)
        check(sha(current) == sha(destination), "Cached result changed during materialization")
        return status


def validate_parts(take, plan, root, parts, complete):
    inputs = Inputs(take, plan)
    known = {j["id"]: j for j in plan["jobs"]}
    current = {}
    for record in parts:
        sid = record["id"]
        check(sid in known and sid not in current, "Unknown or duplicate build part")
        job = known[sid]
        check(
            record["file"] == f"parts/{sid}.mov" and all(record[f] == job[f] for f in HEADER),
            "Unexpected build path or range",
        )
        check(record["key"] == inputs.key(job, record.get("external")), f"Stale render for {sid}")
        file = inside(root, record["file"])
        check(sha(file) == record["sha256"], f"Corrupt render for {sid}")
        if record.get("external"):
            check(record["external"] == record["sha256"], "External shot changed")
        current[sid] = dict(start=job["start"], end=job["end"], file=str(file), sha256=record["sha256"])
    check(not complete or set(current) == set(known), "Complete the remaining shots before assembly")
    return [current[k] for k in known if k in current]


def assemble(take, root, out, silent=False):
    plan = load_plan(take, root)
    manifest = load(inside(root, "assembly.json"))
    take.validate(manifest)
    check(digest(plan) == manifest["plan_sha256"], "Plan changed since the last build")
    parts = validate_parts(take, plan, root, manifest["parts"], True)
    opts = plan["options"]
    flags = []
    if opts["mode"] != "exact":
        flags.append("--edit")
    if silent or opts["silent"]:
        flags.append("--silent")
    with tempfile.TemporaryDirectory() as tmp:
        resolved = Path(tmp) / "parts.json"
        save(resolved, take.record(parts=parts))
        return native("stitch", take.root, resolved, "-o", out, *flags)


def resume_parts(take, location):
    if not location:
        return {}
    record = load(inside(location, "assembly.json"))
    take.validate(record)
    parts = {}
    for item in record["parts"]:
        sid = take.shot(item["id"])["id"]
        check(item["file"] == f"parts/{sid}.mov" and sid not in parts, "Unexpected resume file")
        try:
            file = inside(location, item["file"])
            if sha(file) == item["sha256"]:
                parts[sid] = (file, item)
        except FileNotFoundError:
            continue
    return parts


def work(take, plan, args):
    opts = plan["options"]
    patch = local(args.patch) if args.patch else None
    check((sha(patch) if patch else None) == opts["patch_sha256"], "Use the exact patch declared at planning")
    inputs = Inputs(take, plan)
    selected = set(args.shots.split(",")) if args.shots else set(take.shots)
    check(selected and selected <= take.shots.keys(), "Unknown shot selection")
    resume = resume_parts(take, args.resume)
    results = {}
    if args.results:
        check(args.results.is_dir(), "Choose a results directory with sFRAME.mov files")
        for part in args.results.glob("*.mov"):
            take.shot(part.stem)
            results[part.stem] = inside(args.results, part.name)
        check(results, "No .mov results found")
    items = []
    for job in plan["jobs"]:
        sid = job["id"]
        external = sha(results[sid]) if sid in results else None
        key = inputs.key(job, external)
        if external:
            status = "supplied"
        elif sid in resume and resume[sid][1]["key"] == key:
            status = "resume"
        elif args.cache and valid_entry(args.cache / key[:2], key):
            status = "cached"
        else:
            status = "render" if sid in selected else "pending"
        items.append(
            dict(id=sid, key=key, status=status, external=external, start=job["start"], end=job["end"])
        )
    work_frames = sum(i["end"] - i["start"] for i in items if i["status"] == "render")
    summary = take.record(
        dry_run=args.dry_run,
        render_frames=work_frames,
        workers=args.workers,
        raw_render_bytes=work_frames * take.w * take.h * 4,
        display_detail_bytes=take.summary["detail_bytes"],
        native_detail_bytes=take.summary["native_detail_bytes"],
    )
    if args.dry_run:
        return dict(summary, jobs=items)
    check(args.output, "Choose a new build directory with -o")
    check(
        not args.cache or not args.cache.resolve().is_relative_to(args.output.resolve()),
        "Keep the cache outside the new build",
    )
    failed = []
    with directory(args.output) as out:
        (out / "parts").mkdir()
        save(out / "plan.json", plan)
        records = []
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            scene = build_view(take, plan, Path(tmp) / "scene")

            def render_one(pair):
                job, item = pair
                sid = job["id"]
                if item["status"] == "pending":
                    return None, None
                dest = out / "parts" / (sid + ".mov")
                started = time.monotonic()
                try:
                    if item["status"] == "supplied":
                        shutil.copyfile(results[sid], dest)
                        check(sha(dest) == item["external"], "Supplied result changed while copying")
                    elif item["status"] == "resume":
                        shutil.copyfile(resume[sid][0], dest)
                        check(sha(dest) == resume[sid][1]["sha256"], "Resumed part changed")
                    else:

                        def render(path):
                            return build_part(scene, job, opts, patch, path)

                        item["status"] = cache_render(args.cache, item["key"], dest, render)
                    record = {k: item[k] for k in (*HEADER, "key", "external")}
                    record.update(file=f"parts/{sid}.mov", sha256=sha(dest))
                    return record, None
                except (ValueError, OSError) as exc:
                    dest.unlink(missing_ok=True)
                    item.update(status="failed", reason="Shot export failed")
                    return None, f"{sid} — {exc}"
                finally:
                    item.update(elapsed_s=round(time.monotonic() - started, 4))

            # Only native sections run concurrently. Input selection and hash
            # checks run once. map preserves source order regardless of I/O.
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                for record, error in pool.map(render_one, zip(plan["jobs"], items)):
                    if error:
                        failed.append(error)
                    if record:
                        records.append(record)
        manifest = take.record(plan_sha256=digest(plan), parts=records)
        save(out / "assembly.json", manifest)
        summary.update(complete=len(records) == len(items), assembled=False, jobs=items)
        if patch and sha(patch) != opts["patch_sha256"]:
            failed.append("Patch changed during build")
        if summary["complete"] and not args.no_assemble and not failed:
            try:
                report = assemble(Take(take.root), out, out / "master.mov")
                save(out / "verification.json", report)
                summary.update(assembled=True, master_sha256=sha(out / "master.mov"))
            except (ValueError, OSError) as exc:
                failed.append(f"Assembly — {exc}")
        summary["failed"] = len(failed)
        save(out / "build.json", summary)
    check(not failed, "Published partial build for --resume\n" + "\n".join(failed))
    return summary


def execute(command, args):
    if command == "models":
        return models(args)
    take = Take(args.take, getattr(args, "reviewed", None))
    if command in ("plan", "remake-plan"):
        return make_plan(take, args)
    if command == "remake-run":
        return work(take, load_plan(take, args.plan), args)
    if command == "assemble":
        return assemble(take, args.build, args.output, args.silent)
    from capsule import export

    return export(take, args, command == "capsule-draft")
