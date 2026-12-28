"""Local speech evidence and loss-checked audio stems. No generation services."""

import bisect
from collections import deque
import difflib
import math
import os
import re
import subprocess
import unicodedata
from pathlib import Path

from common import (
    Take,
    arguments,
    check,
    decode,
    directory,
    inside,
    integer,
    load,
    local,
    native,
    probe,
    save,
    sha,
)

SYNC = "aresample=async=1:min_hard_comp=0.0015"


def configure(parser, command):
    arguments(parser, take=False)
    parser.add_argument("input", type=Path, metavar="PROJECT_OR_MEDIA")
    if command == "stems":
        parser.add_argument(
            "--voice", type=Path, help="supplied, aligned vocal stem with identical layout and length"
        )
        return
    parser.add_argument(
        "--model", default="base.en", help="cached faster-whisper name or local model directory"
    )
    parser.add_argument("--language", help="language code, otherwise use model detection")
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--align", type=Path, help="align a supplied SRT to recognized words")
    parser.add_argument("--pause", type=float, default=0.24, help="minimum measured gap, in seconds")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--speakers", type=int, help="suggest N acoustic groups (experimental)")
    group.add_argument("--turns", type=Path, help="supplied list of start_ns, end_ns and speaker objects")


def stream(path):
    data = probe(path, "stream=codec_type,sample_rate,channels,start_time,duration")
    a = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    v = next((s for s in data["streams"] if s["codec_type"] == "video"), {})
    check(a, "No audio stream. Silent pictures do not imply speech")
    origin = round(float(a.get("start_time", 0)) * 1e6) - round(float(v.get("start_time", 0)) * 1e6)
    return int(a["sample_rate"]), int(a["channels"]), origin * 1000


def audio_input(location):
    if location.is_dir():
        take = Take(location)
        check(take.b["audio_included"], "Audio was not included. Import with --sound")
        path = inside(take.root, "audio.wav")
        actual = (
            decode(
                "-i",
                path,
                "-map",
                "0:a:0",
                "-af",
                SYNC,
                "-c:a",
                "pcm_s24le",
                "-f",
                "hash",
                "-hash",
                "sha256",
                "-",
            )
            .decode()
            .strip()
            .split("=")[-1]
        )
        check(actual == take.b["audio_sha256"], "Stored audio differs from the take")
        origin = take.b["audio_start_us"] * 1000
        doc = take.record(audio_sha256=actual, duration_ns=take.times[-1])
    else:
        path = local(location)
        _, _, origin = stream(path)
        doc = dict(version=1, source_sha256=sha(path), clock_sha256=None)
    doc["audio_start_ns"] = origin
    return path, doc


def validate_speech(take, doc):
    take.validate(doc)
    check(
        take.b["audio_included"]
        and doc.get("audio_sha256") == take.b["audio_sha256"]
        and doc.get("audio_start_ns") == take.b["audio_start_us"] * 1000,
        "Speech must be measured on this take's audio",
    )


def ns_label(ns):
    milliseconds = round(max(0, ns) / 1e6)
    seconds, ms = divmod(milliseconds, 1000)
    minutes, sec = divmod(seconds, 60)
    hours, minute = divmod(minutes, 60)
    return f"{hours:02}:{minute:02}:{sec:02},{ms:03}"


def subtitle(path, rows):
    result, index = [], 1
    for item in rows:
        a, b = ns_label(item["start_ns"]), ns_label(item["end_ns"])
        text = item["text"].strip()
        if a != b and text:
            result.append(f"{index}\n{a} --> {b}\n{text}\n")
            index += 1
    if result:
        path.write_text("\n".join(result) + "\n")
        native("cues", path)


def tokens(text):
    return re.findall(
        r"[^\W_]+(?:['’][^\W_]+)*", unicodedata.normalize("NFKC", text).casefold().replace("’", "'")
    )


