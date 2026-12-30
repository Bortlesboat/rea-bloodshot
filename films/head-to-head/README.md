# The Jump Test

A 31-second 4K film made in [Bloodshot](https://github.com/anomalyco/bloodshot) and a second, continuous comparison of all 766 input pictures. Each half of the uncut film shows one full output at 1920×1080. Everything on the timer is the first automatic drawing. The hand-directed [3D performance](../friendship/) is a separate film.

## Watch the comparison

The opening uses identical crops on frames 159–248. The counters use the same source ordinal on both sides. The pullback shows the abbreviated command names in two illustrated Rex windows. The bars race on a shared time axis. The graph uses a square-root vertical scale to keep both the smaller errors and the endpoint spikes visible. At 20.9 seconds the film magnifies a 128×96 region of the actual vector export from frame 213 and separates the fills for inspection.

All effects are generated in Blood, including the lamp hinges and landings, the terminal switches, the mechanical timer and the final latch. The soundtrack contains no audio from the reference.

## Reproduce

Use the same input as the [previous experiment](../friendship/results.md). Keep the source, project, SVG, scene detail sample, renders and media-derived data private. The source movie is omitted from Git. Timing requires the pinned [Rea Video checkout](../two-renders/) and the local host packages in the [command guide](../../docs/commands.md). Install `fonts-noto-mono` for the terminal face. Inter Tight is included under its OFL license.

Run the following in the checkout root using four available CPUs. The first command set creates a fresh comparison. To use a pre-existing checked run, start at `prepare`. Use a fresh destination for every stage.

```sh
export REA_VIDEO_ROOT="$PWD/../rea-video" REA_PAIR_CPUS=2-5
./rea setup
./rea stack
./tests/paired --check
./tests/paired-run input.mp4 target/lamp-trials all --cels
films/head-to-head/render prepare target/lamp-trials target/jump
films/head-to-head/render film target/jump
films/head-to-head/render proof target/jump
films/head-to-head/render package target/jump target/jump-delivery
```

The [preparer](checks/report.py) reads the time receipts and every frame measurement. It matches preview hashes, reconstructs the [fixed-region test](../friendship/checks/jump.py), then reads the actual SVG fills. [The scene](source/main.blood) refuses to use these titles if the measured outcome changes. Preparation checks the mix and render plan before sealing the inputs. Each render verifies the seal twice. The [packager](checks/package) verifies packet clocks, stream-copy integrity, audio and the decoded render. The 1080p review file is a high-quality downscale of the 4K master with its AAC packets copied intact.

The stock mode runs offline `decompose` and `code-remake` with no label overrides. The Rea Bloodshot mode runs [`cels` and `draw-cels`](../../docs/cels.md). Both use their own reconstruction algorithms and H.264 CRF 18. Their color conversion, threading and project formats differ. The comparison is specific to this animated shot. Camera motion, textured live footage and pixel recovery call for different choices.

## Editing the film

- [Timeline and input checks](source/main.blood) own the beat positions and validate the medians, frame errors, motion counts and picture clocks.
- [Edit](source/edit.blood) selects the synchronized playback windows. [Design](source/design.blood) uses the same vector lettering and camera primitives as [Two Renders](../two-renders/source/glass.blood).
- [Rex and timing](source/race.blood), [instruments](source/instruments.blood) and [the magnified cel](source/inspect.blood) draw the benchmark graphics programmatically.
- [Sound](source/sound.blood) uses the [original procedural lamp effects](../friendship/source/foley.blood). Cue times and the clock release depend on the edit and measured speed ratio.
