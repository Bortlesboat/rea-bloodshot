# Rea command guide

[First render](../README.md#first-render) · [Choose a command](#choose-the-smallest-useful-output) · [Architecture](#how-a-take-works) · [Author a film](#make-an-original-film) · [Bloodshot projects](#take-it-into-bloodshot) · [Verification](#what-exact-means) · [Editing](#review-and-edit) · [Setup](#installation-and-limits) · [Tests](#reproduce-the-checks)

Run these commands from the checkout root. Use fresh output names when trying a second approach. For an end-to-end project, follow [Two renders](../films/two-renders/) or the [production guide](production.md).

## Choose the smallest useful output

| Goal | Command | Keep |
| --- | --- | --- |
| Make editable cels | `./rea cels input.mp4 -o art` | [Replay, retime, recolor and export SVG](cels.md) |
| Read the film | `./rea survey input.mp4 -o survey` | Open [`notebook.html`](production.md#read-the-shot-book). It includes key pictures, shot timing and motion peaks. Use `--marks-only` for timing and cuts alone. |
| Update a shot book | `./rea index take -o book --review notes.json` | A portable `VIDEO.md` package with the selected full-size stills. The cut list stays fixed. [Use `--source` for new stills](production.md#change-a-key-without-storing-a-recovery-stream) on a measurement-only take. |
| Import a Bloodshot timeline | `./rea direct films/llm/source --shot-map > lesson.json` | [Keep authored cuts and beat names](production.md#reuse-the-authored-timeline) with `survey --shot-map lesson.json`. |
| Edit exact cut positions | `./rea survey input.mp4 --scrub -o trim` | Open `cuts.html` offline to inspect every exposure. [Download the edit list and reimport it](production.md#edit-the-cuts). |
| Measure a reconstruction | `./rea decompose input.mp4 --measure-only -o measure` | A native scene, measured correction costs and visual report. Reimport to recover the source pixels. |
| Get a preview with the import | `./rea decompose input.mp4 --measure-only --preview -o first` | Play `first/drawing.mp4`. Omit `--measure-only` to keep a recoverable project alongside it. |
| Replay and check the drawing | `./rea code-remake measure -o draft --preview` | Silent `drawing.mp4` with verified pre-encode hashes. Use a constant-rate, even-sized source with square pixels. For [variable-rate input](production.md#review-an-uncorrected-mp4) use `./rea render measure --base -o drawing.mov`. |
| Compare a first drawing | `./rea code-remake take -o comparison` | Watch `base.mov`. Use `uncorrected` in `quality.json` for that drawing. Inspect `editor` for the [separate correction costs](production.md#what-happens-when-tracking-fails). |
| Make a recoverable take | `./rea decompose input.mp4 -o take` | Everything required to regenerate the master. |
| Make a lossless master | `./rea remake input.mp4 --sound -o take` | The take plus a verified master with authorized audio. |
| Refresh a comparison | `./rea report take --frame 42 -o review.html` | Rebuild a sharper offline comparison directly from a recoverable take. The [report guide](production.md#rebuild-a-comparison) explains what gets checked. |
| Inspect an actor | `./rea drive take --track f0-l0 --paint 008cff --dry-run -o path` | Source-bound placements for a track found in `production.json`. |
| Collect shot notes | `./rea review take --standalone --title "Cut one" -o director.html` | A single file with full-size pictures and [editable shot decisions](production.md#direct-the-shot). Add `--speech speech --audio-previews` for private listening checks. |
| Send a review copy | `./rea study take --title "First edit" -o book` | An offline shot editor, PDF, timed evidence and replay instructions. |

**All 31 operations in the [command comparison](coverage.md) have Blood entry points.** Bloodshot supplies the drawing, 3D geometry, lighting, timeline and renderer. Blood also handles [camera measurements](production.md#read-the-camera-path), tracking, shot history, [parallel rebuilds](production.md#rebuild-only-dependent-shots), verification and editorial exports. FFmpeg and FFprobe handle codecs, stream metadata and independent decoding. The HTML controls work offline with JavaScript. Run `./rea help review` or `./rea COMMAND --help` to inspect the options.

`survey` writes `VIDEO.md`, an offline shot book and timestamped evidence. For a portable review, export your changes from `director.html` and run `./rea apply-review take review_answers.json --by editor -o revised`.

An offline study includes a searchable PDF, a shot review and a timing index. The compact form saves the book and omits the master and correction archive. Keep the original movie for a rebuild. Choose the same audio setting both times.

```sh
./rea models
./rea study input.mp4 --compact --title "First edit" -o book
./rea study input.mp4 --from-study book -o rebuilt
./rea verify input.mp4 rebuilt/take/master.mov
```

For speech recognition, run `./rea setup-speech base.en` once. It builds the local [whisper.cpp](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.9.6) decoder and downloads checked weights. For text recognition, run `./rea setup-ocr` to stage Tesseract. The default face detector, stem split, PDF, review and picture diagnostics work with the base install. See the [production guide](production.md#separate-measurements-from-editorial-judgment) for script checks and the optional [uv](https://docs.astral.sh/uv/) adapters.

```sh
./rea remake input.mp4 --sound -o dialogue
./rea asr dialogue --align script.srt -o speech
./rea review dialogue --speech speech --standalone -o director-with-words.html
./rea diagnose input.mp4 dialogue/master.mov --standalone --sound -o inspection
```

Open `inspection/report.html` to [inspect a difference](production.md#diagnose-a-difference) by frame, compare synchronized crops or see the magnified error. For a silent picture comparison, omit `--sound`. To attach recognized words to a review, run `asr` on the same take with sound so the source, picture clock and audio digest agree.

See the [three-panel inspection film](../examples/inspect/) for checking a timed mask alongside the original and replacement. Every shot is addressed by its starting frame. A display match alone cannot tell you which parts you can redraw.

To evaluate results from your own labeled clips, open the [evaluation guide](production.md#exchange-and-evaluate). The offline report separates the first render from the recovered delivery and shows where the most pixels changed.

## How a take works

| Stage | Code | Evidence to inspect |
| --- | --- | --- |
| Read | [Clock](../src/clock.blood), [import](../src/import_reader.blood) and [sampling](../src/survey_grid.blood) | `probe` reports stream ticks, time base and seconds. `survey` reads picture changes without building a master. |
| Choose shots | [Cuts](../src/cuts.blood) and [decisions](../src/review.blood) | `breakdown.json` keeps frame evidence. Use `review.json` to correct an automatic boundary. Frame zero opens the first shot. A stop frame belongs to the next range. |
| Rebuild | [Scan](../src/scan.blood), [authored drawing](../src/author.blood) and [detail](../src/detail.blood) | `scene.json` and `film.blood` hold the reconstruction. `frames/` may contain source pictures. `detail/` holds corrections when the take requires them. |
| Edit | [Timeline](../src/timeline.blood) and [shot jobs](../src/job_run.blood) | `code-remake` writes an editable project and the uncorrected `base.mov`. Keep supplied shot results with the build receipt for later rebuilds. |
| Deliver | [Checks](../src/proof.blood) and [review](../src/report.blood) | The reference and master are decoded again. Read `verification.json` for the verdict and `report.html` for individual frames. |

### Upstream

The upstream renderer is [anomalyco/bloodshot](https://github.com/anomalyco/bloodshot). Rea has its own history. Setup reads the exact upstream commit from [scripts/BLOODSHOT_REV](../scripts/BLOODSHOT_REV). To inspect upstream changes in a fresh checkout while keeping the Rea branch on its own history, use the following commands.

```sh
./scripts/link-upstream
git remote get-url upstream
git fetch --no-tags upstream dev
git diff --stat "$(cat scripts/BLOODSHOT_REV)" upstream/dev
```

Setup links the [upstream URL](../scripts/BLOODSHOT_URL) automatically on a clone of `blooplabs-ai/rea-bloodshot`. This new remote fetches only `dev` and has pushes disabled. Forks can opt in with the same script. The script leaves `origin` and any existing `upstream` untouched. If a different upstream is configured, stop before fetching and inspect `git remote -v`. A fetch never changes the version that Rea builds. Review [the upgrade procedure](engine.md#update-deliberately) before adopting a new commit.

## Make an original film

```sh
./scripts/install-skill
./rea direct examples/original --check
./rea direct examples/original --lint
./rea direct examples/original --test
./rea direct examples/original --dev --stills poses --at f0,f63,f117
./rea direct examples/original -- --lint --json
./rea direct examples/original --render lesson.mp4 --backend ffmpeg
mkdir -p "$PWD/target/my-film"
./rea direct examples/original --build-to "$PWD/target/my-film/camera"
./rea audit examples/original/lesson.mp4 --delivery
```

The installer links [Rea Bloodshot](../skills/rea-bloodshot/SKILL.md) from this checkout into `~/.agents/skills/rea-bloodshot`. Invoke `/rea-bloodshot` in slash-command clients or `$rea-bloodshot` in Codex. Rerun the installer after the rename to migrate this checkout’s old link. The CLI also works without the skill. Copy [examples/original](../examples/original/) into your own directory and put trusted top-level `.blood` files in namespace `film`. Run from a shell with access to the checkout. Rea copies the current film sources into the shared `target/direct` build workspace, supplies the package manifest and compiles `film.main`. That workspace persists between builds. Keep private source files out of shared caches. Assets and relative outputs resolve from the **film directory**. The engine checkout stays unchanged.

`--check`, `--lint` and `--test` immediately after the directory run Blood compiler checks. Use `--` to send a matching option to the film. In the example, `-- --lint --json` checks the whole scene with Bloodshot. The default is a release build. `--dev` compiles a faster development build and forwards the rest to the film. `--build` prints the compiled path for repeated use until the next build. Run that executable from the film directory. Use `--build-to FILE` to reserve a binary for a long render. Its parent directory must exist and the output name must be new, even when the existing name is a dangling link. `--dev --build-to FILE` makes the same guarantee for a development build.

For several references, survey each into its own directory. Mark each source’s role, review proposed boundaries, and record which framing, timing or transitions explain your new subject. A survey uses the local video file. See the [short film study](reference-studies.md) for a repeatable method and [Bloop Clips](https://github.com/blooplabs-ai/bloop-clips) for a full 61-second production, a scene-by-scene map and a bidirectional frame comparison. The original film uses no reference pixels or sound.

## Take it into Bloodshot

For a compatible H.264 clip, the [reader](../src/import_reader.blood) opens the compressed movie with `bloodshot.VideoSource`. Bloodshot’s rational clock selects each picture. Rea checks the frame numbers, timestamps and pixels against an independent decode. If the checks disagree, Rea discards the attempt and retries once with a temporary lossless movie. [See the input requirements and storage estimates](production.md#storage-and-migration).

Follow one frame through the code. The [scanner](../src/scan.blood) reads the picture and tracks motion with `AnchorTracker`. The [painter](../src/scene.blood) places the image and shapes in a Bloodshot scene. The [measurement pass](../src/proof.blood) compares the drawing to the decoded frame and calls `bloodshot.verify_picture`. The [editor exporter](../src/timeline.blood) turns the scene into a portable timeline.

During [delivery](../src/delivery.blood), `bloodshot.SceneReader` draws the base and any active overlays. Rea applies the saved pixel corrections when you request an exact replay. The [audio pass](../src/spectral.blood) also uses Bloodshot’s inverse FFT when estimating a voice stem. Run `./tests/stems` to check that the separated signals sum back to the mix.

```sh
./rea timeline take -o editor
./rea render editor -o from-bloodshot.mov
./rea verify editor from-bloodshot.mov
./rea project validate editor/finished.json
./rea project still editor/finished.json --engine vulkan --at @key1 -o key.png
./rea project render editor/finished.json --engine vulkan --frame-hashes -o preview.mp4
```

`timeline` creates a portable project from a saved take without opening the original video or master. It uses native generators, animated transforms, shot markers, still backgrounds and rectangular regions of moving art. When a take includes sound, the editor carries the selected audio and timing evidence. The native picture JSON is silent. Use `./rea render editor` to include that sound. Use **layers.json** to change the artwork. **finished.json** adds transparent correction tracks only where the native renderer differed. Hide those tracks before changing the recovered layers. A correction is valid for the original composition.

For a tracked pan, Rea joins newly revealed regions into a still when every overlapping pixel agrees. It can separate a toolbar, footer and other stationary graphics. If one solid or translucent subject moves across that view, Rea can test a foreground model against the differing pixels and recover a separate outline and path. Check the estimated background and occlusion counts in `production.json` before moving anything. A conflict left unexplained blocks the proposed decomposition.

On suitable flat backgrounds, Rea separates motion bands from held labels. Each piece gets a position and an interval. A recognized slider becomes an animated track and knob. Held regions share a lossless media file, with one sample per hold, so a project can contain more than 64 stills. The default cut detector also checks local changes within a mostly fixed layout. `--threshold` selects the global change detector alone.

Rea checks Bloodshot’s Vulkan readback before video compression. `proof.json` records a SHA-256 digest for every reconstructed display frame and the number of color pixels that needed replacement. If filtering introduces a one-level error near an edge, Rea retries with four identical texture samples per correction pixel and checks the whole timeline again. The example MP4 above is a lossy viewing copy.

`./rea render editor` asks the native compositor for each finished picture and uses `clock.json` to restore the original presentation intervals in a lossless BGRA8 MOV. Add `--silent` to drop any included sound. It needs only the editor folder. A changed composition, invalid clock or failed decode blocks delivery. Use `./rea frame editor 0 -o still.png` for one picture. After changing `layers.json`, use `./rea render editor --edit -o revised.mov` to omit the correction track. The edited movie is checked against the edited GPU render. The returned verdict measures the changes against the reference. Keep `take/master.mov` for full native sample depth.

A take also includes **edit.json** after a successful remake. It cuts the checked master into one picture-addressed clip per shot. If Rea found drawable geometry, **take/layers.json** substitutes native generators for those portions. These quick projects can reference the master. The separate `editor` folder above is self-contained.

## What exact means

* Rea compares every BGRA8 channel including alpha, dimensions, sample aspect ratio, color primaries and transfer, relative presentation times, frame count and end time. It publishes the lossless MOV only after a second decode succeeds. A single different pixel or presentation tick fails exact verification.
* Supported YUV and high-depth inputs default to native sample preservation. Use `--native` to request the same check for other supported sources. Rea stores a second set of differences and checks the original sample layout, range and matrix using a lossless FFV1 master. Some packed and big-endian inputs use equivalent planar or little-endian storage. Use `--bgra` to request display-only PNG samples, including when verifying a display-only export of YUV or high-depth input.
* A flattened movie cannot uniquely identify its original objects, layers, fonts, occluded pixels or production method. Rea estimates geometry and motion, then stores compressed corrections. A simple animation can need none. Textured or rapidly changing footage can need corrections across most pixels. The report exposes those costs.
* The guarantee is per successful check in the same rendering and decoding environment. Encoded bytes, container metadata, original start offsets, dynamic HDR metadata, secondary video streams and the original editor file are outside it.

## Review and edit

| Action | Command |
| --- | --- |
| Inspect the presentation clock | `./rea probe input.mp4` |
| Survey cuts, create a visual notebook and export `VIDEO.md` | `./rea survey input.mp4 -o survey` |
| Use revised shot starts, keys and notes | `./rea remake input.mp4 -o reviewed --review survey/review.json` |
| Supply zero-based starts | `./rea remake input.mp4 -o manual --cuts 0,45,120` |
| Adjust cut sensitivity | `./rea decompose input.mp4 -o analysis --threshold 0.09` |
| Print measured totals | `./rea summary take` |
| Rebuild a master from the take | `./rea render take -o replay.mov` |
| Inspect geometry before corrections | `./rea render take --base -o base.mov` |
| Measure two videos and show the worst frame | `./rea compare input.mp4 base.mov -o diff` |
| Export data-only edits | `./rea render take --edit -o revised.mov` |
| Replace a moving region on a restored take | `./rea render take --edit --patch actor.mov -o revised.mov` |
| Check a replacement independently of the take | `./rea verify input.mp4 revised.mov --patch actor.mov` |
| Compare flash flags on the same frame clock | `./rea audit delivery.mp4 --strict --reference input.mp4` |
| Record a replacement benchmark | `./tests/benchmark-recast input.mp4 actor.mov revised.mov evidence --delivery delivery.mp4` |
| Compile trusted Blood edits | `./rea film take --edit -o authored.mov` |
| Check the recovered rig with Bloodshot | `./rea stage take --lint --json` |
| Adjust a shot in one still | `./rea stage take --still look.png --at f12 --set shot=1 --set zoom=1.1` |

`decompose` builds the take without a master. Use `review.json` from a survey or **Save review** in the report. Reviews are bound to a source digest. Shot starts must increase from zero. Keys must fall inside the shot. Omit a key to let Rea select one. Read `VIDEO.md`, `video/shots/`, `breakdown.json` and `bloodshot-qa.json` for shot plans, palette, light, motion, cues and measured defects.

Edit `scene.json` for a data-only workflow. Frame numbers begin at zero and end bounds are exclusive. To add a moving panel, append this object to `overlays` for a clip of at least 24 frames.

```json
{"kind":"rect","start":0,"end":24,"x":16,"y":20,"width":32,"height":32,"dx":48,"rgb":16753920}
```

Overlays support `rect`, `circle` and `text`. Positions and sizes use pixels, colors use packed RGB and opacity runs from 0 to 1. Text accepts `text` and `size`. In `--edit` mode, overlays composite after correction. If a drawing or camera transform changes, that frame skips its old correction. Edits and stills use display precision.

For a flat source with a moving subject, see [Replacing a moving region](timed-patch.md). Supply a straight-alpha video containing the repaired background and new action. `--edit --patch` verifies and restores the original base, composites one patch per presentation time and draws overlays last. Rea rejects a changed base or a different clock. Both `survey` and `decompose` write a [cadence report](timed-patch.md#read-the-cadence) for checking repeated exposures.

Only `film` compiles the take’s `film.blood`. Review third-party code first. It supplies loops, motion paths, colors and plate placement over the saved poses. Large irregular runs can remain data-driven. Use `./rea film take --stage --lint --json` to inspect authored geometry. Stage controls include `shot`, `zoom`, `pan.x`, `pan.y` and `roll`. Prefix frame positions with `f`.

Sound delivery is opt-in. Use `--sound` for supplied speech or effects. The first audio stream becomes time-aligned PCM24 with a checked sample hash. For aligned AAC tracks, [`--copy-aac`](production.md#preserve-a-short-final-aac-packet) keeps the original packets, priming and final presentation length. Run `verify --aac` for a packet and sample comparison. Use `--silent` to omit sound on replay. An embedded text track or `--srt FILE` supplies timed SRT and ASS files. Edit `captions.srt` and run `./rea render take --edit --burn-captions -o titled.mov` to typeset the cues with Bloodshot.

### Edit recognized lettering

```sh
./rea setup-ocr
./rea lettering take -o type-draft
./rea project validate type-draft/type.json
./rea project still type-draft/type.json --engine vulkan --at f0 -o lettering.png
```

This optional pass looks at held pieces on a solid background. It compares English OCR on a contrast mask and the original art, estimates lines, size, alignment and color spans, and writes candidate native text clips into **type.json**. Inspect **recognition.json** for each decision and **layers.json** for the original artwork. Uncertain pieces stay images. Review the spelling, font and placement before using the draft. These type substitutions are approximate. Keep the checked editor for exact playback.

On the tested Linux host, `setup-ocr` uses an existing Tesseract installation with English data or extracts packages from the local APT indexes under `target/ocr`. `REA_TESSERACT` can point to an existing executable. Use it for `lettering` or `study --ocr`.

### Inspect the delivered movie

For a moving replacement, run the [recast benchmark](timed-patch.md#record-a-benchmark) before adding titles or additional effects. Its report separates unexpected edits, unchanged pixels and problems that also occurred in the source. A clean pixel comparison alone cannot establish that a gesture looks convincing or a hidden surface was reconstructed well.

```sh
./rea audit delivery.mp4 --delivery --sound > audit.json
./rea verify input.mp4 take/master.mov --sound
./rea verify input.mp4 from-bloodshot.mov --bgra --sound
```

Use the sound checks for a take imported with `--sound`. `verify` checks the audio’s decoded PCM24 hash, sample rate, channels and timing against the source. `audit` checks one delivery on its own. It streams decoded RGB through Bloodshot’s picture scanner, with frame spans and positions for flashes, black edges, low luminance and freezes. The default mode and `--strict` report small-patch flash notices as advisories. `--strict` also rejects black edges, low light and holds that reach the scanner thresholds. `--loop` adds a separate tail-to-head scan without changing the frame count in the main result. The scanner expects constant-rate video from 1 to 240 fps and allows timestamp rounding. Reconstruction and comparison still support variable timing.

For delivery audio, `audit --sound` analyzes up to 256 MiB of decoded stereo at 48 kHz with the engine’s loudness, clipping, DC, seam, stereo and noise checks. Inspect both the report and the actual footage. Automated checks cannot judge the script, casting, permissions or whether every person will find a moving pattern comfortable.

### Check a final export

| Mode | Fails the check when |
| --- | --- |
| `audit` | The scanner reports a flash violation or the picture clock is invalid. |
| `audit --strict` | Any of the above, plus a black head or tail, crushed light or near-frozen stretch at the scanner thresholds. |
| `audit --delivery` | Any of the above, plus any warning, including small-patch flashes and warnings at a requested loop boundary. |
| `audit --delivery --sound` | Any of the above, a missing or unmeasurable first audio stream, a failed Bloodshot audio check, any click or clipped sample, or a failed independent measurement. |

Use the last mode on a finished MP4 or MOV with a timed soundtrack. For a silent export, omit `--sound`. The [independent meter](../src/finish_meter.blood) decodes the encoded track again with FFmpeg’s EBU R128 filter. The measured true peak must be at or below −1 dBTP, and integrated loudness must differ from Bloodshot’s reading by **less than 0.5 LU**. A source WAV can pass and its AAC encode can still exceed the ceiling. Check each final file.

The first audio stream needs a declared start and duration. Its start and end must each be within half a video frame of the first and last **presentation boundaries**. Rea converts the start timestamp and duration from integer ticks in each stream’s time base. It falls back to the declared decimal seconds when audio ticks are unavailable. The container clock excludes the padding at the end of decoded AAC. Endpoint checks cannot detect a slip in the middle of a track. Check impacts and speech against the picture at several points.

```sh
./rea audit delivery.mp4 --delivery --sound --reference original.mp4 > comparison.json
jq '{passed, delivery, flash_frames, flash_warning_frames}' comparison.json
```

Use a reference with the same frame geometry and clock. The two sets of ranges separate violations from advisories. Each records frames flagged only in the reference, only in the candidate, or in both. A shared flag never removes a failure. Read the **top-level** `passed` value and the process status. The nested scanner verdict keeps its original severity. A missing meter or unreadable input can stop the command before it emits JSON.

## Installation and limits

### Host and packages

The tested host is Ubuntu 24.04 x86-64 with Bash, Git, curl, `build-essential`, `flock`, tar, gzip, `sha256sum`, patch, unzip, xz, `apt-get`, `dpkg-deb`, APT indexes including Universe, GCC host libraries, the usual X11, Wayland, Mesa Vulkan, text and image runtime libraries, and Fontconfig. Software Vulkan works.

Setup downloads Clang 20, wgpu-native 29.0.1.1, FFmpeg 8.1.4 shared, fonts and headers below `target/`. The release archives have pinned checksums.

### Toolchain

Setup verifies the checksum of [Blood 0.0.26](https://github.com/anomalyco/blood/releases/tag/v0.0.26) and keeps its standard store alongside the compiler. The [pinned Bloodshot revision](../scripts/BLOODSHOT_REV) provides the renderer and its package snapshot. The upstream package installer also provisions its original compiler. Rea selects 0.0.26 for compilation. The package installer and the compiler used by a production render are versioned separately. Setup needs a network connection and does no system installation. The first project or film command can compile additional local tools.

`BLOODSHOT_ROOT` can point at a Git checkout of the pinned commit. Rea archives the commit into a build directory under `target/`, sets the workspace toolchain and applies a [compatibility patch](../scripts/blood-0.0.26.patch) there. The patch handles the I/O error variant, makes a text copy explicit, restores older entry points and declares the UI message storage constraints required by Blood 0.0.26. For software H.264 exports with `print_roll` enabled, the patch also [fixes the number of encoding workers](verification.md#h264-print-reproducibility) to match the approved film settings.

A Linux font fallback in the build copy keeps text measurements and painted glyphs consistent when a title mixes Latin and East Asian characters. A fresh Linux setup includes Droid Sans Fallback. On an older local install, rerun `./rea setup` to stage the fallback under `target/native`. The installer preserves existing files. Check mixed-script alignment with `./rea engine test --only project_generator`. Local changes in the upstream checkout stay untouched and are excluded from the build. The cache key includes the engine commit, compiler version and patch digest. See `scripts/environment` for overrides and `./rea engine help` for the upstream CLI.

### Input limits

The input must be a decodable local file with a consistent first video stream, usable durations and strictly increasing presentation timestamps. The canvas limit is 7,680 pixels per axis and 35,389,440 pixels in total. Leave room for key pictures, corrections and the master. Allow extra space for a temporary lossless decode if the reader needs it. Unsupported clocks, formats and altered evidence fail explicitly.

Bloodshot’s stage uses a whole-number frame rate. Its project files use a fixed rational picture grid. Both forms of `./rea render` restore variable timing. Rea requests GPU evidence in ranges of at most 100,000 frames. Preview sessions stay open while Rea measures differences.

Use `./rea render editor` or `./rea frame editor` to apply the following display information automatically.

* Small or odd sizes get an even project canvas of at least 16 × 16. Rea removes the padding after GPU readback.
* Transparent frames pair straight RGB with a grayscale `frames/N-opacity.png` file. Rea decodes it with Bloodshot and checks the resulting BGRA bytes, including hidden colors. Directly viewing the opaque color project can expose colors that were originally transparent.
* Above the Linux single-canvas limit of 4,096 pixels per side or 8,388,608 pixels total, Rea renders smaller views of the same full-size project. It verifies each view and assembles the complete image. The upstream stage and project commands retain their platform limits. Large projects need enough memory for each active view.

### Configuration

Set overrides for a single command or shell. Leave these unset for a first install. The build does not require a `.env` file.

| Variable | Effect |
| --- | --- |
| `REA_NATIVE` | Supplies an existing Linux dependency tree. A nonempty value skips the native installer. |
| `BLOOD_BIN` and `BLOOD_STD_STORE` | Choose the film compiler and matching standard store. Both must pass the pinned checksums. |
| `BLOODSHOT_ROOT` | Supplies the pinned Bloodshot checkout. The installer archives the committed tree. |
| `BLOOD_CACHE_DIR` | Overrides the compiler cache at `$XDG_CACHE_HOME/rea-bloodshot` or `~/.cache/rea-bloodshot`. Use an absolute path outside the checkout. |
| `LP_NUM_THREADS` | Controls the llvmpipe software renderer. The launcher defaults to four workers. |
| `REA_ASR_BACKEND` | Select `native` or `faster-whisper` for speech. See [the audio guide](production.md#separate-measurements-from-editorial-judgment). |

### Troubleshooting

| Symptom | What to do |
| --- | --- |
| Setup fails before the first build | Run `./rea doctor`. Check `build-essential`, `flock` and the Ubuntu package indexes. The [engine guide](engine.md) covers constrained build hosts. |
| A compiler or source pin differs | Inspect the overrides above. Start a clean shell and rerun `./rea setup` and `./rea stack`. Preserve the failing log and avoid changing checksums. |
| Output already exists or an edit is stale | Pick a fresh output directory. Keep the old take, review and build receipt until the replacement verifies. |
| No subtitle is detected | Install `./rea setup-ocr`, then try `--ocr eng --ocr-band auto` with `study`. Inspect `packaging/ocr.json` and give an explicit rectangle if discovery chose the wrong row. |
| A visually similar render fails verification | Inspect the first mismatching frame and the clock. Use `diagnose` to see the differences and check the native pixel format before choosing display-only verification. |

## Reproduce the checks

The README strip comes from frames 10, 28, 53 and 88 of the actual Transit movie. After running the [first example](../README.md#run-the-included-example) from the checkout root, recreate the strip under `target/` with the staged codec tools.

```sh
(
    root=$PWD
    . scripts/environment
    ffmpeg -v error -n -i target/transit.rgb.mov \
        -vf 'select=eq(n\,10)+eq(n\,28)+eq(n\,53)+eq(n\,88),format=rgba,tile=4x1' \
        -frames:v 1 -threads:v 1 -compression_level 9 target/transit-strip.png
)
```

See the [measured results and limits](verification.md) for the tested inputs and versions. On Linux x86-64, `./tests/release` runs the native checks, native mesh fixtures, private film builds, mixed-script titles, review and timeline imports, Studio, OCR, seven labeled video cases and the codec and large-frame suite. It installs the optional local tools. To include the local speech and script checks, run `REA_TEST_NATIVE_ASR=1 REA_TEST_ASR=1 ./tests/release`. This builds the optional decoder and fetches the checked `base.en` model if needed. You can run a subset of the checks individually.

```sh
./rea demo --render Transit.rgb.mov --backend ffmpeg
./rea remake Transit.rgb.mov -o Transit
./rea timeline Transit -o Editor
./rea check
./rea lint
./rea test
./rea test --release
uv run --offline --no-project --no-config --python /usr/bin/python3 python -IB tests/guide.py
./tests/help
./tests/direct-private
./tests/timed-patch --film
./tests/inspect
./tests/scrub
./tests/anchors
./tests/preview
./tests/report
./tests/shot-map
./tests/diagnose
./tests/picture-clock
./tests/native-stream
./tests/aac
./tests/jobs
./tests/stems
./tests/study
./rea setup-speech base.en
./tests/speech
./tests/editor
./tests/evaluate
./rea setup-tools
./rea setup-ocr
REA_TEST_OCR=1 ./tests/studio
./tests/corpus -o signals
./rea benchmark signals/cases.json -o scores --strict
REA_TEST_LARGE=1 REA_TEST_CODECS=1 REA_TEST_OCR=1 REA_VALIDATE_VIDEOMD=1 ./rea e2e --keep --film
```

The [guide check](../tests/guide.py) tests local links and section targets. The [help check](../tests/help) verifies individual help output for every name in the [command comparison](coverage.md). Both run offline in the full release test.

For the complete upstream checks on Ubuntu 24.04, run `./tests/engine` after `./rea setup`. It stages the optional MagickWand development files in the local installation, runs the Bloodshot tests, checks for the movie integration result and fails if that suite was skipped. With a custom `REA_NATIVE` installation, make the FFmpeg and MagickWand headers and pkg-config records available yourself. The ordinary Rea survey and film paths do not need MagickWand.

Five physics tests exceed the VM instruction budget in Blood 0.0.26. The engine check runs those five on an untouched archive with the upstream 0.0.23 toolchain as well. On 0.0.26 it uses native worker scheduling for the five tests. The check compares the source of each test before running to make sure its inputs, simulation length and assertions are unchanged.

The end-to-end suite uses `jq` and generates its own footage locally. `--film` also renders a standalone editor for every fixture. After `./rea setup-ocr`, `REA_TEST_OCR=1` includes editable lettering. `REA_TEST_CODECS=1` exercises the additional encoders in the pinned Linux toolchain. `REA_TEST_LARGE=1` includes UHD, long sequences and an 8K boundary test. The optional package validator uses `uvx videomd==1.2.0`. Verification returns 0 for a match and 1 for a mismatch or processing failure. Invalid CLI arguments return 2. `compare` writes diagnostics even when videos differ. See [verification results](verification.md) for the tested scope and upstream failures.