def align(cues, words):
    # Matching runs preserve order across repeated phrases. Never manufacture
    # a word boundary for an unmatched onset or tail.
    script, speech, owners, links = [], [], [], []
    for index, cue in enumerate(cues):
        parts = tokens(cue["text"])
        script.extend(parts)
        owners.extend([index] * len(parts))
    for i, word in enumerate(words):
        parts = tokens(word["text"])
        speech.extend(parts)
        links.extend([i] * len(parts))
    # Report both directions. Perfect script coverage can hide extra speech.
    # Evidence stays in the original word and cue coordinates. Never drop a
    # suspected repetition or silently retime a cue across an insertion.
    matches, differences, disputed = {}, [], set()
    for tag, a, end_a, b, end_b in difflib.SequenceMatcher(
        None, script, speech, autojunk=False
    ).get_opcodes():
        if tag == "equal":
            matches.update({a + j: links[b + j] for j in range(end_a - a)})
            continue
        cue_ids = set(owners[a:end_a])
        if tag == "insert":
            if 0 < a < len(script) and owners[a - 1] == owners[a]:
                cue_ids.add(owners[a])
            # An insertion on a cue boundary may be the same spoken word
            # aligned twice. Either boundary would be a guess.
            if a and speech[b] == script[a - 1]:
                cue_ids.add(owners[a - 1])
            if a < len(script) and speech[end_b - 1] == script[a]:
                cue_ids.add(owners[a])
        disputed.update(cue_ids)
        word_ids = sorted(set(links[b:end_b]))
        # A repeated word can align equally well on either side. Expose
        # all adjacent candidates without declaring which one is wrong.
        left, right = b, end_b
        if tag == "insert":
            while left > 0 and speech[left - 1] == speech[b]:
                left -= 1
            while right < len(speech) and speech[right] == speech[end_b - 1]:
                right += 1
        check_ids = sorted(set(links[left:right]))
        evidence = [words[k] for k in check_ids] or [cues[k] for k in sorted(cue_ids)]
        differences.append(
            dict(
                kind={"insert": "extra speech", "delete": "script only", "replace": "different words"}[tag],
                script=script[a:end_a],
                speech=speech[b:end_b],
                cue_indices=sorted(cue_ids),
                word_indices=word_ids,
                review_indices=check_ids,
                start_ns=min(e["start_ns"] for e in evidence),
                end_ns=max(e["end_ns"] for e in evidence),
                clock="speech" if word_ids else "script",
            )
        )
    rows = []
    offset = 0
    for i, cue in enumerate(cues):
        length = len(tokens(cue["text"]))
        indices = [matches[k] for k in range(offset, offset + length) if k in matches]
        timed = sum(words[j]["end_ns"] > words[j]["start_ns"] for j in indices)
        complete = bool(
            length
            and i not in disputed
            and length == len(indices)
            and all(words[j]["end_ns"] > words[j]["start_ns"] for j in (indices[0], indices[-1]))
        )
        row = dict(
            index=i,
            original_start_ns=cue["start_ns"],
            original_end_ns=cue["end_ns"],
            matched=len(indices),
            timed_matches=timed,
            words=length,
            text=cue["text"],
            proposed=False,
        )
        if complete:
            start, end = words[indices[0]]["start_ns"], words[indices[-1]]["end_ns"]
            if start >= 0 and end > start:
                row.update(start_ns=start, end_ns=end, proposed=True, drift_ns=start - cue["start_ns"])
        rows.append(row)
        offset += length
    # A partial match must never push a trusted cue into a neighbour.
    for row in rows:
        if not row["proposed"]:
            row.update(start_ns=row["original_start_ns"], end_ns=row["original_end_ns"])
    # Restoring one trusted cue can invalidate a previously accepted
    # neighbour. Each cue can revert only once, so this stays linear.
    pending = deque(range(len(rows)))
    while pending:
        j = pending.popleft()
        row = rows[j]
        if not row["proposed"]:
            continue
        before = rows[j - 1]["end_ns"] if j else 0
        after = rows[j + 1]["start_ns"] if j + 1 < len(rows) else math.inf
        if row["start_ns"] < before or row["end_ns"] > after:
            row.update(proposed=False, start_ns=row["original_start_ns"], end_ns=row["original_end_ns"])
            row.pop("drift_ns", None)
            pending.extend(k for k in (j - 1, j + 1) if 0 <= k < len(rows))
    return {
        "script_words": len(script),
        "recognized_words": len(speech),
        "matched": len(matches),
        "timed_matches": sum(row["timed_matches"] for row in rows),
        "coverage": len(matches) / len(script) if script else None,
        "differences": differences,
        "cues": rows,
    }


