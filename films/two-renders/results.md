# Two renders · measured results

**On the four-second 4K shot, Rea Video finished in 32.49 seconds. Rea for Bloodshot took 132.46 seconds and reduced mean BGRA error by 83.7%.** Its first drawing came closer on both measures on all 96 frames. Neither export reproduced a complete frame exactly. On Transit, the smaller animation, Rea for Bloodshot finished first.

These are medians for the two local commands on one host. Transit and rehearsals of Seed informed development. The HD and 4K runs use independently rendered versions of the same shot. The three recordings cannot predict performance on arbitrary footage.

[Reproduce the test](checks/README.md) · [Try Transit](checks/README.md#try-both-on-transit) · [Compare every frame](README.md#compare-every-frame) · [Production plan](production.md) · [Director’s copies and checksums](notes/README.md)

## Inspect both misses

Each column shows the same two exposures from [Transit](../../examples/transit.blood). The top row is B’s largest error and the bottom row is A’s. Follow the edge of the red disc.

| Source | A · Rea Video | B · Rea for Bloodshot |
| --- | --- | --- |
| ![Frames 14 and 95 of Transit](measurements/transit-source.png) | ![Rea Video leaves the crescent open and enlarges the closing ring](measurements/transit-video.png) | ![Rea for Bloodshot closes the crescent early and keeps the final ring inside the frame](measurements/transit-bloodshot.png) |

- **Frame 14** — A scores higher on YUV structural similarity, 0.9449 to 0.9298. B has a smaller average absolute error, 4.43 to 4.92. The measures reward different properties of this edge.
- **Frame 95** — A enlarges the center of the shot. The average errors are 29.61 and 2.33. Both pictures include the full delivered frame.

## Time and picture quality

The stopwatch covers different work. Rea Video ran its local route with vision-language analysis, whole-video analysis, survey, moments, OCR, packaging, stem separation, speech recognition, speaker identification and its own comparison switched off. Rea for Bloodshot measured the drawing during import and checked all 96 frames again during replay. We timed each configured workflow. Both received the same independent picture checks after timing.

The links include each command and 96 frame scores per side. Routing was automatic. Each tool produced the same MP4 bytes on all four trials. Each recording lasts four seconds at 24 fps. Transit has four shots at 640 × 360. Seed is one continuous 3D shot rendered independently at 1920 × 1080 and 3840 × 2160.

| Input | Drawing | Time to MP4 | Range | Peak RSS | BGRA error | YUV SSIM | Worst frame |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Transit](measurements/transit.json) | Rea Video | 5.47 s | 5.43–5.51 s | 175.3 MiB | 15.37 | 0.8707 | 95 |
| [Transit](measurements/transit.json) | Rea for Bloodshot | 4.22 s | 4.11–4.40 s | 310.3 MiB | 2.04 | 0.9904 | 14 |
| [Seed HD](measurements/seed-hd.json) | Rea Video | 9.79 s | 9.40–10.39 s | 565.9 MiB | 22.24 | 0.8700 | 4 |
| [Seed HD](measurements/seed-hd.json) | Rea for Bloodshot | 30.21 s | 29.71–30.81 s | 641.8 MiB | 3.67 | 0.9538 | 3 |
| [Seed 4K](measurements/seed-4k.json) | Rea Video | 32.49 s | 30.71–33.86 s | 1948.6 MiB | 22.63 | 0.9002 | 4 |
| [Seed 4K](measurements/seed-4k.json) | Rea for Bloodshot | 132.46 s | 124.88–139.14 s | 2011.7 MiB | 3.69 | 0.9643 | 3 |

**Time** is the median of four totals from import through MP4. The range spans all four trials. Peak RSS is the largest process reading. Total memory can exceed it.

**BGRA error** averages absolute byte differences across all pixels including opaque alpha. Zero is perfect. **YUV SSIM** compares image structure. One is perfect. Worst frame means the largest BGRA error, counting from zero.

| Input | Lower error A / B | Higher SSIM A / B | Drawing size A / B | Source keys in B |
| --- | ---: | ---: | ---: | ---: |
| Transit | 0 / 96 | 4 / 92 | 85,306 / 102,488 B | 4 |
| Seed HD | 0 / 96 | 0 / 96 | 828,916 / 1,659,371 B | 14 |
| Seed 4K | 0 / 96 | 0 / 96 | 2,665,184 / 5,808,488 B | 14 |

