# Fast animation with Bloodshot

For a locked camera, a flat background and a moving subject, start here. Rea reads each presentation through Bloodshot, fits colored rectangles to the picture, then stores the edits between exposures. A second process renders the animation using only the sheet and the fill program.

```sh
./rea cels input.mp4 -o take
./rea draw-cels take -o proof
./rea cel-svg take 0 -o first.svg
```

Watch `proof/drawing.mp4`. Open `first.svg` in a vector editor to select individual fills from frame zero. Editing the SVG affects that illustration only. For a movie edit, change `take/sheet.json` and draw to a fresh directory.

For a worked example, see [The Jump Test](../films/head-to-head/). A locked-off shot is a good fit when most of the background can hold while small parts of the picture change. The [uncorrected comparison](../films/head-to-head/evidence/first/comparison.json) also shows the file size and memory costs.

## Editing

`exposures` holds one integer per input frame. Set a value to zero to skip that frame or two to show it twice. The skipped geometry still updates later pictures. The default sheet gives every picture one exposure. `cel-svg` always uses the zero-based input index.

`inks` replaces colors across the entire film. The first matching entry wins. Specify 24-bit RGB as an integer. Zero tolerance selects one exact color before encoding. The distance is the sum of absolute channel changes plus a weighted brightness change, `floor(abs(2ΔR + 5ΔG + ΔB) / 4)`. For example, replace near-black paint with blue and extend the first pose.

```sh
mkdir blue
cp take/fills.bin blue/
jq '.inks=[{rgb:0, replacement:45055, tolerance:20}] | .exposures[0]=3' \
    take/sheet.json > blue/sheet.json
./rea draw-cels blue -o blue-proof
```

The output includes H.264 video and `quality.json` with the source and program digests, changed tile count, emitted fills, edit count and delivered frames. Both project files can reconstruct imagery. Treat them like the source.

## What the drawing contains

- Bloodshot `VideoSource` reads one BGRA image per presentation. Rea checks the packet index, dimensions, duration, frame rate and ordinal. It fits a 32-pixel grid, recursively splitting tiles whose samples disagree. Small 2×2 leaves average all four pixels. Flat areas use a coarser staggered grid.
- `fills.bin` stores one length-prefixed Zstandard block per input frame. The block begins with the number of changed tiles. Each increasing row-major tile index precedes a preorder tree of RGB fills. The split marker is `0xffffffff`. Children run top left, top right, bottom left, bottom right. Skip children entirely outside the canvas. Counts, offsets, lengths and paint words use little-endian unsigned 32-bit integers.
- The first drawing covers every tile. Unchanged **geometry** is held. There are no source frames, external assets, correction planes or video underlays in the project. Rea validates tree bounds and paints into Bloodshot's BGRA canvas. Bloodshot `Encoder` renders silent H.264 at CRF 18. A packet copy aligns the MP4 movie clock and track clock to 1,000 ticks per frame. Rea checks every output exposure.
- This is an approximate 2D reconstruction. Fine hairlines, grain, gradients and small text can change. Scene objects, hidden geometry, lighting and semantic layers require separate authoring. Use [native 3D](engine.md) to rig an actor. Use [a recoverable take](commands.md) when matching decoded pixels or preserving sound matters.

## Limits and verification

Use a zero-start, constant, whole frame rate from 1 to 240 fps with square pixels, even dimensions of at least 16 pixels, 8-bit SDR H.264 or AV1 4:2:0 in MP4, M4V or MOV, and 2–65,536 source pictures. AV1 uses a decoded picture index because some packets can contain hidden pictures. Audio tracks are ignored. Canvas limits also apply. Output supports 1–65,536 pictures, up to 240 repeats per source frame and 64 ink rules. The geometry limit is 512 MiB. Large or highly textured projects can be bigger than the original movie. Split long takes at shot boundaries.

```sh
./tests/cels
./rea compare input.mp4 proof/drawing.mp4 -o check
```

For a controlled comparison against [Rea Video](https://github.com/JuneYaooo/rea-video), prepare the [reference checkout](../films/two-renders/) and a silent SDR test file. Use the same CPU allocation for every trial. Run from a clean tree with fresh output paths.

```sh
export REA_VIDEO_ROOT="$PWD/../rea-video" REA_PAIR_CPUS=0-3
./tests/paired --check
./tests/paired-run input.mp4 runs all --cels
```

This runs a stock automatic pilot, warms each side once, then alternates order across four matched pairs. It rejects assisted routing, changed commands, failed processes, altered output bytes and presentation mismatches. Read `runs/pair/film.json` and `runs/pair/runs.json` together. Each total is the sum of both CLI wall times for one run. Take the median of totals. The separately reported stage medians need not sum to that value. Installation, input preparation, scoring, manual animation and sound design are outside the timings.

See [The Jump Test](../films/head-to-head/#release-benchmark) for a worked comparison with Rea Video. On that clip, 88.7% of tiles kept their previous geometry on an average frame after the first one. Cels reached the first MP4 in 31.31 s at the median of four runs. The [general scene workflow](../films/head-to-head/#general-workflow-check) was much slower on that material. Use the measurements for this input when deciding which trade-offs to test on your own film.

The [fitter](../src/cels.blood), [player](../src/cel_replay.blood) and [SVG exporter](../src/cel_svg.blood) are Blood code. The rest of the repository's measurement and recovery workflow remains available for other material.