def acoustic_groups(x, segments, count, origin):
    import numpy as np

    integer(count, 1, 12, "speaker count")
    check(len(segments) >= count, "Too few speech segments to estimate that many groups")
    if count == 1:
        return [0] * len(segments)
    band_edges = np.geomspace(80, 7600, 26) / 16000 * 512
    freqs = np.arange(257)
    filters = np.array(
        [
            np.clip(np.minimum((freqs - left) / (mid - left), (right - freqs) / (right - mid)), 0, 1)
            for left, mid, right in zip(band_edges, band_edges[1:], band_edges[2:])
        ]
    )
    basis = np.cos(
        (np.arange(len(filters)) + 0.5)[None, :] * np.arange(1, 14)[:, None] * np.pi / len(filters)
    )
    features = []
    for segment in segments:
        a, b = (max(0, round((segment[key] - origin) * 16000 / 1e9)) for key in ("start_ns", "end_ns"))
        samples = x[a:b]
        check(len(samples) >= 400, "A group needs at least 25 ms of signal per segment")
        windows = np.lib.stride_tricks.sliding_window_view(samples, 400)[::160]
        power = abs(np.fft.rfft(windows * np.hanning(400), 512)) ** 2
        energy = power.sum(axis=1)
        voiced = power[energy >= np.percentile(energy, 35)]
        cepstrum = np.log(1e-8 + voiced @ filters.T) @ basis.T
        features.append(np.concatenate((cepstrum.mean(axis=0), cepstrum.std(axis=0))))
    values = np.asarray(features)
    values = (values - values.mean(axis=0)) / (values.std(axis=0) + 1e-6)
    centroids = values[:1]
    for _ in range(1, count):
        distance = ((values[:, None] - centroids) ** 2).sum(axis=-1).min(axis=1)
        centroids = np.vstack((centroids, values[distance.argmax()]))
    for _ in range(30):
        groups = ((values[:, None] - centroids) ** 2).sum(axis=-1).argmin(axis=1)
        check(len(np.unique(groups)) == count, "Insufficient acoustic variation for the requested groups")
        new = np.asarray([values[groups == i].mean(axis=0) for i in range(count)])
        if np.allclose(new, centroids):
            break
        centroids = new
    return groups.tolist()


