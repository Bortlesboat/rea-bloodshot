# From a reference to an editable film

Begin in the repository root on Linux x86-64. Use trusted local media and new destinations throughout. Run `./rea setup` and `./rea stack` first. Keep the source, cache, shot labels and generated movies private.

## Start with a decision

- For cut points and timing, run `./rea survey input.mp4 --marks-only -o marks`. No preview media is written. Omit `--marks-only` to inspect first, representative and last pictures. Survey reads the display stream without writing a lossless intermediate movie.
- For a native film, use [direct authoring](../README.md#make-an-original-film) and [Bloodshot geometry](engine.md). Blood defines animation, fitting, composition, the clock and pixel checks. FFmpeg handles codecs and independent readback. No model account or Python environment is needed for this path.
- For a fast decision on storage, `./rea decompose input.mp4 --measure-only -o probe-take` measures the compressed display corrections, saves the scene and supports a base render. It omits recovery files and native-plane corrections. On compatible clips, Bloodshot can [read the source directly](#storage-and-migration) for this measurement and the full import.
- For shot notes, key changes and revision history, go straight to [Direct the shot](#direct-the-shot). `./rea help review` shows the native commands.
- For a PDF, a face crop, audio stems or an offline study, use the base install. For text in a picture add `./rea setup-ocr`. For local speech recognition add `./rea setup-speech base.en`. Check availability with `./rea models`. See [speech and editorial notes](#separate-measurements-from-editorial-judgment) for details.

## Score a labeled example

The standard JSON path runs in Blood. `benchmark` remakes each source and deletes the temporary take after scoring it. `eval` uses existing takes. Here is a minimal `labels.json` for a 12-frame shot with no internal cuts. Paths resolve from the label file. Replace the paths and labels with your own.

```json
{
  "version": 1,
  "cases": [{
    "id": "opening", "family": "graphics", "creator": "studio-a",
    "template": "first-card", "split": "heldout",
    "source": "opening.mov", "take": "opening-take",
    "require_delivery": true,
    "truth": {"frames": 12, "cuts": []}
  }]
}
```

```sh
./rea eval labels.json -o existing --strict
./rea benchmark labels.json -o regenerated --strict
```

Use `--only opening` to select IDs and `--tolerance 1` if the comparison allows a one-frame margin. The default boundary tolerance is zero. A scored miss with `--strict` returns a failing status after writing the report. A malformed manifest is an input error. See [the runnable example](../tests/evaluate) for caption, onset, category and correction checks. Define a creator and template for each case and keep each on one side of the development and held-out split. Use distinct sources across cases.

Blood handles JSON labels and Unicode word scoring. `benchmark --asr` transcribes locally. Use these optional installers for speech or OCR.

```sh
./rea setup-speech base.en
./rea setup-ocr
./rea models
```

`./rea setup-tools` creates a private uv environment with pinned packages. Use it for YAML labels, the external VIDEO.md validator, YuNet landmarks or the faster-whisper adapter. A JSON benchmark with the standard native speech engine can run without this environment.

### Preserve a short final AAC packet

When a film uses AAC, the final packet may play for fewer samples than the decoder returns. On a 61-second test the last packet played for 384 samples. The decoder returned 1,024. Copying all the samples to PCM extended the container by 640 samples at 48 kHz, or 13.33 ms. Both choices keep the decoded sound. Use the packet option to keep the declared audio endpoint, too.

A source can also express an edit in movie ticks. On the LLM lesson, remuxing on the 48 kHz sample clock moved the endpoint by 32 samples even with the same packets. Rea checks the first remux. If it differs, Rea reads the source movie clock, retries on that scale and checks the result again. This lesson uses 1,000 ticks per second.

```sh
./rea remake original.mp4 --copy-aac -o take
./rea verify original.mp4 take/master.mov --aac
./rea render take -o replay.mov
./rea verify take replay.mov --aac
```

`--copy-aac` replaces `--sound` on `decompose`, `remake` and `study`. A compact study records this choice and requires the same flag for replay. Use local media you can copy. The first audio track must be AAC on its sample clock, with both streams aligned at zero. Rea saves `audio.wav` for analysis, plus `audio.m4a` for delivery. Replaying a take, exporting an editor and stitching shots carry the recorded packets. Use `--silent` to omit audio on replay.

With `verify --aac`, Rea checks PCM24 and the packet evidence. That evidence includes the codec configuration, time base, track length, priming, payload digests, flags, timestamps and durations. A take imported with `--copy-aac` also requires its packet evidence during `verify TAKE OUTPUT --sound`. With a plain source video, `--sound` compares decoded samples, rate, channel count and offset only. Inspect `audio_matches` and `aac_packets_match` separately. Missing packet evidence or a changed packet fails the stricter check.

The packet digest uses the compact output of the pinned FFprobe build. Unsupported clocks, shifted tracks and containers that cannot carry the original packets require `--sound` for PCM output. Changing the stored waveform does not edit an AAC bitstream. Reimport intentionally revised audio.

### How a survey samples motion

Blood picks the same stratified locations on every exposure and measures the color at each point and two neighboring edges. From 57,600 pixels upward it gives the decoder two integer coordinate maps for that exact set of BGRA pixels. This caps the transfer at 18,432 bytes per exposure. It reduces copies across the decoder pipe. Decoding still reads the whole picture. The final shot stills, lossless imports and pixel checks always use full resolution. The presentation clock comes from the source, including when frame durations vary.

## Read the shot book

```sh
./rea survey input.mp4 -o first-look
./rea survey input.mp4 --review first-look/review.json --title "First assembly" --sound --srt script.srt -o annotated
```

Open `first-look/notebook.html` offline. Set an optional `--title` for the book while keeping the filename and hash in the source record. The color strip follows shot order and duration. Pick a segment to see the opening, representative and last picture. The gray bars measure changes between consecutive samples **inside** this shot. They are scaled to its own peak. An orange mark gives the exposure to inspect. With sound enabled, blue marks show candidate attacks on the same clock. Check the sound itself to find the cause.

The book is a static page written in Blood. It displays escaped reviewer notes and requires no script or server. Pictures use up to 24 MiB of inline base64 data. A larger book tells you to keep `frames/` beside the page. Full-resolution stills and the paginated contact sheets always stay in the package. These files can contain private material.

- `survey.json` records the source digest, clock digest, selected pictures, absolute times relative to the first frame, color, lighting, strongest internal change, quiet pairs and suggested shot roles. Frame numbers and cue indices start at zero. End times are exclusive. Exact times are nanoseconds. The page truncates the time display to milliseconds.
- `VIDEO.md` links to the ordered timeline, individual shot files, story notes, moments, rhythm and look. `review.json` remains the editable cut list. Editing a label or selecting a different key is safe to do before the next import. Keep the original hash.
- `--srt` alone reads supplied subtitles. `--sound` inspects the source audio, writes a PCM copy when present and uses embedded text when no subtitle file was supplied. Both require the full survey. The default is visual only.
- A quiet pair has identical measurements on the sampling grid. Check full images before calling it a hold. The survey does not fit shapes, track subjects or compute a reconstruction score. Use `decompose` for those tasks.

### Reissue a book after editing a take

```sh
./rea index take -o revised --review notes.json
./rea videomd revised --check
```

The first step runs entirely in the native workflow. It copies existing stills into the new folder. If you change a key to a new interior frame, Rea renders that picture from the take, with no original movie or exported master required. A measurement-only take can use its stored opening, closing and key pictures. For a new frame, [supply the original](#change-a-key-without-storing-a-recovery-stream). A different cut list requires a new import. The second step uses the optional Studio validator installed by `setup-tools`. It checks both types of package, including shot ranges, keys and local files.

## Rebuild a comparison

Run these commands in a fresh directory. A project created by `remake` works too.

```sh
./rea decompose reference.mp4 -o take
./rea report take -o first.html
# Use “Review this shot” in first.html and save review.json.
./rea report take --review review.json -o second.html
```

**Pair** shows two pictures, with the uncorrected Bloodshot render on the left and the source on the right. **Wipe** overlays the two views. Drag the divider or focus it and use the arrow keys. Choose **Diff ×6** to amplify the difference between the previews. The chart always reports full-resolution measurements. The frame numbers above it distinguish a displayed preview from an intervening frame under the pointer.

Each fresh report replays the first, selected and last picture of each shot, the peak correction frame and a regular sample. Use `--frame N` to include a specific zero-based frame. Representative pictures get a larger share of the image budget. Rea checks the stored base and restored pixel hashes before embedding a preview and publishes the new file only on success. Report generation does not need the original video, a master or Studio. It will refuse a measurement-only take, a changed cut list or a review for another source.

A held base picture at the same preview size can reuse an earlier PNG. If you read the embedded data directly, `base_from` is the earlier frame number. Resolve that record’s `base` or, when empty, its `reference`. A link must point backward to a full entry with the same `base_sha256`. Each displayed source keeps its own frame number, timing and metrics.

The report checks the sampled pictures. Other measurements come from the original import. To check a complete delivery, run `./rea verify take master.mov` with `--native` and `--sound` when applicable. Keep the HTML private. It contains pictures, input names, notes, timing and any included captions.

## Reuse the authored timeline

If you have the Bloodshot scene, read the editor’s decisions directly. These commands need the same trusted Blood source you use to render the film. The directory must provide `pub fn build_scene()` returning its Bloodshot scene. Running `direct` compiles and executes that code on your machine. The normal importer only reads JSON.

```sh
./rea direct examples/original --dev --shot-map > jar.json
./rea direct films/llm/source --shot-map > lesson.json
./rea survey lesson.mp4 --shot-map lesson.json --scrub -o cut-check
./rea remake lesson.mp4 --review cut-check/review.json -o lesson-take
```

In this example `lesson.mp4` is the corresponding 4,693-frame clean lesson. You can also pass `--shot-map lesson.json` directly to `remake`, `decompose` or `study` on a new input. Choose one source for boundaries per run. Use `--review` for later edits. A compact study records the resolved import decisions for replay.

Version 1 carries the scene title, integer fps, exposure count, duration, cut times and named beats in nanoseconds. Bloodshot maps cuts to the first exposure at or after each time. Only a cut opens a shot. A beat adds a frame-stamped note, and the first beat at a shot's start names that shot. The lesson has 18 internal cuts and 28 beats. A detector that splits every beat would invent edits.

The importer checks the frame count and every presentation boundary, including the final exposure. Relative timestamps may differ by one container tick plus rounding, up to a quarter frame. It rejects cuts that resolve to the same exposure or leave the film. **A matching clock cannot identify the artwork.** Choose the correct render and confirm the board. Rea binds the resulting review to that input’s SHA-256. For another cut or a retimed export, use its own scene or survey it directly.

## Edit the cuts

The default survey proposes hard cuts and gradual edits. It first finds abrupt changes, then looks for a dissolve, a directional wipe or push, or a dip inside each interval. The search uses the existing 4 × 4 color thumbnails and two pictures of context at each end. It tests spans of 5 to 72 frame steps. A soft boundary falls at the midpoint of the proposed span, rounded down. Check the actual transition in motion.

`cadence.json` records each candidate in `transitions`. `first` is inclusive, `stop` is exclusive and `boundary` opens the next shot. These are frame numbers. The survey and production book also name the candidate and its span. A fast pan, moving foreground, exposure change or complex composite can fool detection. Low-contrast edits can disappear. For the original global-threshold behavior use `--threshold 0.12`. A supplied `--cuts` list, `--review` or authored `--shot-map` takes precedence over detection.

The survey treats packet times as provisional. On large images Rea checks a separate timestamp stream before it reduces the picture to a small grid. When that clock disagrees with the packet index, Rea retries with the decoded timeline. This matters for variable frame rates and videos whose container rounds nearby timestamps to the same millisecond.

Run `./rea survey input.mp4 --scrub -o trim`. Open `trim/cuts.html` in a local browser. It contains a silent preview of every presentation, including held frames. The color strip follows the source clock. The bars below it show picture change. A tall bar can also be motion, a flash or a subtitle.

1. Select a shot to see the two pictures on either side of its start. Frame numbers start at zero. The first shot is anchored to frame zero.
2. Step with the left and right arrows. The shot stays selected when you step across its boundary. Use **Move cut to cursor** or the **−1** and **+1** controls. Dragging the timeline selects the shot at the cursor. Use the up and down arrows to select neighboring shots.
3. Split a long shot, merge adjacent shots, set a key picture or write notes. A merge keeps both names and notes. When a trim strands a key picture, Rea chooses a new one at the temporal midpoint. Undo and redo keep up to 100 edits in the tab.
4. Choose **Download cuts** before closing the tab. The folder button opens a previous `review.json` for this exact movie. Rea checks the source hash and every range again during import.

```sh
./rea survey input.mp4 --review review.json --marks-only -o checked
./rea remake input.mp4 --review checked/review.json -o edited
```

The browser changes shot boundaries and keys for the next import. It keeps every frame of the original film. The HTML contains private JPEG previews, the original filename and all shot notes. Its longest preview side is 512 pixels up to 4,000 frames, 320 up to 12,000 and 192 beyond that. Consecutive identical previews share picture data. Encoded preview data is capped at 256 MiB. For larger inputs use the normal survey or work on a shorter source. The photo size has no effect on delivery resolution.

## One command for the review

Install the optional tools only for the features you want. This example uses speech, English OCR and the external VIDEO.md validator.

```sh
./rea setup-speech base.en
./rea setup-ocr
./rea setup-tools
./rea study input.mp4 --title "Rough cut" --sound --srt script.srt \
  --asr --audio-previews --ocr eng -o first
./rea verify input.mp4 first/take/master.mov --sound
./rea videomd first --check
```

Use only the switches you need. Sound defaults to off. A silent, local book can be as simple as `./rea study input.mp4 -o first`. Supply `--review marks/review.json` at import to reuse edited shot starts. Use `--without-master` to retain the recoverable take and skip delivery. Use `--compact` to retain the book, evidence and replay settings only. Use `--no-pdf` for HTML only. A folder supplied in place of a video reuses the existing take without modifying it. The book has the following parts.

| File | What to inspect |
| --- | --- |
| `report.html` | Open locally in a browser. Use the arrow keys to move between shots. Open a picture to switch between In, Key and Out at actual pixel size. Word timing, sound and OCR appear where measured. |
| `shotbook.pdf` | Printable contact sheets with the director's actions and cited frames. Use `--font` for a local fallback font and `--dpi` to control image resolution. |
| `VIDEO.md` and `video/` | Machine-readable overview, timeline and per-shot records. |
| `production.json` | Source and clock digests, zero-based frame ranges, timing, measured rendering costs, identity suggestions and stable tracks. |
| `import.json`, `decisions.json` and `review_tasks.json` | Cut decisions, review history and outstanding questions. A shot ID such as `s95` means that shot starts at frame 95. Stop frames are exclusive. |
| `story/` and `packaging/` | Key actions, captions, peaks and optional evidence. Audio excerpts are parts of the mix. |
| `plan/` | A local shot plan. An exact build still requires a recoverable take. |
| `proof/` | A separate text-free, media-free summary with digests and measurement counts. Timing and source identifiers remain visible. |

Restore a compact review using exactly the same source and audio option used at import (`--sound`, `--copy-aac` or neither). Reuse of the supplied script, speech evidence and editorial decisions is checked against source and clock digests. Request OCR and audio excerpts again when you need them in the new book. A reviewed key may require the original take to regenerate a new picture.

```sh
./rea study input.mp4 --sound --compact --srt script.srt -o compact
./rea study input.mp4 --sound --from-study compact -o restored
./rea verify input.mp4 restored/take/master.mov --sound --native
```

The last command is for a take with saved native planes. On a display-only take use `--bgra`. A compact book cannot restore missing footage. The full book contains source pictures, potentially dialogue, and private review notes. Share only the minimum evidence authorized for the recipient.

## Read the camera path

Select a shot by its start frame. To examine a turn near frame 60 in the layers fixture, point `--source` at the input used for the take. A take with a verified master can use that file by default.

```sh
jq '.shots[] | select(.id == "s40") | {camera,review}' take/production.json
./rea frames take --source layers.mkv --at 58,59,60,61,62 -o turn
```

The `camera` field describes the tracked image. Axes point right and down. Angles increase clockwise. Travel adds the distances between consecutive plate centers. The signed displacement sums only comparable steps. Peak speed uses each pair of presentation timestamps. Zoom and rotation travel sum the absolute relative scale changes and the shorter arcs in degrees. A moving subject can pull an anchor. Check the background before calling this a physical camera move.

- `measured` counts changing intervals with comparable transforms on one plate. A tracked sample needs at least ten inliers, confidence of at least 0.7 and a scale from 0.25 to 4. Each actual key supplies the local origin.
- `holds` counts identical adjacent source pictures. `unknown` counts the remaining intervals. Keys, failed estimates and clock gaps never connect two runs. `key_changes` is a separate count and can overlap a hold or an unknown interval. A null camera field means the shot lacks an image plate or a second frame.
- `turns` gives the pivot, source time, axis and new direction. Each leg needs at least two steps totaling four pixels, a one percent scale change or one degree of rotation. The first 16 events are included. `turn_count` counts all accepted events. Inspect `scene.json` for each transform.

### What happens when tracking fails

Use `./rea render take --base -o drawing.mov` to inspect the first drawing. Read `plates` in `scene.json` as zero-based source frame numbers. A pose's `plate` indexes that list. These images come from the source and count toward the cost of a take.

Rea tries stable camera motion, separated artwork and exact panoramas first. For an ordinary image track with unreliable motion over at least a quarter of the span, the [key selection pass](../src/relock.blood) weighs the sampled error of a long hold against the cost of another image. Each extra key covers at least four frames. Adjacent new starts are at least 160 ms apart. No key can cross a cut, move a presentation time or turn a verified panorama back into separate images. Additional keys use space and can reduce the amount of pixel detail needed later.

A high-confidence track can come from the stationary background. When predicted movement stays within one pixel, Rea checks whether most of the image stays quiet while a smaller region changes. If the change lasts, a later key can restore the moving object. A single fleck does not justify another picture.

This pass uses a transient 24 × 16 grid of luma and color differences. It is bounded to 65,536 pictures, canvases at least 64 × 48 and individual key spans of at most 192 pictures. Outside those limits the camera tracker keeps its regular schedule.

During a pullback, the first key can be missing the sides of the picture. In the second half of a short gap, Rea can use a later image from the same shot, up to 16 frames and 320 ms ahead. The [camera fit](../src/framing.blood) tests centered crops on a small analysis image and tracks the remaining shift, scale and rotation with Bloodshot. The final drawing samples the full-size key. A later key can bring future action into the current frame. Check hands, faces and occlusions at normal speed.

If a camera transform would leave the stage visible, Rea can hold the outer edge of a [mesh](../src/pins.blood) in place and move its interior. Look for `motion.lock_border` in `scene.json`. Set it to `false` to inspect the rigid transform in an editable copy. Older projects default to that rigid transform. The fitted motion remains available to the shot book. Check for stretching near the edge when editing it.

For independent movement without a reliable global transform, [local optical flow](../src/local_motion.blood) estimates where parts of the picture moved. Rea keeps a proposed change only when it lowers full-frame absolute error against the source. Average error can fall even when an individual detail looks worse.

The mesh uses even canvases from 128 × 96 through 4,096 pixels per edge with at most 8,388,608 pixels. Automatic fitting skips a take if a full set of poses would exceed 12 million coordinate values. A nonempty `pins16` holds signed x and y displacements in sixteenths of a display pixel, row by row, with a fixed perimeter. See `pin_net` for grid sizing. Clearing the array removes the local motion. The reader rejects short, folded or out-of-bounds grids. [The integration test](../tests/anchors) exercises both camera rotation and independent movement, seeks in reverse, checks uncorrected hashes and verifies lossless recovery.

Use `.shots[].drawing` in `breakdown.json` or `production.json` for the counts of key pictures, frames using a later key, global fits, local fits and exact drawings. `held_on_change` counts identical successive drawings when the original changed within a shot. `worst_frame` is the first frame with the highest mean absolute BGRA error in that shot. Older takes can lack this field.

### Review an uncorrected MP4

For the first viewing, encode the drawing while importing the clip. Open `first/drawing.mp4`. Each picture comes from the same Bloodshot buffer used to measure that exposure. The writer checks the finished MP4 clock and format. A failed preview rolls back this import.

```sh
./rea decompose input.mp4 --measure-only --preview -o first
./rea compare input.mp4 first/drawing.mp4 -o scores
```

For a recoverable take with the same silent preview, omit `--measure-only`. A project may include audio with `--sound`. The preview is always silent.

To verify an independent replay of the saved drawing, run the following command. It renders each pose from the project. The [two-tool benchmark](../films/two-renders/checks/) runs this replay after a normal measurement-only import. It never gives the replay an MP4 from the import.

```sh
./rea code-remake first -o draft --preview
```

Both previews require even dimensions, square pixels and constant frame duration. Use `render --base` for a different picture clock. On replay Rea checks each native drawing against `base_sha256` as it streams to the H.264 encoder. It checks output dimensions, codec and every presentation time. `draft/quality.json` records the number equal to the original **before** compression. `scores/frames.json` measures the decoded import preview. Both commands use the same H.264 conversion as the reference comparison. The resulting previews can lose color tags. Use the verified master for delivery. This path skips overlays, recovery files, sound and the portable timeline. Use a fresh output directory. A modified drawing fails the hash check. For deliberate changes use `render --edit`.

## Direct the shot

For a single file you can open on another device, start with a recoverable take. Blood packages the original first, key and last pictures. The browser uses local JavaScript to navigate and export your decisions.

```sh
./rea review take --standalone --title "Cut one" -o director.html
# Open director.html, edit a shot and export review_answers.json.
./rea apply-review take review_answers.json --by editor -o revised
./rea plan take --reviewed revised -o revised-plan
```

Keep the starting revision. If the book was created with `--reviewed previous`, repeat that option when applying its answers. For text only, use `--reader text`. Timed speech and sound excerpts are independent options. Use a folder for video or more than 256 MiB of encoded pictures and excerpts. Both kinds of export are private.

For a folder with separate files, the following example starts a new take. Blood lays out the PDF with Pango and Cairo. The external validator used by `--check` needs `./rea setup-tools`.

```sh
./rea remake input.mp4 --sound --srt script.srt -o take
./rea review take --reader pictures -o round-one
# Open round-one/report.html and export the changed answers to a new file.
./rea apply-review take answers.json --reviewed round-one --by editor -o reviewed
./rea correct take s0 --reviewed reviewed --set 'label=Opening' --set 'role=Question' -o round-two
./rea moments take --reviewed round-two --pictures -o moments
./rea pdf take --reviewed round-two --title "Director copy" -o director.pdf
./rea videomd take --reviewed round-two --check -o handoff
./rea clean-paths take -o measures
```

Both `./rea clean-paths take -o measures` and `./rea provenance input.mp4` run in Blood. The first emits a fixed set of numeric measurements, take identifiers and a checksum. It excludes free text, source names and pictures. The second reports selected container clues and drops path-bearing tag values. It cannot authenticate a recording. Keep capture metadata private unless it has been checked separately.

Use `--reader text` to omit pictures, `pictures` for local stills or `video` for a local proxy with available sound. Answer only what you can support. Cite a contact, gaze change, hold, occlusion or payoff at its visible frame. Title, key, story role, camera, method, origin and certainty are editable. No editor name is inferred. The browser keeps edits in memory until you export. A change carries the revision of the affected shot. Reusing an out-of-date answer, merging contradictory answers or editing the saved history by hand fails.

Change shot boundaries by editing the import review and reimporting. Start at zero, increase each subsequent start, and place keys inside their shot. Removing a key asks Rea to choose a representative. After a recut, verify previous judgments again. To keep preferences local use `./rea prefs --workspace production reader pictures` and pass the same workspace to review or planning. Use `./rea memory take --reviewed reviewed` to inspect the history for that take.

### Change a key without storing a recovery stream

A `--measure-only` take keeps each shot's first, chosen and last frame. Choosing another interior frame needs the original file. Pass it explicitly to the command that writes pictures. This example picks frame 5 from a clip with at least seven frames, using one shot.

```sh
./rea decompose input.mp4 --measure-only --cuts 0 -o compact
./rea correct compact s0 --set key=5 --source input.mp4 -o revised
./rea pdf compact --reviewed revised --source input.mp4 --story -o revised.pdf
./rea moments compact --reviewed revised --pictures --source input.mp4 -o moments
```

The `--story` PDF gives the chosen frame most of the page. The small marks under the picture are reviewed cues. The blue mark is the key. Both follow presentation time, including held exposures. Omit `--story` for the three pictures and the reconstruction statistics.

Use `--source` with `index`, `apply-review`, `correct`, `review --reader pictures`, `moments --pictures`, `videomd -o DIR` or `pdf`. Rea never follows a filename recorded by another editor. It verifies the file's SHA-256 and clock, compares each selected frame's decoded pixels with its import hash and checks the file again before publishing. Moving the original is fine. A re-encode, changed timing or even a metadata edit fails. The source is read locally. The project and its saved pictures stay unchanged. The new package can include full-resolution stills, so share it only with people authorized to see them.

## Separate measurements from editorial judgment

```sh
./rea setup-speech base.en
./rea asr take --model base.en --align script.srt --speakers 1 -o speech
./rea review take --speech speech --standalone -o director-with-words.html
# Only for a reviewer who can hear the original mix.
./rea review take --reviewed reviewed --speech speech --audio-previews --standalone -o listen.html
./rea study take --reviewed reviewed --speech speech --audio-previews -o dialogue
./rea stems take --voice isolated.wav -o stems
./rea setup-ocr
./rea study input.mp4 --compact --ocr eng --ocr-band auto -o discovered
./rea study take --source input.mp4 --ocr eng --ocr-band 80,1270,852,160 --ocr-min 70 -o lettering
```

Open **On the clock**. Select the voice clip count to step through disputed readings. Press Enter to play a focused excerpt. Each card shows the recognition estimate, the caption active at the onset if available and its frame number. The waveform shows the largest absolute sample across channels in each time bin, scaled to the loudest peak in that excerpt. Orange marks the evidence. Select the round button to play or pause. The length is shown in seconds to two decimals. Drag on the waveform to seek, or use the arrow keys with the waveform focused. A dark line follows playback. Starting another clip or changing the shot stops the previous player.

Speech excerpts start up to 250 ms before the first disputed word and continue up to 1.10 seconds after its onset. Checks within 600 ms of that first onset share an excerpt. Later checks get separate players even in the same sentence. Sound attacks include up to 80 ms before and 320 ms after the measured event. The recording bounds both windows. Directory exports include the original channel layout in 24-bit PCM WAV files and a `packaging/audio.json` index. `first_sample` is relative to the beginning of the mix. `markers` are sample offsets within the excerpt. Rea verifies each WAV before placing it in a single file. Omit `--audio-previews` for a silent picture review.

- `./rea setup-speech base.en` installs [whisper.cpp 1.9.6](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.9.6) and checked English weights. Use `base` for the multilingual version. To install from a local cache, set `REA_WHISPER_SOURCE` to the pinned source archive and `REA_WHISPER_WEIGHTS` to the matching model file. Both are checksum-verified. See `./rea setup-speech --help` for other sizes.
- Blood combines decoder and attention timestamps for named models. `--fast` and custom `.bin` weights use the decoder timing alone. Use `--threads 1` through `--threads 64` to bound inference workers. `REA_ASR_BACKEND=native` selects the local native engine explicitly. For the older adapter use `./rea setup-tools`, then `./rea models --fetch-speech base.en` and `REA_ASR_BACKEND=faster-whisper ./rea asr take -o alternate`.
- Speech recognition runs locally with cached weights. A different language can use a suitable local multilingual model and `--language`. For known speaker boundaries pass `--turns` with a JSON list of `start_ns`, `end_ns` and `speaker` records. Acoustic groups from `--speakers` are provisional. Inspect word errors, unaligned tokens and pauses. A detected onset with no duration stays marked as an onset.
- With `asr --align script.srt`, review `alignment.json` and `proposed.srt`. Coverage counts the script words that aligned. Extra recognized speech can coexist with full coverage. The differences list gives zero-based cue and word indices, a time range and its clock. An ambiguous repeated word lists both candidates under `review_indices`. The browser, story and PDF flag those words. Check the recording before accepting a correction. The raw transcript is preserved and disputed cues keep the supplied timing.
- The supplied stem must match the timeline and channel layout. Without it, Rea estimates a centered voice and assigns the remainder to a residual file. A successful sum check establishes signal retention. Verify isolation by listening. The optional previews extend 80 ms before and 320 ms after each detected rise. When an aligned transcript flags a word, the review also offers up to 250 ms before and 1.1 s after its onset. Nearby disputed words in one shot share a clip. These are excerpts of the authorized mix. Omit `--audio-previews` to keep all sound out of the review package.
- OCR samples first, key and last pictures with a default confidence of 75. `--ocr-band auto` estimates one changing line from those word boxes, discounts fixed titles and reads the selected strip on every frame. Inspect `packaging/ocr.json` for the band in pixels and the discovery samples. If no line qualifies, Rea keeps the sparse observations. A subtitle absent in all sampled pictures can escape discovery. For a known location supply `x,y,width,height` directly. The example rectangle belongs to a 1080 × 1920 portrait. Either mode follows one stationary high-contrast line of light or dark lettering. Moving, stacked or low-contrast subtitles need separate inspection.
- `--tessdata` accepts a directory of local traineddata files. Use `estimated.srt` to inspect observations. `aligned.srt` exists only when all normalized characters agree with the supplied script at whole-word boundaries. Its times still come from the pictures. Keep both for review.
- To examine capture and encoder tags, use `./rea provenance input.mp4`. Metadata is a clue only. To calibrate a local reader create a private challenge with `./rea sight -o challenge`. Score the reported order and number of pulses using `./rea sight --test challenge --order circle,square,line --beeps 2 -o answer`. The challenge is randomized.

## Keep an outline and shadow editable

Use [the cutout example](../examples/sticker/) to preview a subject on its own before compositing it into the new shot. In `style()`, a half-pixel trim cleans the edge. A white shadow with no offset and no blur draws a border. A second shadow gives it depth. This order makes the whole outlined shape cast the shadow, including the edges around transparent holes.

```sh
./rea direct examples/sticker -- "$PWD/actor.png" "$PWD/target/outlined.png"
./tests/sticker
```

Keep the transparent original. To animate the look, reuse the three effects in a Bloodshot layer and evaluate the offsets on the shot clock. The generated PNG is a preview of one pose. Use the original subject and the declared replacement mask for a pixel test. A rim or shadow extends beyond the subject, so include its footprint in the permitted region for that pass.

## Edit a subject behind a post

Rea looks for two kinds of evidence in simple animation. It can recover an analytic circle with a sharp sampled edge. On a moving, textured background it can also find a repeated silhouette, estimate its fill and opacity, and place it behind fixed graphics. Both paths produce Blood you can edit. See [the recorded results](verification.md) for the limits of each test.

To try these edits with the bundled fixtures, start in a fresh checkout. `setup-tools` is for the test signal generator. A real local input goes directly to `remake`.

```sh
./rea setup-tools
./tests/corpus -o signals
./rea remake signals/actor.mkv -o disc
./rea remake signals/layers.mkv -o posts
./rea summary disc
./rea summary posts
```

To see the two original clips next to the edited ones, run `./examples/layers/build signals crossing`. The [layer study](../examples/layers/) checks both paths against the changed pixels before it plays the edit at half speed.

### A solid crossing

Open `disc/film.blood`. Rea reduced all 96 positions to this expression.

```blood
sampled_disk(81 + 5 * i, 181, 46, 0x0a64ffu32)
```

The first two arguments are twice the center coordinates, so the horizontal position starts at 40.5 pixels and advances by 2.5 each frame. The third argument is the diameter in pixels. The last argument is the fill. Change it to `0xd44126u32`, then compile the trusted file.

```sh
./rea film disc --edit -o coral.mov
./rea compare signals/actor.mkv coral.mov -o changes
```

For a portable edit, run `./rea timeline disc -o layers`. In `layers/layers.json` change `media.layer_0_1.color` to `#d44126` and save it. Run `./rea render layers --edit -o timeline.mov`, then `./rea verify coral.mov timeline.mov --bgra`. These two edits should match each other on this case. The matte is created from the center and diameter in Blood. The solid layer owns the color and the matte clip owns the position keys. Masks may reuse the same mathematical circle at different phases of the sample grid.

Rea tries nearby centers on a half-pixel grid and integer diameters up to 256 pixels. It accepts a unique candidate only when all visible runs agree, including the unpainted space. The portable editor uses at most 32 such matte clips, then falls back to native shape generators. Other soft or uncertain contours use the ordinary shape fit. Always inspect the measured result.

A compression artifact near a sharp edge can resemble a third paint color. If the [palette fit](../src/fit.blood) cannot recover shapes or a foreground opening, it checks uncertain pixels against nearby colors in a 5 × 5 window. At least two colors need local support, and a neighboring match protects a genuine mark. This only changes the candidate drawing. The original image still determines the reported error and any correction data. [Try the moving disc example](../films/two-renders/checks/README.md#try-both-on-transit).

### A translucent crossing

Open `posts/film.blood` and change the three generated paint calls to the following. Each shot owns a separate path. A fourth line can move only the middle one.

```blood
p.recolor(0, 0xaf2c82u32)
p.recolor(4, 0xaf2c82u32)
p.recolor(8, 0xaf2c82u32)
// Optional movement in the second shot
// p.adjust(4, -12.0, 6.0, 1.0)
```

```sh
./rea film posts --edit -o berry.mov
./rea compare signals/layers.mkv berry.mov -o visible
./rea film posts --stage --still pose.png --at f30
```

For a data-only edit, change the number in `pieces[j].stencil.paint.rgb` within `scene.json` and use `./rea render posts --edit -o paint.mov`. A compiled `film.blood` can override entries in `scene.json`. The portable editor uses transparent source art with transform keys. To change its color, replace the corresponding art while preserving alpha. Exporting a source timeline and compiling a modified film are separate operations.

**How to inspect the evidence**

- `stencil.bands` defines the silhouette as rectangles. `stencil.path` stores its full top-left position at each exposure, including frames when part of the object is behind a post. `stencil.hidden` counts predicted hidden samples over the path.
- `stencil.paint.witnesses` counts registered background positions observed in both states. `alpha` uses a scale from 0 to 255. An `inferred` value above zero means that many background positions have compatible estimates from the inverse blend. Their original values are unknown. Review those areas before removing or moving a subject. A surface hidden behind a fixed panel may never have been visible.
- `production.json` carries the evidence and review suggestions. The straight-alpha images under `frames` are useful for checking the object in isolation. The independent stage and editor blend layers in linear light. For integer-aligned motion with opaque panels, the native film renderer can reproduce the measured blend in encoded color values. Inspect `proof.json` for the independent editor's correction count.

The moving-background fit is intentionally constrained. It checks 5–240 frames of opaque material up to 2,097,152 pixels per view. It searches for unique integer translations, identifies stationary rectangles, solves one uniform paint and checks the remaining samples against a single silhouette. It needs at least two complete views and one unambiguous placement on every frame. Noise, a changing shape, a fully hidden subject or multiple compatible placements can force a fallback. Preserve hand-drawn masks when the inferred outline is insufficient.

## Follow a character

These commands use the compiled Blood program. Use a single shot for each path. The numbers and colors here illustrate one selection on a portrait frame. Choose them from your actual footage.

```sh
./rea track take --shot s0 --roi 91,411,642,532 -o camera
./rea track take --shot s0 --guide camera/track.json --largest \
  --ink ffaec9 --background 141f46 --hue-range 37 --min-value 160 -o skin
./rea drive take --path skin/track.json --hue 008cff --strict -o blue
./rea verify take/master.mov blue/master.mov --patch blue/patch.mov
```

A textured selection follows a group of corners using Bloodshot's similarity transform. A unique translation of a sufficiently textured patch can lock to the original at whole-pixel precision. If a subject is lost, inspect the footage and restart at explicit anchors. Pass `--anchors anchors.json` alongside `--roi`. Example content is `{"30":[115,6,65,45]}`. Coordinates are left, top, width and height in source pixels on the zero-based, absolute frame. A box alone is enough to pin a graphic with `--pin --art badge.mov`. Replacement on a textured background needs a checked matte and a clean plate for the area exposed behind the subject.

For flat-color subjects, `--ink` without a guide follows connected components. It estimates motion from full observations, keeps visible fragments around a crossing object and flags ambiguity. Use `--tolerance N` for per-channel differences. The hue option compares angles on the color wheel inside a guide and excludes shadows and neutral colors. `--min-value` sets a floor on the brightest RGB channel. For this selection a floor of 160 protects the dark outline while the wider hue window keeps the lit cheek. If the selected region touches a guide edge, check the flagged frame and enlarge or reseed the guide. A single hue can still cover several different objects. Inspect `mask.mov` before committing the edit. Black protects, gray permits new art and white removes old ink. `focus.mov` follows the selection for inspection. Only the focus roll changes speed with `--slowdown`.

When a take already has fitted tracks in `production.json` you can go directly to an edit. Inspect the proposed poses before rendering.

```sh
./rea drive take --track f0-l0 --art poses.mov --poses holds.json --dry-run -o placement
./rea drive take --track f0-l0 --art poses.mov --poses holds.json --strict -o replaced
./rea verify take/master.mov replaced/master.mov --patch replaced/patch.mov
```

Use straight alpha for the artwork. A pose file such as `{"0":0,"12":1,"27":0}` holds each zero-based sprite index until the next key. The default size comes from the median observation. Use `--fit box` to follow the measured span, `--level` to ignore rotation and `--dx`, `--dy` or `--scale` for a correction. Repeat `--track` for non-overlapping appearances. With the optional host tools, `--reviewed reviewed --actor NAME` resolves approved track IDs from the review history before executing the same Blood edit.

A matching patch proof establishes pixel coverage and clock agreement. A poor matte can still yield a valid proof. Inspect the original, the matte and the proposed result together using the [Bloodshot comparison film](../examples/inspect/README.md). Recheck integrated captions and sound after any later edits. `--strict` rejects flagged paths or empty mattes. To fix them, choose more reliable evidence and retrack.

## Diagnose a difference

```sh
./rea compare input.mp4 delivery.mov --ink 0a64ff:8 -o diff
./rea diagnose input.mp4 delivery.mov --project take --track f0-l0 \
  --reference-srt script.srt --candidate-srt delivery.srt --sound \
  --limit 6 --spacing 12 --standalone -o diagnosis
./rea frames take --times 0,0.041,0.042,3.99 -o sampled
./rea tiles take --start 1.2 --end 1.6 --every 0.1 --grid -o contact
./rea face-clip take --shot s0 --slowdown 6 -o faces
```

Open `diagnosis/report.html` to inspect the ranked frames. This example selects up to six crops spaced at least 12 frames apart. Drag the wipe, use the arrow keys to move between selections and toggle the error view to amplify the absolute difference sixfold. `--standalone` embeds up to 128 MiB of crops. Keep the folder for the full evidence.

To sample a take without a master, give `frames` or `tiles` the imported file with `--source input.mp4`. Rea can decode a small selection directly if the file digest, decoder version and presentation clock still match the import. For widely spaced requests, it tries seeking to each exact timestamp. Every chosen picture must match its stored hash. A missing or wrong picture causes a sequential retry. On a different file or decoder Rea checks the whole stream, including pictures outside your selection.

`frames --all` includes pictures whose exposure intersects the requested interval. `tiles --grid` adds tenths to the contact sheet only. Tracking also supports `--source`. Face detection is a local candidate search with an optional YuNet model. Check the chosen subject before trusting face motion. The diagnostics rank differences and possible causes from observed color, timing, overlap and caption boundaries. Use the first failing frame to reproduce the issue. A likely cause remains a hypothesis until an edit and rerender confirm it.

## Rebuild only dependent shots

```sh
./rea plan take -o plan
./rea remake-run take plan --dry-run
./rea remake-run take plan --workers 2 --cache cache --no-assemble -o first-pass
./rea assemble take first-pass -o assembled.mov
./rea verify take assembled.mov --sound
./rea remake-plan take --mode edit --burn-captions -o type
./rea remake-run take type --workers 2 --cache cache -o type-pass
```

The commands above run in Blood without the Studio environment. `plan` and `remake-plan` create the same local job format. Add `--reviewed reviewed` or `--workspace production` to use editorial choices. The native planner checks revision history before using those choices. The three modes are `exact` for source checks, `edit` for intentional changes and `base` for examining the underlying reconstruction. Supply the same `--patch` during planning and execution if painting a timed layer. After a change generate a fresh plan and use the same cache. The cache includes inputs to each shot. A change to a caption invalidates shots using that cue. Cross-shot dependencies may require more work. Use `--shots s0,s24` to select missing renders, `--resume first-pass` to reuse a completed build or `--results approved` to supply approved silent `sFRAME.mov` parts on their original exposure clocks in edit mode. Inspect the resulting `assembly.json` and verification before release. Keep all private cache, work, review and output folders secure. `assemble` writes one new MOV.

On resume, keep `build.json`, `assembly.json` and the `parts` directory together. Rea verifies the saved replacement against both receipts, the current job key and the part digest. Even a one-shot resume retains all verified replacements. Missing, corrupt or incompatible replacements stop the build before any new rendering. Supply `--results approved` to restore a lost part or explicitly supersede one. Check the `external` digest for each approved shot in the new `assembly.json`. To remove a replacement deliberately, start a new build without `--resume`.

Use one to eight workers. Start with two and check memory and available disk before increasing the count. Each worker runs a native `section` process. Concurrent builders can use the same private cache. The first builder writes a receipt and the others check the file digest before copying. A damaged receipt triggers a rebuild of that shot. Editing a result never edits the cache. Changing the executable, decoding tools, dependent media, clock, correction bytes or active edits can invalidate work. A saved `assembly.json` binds the exact bytes of `plan.json`. Reformatting that file invalidates the assembly.

When you join sections with `stitch`, Rea checks each file and its clock, decodes the frames and compares them with the finished movie. A section in Rea’s own layout can reuse its compressed PNG frames. The entire index must match the expected layout, and each frame needs the original three PNG chunks with valid sizes and checksums. A foreign index or additional PNG chunks trigger re-encoding of the affected pictures. This keeps ancillary text and profiles out of the new track. The output still needs to pass the pixel and timing checks.

To inspect a source-bound code remake, `./rea code-remake take -o comparison` writes an editable Bloodshot timeline, `base.mov` and `quality.json`. Quote `uncorrected.matched_frames` for the native drawing in `base.mov`. This drawing can use key pictures and local meshes. The portable editor uses image layers and global transforms, with correction media where needed. Compare `editor.exact_before_detail` with `editor.matched_after_detail` and `editor.corrected_pixels`. The top-level `matched_frames` retains the corrected editor count for older readers. Always inspect the uncorrected base and the number of editable shapes before quoting redraw accuracy.

### Storage and migration

Rea probes the presentation clock while hashing the source. For H.264 `yuv420p` in MP4, MOV or M4V, it can read the original through [Bloodshot’s video reader](../src/import_reader.blood). This requires BT.709 or unspecified primaries and transfer, a usable packet index starting at zero, a constant cadence and at least two pictures. It applies to `decompose`, including `--measure-only`, and `remake`. No setting is required.

Bloodshot and an independent decode must agree on the display dimensions, frame count, clock and pixels. The reader requests each frame at the rational time given by `bloodshot.edit.Timebase`. Rea checks the returned frame number, compares the display hashes with the independent decoder and checks repeated reads against the first pass. Look for `Verified … pictures directly with Bloodshot VideoSource`. If the reader fails a check, Rea discards that attempt and retries once with a lossless movie, provided the source file is unchanged. Any persistent picture disagreement stops the import.

Other inputs and retries use a temporary movie with a numbered frame clock. At up to 2 GiB of pixel data, Rea can write the temporary roll as BGRA. Larger jobs use QTRLE compression. Budget separately for key pictures, corrections and the final movie. Its presentation times come from the source. See [the measured effect on writes](verification.md#direct-input-with-bloodshot).

For sRGB, wider primaries or HDR, Rea measures the decoder's BGRA code values. The internal RGB movie carries no transfer or primary tags. This prevents a second color conversion inside Bloodshot. The original tags stay on the project clock. Use `--native` to verify original sample values, format and color metadata at delivery. Preview images are unsuitable for judging HDR brightness. Rea does not grade or tone-map them.

A direct render of a take with native planes streams the verified Bloodshot frames into plane conversion and FFV1 encoding. This skips a second full display roll during export. Leave room for the encoded FFV1 file and its retimed copy. The final check compares presentation times as well as hashes on both the display and native streams. A fast packet clock is only a proposal. If it disagrees with decoded timestamps during import, Rea rescans using the full decoded clock.

On an unlayered key picture, Rea can reject a motion estimate early if two interleaved grids both predict a clear increase in pixel error. Close calls still go to Bloodshot. A supported motion must beat the held draw over the whole viewport. This heuristic can miss a small useful move. Inspect base frames and camera coverage before relying on a path. All delivered frames undergo the same verification.

Rea measures correction area against the rendered scene. A clean frame needs no display correction file. Local changes can use spans. Large dense display differences can use a reversible color transform and horizontal differences before Zstandard compression. The transform preserves every channel, including hidden colors. Native sample-plane differences retain their existing layout.

This version reads the previous sparse and dense files. Keep the matching executable or source revision with a take. An older reader may reject the new display format. Before reclaiming disk space, render into a fresh location and verify picture, clock and any included audio. A smaller correction payload has no effect on the number of editable shapes.

## Exchange and evaluate

Use `./rea probe clip.mp4` to inspect the clock before sending times to another tool. In `rea.probe.v1`, `pts` are absolute ticks and `duration` is the span in ticks. `duration_ticks` names that span explicitly. Each tick lasts `num / den` seconds. Use `duration_s` when another program expects seconds. `duration_ns` is rounded once from the tick count. To time frame `i` from the beginning use `(pts[i] - pts[0]) * num / den`. This preserves variable exposure lengths and nonzero starts.

Choose the check for the package in hand. Both validation paths are local.

```sh
./rea videomd imported --check-format    # Portable VIDEO.md, after ./rea setup-tools
./rea videomd reviewed --check-index     # Rea source, shot boundaries, keys and required files
./rea videomd reviewed --check           # Both checks
```

Pass `--reviewed reviewed` to `study`, `plan`, `moments`, `videomd` or `capsule-draft`. The editor’s selected role is carried into the timeline and plan. The original suggestion stays in `role_hint`. If a role is cleared, the suggestion becomes active again. The default reusable draft retains common story vocabulary such as hook, proof and payoff. Adjacent identical beats share a single instruction while each shot keeps its own clock. Arbitrary notes and labels remain private unless you explicitly include source evidence.

The Capsule JSON preview keeps `current_run_input_may_reuse_literal` false. Some consumers require true. Keep the policy and use a reviewed `VIDEO.md` with such a consumer. Inspect its stills, captions, decisions and notes before any transfer. A successful format check alone says nothing about reuse permission or agreement with source pixels.

```sh
./rea capsule take -o analysis.json
./rea capsule-draft take --name trial -o draft
./tests/corpus -o signals
./rea benchmark signals/cases.json -o measured --strict
```

Open `measured/evaluation.html` offline to sort by correction area or import time, separate development and held-out cases and inspect each clip. The blue graph shows the fraction of display pixels needing correction on each frame. For clips over 256 frames it shows the highest value in each consecutive group, including the exact frame number of the first peak. The final group can be shorter. Use the slider or arrow keys to investigate one span. The chart never averages a brief error away. An exact delivery can still rely on substantial correction data.

The same folder contains a text report and the full evaluation JSON. The browser file embeds those measurements, case identifiers and input hashes. It contains no video, audio or preview stills. Keep the reports private if the labels reveal sensitive information.

Blood writes both Capsule exports. Retaining original text requires `--keep-source-text`. Check the selected evidence before sharing. No command here starts a hosted generation job. Look at misses by group, runtime and disk usage alongside the totals. The generated fixtures are regression tests. For a held-out evaluation, supply independent footage and labels before running the detector. See [coverage](coverage.md) and [recorded checks](verification.md).
