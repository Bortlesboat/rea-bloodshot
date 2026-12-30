# The Jump Test

A 31-second 4K film made in [Bloodshot](https://github.com/anomalyco/bloodshot) and a second, continuous comparison of all 766 input pictures. Each half of the uncut film shows one full output at 1920×1080. Everything on the timer is the first automatic drawing. The hand-directed [3D performance](../friendship/) is a separate film.

## Choose a cut

| Cut | Duration | Format | What it shows |
| --- | ---: | --- | --- |
| The Jump Test | 31 s | 4K60 and 1080p60 | The race, both stages, memory, motion and every frame’s error |
| Vertical | 12 s | 1080 × 1920 at 60 fps | The ratio on the first frame, both clocks, all eight times and two tests of the animation |
| Uncut | 25.53 s | 4K30 | Every original frame interval, both first renders side by side |

The [vertical cut](source/sprint.blood) has its own camera, text placement and sound mix. Both edits show the same source frames on both sides during the jump, the arrival of the other lamps and the lighting change. The [panel check](checks/alignment.py) reads the encoded 4K, HD, vertical and uncut movies independently. It compares the image areas against the original timed files at offsets of up to two source frames. Its timing test uses only the panels that contain motion.

## Watch the comparison

The opening uses identical crops on frames 159–248. The counters use the same source ordinal on both sides. The pullback shows the abbreviated command names in two illustrated Rex windows. The bars race on a shared time axis. The graph uses a square-root vertical scale to keep both the smaller errors and the endpoint spikes visible. At 20.9 seconds the film magnifies a 128×96 region of the actual vector export from frame 213 and separates the fills for inspection. At 26.1 seconds the edit holds frame 698 for 1.6 seconds to show the largest Rea Video error next to the input and Cels. The uncut comparison plays the full fade at original speed.

Open `Compare.html` locally for a [frame inspector](checks/view.py). Press **Play** to watch both drawings on one clock. **Loop jump** repeats frames 159–248. Use **¼×** to inspect the landing. Scrub the error plot or step one frame at a time with the arrow keys. Zoom uses an identical crop on both sides. The player waits for both frames to decode before it advances. Slower devices may play below 30 fps. WebP previews are 960×540. Every metric uses the 4K outputs. The file works offline and contains no source movie. Packaging checks every embedded preview container and the exact measurements in the page against the data that drove the film.

All effects are generated in Blood, including the lamp hinges and landings, the terminal switches, the mechanical timer and the final latch. The soundtrack contains no audio from the reference.

## Replication before the crop fix

The second set ran on [Rea Bloodshot be4accf](https://github.com/blooplabs-ai/rea-bloodshot/commit/be4accffe1be7b562ab60f4fc521a46b3b720eb4) with [Bloodshot 9be9c1b](https://github.com/anomalyco/bloodshot/commit/9be9c1b008b9f858e079470298a2df0077ae06f1). It used the same input, stock checkout, CPU allocation and command lines as the first set. The [eleven receipts](evidence/second/runs.json) include the routing pilot and both warm-ups. The [frame scores](evidence/second/frames.csv) and [motion measurements](evidence/second/motion.json) match the first series byte for byte.

| Second series | Run 1 | Run 2 | Run 3 | Run 4 | Median |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rea Video | 142.80 s | 147.19 s | 144.95 s | 145.95 s | 145.45 s |
| Rea Bloodshot Cels | 37.45 s | 36.32 s | 35.02 s | 31.09 s | 35.67 s |

The [median speed ratio](evidence/second/comparison.json) was **4.08×**. Elapsed times varied on this shared machine. Keep the series separate when quoting speed.

One unrelated upstream test failed on this build. In the Linux CPU path tracer, an unaligned crop could give different floating-point results from the full image during denoising. The seven crop tests passed with [the upstream fix](https://github.com/anomalyco/bloodshot/blob/06445288c85eda4ed9cca72636174b2d3c7916fc/src/linux/trace/filter.c#L9-L13). Cels uses flat fills. We moved to that fixed build before running another general workflow control.

## First series

The first set began on [Rea Bloodshot 049ab2f](https://github.com/blooplabs-ai/rea-bloodshot/commit/049ab2fb9a0ec6d42dfe292842b1330227986070) with [Bloodshot bff3b01](https://github.com/anomalyco/bloodshot/commit/bff3b01c24acaa8564f964c62149c5c6db4de633) and [Rea Video fc2879f](https://github.com/JuneYaooo/rea-video/commit/fc2879f92e7392311aa312bbba2fe5c1a7c30362). The engine changed while the jobs were running. These [timings](evidence/first/runs.json) stay together under their original pin.

| First series | Run 1 | Run 2 | Run 3 | Run 4 | Median |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rea Video | 127.87 s | 126.28 s | 128.57 s | 128.10 s | 127.985 s |
| Rea Bloodshot Cels | 28.89 s | 29.38 s | 28.22 s | 27.90 s | 28.555 s |

The median speed ratio was **4.48×**. Rea Bloodshot saved 99.43 seconds on this clip and used more peak memory, 2.53 GiB versus 1.92 GiB. The [summary](evidence/first/comparison.json) includes the memory cost, file sizes and timing per stage. The [frame measurements](evidence/first/frames.csv) and [motion counts](evidence/first/motion.json) are independent of timing.

In a [separate control](evidence/first/control.json), Rea Bloodshot’s general `decompose` and `code-remake` workflow took 1,076.76 seconds once and Rea Video took 204.62 seconds once. That drawing had the same hash as the earlier automatic lamp attempt. Removing the old dependency preserved the result. The speed and motion gains come from using the Cels algorithm for this type of animation. Neither single-run timing enters a median.

## Reproduce

Start with the [specific AV1 upload](../friendship/README.md#preserve-the-time-base). Set `UPLOAD` to its local path. The normalizer removes the audio and checks that the decoded pixels and presentation times match the input used in the [earlier experiment](../friendship/results.md). Keep the source, project, SVG, scene detail sample, renders and media-derived data private. The source movie is omitted from Git. Timing requires the pinned [Rea Video checkout](../two-renders/checks/) and the local host packages in the [command guide](../../docs/commands.md). Install `fonts-noto-mono` for the terminal face. Inter Tight is included under its OFL license.

Run the following in the checkout root using four available CPUs. The first command set creates a fresh comparison. To use a pre-existing checked run, start at `prepare`. Use a fresh destination for every stage.

```sh
export REA_VIDEO_ROOT="$PWD/../rea-video" REA_PAIR_CPUS=2-5
./rea setup
./rea stack
./tests/paired --check
(
    root=$PWD
    . ./scripts/environment
    films/friendship/checks/normalize "$UPLOAD" target/jump-input
)
./tests/paired-run target/jump-input/Friendship.mp4 target/lamp-trials all --cels
films/head-to-head/render prepare target/lamp-trials target/jump
films/head-to-head/render film target/jump
films/head-to-head/render proof target/jump
films/head-to-head/render short target/jump
films/head-to-head/render package target/jump target/jump-delivery
```

The [preparer](checks/report.py) reads the time receipts and every frame measurement. It matches preview hashes, reconstructs the [fixed-region test](../friendship/checks/jump.py), then reads the actual SVG fills. [The scene](source/main.blood) refuses to use these titles if the measured outcome changes. Preparation checks the mix and render plan before sealing the inputs. Each render verifies the seal twice. The [packager](checks/package) verifies packet clocks, stream-copy integrity, audio and the decoded render. An independent [panel check](checks/alignment.py) crops the final side-by-side movie and compares both halves against the corresponding automatic MP4 at five offsets. A mean luma error under three and a best match at zero offset are required. Identical holds cannot establish a unique frame number. The 1080p review file is a high-quality downscale of the 4K master with its AAC packets copied intact.

The [full command arguments](../../tests/paired_summary.py) include the reference tool’s offline flags. They disable multimodal services, speech, OCR, stems, packaging and other optional analysis. The stock mode runs offline `decompose` and `code-remake` with no label overrides. The Rea Bloodshot mode runs [`cels` and `draw-cels`](../../docs/cels.md). Both use their own reconstruction algorithms and H.264 CRF 18. Their color conversion, threading and project formats differ. The comparison is specific to this animated shot. Camera motion, textured live footage and pixel recovery call for different choices.

## Inspect the originals

The [exporter](checks/bundle.py) creates `First-Renders.zip` with both silent, unmodified MP4s and their measurements. `Cels-Project.zip` contains the exact timed drawing and exposure sheet. Unpack it beside the repository and run `./rea draw-cels ../take -o proof` from the checkout to replay the whole film without the source. The separate `Flight.svg` is the individual illustration shown in the close-up.

Open `Verification.zip` for the time receipts, `frames.csv`, encoded panel comparisons and decoded sound and picture checks. `delivery.json` lists the SHA-256 digest of each deliverable, including the individual movies and the optional vertical cut. Run `sha256sum -c SHA256SUMS` from the delivery directory to recheck it locally.

The optional `short` command renders the vertical edit. Packaging includes it when a sealed vertical render exists. `Cover.png` shows the actual jump. `Results.png` is a media-free Bloodshot still using the same medians and error scores as the film.

## Rebuild without access to the reference

Use [the isolated replay check](checks/replay) on the Linux build that produced the trials. It needs `bwrap` from the optional `bubblewrap` package. Normal drawing and movie packaging work without it.

```sh
films/head-to-head/checks/replay target/lamp-trials/cels-1 target/isolated
```

The check validates the drawing, encoder and Rea binary against the first measured receipt. It runs `draw-cels` in a fresh mount and network namespace with the runtime, two read-only project files and an empty output directory. The reference movie and the user’s home directory are absent. After rendering, the parent compares the new MP4 with the measured one byte for byte. A separate build directory can be given as the third argument.

## Editing the film

- [Timeline and input checks](source/main.blood) own the beat positions and validate the medians, frame errors, motion counts and picture clocks.
- [Edit](source/edit.blood) selects the synchronized playback windows. [Design](source/design.blood) uses the same vector lettering and camera primitives as [Two Renders](../two-renders/source/glass.blood).
- [Rex and timing](source/race.blood), [instruments](source/instruments.blood) and [the magnified cel](source/inspect.blood) draw the benchmark graphics programmatically.
- [Sound](source/sound.blood) uses the [original procedural lamp effects](../friendship/source/foley.blood). Cue times and the clock release depend on the edit and measured speed ratio.