def transcribe(path, doc, args, out):
    import numpy as np

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    from faster_whisper import WhisperModel
    from faster_whisper.utils import download_model

    check(0 < args.pause < 3600, "Use a positive pause under one hour")
    threads = integer(args.threads, 1, 64, "threads")
    model_dir = Path(args.model)
    if not model_dir.is_dir():
        try:
            model_dir = Path(download_model(args.model, local_files_only=True))
        except Exception as exc:
            raise ValueError(
                "Speech model is not cached. Run ./rea models --fetch-speech base.en or pass a local --model"
            ) from exc
    for required in ("model.bin", "config.json", "tokenizer.json"):
        local(model_dir / required)
    wav = decode(
        "-i",
        path,
        "-map",
        "0:a:0",
        "-af",
        SYNC,
        "-ar",
        "16000",
        "-ac",
        "1",
        "-c:a",
        "pcm_f32le",
        "-f",
        "f32le",
        "-",
    )
    x = np.frombuffer(wav, dtype="<f4")
    check(len(x) > 0 and np.isfinite(x).all(), "Expected finite PCM samples")
    model = WhisperModel(
        str(model_dir), device="cpu", compute_type="int8", cpu_threads=threads, local_files_only=True
    )
    raw, meta = model.transcribe(
        x,
        word_timestamps=True,
        language=args.language,
        condition_on_previous_text=False,
        beam_size=5,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 350, "speech_pad_ms": 180},
    )
    origin = doc["audio_start_ns"]
    limit = origin + round(len(x) / 16000 * 1e9)

    def instant(time):
        return min(limit, origin + round(time * 1e9))

    segments, words = [], []
    for part in raw:
        start, end = instant(part.start), instant(part.end)
        if end <= start or not part.text.strip():
            continue
        segid = len(segments)
        segments.append(
            dict(
                start_ns=start,
                end_ns=end,
                text=part.text.strip(),
                speaker=None,
                no_speech_probability=float(part.no_speech_prob),
            )
        )
        for word in part.words or []:
            a, b = instant(word.start), instant(word.end)
            # Whisper sometimes supplies an onset without a duration. Keep the word.
            if word.word.strip() and b >= a:
                words.append(
                    dict(
                        segment=segid,
                        text=word.word.strip(),
                        start_ns=a,
                        end_ns=b,
                        probability=float(word.probability),
                        speaker=None,
                        anchor_only=a == b,
                    )
                )
    kind = "unknown"
    if args.speakers is not None:
        kind = "estimated acoustic clusters"
        for seg, group in zip(segments, acoustic_groups(x, segments, args.speakers, origin)):
            seg["speaker"] = f"group-{group + 1}"
        for word in words:
            word["speaker"] = segments[word["segment"]]["speaker"]
    if args.turns:
        turns = load(args.turns)
        previous = origin
        for turn in turns:
            check(
                type(turn["start_ns"]) is int
                and type(turn["end_ns"]) is int
                and previous <= turn["start_ns"] < turn["end_ns"] <= limit
                and isinstance(turn["speaker"], str)
                and turn["speaker"].strip(),
                "Invalid speaker turns",
            )
            previous = turn["end_ns"]
        kind = "supplied"
        starts = [turn["start_ns"] for turn in turns]
        for row in segments + words:
            mid = (row["start_ns"] + row["end_ns"]) // 2
            j = bisect.bisect_right(starts, mid) - 1
            if j >= 0 and mid < turns[j]["end_ns"]:
                row["speaker"] = turns[j]["speaker"]
    gaps = [
        dict(start_ns=a["end_ns"], end_ns=b["start_ns"])
        for a, b in zip(words, words[1:])
        if b["start_ns"] - a["end_ns"] >= round(args.pause * 1e9)
    ]
    doc.update(
        model_sha256=sha(model_dir / "model.bin"),
        language=meta.language,
        language_probability=float(meta.language_probability),
        words=words,
        segments=segments,
        speaker_method=kind,
        pauses=gaps,
    )
    subtitle(out / "speech.srt", segments)
    result = dict(
        language=meta.language,
        segments=len(segments),
        words=len(words),
        anchor_only=sum(w["anchor_only"] for w in words),
        pauses=len(gaps),
    )
    if args.align:
        script = local(args.align)
        doc["script_sha256"] = sha(script)
        report = align(native("cues", script), words)
        check(sha(script) == doc["script_sha256"], "Script changed while aligning speech")
        for item in report["differences"]:
            for j in item["review_indices"]:
                words[j]["check_script"] = True
        report.update(
            script_sha256=doc["script_sha256"],
            source_sha256=doc["source_sha256"],
            audio_sha256=doc.get("audio_sha256"),
        )
        save(out / "alignment.json", report)
        subtitle(out / "proposed.srt", report["cues"])
        result.update(
            matched_tokens=report["matched"],
            timed_matches=report["timed_matches"],
            script_tokens=report["script_words"],
            differences=len(report["differences"]),
        )
    save(out / "speech.json", doc)
    return result


def execute(command, args):
    path, doc = audio_input(args.input)
    with directory(args.output) as out:
        if command == "asr":
            return transcribe(path, doc, args, out)
        return stems(path, doc, args, out)


def samples(path, channels):
    import numpy as np

    raw = decode("-i", path, "-map", "0:a:0", "-af", SYNC, "-c:a", "pcm_f64le", "-f", "f64le", "-")
    pcm = np.frombuffer(raw, dtype="<f8").reshape(-1, channels)
    check(len(pcm) > 0 and np.isfinite(pcm).all(), "Invalid or empty audio stream")
    return pcm


def write_pcm(path, data, rate):
    args = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-n",
        "-f",
        "f64le",
        "-ar",
        str(rate),
        "-ac",
        str(data.shape[1]),
        "-i",
        "-",
        "-c:a",
        "pcm_f64le",
        str(path),
    ]
    completed = subprocess.run(args, input=data.astype("<f8", copy=False).tobytes(), stderr=subprocess.PIPE)
    check(not completed.returncode, completed.stderr.decode(errors="replace")[-500:])


