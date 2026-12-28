# Rea for Bloodshot

Make an original film in [Blood](https://github.com/anomalyco/blood), or take apart a local video and check a reconstruction against every decoded frame. Rea uses the [Baku Blood SDK](https://github.com/anomalyco/baku/tree/f7d63dcab9dda23f044940eb6e2dded764909d66/bindings/blood) for 3D scenes and [Bloodshot](https://github.com/anomalyco/bloodshot) for drawing, editing, rendering and quality checks. FFmpeg handles codecs and the independent decode. Processing stays local.

[Read the setup and 3D guide](docs/baku.md) before the first build. Setup builds the native Baku host from the pinned source on Linux x86-64. Allow time for a Rust build on a fresh machine. The scene language is Blood. The compiler versions for the Baku CLI and the film workspace are isolated.

**Try a finished film.** [How does an LLM work?](films/llm/) includes editable Blood code, the measured model experiment, two voice endings, sound effects, licensed fonts, English captions, cover art and rebuild checks. The clean lesson runs for 4,693 frames. The YouTube and Instagram cuts each run for 4,896 frames.

The upstream renderer is [anomalyco/bloodshot](https://github.com/anomalyco/bloodshot). Rea has its own history. Setup reads the exact upstream commit from [scripts/BLOODSHOT_REV](scripts/BLOODSHOT_REV). To inspect upstream changes in a fresh checkout while keeping the Rea branch on its own history, use the following commands.

```sh
git remote add upstream https://github.com/anomalyco/bloodshot.git
git fetch --no-tags upstream dev
git diff --stat "$(cat scripts/BLOODSHOT_REV)" upstream/dev
```

This is a clean-room reimplementation of the local reconstruction workflow described in the [Rea Video CLI guide](https://github.com/JuneYaooo/rea-video/blob/1915b89e05c92f9b7b83714ad3b73e23125e8a5b/docs/en/cli.md). The source, algorithms and tests here were written independently. Shot decisions and corrections live in each project. The core needs no service account, model download or daemon. Optional local text recognition uses Tesseract. There is no cloud generation, speech transcription or stem separation.

```sh
./rea setup
./rea stack
./rea remake input.mp4 -o take
./rea verify input.mp4 take/master.mov
./rea frame take 0 -o first.png
```

Open `take/report.html` to play the reference, see the uncorrected Bloodshot reconstruction, and inspect amplified differences. Click a shot or the peak correction count. Large films use a smaller set of previews. The measurements cover every frame at full resolution.

Use a new output path each time. Keep the entire take private. Its key pictures, differences, previews, captions and optional sound can reproduce source material.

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
./rea audit examples/original/lesson.mp4 --strict
```

The installer links the [Rea skill](skills/rea/SKILL.md) from this checkout into `~/.agents/skills/rea`. The CLI also works without the skill. Copy [examples/original](examples/original/) into your own directory and put trusted top-level `.blood` files in namespace `film`. Run from a shell with access to the checkout. Rea creates a temporary workspace next to the pinned engine, supplies the package manifest and compiles `film.main`. Assets and relative outputs resolve from the **film directory**. The engine checkout stays unchanged.

`--check`, `--lint` and `--test` immediately after the directory run Blood compiler checks. Use `--` to send a matching option to the film. In the example, `-- --lint --json` checks the whole scene with Bloodshot. The default is a release build. `--dev` compiles a faster development build and forwards the rest to the film. `--build` prints the compiled path for repeated use until the next build. Run that executable from the film directory. Use `--build-to FILE` to reserve a binary for a long render. Its parent directory must exist and the output name must be new, even when the existing name is a dangling link. `--dev --build-to FILE` makes the same guarantee for a development build.

For several references, survey each into its own directory. Mark each source’s role, review proposed boundaries, and record which framing, timing or transitions explain your new subject. A survey uses the local video file. See the [short film study](docs/reference-studies.md) for a repeatable method and [Bloop Clips](https://github.com/blooplabsai/bloop-clips) for a full 61-second production, a scene-by-scene map and a bidirectional frame comparison. The original film uses no reference pixels or sound.

## Take it into Bloodshot

```sh
./rea timeline take -o editor
./rea render editor -o from-bloodshot.mov
./rea verify editor from-bloodshot.mov
./rea project validate editor/finished.json
./rea project still editor/finished.json --engine vulkan --at @key1 -o key.png
./rea project render editor/finished.json --engine vulkan --frame-hashes -o preview.mp4
```

`timeline` creates a portable project from a saved take without opening the original video or master. It uses native generators, animated transforms, shot markers, still backgrounds and rectangular regions of moving art. When a take includes sound, the editor carries the PCM file and the timing evidence. The native picture JSON is silent. Use `./rea render editor` to include that sound. Use **layers.json** to change the artwork. **finished.json** adds transparent correction tracks only where the native renderer differed. Hide those tracks before changing the recovered layers. A correction is valid for the original composition.

For a tracked pan, Rea tests whether one still can explain a series of integer translations. It joins newly revealed pixels into the background only if every overlapping pixel agrees. A direction change can reveal both edges of the same background. Other shots use traced shapes, foregrounds over stills, or measured camera transforms on key pictures.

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
| Survey cuts and create a storyboard | `./rea survey input.mp4 -o survey` |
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

For a flat source with a moving subject, see [Replacing a moving region](docs/timed-patch.md). Supply a straight-alpha video containing the repaired background and new action. `--edit --patch` verifies and restores the original base, composites one patch per presentation time and draws overlays last. Rea rejects a changed base or a different clock. Both `survey` and `decompose` write a [cadence report](docs/timed-patch.md#read-the-cadence) for checking repeated exposures.

Only `film` compiles the take’s `film.blood`. Review third-party code first. It supplies loops, motion paths, colors and plate placement over the saved poses. Large irregular runs can remain data-driven. Use `./rea film take --stage --lint --json` to inspect authored geometry. Stage controls include `shot`, `zoom`, `pan.x`, `pan.y` and `roll`. Prefix frame positions with `f`.

Sound delivery is opt-in. Use `--sound` for supplied speech or effects. The first audio stream becomes time-aligned PCM24 with a checked sample hash. Use `--silent` to omit sound on replay. An embedded text track or `--srt FILE` supplies timed SRT and ASS files. Edit `captions.srt` and run `./rea render take --edit --burn-captions -o titled.mov` to typeset the cues with Bloodshot.

### Edit recognized lettering

```sh
./rea setup-ocr
./rea lettering take -o type-draft
./rea project validate type-draft/type.json
./rea project still type-draft/type.json --engine vulkan --at f0 -o lettering.png
```

This optional pass looks at held pieces on a solid background. It compares English OCR on a contrast mask and the original art, estimates lines, size, alignment and color spans, and writes candidate native text clips into **type.json**. Inspect **recognition.json** for each decision and **layers.json** for the original artwork. Uncertain pieces stay images. Review the spelling, font and placement before using the draft. These type substitutions are approximate. Keep the checked editor for exact playback.

On the tested Linux host, `setup-ocr` uses an existing Tesseract installation with English data or extracts packages from the local APT indexes under `target/ocr`. `REA_TESSERACT` can point to an existing executable. Only `lettering` needs this tool.

### Inspect the delivered movie

For a moving replacement, run the [recast benchmark](docs/timed-patch.md#record-a-benchmark) before adding titles or additional effects. Its report separates unexpected edits, unchanged pixels and problems that also occurred in the source. A clean pixel comparison alone cannot establish that a gesture looks convincing or a hidden surface was reconstructed well.

```sh
./rea audit delivery.mp4 --loop --strict --sound > audit.json
./rea verify input.mp4 take/master.mov --sound
./rea verify input.mp4 from-bloodshot.mov --bgra --sound
```

Use the sound checks for a take imported with `--sound`. `verify` checks the audio’s decoded PCM24 hash, sample rate, channels and timing against the source. `audit` checks one delivery on its own. It streams decoded RGB through Bloodshot’s picture scanner, with frame spans and positions for flashes, black edges, low luminance and freezes. Small-patch flash notices stay advisory. `--strict` makes picture-health warnings fatal. `--loop` adds a separate tail-to-head scan without changing the frame count in the main result. The scanner expects constant-rate video from 1 to 240 fps and allows timestamp rounding. Reconstruction and comparison still support variable timing.

For delivery audio, `audit --sound` analyzes up to 256 MiB of decoded stereo at 48 kHz with the engine’s loudness, clipping, DC, seam, stereo and noise checks. Inspect both the report and the actual footage. Automated checks cannot judge the script, casting, permissions or whether every person will find a moving pattern comfortable.

## Installation and limits

The tested host is Ubuntu 24.04 x86-64 with Bash, Git, curl, patch, unzip, xz, APT indexes including Universe, GCC host libraries, the usual X11, Wayland, Mesa Vulkan, text and image runtime libraries, and Fontconfig. Software Vulkan works. Setup downloads Clang 20, wgpu-native 29.0.1.1, FFmpeg 8.1.4 shared, fonts and headers below `target/`. The release archives have pinned checksums. Setup verifies the checksum of [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) and keeps its standard store alongside the compiler. The [pinned Bloodshot revision](https://github.com/anomalyco/bloodshot/commit/3894a0c3a6b49308cd407c9b5f72e5c6596698a4) provides the renderer and its package snapshot. The upstream package installer also provisions its original compiler. Rea selects 0.0.25 for compilation. The package installer and the compiler used by a production render are versioned separately. Setup needs a network connection and does no system installation. The first project or film command can compile additional local tools.

`BLOODSHOT_ROOT` can point at a Git checkout of the pinned commit. Rea archives the commit into a build directory under `target/`, sets the workspace toolchain and applies a [compatibility patch](scripts/blood-0.0.25.patch) there. It handles the new I/O error variant, makes a text record copy explicit and supplies a fixed recovery shutter without exposing private renderer state. Local changes in the upstream checkout stay untouched and are excluded from the build. The cache key includes the engine commit, compiler version, patch digest and Baku revision. See `scripts/environment` for overrides and `./rea engine help` for the upstream CLI.

The input must be a decodable local file with a consistent first video stream, usable durations and strictly increasing presentation timestamps. The canvas limit is 7,680 pixels per axis and 35,389,440 pixels in total. Provide disk space for a temporary lossless decode, key pictures, corrections and the master. Unsupported clocks, formats and altered evidence fail explicitly.

Bloodshot’s stage uses a whole-number frame rate. Its project files use a fixed rational picture grid. Both forms of `./rea render` restore variable timing. Rea requests GPU evidence in ranges of at most 100,000 frames. Preview sessions stay open while Rea measures differences.

Use `./rea render editor` or `./rea frame editor` to apply the following display information automatically.

* Small or odd sizes get an even project canvas of at least 16 × 16. Rea removes the padding after GPU readback.
* Transparent frames pair straight RGB with a grayscale `frames/N-opacity.png` file. Rea decodes it with Bloodshot and checks the resulting BGRA bytes, including hidden colors. Directly viewing the opaque color project can expose colors that were originally transparent.
* Above the Linux single-canvas limit of 4,096 pixels per side or 8,388,608 pixels total, Rea renders smaller views of the same full-size project. It verifies each view and assembles the complete image. The upstream stage and project commands retain their platform limits. Large projects need enough memory for each active view.

## Reproduce the checks

```sh
./rea demo --render Transit.rgb.mov --backend ffmpeg
./rea remake Transit.rgb.mov -o Transit
./rea timeline Transit -o Editor
./rea check
./rea lint
./rea test
./rea test --release
./tests/direct-private
./tests/timed-patch --film
REA_TEST_LARGE=1 REA_TEST_CODECS=1 REA_TEST_OCR=1 REA_VALIDATE_VIDEOMD=1 ./rea e2e --keep --film
```

The end-to-end suite uses `jq` and generates its own footage locally. `--film` also renders a standalone editor for every fixture. After `./rea setup-ocr`, `REA_TEST_OCR=1` includes editable lettering. `REA_TEST_CODECS=1` exercises the additional encoders in the pinned Linux toolchain. `REA_TEST_LARGE=1` includes UHD, long sequences and an 8K boundary test. The optional package validator uses `uvx videomd==1.2.0`. Verification returns 0 for a match and 1 for a mismatch or processing failure. Invalid CLI arguments return 2. `compare` writes diagnostics even when videos differ. See [verification results](docs/verification.md) for the tested scope and upstream failures.
