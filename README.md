# Rea for Bloodshot

Reconstruct a local video as editable [Bloodshot](https://github.com/anomalyco/bloodshot) scenes, inspect the shots, and check the result against every decoded frame. Rea runs locally in Blood. FFmpeg handles codecs and an independent decode. There is no service account, inference API, model download or background daemon.

This is a clean-room reimplementation of the local reconstruction workflow described in the [Rea Video CLI guide](https://github.com/JuneYaooo/rea-video/blob/1915b89e05c92f9b7b83714ad3b73e23125e8a5b/docs/en/cli.md). The source, algorithms and tests here were written independently. Shot decisions and corrections live in each project. The tool omits hosted generation, production-origin guesses, global memory, OCR, speech recognition and stem separation.

```sh
./rea setup
./rea remake input.mp4 -o take
./rea verify input.mp4 take/master.mov
./rea frame take 0 -o first.png
```

Open `take/report.html` to play the reference, see the uncorrected Bloodshot reconstruction, and inspect amplified differences. Click a shot or the peak correction count. Large films use a smaller set of previews. The measurements cover every frame at full resolution.

Use a new output path each time. Keep the entire take private. Its key pictures, differences, previews, captions and optional sound can reproduce source material.

## Take it into Bloodshot

```sh
./rea timeline take -o editor
./rea render editor -o from-bloodshot.mov
./rea verify editor from-bloodshot.mov
./rea project validate editor/finished.json
./rea project still editor/finished.json --engine vulkan --at @key1 -o key.png
./rea project render editor/finished.json --engine vulkan --frame-hashes -o preview.mp4
```

`timeline` creates a portable, silent project from a saved take without opening the original video or master. It uses native solid generators, animated transforms, shot markers and still backgrounds. Use **layers.json** to change the artwork. **finished.json** adds transparent correction tracks only where the native renderer differed. Hide those tracks before changing the recovered layers. A correction is valid for the original composition.

For a tracked pan, Rea tests whether one still can explain a series of integer translations. It joins newly revealed pixels into the background only if every overlapping pixel agrees. A direction change can reveal both edges of the same background. Other shots use traced shapes, foregrounds over stills, or measured camera transforms on key pictures.

Rea checks Bloodshot’s Vulkan readback before video compression. `proof.json` records a SHA-256 digest for every reconstructed display frame and the number of color pixels that needed replacement. If filtering introduces a one-level error near an edge, Rea retries with four identical texture samples per correction pixel and checks the whole timeline again. The example MP4 above is a lossy viewing copy.

`./rea render editor` asks the native compositor for each finished picture and uses `clock.json` to restore the original presentation intervals in a silent lossless BGRA8 MOV. It needs only the editor folder. A changed composition, invalid clock or failed decode blocks delivery. Use `./rea frame editor 0 -o still.png` for one picture. After changing `layers.json`, use `./rea render editor --edit -o revised.mov` to omit the correction track. The edited movie is checked against the edited GPU render. The returned verdict measures the changes against the reference. Keep `take/master.mov` for full native sample depth and any opted-in sound.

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
| Compile trusted Blood edits | `./rea film take --edit -o authored.mov` |
| Check the recovered rig with Bloodshot | `./rea stage take --lint --json` |
| Adjust a shot in one still | `./rea stage take --still look.png --at f12 --set shot=1 --set zoom=1.1` |

`decompose` builds the take without a master. Use `review.json` from a survey or **Save review** in the report. Reviews are bound to a source digest. Shot starts must increase from zero. Keys must fall inside the shot. Omit a key to let Rea select one. Read `VIDEO.md`, `video/shots/`, `breakdown.json` and `bloodshot-qa.json` for shot plans, palette, light, motion, cues and measured defects.

Edit `scene.json` for a data-only workflow. Frame numbers begin at zero and end bounds are exclusive. To add a moving panel, append this object to `overlays` for a clip of at least 24 frames.

```json
{"kind":"rect","start":0,"end":24,"x":16,"y":20,"width":32,"height":32,"dx":48,"rgb":16753920}
```

Overlays support `rect`, `circle` and `text`. Positions and sizes use pixels, colors use packed RGB and opacity runs from 0 to 1. Text accepts `text` and `size`. In `--edit` mode, overlays composite after correction. If a drawing or camera transform changes, that frame skips its old correction. Edits and stills use display precision.

Only `film` compiles the take’s `film.blood`. Review third-party code first. It supplies loops, motion paths, colors and plate placement over the saved poses. Large irregular runs can remain data-driven. Use `./rea film take --stage --lint --json` to inspect authored geometry. Stage controls include `shot`, `zoom`, `pan.x`, `pan.y` and `roll`. Prefix frame positions with `f`.

Sound delivery is opt-in. Use `--sound` for supplied speech or effects. The first audio stream becomes time-aligned PCM24 with a checked sample hash. Use `--silent` to omit sound on replay. An embedded text track or `--srt FILE` supplies timed SRT and ASS files. Edit `captions.srt` and run `./rea render take --edit --burn-captions -o titled.mov` to typeset the cues with Bloodshot.

## Installation and limits

The tested host is Ubuntu 24.04 x86-64 with Bash, Git, curl, unzip, xz, APT indexes including Universe, GCC host libraries, the usual X11, Wayland, Mesa Vulkan, text and image runtime libraries, and Fontconfig. Software Vulkan works. Setup downloads Clang 20, wgpu-native 29.0.1.1, FFmpeg 8.1.4 shared, fonts and headers below `target/`. The release archives have pinned checksums. The [pinned Bloodshot revision](https://github.com/anomalyco/bloodshot/commit/d3585dc2473cb2bb86b89c405bec1aa82001fc01) supplies Blood 0.0.23 and its packages. Setup needs a network connection and does no system installation. The first project or film command can compile additional local tools.

Use `BLOODSHOT_ROOT` for a matching checkout. See `scripts/environment` for runtime overrides and `./rea engine help` for the upstream CLI. No source changes to Bloodshot are required.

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
REA_TEST_LARGE=1 REA_TEST_CODECS=1 REA_VALIDATE_VIDEOMD=1 ./rea e2e --keep --film
```

The end-to-end suite uses `jq` and generates its own footage locally. `--film` also renders a standalone editor for every fixture. `REA_TEST_CODECS=1` exercises the additional encoders in the pinned Linux toolchain. `REA_TEST_LARGE=1` includes UHD, long sequences and an 8K boundary test. The optional package validator uses `uvx videomd==1.2.0`. Verification returns 0 for a match and 1 for a mismatch or processing failure. Invalid CLI arguments return 2. `compare` writes diagnostics even when videos differ. See [verification results](docs/verification.md) for the tested scope and upstream failures.
