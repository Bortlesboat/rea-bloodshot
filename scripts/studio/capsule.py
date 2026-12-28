"""Data-only Capsule Cinema exchange. No models, scripts or uploads in a recipe."""

import math
import re

from common import check, directory, save, single
from editorial import check_book, write_index


def stamp(ns):
    seconds, milliseconds = divmod(round(ns / 1e6), 1000)
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes:02}:{seconds:02}.{milliseconds:03}"


def analysis(take, include_text):
    common = math.gcd(take.w, take.h)
    ratio = f"{take.w // common}:{take.h // common}"
    segments = []
    for shot in take.shots.values():
        sid = shot["id"]
        notes = take.decisions.get(sid, {})
        route = notes.get("route", shot["route"])
        timing = f"F{shot['start']}–F{shot['end'] - 1}"
        beat = notes.get("role", shot["role_hint"]) if include_text else shot["role_hint"]
        text = " ".join(take.b["cues"][k]["text"] for k in shot["captions"]) if include_text else ""
        segments.append(
            dict(
                start_time=stamp(shot["start_ns"]),
                end_time=stamp(shot["end_ns"]),
                beat=beat,
                visuals=notes.get("action", "") if include_text else "{new_scene}",
                material=route,
                motion=f"{timing}, {shot['holds']} held pictures",
                copy=text,
                audio=f"{len(shot['onset_ns'])} measured attacks",
                reuse_lesson=f"Review the {shot['boundary_hint']} at {timing}. Build with {route}.",
            )
        )
    scope = dict(
        schema_version="capsule.content_scope.v1",
        series_fixed=["aspect_ratio", "beat_order"],
        episode_variable=["cast", "visuals", "dialogue", "sound_effects"],
        forbidden_reusable_literals=[],
        policies=dict(
            allow_series_fixed_defaults=True,
            forbid_episode_specific_defaults=True,
            active_recipe_examples_must_use_placeholders=True,
            current_run_input_may_reuse_literal=False,
        ),
    )
    rules = dict(
        when_to_use=["Reuse the ordered visual beats with an original script."],
        when_not_to_use=["Independent editable layers are required but only flattened plates exist."],
        structure_rules=[f"Use {len(segments)} intervals in the order given. Review every transition."],
        copy_rules=["Write original dialogue for {topic}."],
        visual_rules=["Use approved artwork for {cast} and preserve legible silhouettes."],
        motion_rules=["Animate on the presentation clock and review all holds."],
        audio_rules=["Use supplied speech and original sound effects only. Preserve quiet beats."],
        quality_rules=["Check timestamps, frame count, caption edges and coverage before delivery."],
        default_runtime={"aspect_ratio": ratio},
    )
    strategy = dict(
        mode="review_required",
        reason="Capture method unknown. Review proposed reconstruction routes.",
        deterministic_steps=["plan", "render", "verify"],
        parameterized_inputs=["topic", "cast"],
        episode_specific_values=[],
        evidence={"cross_topic_verified": False, "successful_runs": 0},
    )
    return dict(
        summary=f"{len(segments)} shots in {take.times[-1] / 1e9:.3f} seconds. Based on observed timing.",
        source_profile=dict(
            likely_format="short_video" if take.times[-1] <= 180e9 else "video",
            aspect_ratio=ratio,
            target_platform="",
            primary_audience="",
        ),
        segments=segments,
        capsule_recipe=rules,
        content_scope=scope,
        execution_strategy=strategy,
        warnings=["Preview only. A suggested route does not establish the original production method."],
        rea_video=dict(verdict="unknown", production_mix=[], confidence=0.0),
    )


def export(take, args, draft):
    doc = analysis(take, args.keep_source_text)
    if not draft:
        with single(args.output) as path:
            save(path, doc)
        return {"segments": len(doc["segments"]), "source_text": args.keep_source_text}
    check(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", args.name), "Use a lower-case capsule name with dashes")
    rules = doc["capsule_recipe"]
    item = dict(
        schema_version="capsule_cinema.capsule_draft.v1",
        name=args.name,
        display_name=args.name.replace("-", " ").title(),
        summary=doc["summary"],
        category="video_to_capsule",
        primary_workflow="local_script",
        capabilities=["local_script"],
        tags=["Bloodshot", "review"],
        when_to_use=rules["when_to_use"],
        when_not_to_use=rules["when_not_to_use"],
        input_schema={"fields": {k: {"type": "string", "required": True} for k in ("topic", "cast")}},
        runtime={
            "video_elements": {},
            "output_contract": rules["default_runtime"],
            "copywriting_structure_contract": {},
        },
        recipes={k: rules[k + "_rules"] for k in ("structure", "copy", "visual", "audio", "motion")},
        quality_rules=rules["quality_rules"],
        lessons=[],
        content_scope=doc["content_scope"],
        execution_strategy=doc["execution_strategy"],
        analysis=dict(
            tool="rea-bloodshot",
            source_summary=doc["summary"],
            segment_count=len(doc["segments"]),
            content_scope_declared=True,
        ),
    )
    with directory(args.output) as out:
        save(out / "video_breakdown.json", doc)
        save(out / "capsule_draft.json", item)
        if args.keep_source_text:
            # A VideoMD preview includes original pictures and captions. It is opt-in.
            book = out / "evidence"
            book.mkdir()
            write_index(take, book)
            check_book(book)
    return {"segments": len(doc["segments"]), "preview": True, "source_evidence": args.keep_source_text}