The first two numeric columns count frames for Rea Video (A) and Rea for Bloodshot (B). A key is a retained source picture. No encoded drawing matched a whole frame exactly. Both exports dropped some color tags. See `clocks.json` in the evidence package for all four tags. The `color_matches` field covers transfer and primaries only. Use the [separate native control](checks/README.md#run-a-separate-recovery-control) for color approval.

## Where the differences came from

Most of the time difference on Seed comes from the first command. In 4K, median import times were 12.54 and 86.30 seconds. Rea for Bloodshot fits motion to the source at this stage. The second command redraws each frame from the project and checks it before encoding.

| Input | A import | B import | A drawing and export | B replay and export |
| --- | ---: | ---: | ---: | ---: |
| Transit | 3.55 s | 3.31 s | 1.93 s | 0.89 s |
| Seed HD | 4.97 s | 19.57 s | 4.83 s | 10.64 s |
| Seed 4K | 12.54 s | 86.30 s | 19.71 s | 45.57 s |

Each cell is the median for that step. The [overall times](#time-and-picture-quality) use the four complete runs. Adding two medians can give a different total.

Rea Video chose a moving cutout per shot. On Seed HD the cutout cannot follow the two rings turning in front of the face. Rea for Bloodshot kept 14 source pictures, fit camera motion on 16 frames and used local mesh fits on 66 frames. It spent 19.57 seconds at the median importing that shot before the checked replay. On Transit it used 69 shape drawings and 21 local fits.

Both Seed tests used the same number of keys and motion fits. These runs exclude saved pixel corrections for [recovery](../../README.md#what-exact-means) and the newer [preview during import](../../docs/production.md#review-an-uncorrected-mp4), which skips the replay.

## Run conditions

- [Rea Video](https://github.com/JuneYaooo/rea-video/tree/fc2879f92e7392311aa312bbba2fe5c1a7c30362) and [Rea for Bloodshot](https://github.com/blooplabs-ai/rea-bloodshot/tree/ca8cee9b1f4d680beb51fe3f16346e24f5ccc240) ran serially on CPUs 2–5 of an AMD EPYC 9554P host. The [4K checkout](https://github.com/blooplabs-ai/rea-bloodshot/tree/543ea5242dffb3199ea2486a68eca87fed5fcc77) also contains the final camera moves and the 4K input digest. The installed Rea executable has the same hash in all three recordings.
- Each process had a clean home and no network access. After a routing probe and one warmup per tool, the order was A/B, B/A, A/B, B/A. The tools ran `decompose` followed by `code-remake`. The [protocol](checks/README.md#run) identifies the different work included in each command.
- All six exported drawings are 4:2:0 H.264. The x264 settings embedded in each file report `rc=crf` and `crf=18.0`. Installation, probes, warmups, independent scoring, recovery and the 38-second comparison film are outside the times. The [comparison edit](https://github.com/blooplabs-ai/rea-bloodshot/tree/7c9fa99fe3e62d0a211deb79cfc2990431f309f1/films/two-renders/source) uses a typeset Rex replay and original stereo effects.

## Optional preview during import

The two-tool comparison above runs the checked replay. A separate [preview experiment](measurements/preview.json) tested a newer Rea for Bloodshot build on the same files. The only change between the two paths below is when the MP4 is made. Each still measures all 96 input frames. The first path redraws every frame from the saved project and checks its hash before encoding. The second encodes each frame during analysis.

| Input | Import and checked replay | During import | Same MP4 |
| --- | ---: | ---: | ---: |
| Transit | 4.14 s (3.93–4.45) | 3.31 s (3.22–3.44) | 8/8 |
| Seed HD | 33.18 s (32.12–35.54) | 23.60 s (22.83–24.11) | 8/8 |
| Seed 4K | 130.91 s (126.09–142.17) | 94.58 s (88.70–100.59) | 8/8 |

Each cell gives the median wall time in seconds and the full range of four serial trials on the same four CPUs. A separate warmup preceded each path. The order alternated between paths by trial. The project, measurements and MP4 had to match on every run, including warmups. All 30 exports also matched the Rea for Bloodshot MP4 used in their comparison. The [checker](checks/table.py) verifies the run order, timings and output digests.

To repeat one comparison, use the [first preview implementation](https://github.com/blooplabs-ai/rea-bloodshot/tree/c42e73eb2dc6701fe0cd02fbecb4e73e2290d23e) with the film’s renderer. The source tree under `src` was `4796db8ab1bf97d835afb704a5cdf61f85e9474a`. Use the [Transit recipe](checks/README.md#try-both-on-transit) for the example MP4. Run from the repository root with unused output folders.

```sh
clip=target/Transit.mp4
./rea decompose "$clip" --measure-only --bgra -o target/replay-input
./rea code-remake target/replay-input -o target/replay --preview
./rea decompose "$clip" --measure-only --bgra --preview -o target/first-pass
cmp target/replay/drawing.mp4 target/first-pass/drawing.mp4
```

## Check the numbers

From the repository root, recompute the tables. This checks arguments, order, tool revisions, digests, times and scores.

```sh
uv run --offline --no-project --no-config --python /usr/bin/python3 python -IB \
    films/two-renders/checks/table.py
```

To [recount the pixels](checks/README.md#verify-a-handoff), use the private evidence package. Its `pair` directory holds the three original MP4s, clock and checksums.
