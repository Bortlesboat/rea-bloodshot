# Rea Bloodshot

Rebuild a local video, edit its timing and verify the result frame by frame. [Bloodshot](https://github.com/anomalyco/bloodshot) is the only rendering engine. Rea uses [Blood](https://github.com/anomalyco/blood) for drawing, 3D geometry, animation and sound design. FFmpeg handles codecs and independent measurements.

For flat animation with a fixed camera, [Cels](docs/cels.md) produces an editable two-file drawing. For pixel recovery, [remake](#first-render) preserves details that the first drawing missed. For a 3D performance, [author a scene](#make-an-original-film) with native Bloodshot meshes.

[First render](#first-render) · [The Jump Test](films/head-to-head/) · [Commands](docs/commands.md) · [Editing](docs/production.md) · [Benchmarks](#what-the-tests-show) · [Setup](#installation-and-limits) · [Checks](#reproduce-the-checks)

[![The Jump Test. Rea Bloodshot Cels took 31.31 seconds to reach a first 4K movie. Rea Video took 174.78 seconds.](films/head-to-head/evidence/results.webp)](films/head-to-head/)

On [one 766-frame 4K animation](films/head-to-head/), Rea Bloodshot Cels reached the first automatic MP4 in **31.31 seconds**. Stock Rea Video took **174.78 seconds**. Cels ran **5.58× as fast** at the median of four runs per tool and cut mean pixel error by **84.0%**. Peak process memory rose from 1.92 to 2.54 GiB. [See all timings and frame scores](films/head-to-head/#release-benchmark) or [verify a downloaded movie](films/head-to-head/release.md#verify-a-download).

## First render

Use Ubuntu 24.04 x86-64 with a C and C++ toolchain, a linker and current APT indexes including Universe. Software Vulkan works. [Check host requirements](docs/commands.md#host-and-packages) before the first install, which downloads the pinned toolchain, packages, fonts and codec libraries.

```sh
git clone https://github.com/blooplabs-ai/rea-bloodshot.git
cd rea-bloodshot
./rea --help
./rea doctor
./rea setup
./rea stack
```

The repository is private. Use a GitHub account with access. From an existing checkout start with `./rea doctor`. The command list, `./rea help direct` and `./rea doctor` work offline before installation. Setup needs the network. The stack check prints the pins and exercises native 3D mesh construction. The core renderer runs locally without a service account.

### Run the included example

[![Four shots from Transit. An orbit, a moving set of bars, a disc behind a grille and a red closing frame.](docs/transit.png)](examples/transit.blood)

*Four frames from [Transit](examples/transit.blood), the included example. The first run renders it, rebuilds it and checks all 96 frames.*

```sh
./rea demo --render target/transit.rgb.mov --backend ffmpeg
./rea remake target/transit.rgb.mov -o target/first-take
./rea verify target/transit.rgb.mov target/first-take/master.mov
./rea frame target/first-take 0 -o target/first.png
```

Expect **four shots, 96 matched frames, zero timing errors** and `"exact":true`. Open `target/first-take/report.html` locally. Drag **Wipe** to compare the first drawing with the reference, then inspect the amplified difference. The last command writes the first frame to `target/first.png`.

To try your own movie, substitute its path in `remake` and `verify`. Choose new output names for each attempt. Keep the entire take private. Key pictures, corrections and optional audio can reproduce the source.

### Rebuild an animation

For a short SDR H.264 or AV1 animation with a fixed camera, try [Cels](docs/cels.md). Get a silent movie and export a frame as editable shapes.

```sh
./rea cels input.mp4 -o animation
./rea draw-cels animation -o proof
./rea cel-svg animation 0 -o first.svg
```

The two-file animation project replays without the source. Change the ink colors or frame holds in `animation/sheet.json`. This is an approximate drawing. Use `remake` for recovery.

## What exact means

**The first drawing and the recovered master answer different questions.** The drawing can contain inferred shapes, moving cutouts, mesh deformations and selected images. `exact_before_detail` counts the frames it matched on its own. Rea records compressed differences so the recovered master can also restore what the drawing missed.

`verify` compares decoded pictures and timing. Supported high-depth and YUV sources also get native sample checks by default. A successful check applies to that file and environment. It does not recover a lost editor project, hidden geometry or original encoding. See [the exact checks and exclusions](docs/commands.md#what-exact-means).

## Choose the smallest useful output

| Task | Command | Inspect |
| --- | --- | --- |
| Rebuild flat animation | `./rea cels input.mp4 -o art` | [Color fills and an exposure sheet](docs/cels.md) |
| Find cuts and motion | `./rea survey input.mp4 -o survey` | [Shot book](docs/production.md#read-the-shot-book) and `VIDEO.md` |
| Measure an initial drawing | `./rea decompose input.mp4 --measure-only -o measure` | `report.html` and estimated correction sizes |
| Get a preview with the import | `./rea decompose input.mp4 --measure-only --preview -o first` | Silent `first/drawing.mp4` for [square-pixel, even-sized, constant-rate clips](docs/production.md#review-an-uncorrected-mp4) |
| Verify a fresh drawing | `./rea code-remake first -o draft --preview` | `draft/quality.json` and a new MP4 after checking every drawing against the project |
| Preserve a take for editing | `./rea decompose input.mp4 -o take` | `scene.json`, key pictures and differences |
| Compare before recovery | `./rea code-remake take -o comparison` | `base.mov` and `quality.json` |
| Rebuild with authorized sound | `./rea remake input.mp4 --sound -o full` | `./rea verify input.mp4 full/master.mov --sound` |

For a quick look, `decompose --preview` writes the MP4 during import. Use `code-remake --preview` when you need to verify that the project can draw it again. [Compare the two preview paths](films/two-renders/results.md#optional-preview-during-import).

Use `./rea help COMMAND` for command options. The [command guide](docs/commands.md) covers review files, captions, audio, optional models and [troubleshooting](docs/commands.md#troubleshooting).

## What the tests show

[The Jump Test](films/head-to-head/) compares the first uncorrected drawings from one silent 4K clip. Both tools had the same input and CPU allocation. The [separate general workflow check](films/head-to-head/#general-workflow-check) shows why the choice of algorithm matters.

**[Two renders](films/two-renders/)** compares [JuneYaooo/rea-video](https://github.com/JuneYaooo/rea-video) and this repository on the same silent input. [Try both on Transit](films/two-renders/checks/#try-both-on-transit), [rehearse without private assets](films/two-renders/#try-the-whole-workflow-without-private-artwork) or [run the benchmark](films/two-renders/checks/). Keep the automatic routing decision, four timed trials per side and both uncorrected movies. [Screen your own clip](films/two-renders/#screen-your-own-clip) with the same camera move, Rex sessions and side-by-side playback. [Open the verified release](films/two-renders/#watch-a-verified-copy) or [scrub all three pictures together](films/two-renders/#compare-every-frame) to see where the drawings diverge.

| Test | Result and scope |
| --- | --- |
| [The Jump Test](films/head-to-head/#release-benchmark) | Cels finished in 31.31 s versus 174.78 s at the median. During the jump, Cels matched 71 of 71 visible changes and Rea Video matched zero. Cels uses more memory and produces a larger file. |
| [Earlier Friendship Day test](films/friendship/results.md) | Before Cels, on the same 766-frame 4K shot, Rea Video took 153.88 s and Rea for Bloodshot took 971.25 s at the median. Both automatic drafts missed the jump. [Two hand-keyed versions](films/friendship/#second-directed-render-and-sound) restored the timing. |
| [First exports](films/two-renders/results.md) | On the four-second 4K shot, Rea Video finished in 32.49 s. Rea for Bloodshot took 132.46 s with 83.7% lower mean BGRA error. On the smaller Transit animation, Rea for Bloodshot finished first. [See both tools’ largest misses](films/two-renders/results.md#inspect-both-misses). |
| [Cut detection](docs/verification.md#nine-production-films) | On nine films, Rea found 94 of 97 labeled cuts on the exact frame, with nine extra detections. Rea Video found 83 with 15 extras. Five films informed tuning. |
| [Gradual edits](docs/verification.md#gradual-edits-and-shot-boundaries-29-december-2026) | Rea located 22 of 22 gradual edits within one frame of their midpoint on a 66-clip development set. |
| [Tracking](docs/verification.md#motion-before-recovery) | Across 7,488 development frames, camera and foreground changes lowered mean absolute BGRA error from 5.23 to 4.49. The new pass used 629 keys instead of 624. Estimated storage grew 1.7%. Sampled similarity fell slightly on 2 of 66 clips. |
| [Recovery](docs/verification.md#controlled-inputs) | The first drawing matched 779 of 1,248 controlled frames. All 1,248 matched after correction. On [The Last Light](docs/verification.md#restoration-and-intentional-edits), only 11 of 3,660 matched before correction. |

This project independently implements the local workflow described in the [Rea Video CLI guide](https://github.com/JuneYaooo/rea-video/blob/fc2879f92e7392311aa312bbba2fe5c1a7c30362/docs/en/cli.md). All 31 command names have Blood entry points. The [comparison table](docs/coverage.md) explains differences in options, formats and capabilities. Read [the timing runs](docs/verification.md#timing) alongside the inputs and quality checks.

## How a take works

The [reader](src/import_reader.blood) checks the picture clock. The [scanner](src/scan.blood) proposes shots and tracks motion. [Bloodshot draws the scene](src/scene.blood) and [Rea measures each frame](src/proof.blood). The [delivery step](src/delivery.blood) replays the approved project and checks the output. [Follow one frame through the pipeline](docs/commands.md#take-it-into-bloodshot).

[anomalyco/bloodshot](https://github.com/anomalyco/bloodshot) is the upstream renderer. Rea has its own Git history. Setup uses [the pinned commit](scripts/BLOODSHOT_REV). [Inspect upstream changes](docs/commands.md#how-a-take-works) and follow the [upgrade procedure](docs/engine.md) when changing the pin.

## Make an original film

```sh
./rea direct examples/original --test
./rea direct examples/original --render lesson.mp4 --backend ffmpeg
./rea audit examples/original/lesson.mp4 --strict
```

Direct film paths resolve inside the film directory. Copy [the example](examples/original/) to start a new scene. Only compile trusted source. For the optional [Rea skill](skills/rea/SKILL.md), use `./scripts/install-skill`. See [the authoring guide](docs/commands.md#make-an-original-film) for compiler checks, stills and private binaries.

| Example | What to look for |
| --- | --- |
| [Layers](examples/layers/) | Edit the color of a disc as it passes behind a post. |
| [Sticker](examples/sticker/) | Keep trim, outline, offset and soft shadow adjustable. |
| [How does an LLM work?](films/llm/) | Inspect a finished lesson with platform endings, sound, captions and rebuild checks. |
| [Friendship Day](films/friendship/) | Inspect the 4K lamp benchmark, animate seven independent rigs and compare both directed films on one clock. |
| [Two renders](films/two-renders/) | Render an original 3D shot and compare the two drawings on one clock. |

## Review and edit

Open the report before deciding what to change. A survey helps [edit cut points](docs/production.md#edit-the-cuts). A recoverable take supports a [portable Bloodshot timeline](docs/commands.md#take-it-into-bloodshot), [text changes](docs/commands.md#edit-recognized-lettering) and [tracked replacements](docs/timed-patch.md). Review the [source and drawing side by side](docs/commands.md#review-and-edit). A measurement-only import needs a new import for recovery.

## Installation and limits

[Host requirements and configuration](docs/commands.md#installation-and-limits) cover the tested Ubuntu setup, Blood 0.0.26, FFmpeg, software Vulkan and fonts. Check the [engine guide](docs/engine.md) for offline reuse, version upgrades and mesh tests.

Use a local file with strictly increasing presentation timestamps. Allow space for a lossless intermediate, key images, corrections and the master. The [input limits](docs/commands.md#input-limits) describe large canvases, odd dimensions, variable frame timing and transparency.

## Reproduce the checks

```sh
./tests/quickstart
./rea check
./rea lint
./rea test
./rea test --release
```

Install `jq` before `./tests/quickstart` and `uv` before the full local suite. Run `./tests/release` for that suite. It checks [local links and shell syntax](tests/guide.py) and [help for all 31 reference commands](tests/help). Run `./tests/engine` separately for upstream Bloodshot. The [test guide](docs/commands.md#reproduce-the-checks) lists dependencies, optional speech checks and individual stages. The [verification record](docs/verification.md) lists measured outcomes and caveats.

## Production handoff

Follow the [production guide](docs/production.md), [the 4K comparison recipe](films/head-to-head/#reproduce) or the [earlier film plan](films/two-renders/production.md). Record the checkout, stack, inputs, decisions and [delivery checks](docs/commands.md#inspect-the-delivered-movie). Verify the final export and record its SHA-256 before transfer. Publication requires separate approval.

Keep the last verified revision and matching project assets until a fresh build passes. See [repository instructions](AGENTS.md) before contributing. This private project has no top-level redistribution license. Check dependency and artwork terms before sharing.
