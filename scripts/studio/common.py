"""Local I/O and source contracts shared by Rea's optional host tools."""

import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "target/rea"
TOOLS = ROOT / "target/studio/bin"


class Invalid(ValueError):
    """The user's inputs cannot meet a production invariant."""


def check(condition, message):
    if not condition:
        raise Invalid(message)


def local(name):
    path = Path(name).expanduser().resolve(strict=True)
    check(path.is_file() and path.stat().st_size, f"Expected a nonempty local file at {name}")
    return path


def inside(root, name):
    """Resolve a path supplied by a manifest. Never follow a link out of the bundle."""
    check(isinstance(name, str) and name and not Path(name).is_absolute(), "Expected a relative path")
    check(".." not in Path(name).parts, "Parent paths are not allowed in a manifest")
    root = Path(root).resolve()
    path = root / name
    check(not path.is_symlink() and path.resolve().is_relative_to(root), "File outside its package")
    return local(path)


def sha(path):
    with local(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def digest(obj):
    data = json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def _pairs(entries):
    result = {}
    for key, value in entries:
        check(key not in result, f"Duplicate field {key!r}")
        result[key] = value
    return result


def parse(text):
    def reject(value):
        raise Invalid(f"Non-finite number {value}")

    return json.loads(text, parse_constant=reject, object_pairs_hook=_pairs)


def load(path):
    return parse(local(path).read_text(encoding="utf-8-sig"))


def save(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n")


def fresh(name):
    out = Path(name).expanduser().absolute()
    check(not out.is_symlink() and not out.exists(), f"Choose a new output path. {name} already exists")
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


@contextlib.contextmanager
def directory(name):
    """Build privately next to the destination. Never expose a partial result."""
    out = fresh(name)
    tmp = Path(tempfile.mkdtemp(dir=out.parent, prefix=".rea-"))
    try:
        yield tmp
        fresh(out)
        tmp.rename(out)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)


@contextlib.contextmanager
def single(name):
    out = fresh(name)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        path = Path(tmp) / out.name
        yield path
        os.link(local(path), out)


def run(*args, allowed=(0,), cwd=None):
    params = [str(a) for a in args]
    process = subprocess.run(
        params, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    if process.returncode not in allowed:
        error = (process.stderr or process.stdout).decode(errors="replace").strip()[-1600:]
        raise Invalid(f"{Path(params[0]).name} failed ({process.returncode})\n{error}")
    return process.stdout


def native(*args, **kw):
    output = run(ENGINE, *args, **kw).strip()
    if args[0] == "remake" and output:
        # The native importer writes one compact JSON line, then the renderer
        # writes a second line containing the independently decoded verdict.
        rows = [parse(line) for line in output.splitlines() if line]
        check(len(rows) == 2 and rows[-1].get("exact"), "Incomplete remake verdict")
        return rows[-1]
    return parse(output) if output else None


def decode(*args):
    return run(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-filter_threads",
        "1",
        "-protocol_whitelist",
        "file,pipe",
        *args,
    )


def probe(path, entries):
    return parse(
        run(
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-show_entries",
            entries,
            "-of",
            "json",
            local(path),
        )
    )


def integer(value, low, high, label):
    check(type(value) is int and low <= value <= high, f"Invalid {label}. Use {low} through {high}")
    return value


def color(value):
    check(isinstance(value, str) and re.fullmatch(r"#?[0-9a-fA-F]{6}", value), "Expected RRGGBB")
    return int(value.lstrip("#"), 16)


class Take:
    """A verified frame clock, native evidence and, optionally, editorial decisions."""

    def __init__(self, directory, reviewed=None):
        self.root = Path(directory).resolve(strict=True)
        self.summary = native("summary", self.root)
        self.b = load(inside(self.root, "breakdown.json"))
        self.scene = load(inside(self.root, "scene.json"))
        # Existing v1 projects can participate without an in-place migration.
        if (self.root / "production.json").exists():
            self.data = load(inside(self.root, "production.json"))
        else:
            with tempfile.TemporaryDirectory() as tmp:
                pkg = Path(tmp) / "index"
                native("index", self.root, "-o", pkg)
                self.data = load(pkg / "production.json")
        self.ids = {field: self.b[field] for field in ("source_sha256", "clock_sha256")}
        self.validate(self.data)
        self.frames = self.b["frames"]
        self.n = len(self.frames)
        self.times = [f["time_ns"] for f in self.frames] + [self.b["duration_ns"]]
        self.w, self.h = self.b["width"], self.b["height"]
        check(
            (self.data["frames"], self.data["width"], self.data["height"]) == (self.n, self.w, self.h),
            "Production geometry or length changed",
        )
        self.shots = {s["id"]: s for s in self.data["shots"]}
        check(len(self.shots) == len(self.b["shots"]) == len(self.data["shots"]), "Shot count changed")
        for shot, base in zip(self.shots.values(), self.b["shots"]):
            check(
                all(shot[k] == base[k] for k in ("start", "end", "start_ns", "end_ns"))
                and shot["id"] == f"s{base['start']}",
                "Production shot boundaries changed",
            )
        self.tracks = {t["id"]: t for s in self.shots.values() for t in s["tracks"]}
        check(len(self.tracks) == sum(len(s["tracks"]) for s in self.shots.values()), "Duplicate track ID")
        self.decisions = {}
        self.history = []
        self.review_flags = ["--reviewed", reviewed] if reviewed else []
        if reviewed:
            history = native("memory", self.root, *self.review_flags)
            self.decisions = history["decisions"]
            self.history = history["history"]

    def validate(self, obj):
        check(
            obj.get("version") == 1 and all(obj.get(k) == v for k, v in self.ids.items()),
            "Source, clock or schema version differs from this take",
        )

    def record(self, **values):
        return dict(version=1, **self.ids, **values)

    def master(self, source=None):
        candidate = local(source) if source else inside(self.root, "master.mov")
        verdict = native("verify", self.root, candidate, "--bgra")
        check(verdict["exact"], "Input is not the unedited take")
        return candidate

    def shot(self, sid):
        check(sid in self.shots, f"Unknown shot {sid!r}")
        return self.shots[sid]

    def moment(self, frame):
        return {"frame": frame, "time_ns": self.times[frame]}


def arguments(parser, take=True, output=True, review=False):
    if take:
        parser.add_argument("take", type=Path, metavar="PROJECT")
    if output:
        parser.add_argument("-o", "--output", required=True, type=Path)
    if review:
        parser.add_argument("--reviewed", type=Path, help="reviewed package or decisions.json")
    return parser
