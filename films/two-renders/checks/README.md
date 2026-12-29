# Compare the two drawing commands

This is a single-source test of local CLI paths. [Rea Video](https://github.com/JuneYaooo/rea-video/tree/fc2879f92e7392311aa312bbba2fe5c1a7c30362) can also plan shoots and call generation services. Those paths are outside this test. The visual comparison uses the two delivered H.264 files. Both renderers can derive images from the source. Never substitute a corrected movie in the comparison.

[Read the measured results](../results.md) or [check the published tables](../results.md#check-the-numbers) without installing either renderer. To time a new run, continue below.

## Prepare the reference

Use a fresh sibling checkout for Rea Video. Run from the Rea for Bloodshot root on Linux with Git, uv, Python 3.12, jq, GNU time at `/usr/bin/time`, `taskset` and unprivileged user and network namespaces. A host that forbids the namespaces will stop before the measurement.

```sh
./rea doctor
./rea setup
./rea stack
git clone https://github.com/JuneYaooo/rea-video.git ../rea-video
git -C ../rea-video checkout --detach "$(cat tests/REA_VIDEO_REV)"
uv venv --python 3.12 ../rea-video/.venv
ref=../rea-video/.venv/bin/python
uv pip install --python "$ref" -r films/two-renders/checks/reference-requirements.txt ../rea-video
uv run --no-project --no-config --offline --python "$ref" python -IB -c '
from rea_video import faces, face_mesh
if not (faces._ensure_model() and face_mesh._ensure_model()):
    raise SystemExit("Reference model preparation failed")
'
```

The last step can download the two public face models from locations pinned in the reference checkout. The launcher and scorekeeper both enforce the [recorded Rea Video revision](../../../tests/REA_VIDEO_REV). The comparison verifies the installed package against the selected source and both weights against their upstream hashes. Set `REA_VIDEO_ROOT` and `REA_VIDEO_MODELS` for other locations. Use an existing prepared checkout by skipping the clone and installation.

## Check the host

Choose a CPU list available to both sessions. The examples preserve an existing `REA_PAIR_CPUS` and default to 2 through 5, the CPUs used here. On a two-CPU host with CPUs 0 and 1, run `export REA_PAIR_CPUS=0-1` before the examples. If you have the approved sculpture, export `REA_SEED_MODEL` before this check.

```sh
taskset --cpu-list --pid "$$"
export REA_PAIR_CPUS="${REA_PAIR_CPUS:-2-5}"
films/two-renders/render doctor
```

Expect `PASS  comparison setup`. The check parses the three Rea Video commands using the same global options and interpreter as the timed workflow. It creates no run directory and starts no timer. Without a sculpture, it checks the procedural route. For just the two CLI environments use `./tests/paired --check`. Its JSON includes the checkout IDs, engine, installed package fingerprint, effective CPUs and Git status.

| If the check stops | What to do |
| --- | --- |
| Mismatched package, code or model | Rebuild the reference environment above in a fresh checkout. Keep the two verified model files available locally. |
| Local edits | Commit your work or choose clean checkouts. Keep private footage under an ignored output folder or outside Git. |
| CPU selection or namespace error | Select available CPUs. Use a host that permits user and network namespaces for the isolated commands. |
| Missing film font | Install `fonts-dejavu-core` and `fonts-noto-mono`. Keep the bundled body face with its license. |
| Wrong sculpture | Use the approved GLB or unset `REA_SEED_MODEL` for the procedural study. |

## Try both on Transit

Complete [reference setup](#prepare-the-reference) and [check the host](#check-the-host) first. [Transit](../../../examples/transit.blood) is the four-shot film in the top-level README. The [quickstart test](../../../tests/quickstart) checks the lossless demo, makes a silent H.264 copy and tests the first drawing on the compressed copy. The last step saves that input for both tools. It requires a new destination.

```sh
export REA_PAIR_CPUS="${REA_PAIR_CPUS:-2-5}"
./tests/quickstart --keep-transit target/Transit.mp4
./tests/paired-run target/Transit.mp4 target/transit-trials rehearsal
pair=target/transit-trials/pair
films/two-renders/render pixels "$pair"
films/two-renders/render review "$pair" target/transit-review.html
```

Open `target/transit-review.html` locally. You can also [switch between multiple recordings](../README.md#compare-several-recordings) on a common scale. Scrub frames 48–71 for the moving disc behind the grille. Both tools chose their own routes on our 640 × 360 input. This exercise uses one trial per tool. For a timed comparison use `all` in a fresh directory. Transit informed development, so interpret it as a known example. The branded edit and its sound effects belong to [Seed](../README.md#production).

## Run

Keep the import and the checked replay as separate commands for this comparison. The [optional preview during import](../../../docs/production.md#review-an-uncorrected-mp4) avoids a second render. It answers a different timing question and is excluded from these measurements.

Use a flattened, authorized, silent, square-pixel H.264 YUV420P clip with even dimensions and a uniform frame duration. Use the same free CPU set for both tools. This command needs a new output directory.

```sh
export REA_PAIR_CPUS="${REA_PAIR_CPUS:-2-5}"
./tests/paired-run input.mp4 target/trials all
pair=target/trials/pair
films/two-renders/render pixels "$pair"
(cd "$pair" && sha256sum -c SHA256SUMS)
uv run --no-config --offline --no-project --python /usr/bin/python3 python -IB \
    films/two-renders/checks/reject.py "$pair"
```

### Run in two Rex sessions

For a live side-by-side run, open one [Rex](https://www.superlogical.com/rex/docs/reference/cli) session for A and one for B on the same host. Start both in the Rea for Bloodshot root. Keep the path to the reference checkout, the input and `REA_PAIR_CPUS` identical. Each session can check the file with `sha256sum input.mp4` before starting. In the production run the two agents inspected the source and handed the panes back for these commands. Agent time is outside the benchmark.

Use a fresh folder for this version of the test. The first step in A creates it. Export the same CPU list in B before its first command.

```sh
export REA_PAIR_CPUS="${REA_PAIR_CPUS:-2-5}"
./tests/paired-run input.mp4 target/live auto-video
```

Leave the first two arguments unchanged in each session. Run one phase at a time, reading left to right and then down the table. The first command above is included in the first row. Wait for each process to exit successfully. The directory lock rejects overlapping commands.

| Round | First | Second |
| --- | --- | --- |
| Route | A · `auto-video` | |
| Warmup | A · `warm-video` | B · `warm-bloodshot` |
| 1 | A · `video-1` | B · `bloodshot-1` |
| 2 | B · `bloodshot-2` | A · `video-2` |
| 3 | A · `video-3` | B · `bloodshot-3` |
| 4 | B · `bloodshot-4` | A · `video-4` |
| Check | B · `score` | |

After scoring, use `pair=target/live/pair` for the pixel and checksum checks above. Run `./tests/paired-run --help` to see the complete sequence.

### How to read the results

A declined automatic pass is recorded when and only when the reference identifies no code-rendered shots. The assisted run then uses its native `correct --shots all --label code_render`. The time for that command counts. A decline carries no timing score, no picture and no artificial quality penalty.

- **Isolation.** Each launch uses an empty home, new decision memory, a network namespace and the same CPU affinity. The two checkouts, local model weights and codec binaries are preinstalled. No optional model service, sound, caption or effect is involved.
- **Timing.** [The runner](../../../tests/paired) measures process wall time from launch to return, including CLI startup, using GNU time to 0.01 s. One warm run per side is followed by A/B, B/A, A/B, B/A in sequence. A is Rea Video. B is Rea for Bloodshot. A result is the median of the four sums of stage times. Also retain all individual times. Peak RSS is the largest GNU time per-process reading. It excludes aggregate process memory.
- **Boundaries.** Time `decompose`, any routing command and `code-remake` through the delivered MP4. A uses its bundled renderer with `--reset --no-compare`. B uses `--measure-only --bgra` and `--preview`. B measures the cost of recovery and checks each base drawing, without writing the recovery movie or editor. Both encode BGR24 to 4:2:0 using libx264 at CRF 18. This includes the Rea for Bloodshot preview's final check of the encoded picture format and timestamps. Setup, the automatic routing probe, warmups, independent verification, full recovery and production of the comparison film are excluded.
- **Receipts.** Each `paired.v3` step records the argument list that ran, including the interpreter and every flag. The tokens `<tool>`, `<run>` and `<input>` replace the checkout directory, output directory and movie path. The reader checks each list against the command log and the documented workflow. Older `paired.v2` receipts lack this check. The displayed median rounds to hundredths, with half-hundredths rounded up. Keep the raw step values for recalculation.
- **Repeatability.** Leave each program’s native encoder options intact. The same CPU selection applies to both tools and recovery. Automatic thread counts can affect encoded bytes. If a repeat differs, keep the rejected set, choose one available CPU for `REA_PAIR_CPUS` and repeat the entire schedule on both sides in a fresh folder. Never combine runs from different CPU selections.
- **Source pictures and motion.** Before scoring, the reader opens the original classification, final labels and drawing specification on the Rea Video side. On the Bloodshot side it counts plate indices and movement in `scene.json` and checks every reported total against the project. `tracked` counts camera fits, including `locked` fits that hold the outside edge in place. `mesh` counts independent local fits. `from_next` counts uses of a later source image and can overlap both kinds of motion.
- **Picture.** The [independent reader](../../../tests/paired_summary.py) requires byte-identical deliveries across attempts for each tool, so each distinct movie needs one score. It checks every relative PTS and the final duration with rational arithmetic. It averages absolute error over decoded BGRA8 bytes including opaque alpha. FFmpeg separately measures SSIM on all native YUV frames. Read `clocks.json` for color tags. Untagged exports can differ from the tagged input. Report encoded results as delivered and retain the source unchanged.
- **Evidence.** `pair/film.json` drives the comparison. `runs.json` contains process receipts. `clocks.json` records each exposure and stream metadata. `*-frames.json` records every error. `source.mp4`, `video.mp4` and `bloodshot.mp4` are byte-for-byte copies. Check `SHA256SUMS` before rendering. Keep the individual take directories and raw logs private. Any changed tool, mixed CPU set, overwritten stage, missing picture or timing mismatch needs investigation and a new folder.

The `rehearsal` phase of `tests/paired-run` runs only the automatic routing probe and a single pass on each side. It passes `--rehearsal` to the summary. The `--rehearsal` option of `tests/paired-summary` accepts one development run of each command and the automatic probe. A rehearsal can use uncommitted code. The resulting `film.json` is marked accordingly. Do not publish those timings.

## Verify a handoff

From the Rea for Bloodshot checkout, run the following commands on a `pair` directory. The reference virtual environment supplies NumPy for the independent pixel count. No code from either renderer runs during that count. Use the staged FFmpeg version so the clock metadata and color conversions agree. The checker treats a missing stream group list in FFprobe 6 and an empty list in FFprobe 8 as equivalent. A real group, timestamp or color metadata change still fails.

```sh
pair=target/trials/pair
films/two-renders/render pixels "$pair"
```

[The checker](check_pair.py) verifies all eight file digests, aligns the three streams, checks the routing record, recomputes the median, range inputs, frame selection and both score summaries, then decodes the three MP4s one picture at a time. Its independent pixel pass checks the mean and maximum absolute BGRA error and the count of changed pixels in every frame. The checker also repeats the FFmpeg YUV structural similarity measurement for each frame. Both passes use the same decoder. This catches arithmetic and reporting mistakes. It does not test decoder agreement across different FFmpeg versions.

Run `films/two-renders/render review "$pair" target/review.html` to repeat the pixel checks and export a [self-contained viewer](../README.md#compare-every-frame). Pick a new filename. The viewer includes downsampled images and results for every exposure, including all trial times and the recording hashes. It has no external scripts or network dependencies. Expand **Trials, file details and revisions** to inspect memory use, output bytes, the count of frames with lower error and all four color tags. The page flags a difference in primaries, transfer, matrix or range. The original `color_matches` value only tests primaries and transfer. The stream tags come from `clocks.json`.

The viewer accepts a verified constant-rate pair at its measured rate and aspect ratio. [Screen a supplied clip](../README.md#screen-your-own-clip) to keep that timing through the comparison film. The `film` command still uses the [Seed clock](../README.md#production). In an additional rehearsal with 119 exposures at 30000/1001 fps, Rea Video wrote 2997/100 fps. The checker rejected the timing mismatch before scoring. A separate test with 47 exposures at 2997/100 fps aligned exactly. Keep the original source and report a changed clock, even when rounded rates look identical.

The [negative tests](reject.py) change copies of the receipts and edit data in memory. Each altered record must fail. Hashes can detect an accidental change within a handoff. For distribution, keep the agreed SHA-256 of the exported package separately so a reviewer can also verify the handoff itself.

## Check the export

Run this on an export with its own manifest. Use the same `pair` used to build the film.

```sh
films/two-renders/render delivery "$pair" target/finished
```

The [checker](delivery.py) prints JSON to standard output and reports failures on standard error. Preserve only successful results. It checks the recording and export hashes, every video and audio timestamp, and the exact end time. For a supplied clip it recomputes all cuts from the input rate, checks `clock.json` and verifies the stereo effects in each of the ten sections. The [container check](movie-clock) uses a 48 kHz movie clock when the 60 Hz cut ends between milliseconds. It checks the encoded video and audio hashes before and after remuxing. Neither benchmark export is modified.

For the 38-second Seed edit the checker expects 2,280 presentation timestamps. It decodes the 48 kHz stereo effects and AAC output at the same sample positions. In each four-second block and the two-second tail, each channel must correlate above 0.95 with its source, with a higher average correlation than a channel swap. Less than one AAC frame of decoded padding is allowed beyond the presentation end.

The Seed production export also gets a second audio check. Compare the four playbacks at 4, 12, 16 and 20 seconds. The spread in RMS level must stay below 0.2 dB and the stereo waveforms must correlate above 0.97 with the source pass. The housing seats at frame 74 of the 24 fps shot. The strongest one-millisecond interval in the landing must fall within one output frame of that contact. Earlier rehearsals used a longer entrance effect and a different motion, so they retain the section and channel checks alone.

There are five playback views. The source and each drawing appear alone, then both drawings appear together. For every frame of each view, the checker samples the projected picture at its original frame index, excludes the outer border and compares a 78 × 43 luminance grid. Mean error must stay below 3 levels across the view and 6 in each frame, on a 0–255 scale. These checks catch large projection or timing mistakes. Similar adjacent pictures may be indistinguishable. Use the original recordings and full-resolution scores for fidelity claims.

The checker also returns to 11 selected frames in reverse order. Each seek must match the forward decode at 640 × 360 in grayscale. Mean error against each corresponding authored PNG must be below 4 levels after compression. Review any flash advisories in `audit.json` alongside the actual footage.

### Test the screening clock

Run the [screening tests](screen_test.py) after preparing the reference environment. They check every playback tick on 32 combinations of rate, duration and aspect ratio. Three tiny MP4s also test both kinds of millisecond rounding and an exact end time. The checker rejects a deliberately incorrect frame count for each file. The tests extract a silent track from one of these files, verify the new manifest and check that a second run cannot overwrite the first.

```sh
ref="${REA_VIDEO_ROOT:-../rea-video}/.venv/bin/python"
uv run --offline --no-config --no-project --python "$ref" python -IB \
    films/two-renders/checks/screen_test.py
```

The two raw exports must preserve the same frame rate as the source. For example, `30000/1001` and `2997/100` differ. A rate change ends the comparison before scoring. Keep the original input and report the mismatch.

## Run a separate recovery control

Run this extra pass on the same checkout, machine and CPU set. The runner reads the CPU list from the measured pair. It uses the frame count from the measured pair and requires a native YUV source. Use new directories and budget space for the lossless take and editor.

```sh
pair=target/trials/pair
films/two-renders/render control "$pair" target/control
(cd target/control && sha256sum -c SHA256SUMS)
```

The [control](handoff.py) calls `remake --native`, independently verifies the resulting movie, runs `code-remake` on the recovered project and checks a fresh `--preview` export. Inspect `native.json`, `editor.json` and `draft.json`. Expect matching native and display samples, zero timing errors, a fully restored editor, identical first-drawing counts and the exact bytes of the timed Bloodshot MP4. This time and the recovered movies are separate from the benchmark.

## Assemble the review files

```sh
films/two-renders/render pack "$pair" target/finished target/control target/handoff
```

The packer validates the control, regenerates the offline viewer from the three input files and repeats the [export checks](#check-the-export). The raw source must pass its picture audit. Each drawing keeps its own findings, including any held frames or flashing regions. Use the results page to locate advisories before playback. The ZIP includes the unaltered source and timed drawings, the master and audio effects, stills, cover, receipts, viewing page and verification files. The large intermediate movies have hashes in `control/integrity.json`. Keep those movies in the private working folder. No model, local terminal log, original project or binary enters the ZIP.

Keep the printed ZIP digest separately. After extracting the review folder, run `sha256sum -c SHA256SUMS` on Linux or `shasum -a 256 -c SHA256SUMS` on macOS. Compare the reviewed movie digest before any transfer or release. These commands never post a video.
