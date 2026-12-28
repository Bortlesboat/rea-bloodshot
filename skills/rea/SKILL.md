---
name: rea
description: Analyze video references, recover editable Bloodshot scenes and author 3D with Baku's native Blood SDK. Use for Rea, blood-rea, rea-blood, REA Video, shot matching, adaptation and verified timeline export.
---

# Rea for Bloodshot

Use the checkout containing this skill. Run `scripts/rea` beside this file, or `./rea` from its repository root. Keep source media and generated takes private.

## Use the native Blood stack for every film

1. Load the Blood skill or read `blood guide`. Run `./rea setup` once and `./rea stack` to check the exact compilers, host, SDK and animated mesh. Follow [the stack guide](../../docs/baku.md) to fix setup failures. Keep upstream pins intact throughout a benchmark.
2. Write production code in [Blood](https://github.com/anomalyco/blood). Use [Baku](https://github.com/anomalyco/baku) through its Blood SDK for 3D objects, cameras, rigs, physics and animation. Use `./rea baku run scene.blood` or `rea3d.scene()` in a direct film. Never switch to Blender, a legacy Baku language or a global scene executable.
3. Use [Bloodshot](https://github.com/anomalyco/bloodshot) for the timeline, drawing, rendering and checks. Keep reviewed 2D timing and real 3D geometry separate. Check scale, winding, UVs, evaluated shape keys and random seeks before long renders. Render a few contacts, occlusions and cuts at full resolution before the whole film.
4. For a new issue, isolate the smallest reproducible case. Add a test and a measured result to the repository. Keep examples synthetic. Review the actual delivery as well as the master.

## Understand the request

Decide whether the output is an exact copy of supplied picture data, an editable reconstruction, or an original film using visual references. For a new topic record the new question, audience, reveal, target format and audio restrictions. Never call an adaptation an exact match.

## Read the pictures

1. For each local reference run `./rea survey VIDEO -o UNIQUE_DIR`. Record frame rate, dimensions, reference priority and source hash. Keep a separate directory per source. A cut is a candidate. The default also finds local changes on fixed backgrounds. Use `--threshold` alone for a global threshold. Watch the opening, the end and both sides of transitions. Correct false boundaries and complete the labels and notes in review.json.
2. For a reference set, compare pacing, character acting, staging, framing, camera, typography and sound separately. Record each design decision and what it demonstrates. Use original characters, art, dialogue and licensed sounds. Never put analysis media into an original film by default.
3. For a new short based on several examples, read `../../docs/reference-studies.md`. Map story landmarks, then compare on the two native clocks in both directions. Record evidence, the change and what would disprove it. Separate measured differences from artistic judgments. Keep private OCR, downloaded pictures and reference audio out of the shipped film and repository.
4. Reconcile a planned narration with actual word timing and breaths. Match transitions to actions, then captions to speech. Test at phone size.

## Build and prove

### Replace a moving subject

1. Read [the timed patch workflow](../../docs/timed-patch.md). Verify any pattern in `cadence.json` against consecutive pictures. Preserve every timestamp, including held drawings.
2. Inspect the repaired background, the isolated performance and the composite at full size. Track near and far surfaces separately when they move at different speeds. Review wisps, eye lines, contact, shadows, blur, foreground crossings and both sides of cuts even when hashes match.
3. On an unchanged take, run `./rea render TAKE --edit --patch PATCH.mov -o MASTER.mov`. Before later overlays use `./rea verify ORIGINAL MASTER.mov --patch PATCH.mov`. Report source identity and agreement with the intended edit separately. Inspect any changes outside the patch.
4. For constant-rate video use `./tests/benchmark-recast ORIGINAL PATCH MASTER NEW_DIR --delivery MP4`. Review the worst delivery frame and small-area warnings. Set `--min-ssim` when the job has a quality floor. Compare flagged times with `./rea audit CANDIDATE --strict --reference ORIGINAL`. Shared flags never waive a failure. Keep lighting changes in a separate pass. Check the actual encode again.

### Recover and edit

- For recovery run `./rea remake VIDEO --review UNIQUE_DIR/review.json -o TAKE`. Include authorized audio only with `--sound`. Open report.html. Compare frames with and without correction. Identify which parts are drawings, cropped media, key pictures or correction data. Save changes in a copy.
- Run `./rea timeline TAKE -o EDITOR` to get native Bloodshot project files. Validate with `./rea project validate EDITOR/finished.json`. Change layers.json for an art edit. Corrections are specific to an unchanged composition. Inspect the piece ranges, transparent art rolls and timing of any held images. A saved editor includes the opted-in audio. Use `./rea render EDITOR --edit -o CHANGED.mov` for layer edits or `--silent` to drop sound.
- For English text held on a solid backing, run `./rea setup-ocr` then `./rea lettering TAKE -o DRAFT`. Check recognition.json and validate DRAFT/type.json. Compare the new type clips with layers.json. Correct wording, size and colors by eye before using this separate draft.
- For an original, read the pinned engine's skills/bloodshot guide and use the Blood skill. Create DIRECTORY/main.blood in namespace film. Add other .blood files in the same directory. Use a Bloodshot Scene, Painter, Seq, cuts and a timed sound mix. Compile only trusted code. Run `./rea direct DIRECTORY --test`, then `./rea direct DIRECTORY --stills proof --at f0,f30`. Direct runs in DIRECTORY. The arguments after it belong to the film. The example in `examples/original` is a small working film. Run `--check`, `--lint`, `--test` and a release build before delivery. Use `-- --lint --json` to run Bloodshot scene checks on the release build. With `--dev --lint --json` the scene checks use a development build. For a long render or concurrent builds, use `./rea direct DIRECTORY --build-to /absolute/new/path`, snapshot the assets and run the private binary from the film directory. For timed animation use the sample timestamp, cut boundaries and shutter tests. Keep the frame number for deterministic cue selection.
- Verify lossless projects with `./rea verify VIDEO TAKE/master.mov`, `./rea render EDITOR -o REPLAY.mov` and `./rea verify VIDEO REPLAY.mov --bgra`. Inspect timing and frame counts. Native-plane and displayed-pixel checks have different guarantees. When checking sound, add `--sound` to both verification commands and check the offset and sample hash. For an original delivery survey the actual encoded file again. Run `./rea audit OUTPUT --strict` on the constant-rate movie. Add `--loop` for a looping piece and `--sound` when the film has audio. Read the individual spans and small-patch notices even if the command passes. Check duration, sound, caption boundaries, first and last frames, every cut, and whether a clean rerender reproduces the result.
- Return the film, editable project and concise evidence. Report disagreements, unsupported inputs, manual decisions and any outstanding approval. Never publish or transfer a reference without permission.