def estimate_voice(x, rate):
    """Offline DSP baseline. Stationary noise and off-centre energy go to the residual."""
    import numpy as np

    size = 2 ** round(math.log2(rate * 0.04))
    hop = size // 4
    win = np.sqrt(np.hanning(size))
    mono = x.mean(axis=1)
    padded = np.pad(mono, (size, size))
    frames = np.lib.stride_tricks.sliding_window_view(padded, size)[::hop]
    # Estimate a per-bin noise floor from a bounded sample of the whole mix.
    references = frames[:: max(1, len(frames) // 500)]
    power = abs(np.fft.rfft(references * win)) ** 2
    floor = np.quantile(power, 0.18, axis=0)
    hz = np.fft.rfftfreq(size, 1 / rate)
    band = np.minimum(np.clip((hz - 65) / 60, 0, 1), np.clip((8500 - hz) / 2200, 0, 1))
    restored = np.zeros_like(padded)
    norm = np.zeros_like(padded)
    for j in range(0, len(frames), 128):
        spectra = np.fft.rfft(frames[j : j + 128] * win)
        p = abs(spectra) ** 2
        weight = (p / (p + floor * 3 + 1e-10)) * band
        if x.shape[1] == 2:
            a, b = j * hop, min(len(x) + size * 2, (j + len(p) - 1) * hop + size)
            stereo = np.zeros(b - a)
            first, last = max(0, a - size), min(len(x), b - size)
            stereo[first + size - a : last + size - a] = (x[first:last, 0] - x[first:last, 1]) / 2
            side = np.lib.stride_tricks.sliding_window_view(stereo, size)[::hop]
            side_power = abs(np.fft.rfft(side * win)) ** 2
            weight *= p / (p + 1.5 * side_power + 1e-10)
        selected = np.fft.irfft(spectra * weight, n=size) * win
        for k, block in enumerate(selected):
            start = (j + k) * hop
            restored[start : start + size] += block
            norm[start : start + size] += win**2
    y = restored[size : size + len(mono)] / norm[size : size + len(mono)]
    return np.repeat(y[:, None], x.shape[1], axis=1)


def attacks(data, rate):
    import numpy as np

    block = max(1, rate // 100)
    count = len(data) // block
    if count < 2:
        return []
    frames = data[: count * block].reshape(count, block, -1)
    rms = np.sqrt(np.mean(frames**2, axis=(1, 2)))
    events, level = [], float(rms[0])
    for j in range(1, count):
        value = float(rms[j])
        if value > 0.018 and value > level * 2.5 and (not events or j - events[-1] >= 7):
            events.append(j)
        level = max(value, level * 0.81)
    return [round(j * block * 1e9 / rate) for j in events]


def stems(path, doc, args, out):
    import numpy as np

    rate, channels, _ = stream(path)
    check(8000 <= rate <= 192000 and 1 <= channels <= 8, "Check sample rate or channel count")
    mix = samples(path, channels)
    if args.voice:
        voice_file = local(args.voice)
        check(stream(voice_file)[:2] == (rate, channels), "Voice layout differs from mix")
        voice = samples(voice_file, channels)
        check(voice.shape == mix.shape, "Use an aligned recording with the same sample count")
        doc.update(method="supplied vocal and difference", voice_input_sha256=sha(voice_file))
    else:
        check(channels <= 2, "Supply a voice track for multichannel audio")
        voice = estimate_voice(mix, rate)
        doc.update(
            method="estimated centre and spectral mask",
            caveat="The estimate can contain effects and miss off-centre voices. Reassembly measures signal retention only.",
        )
    other = mix - voice
    write_pcm(out / "voice.wav", voice, rate)
    write_pcm(out / "residual.wav", other, rate)
    readback = samples(out / "voice.wav", channels) + samples(out / "residual.wav", channels)
    check(readback.shape == mix.shape, "Reassembly changed duration")
    error = float(np.max(abs(mix - readback)))
    check(error <= 1e-12, "Stem sum differs from the mix")
    result = dict(
        samples=len(mix),
        sample_rate=rate,
        channels=channels,
        peak_sum_error=error,
        voice_sha256=sha(out / "voice.wav"),
        residual_sha256=sha(out / "residual.wav"),
    )
    doc.update(**result)
    doc["residual_attack_ns"] = [ns + doc["audio_start_ns"] for ns in attacks(other, rate)]
    save(out / "stems.json", doc)
    return result
