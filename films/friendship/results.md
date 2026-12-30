# Seven lamps on one clock

This table records the [original comparison](https://github.com/blooplabs-ai/rea-bloodshot/tree/0a43101ff716d0099c8cd48db2d2df7c93950b08/films/friendship). The figures belong to that revision.

Rea Video finished the automatic workflow faster. Its four-run median was **153.88 s** versus **971.25 s** for Rea for Bloodshot. On this shot, the Bloodshot workflow took 6.31 times as long and had 1.37% lower mean absolute error. Both missed the jump. The largest part of the picture is a stationary blue wall.

Import accounts for the speed gap. Rea for Bloodshot took **898.00 s** to analyze the clip at the median, compared with **32.83 s** for Rea Video. Once that was done, drawing and encoding took **75.02 s** in the Bloodshot workflow and **119.44 s** in Rea Video. This points to import as a useful place to start profiling this workload.

## Automatic exports

The input was the same silent, 3840 × 2160 recording in both Rex sessions. The uploaded AV1 video and the lossless H.264 input have matching decoded YUV frame hashes and presentation timestamps. Both tools chose their own route. They could use source pixels. Neither received the custom motion tracks.

| Workflow | Run 1 | Run 2 | Run 3 | Run 4 | Median |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rea Video | 131.78 s | 150.24 s | 157.51 s | 437.68 s | **153.88 s** |
| Rea for Bloodshot | 982.96 s | 997.72 s | 924.23 s | 959.53 s | **971.25 s** |

| Workflow | Median import | Median render | Peak RSS | File size |
| --- | ---: | ---: | ---: | ---: |
| Rea Video | 32.83 s | 119.44 s | 1.92 GiB | 2,353,896 bytes |
| Rea for Bloodshot | 898.00 s | 75.02 s | 2.52 GiB | 2,801,989 bytes |

Time to MP4 adds the wall times of `decompose` and `code-remake` in each trial. Stage medians are computed independently. Peak RSS is the highest maximum resident set size reported for either command in any of the four runs. It does not sum simultaneous processes.

Rea Video labelled one shot as `cg_3d` and used three cutout scenes. Rea for Bloodshot used 21 key pictures and 96 local fits, checking all 766 pictures in its workflow. Its timer includes that work. Both workflows exclude installation, the routing probe, warm-ups, scoring, external checks and the directed production. Each workflow produced a byte-identical MP4 on all four measured runs.

### Why report every trial?

Rea Video’s fourth run took longer. The time spent in the operating system during its render also increased. The table shows the process CPU seconds for `code-remake` alone. The CPU clock sums work across threads and can exceed wall time. This observation does not identify a cause. All eight observations contribute to the reported medians.

| Workflow | Trial | Render elapsed | User CPU | System CPU |
| --- | ---: | ---: | ---: | ---: |
| Rea Video | 1 | 102.06 s | 144.94 s | 51.06 s |
| Rea Video | 2 | 114.84 s | 155.64 s | 53.28 s |
| Rea Video | 3 | 124.04 s | 152.22 s | 65.12 s |
| Rea Video | 4 | 405.50 s | 158.98 s | 440.62 s |
| Rea for Bloodshot | 1 | 76.36 s | 157.41 s | 14.20 s |
| Rea for Bloodshot | 2 | 77.63 s | 157.27 s | 12.66 s |
| Rea for Bloodshot | 3 | 73.67 s | 146.25 s | 12.74 s |
| Rea for Bloodshot | 4 | 70.13 s | 142.47 s | 11.58 s |

## What changed on screen

At frame 231 the white lamp is high above the letter. Rea Video has already put the lamp on the floor. The Bloodshot draft still shows it perched at the top of the letter. The [directed remakes](README.md#native-drawing) use 365 hand-authored poses, a common exposure sheet and two drawing implementations. The Rea Video version adds a custom OpenCV scene to its generated renderer. The other uses Blood and Baku in Bloodshot. The remakes share the set measurements, letter paths and original stereo sound effects. Their scores describe extra production work.

| Version | BGRA MAE ↓ | YUV SSIM ↑ | Worst frame by MAE | Exact frames |
| --- | ---: | ---: | ---: | ---: |
| Automatic · Rea Video | 6.0791 | 0.9736 | 698 | 0 / 766 |
| Automatic · Rea for Bloodshot | 5.9961 | 0.9823 | 30 | 0 / 766 |
| Directed · Rea Video | 1.6798 | 0.9811 | 419 | 0 / 766 |
| Directed · Rea for Bloodshot | 1.4417 | 0.9828 | 419 | 0 / 766 |

Each picture contributes equally. MAE averages absolute differences across the four decoded BGRA channels, including the constant alpha channel. SSIM uses FFmpeg’s native YUV420 plane-weighted All score. The automatic MP4s differ from the input in color tags. The directed versions carry limited-range Rec. 709 primaries, matrix and transfer. The viewer reports the tags separately.

## Did the lamp move?

The fixed jump window spans frames 159 through 248 at 30 fps. Frame numbers start at zero. The crop starts at (768, 96) and measures 864 × 1440 pixels. For each of 89 consecutive pairs, count a change if at least 0.25% of those pixels differ by the indicated number of luma steps or more. The film uses 12. The two adjacent columns test sensitivity to this choice. The last column measures a separate quantity, the average absolute luma error against the reference in the same crop over all 90 pictures. It uses every pixel without thresholding.

| Version | 8 steps | 12 steps | 20 steps | Decisions matching the source at 12 | Crop Y MAE ↓ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Source | 71 | 71 | 71 | 89 / 89 | 0.0000 |
| Automatic · Rea Video | 0 | 0 | 0 | 18 / 89 | 6.1431 |
| Automatic · Rea for Bloodshot | 2 | 2 | 2 | 16 / 89 | 4.0870 |
| Directed · Rea Video | 71 | 71 | 71 | 89 / 89 | 2.3113 |
| Directed · Rea for Bloodshot | 71 | 71 | 71 | 89 / 89 | 1.9295 |

The test measures when the picture changes. It cannot establish the exact shape or position of the reflector, and a reflection can trigger it. Compare the white shade in midair at frame 231, the blur on the large red lamp as it lands at 419, the hinges at 570 and the brief afterglow at 720–722. The lamps have the same timing in the two directed versions. Their joints, reflections and shadows differ from the recording. Neither matches a full reference frame exactly.

## Where the drawings differ

The following means use all pixels in each listed group of frames. The final 43 black pictures are included in the whole-film comparisons above. The active intervals below keep those holds separate so that a long black tail cannot mask the motion.

| Part of shot | Frames | Rea Video MAE ↓ | Rea for Bloodshot MAE ↓ |
| --- | ---: | ---: | ---: |
| Opening | 0–24 | 0.6991 | 0.8044 |
| Approach | 25–158 | 1.0286 | 0.8267 |
| Jump | 159–248 | 1.0138 | 0.8316 |
| Recovery | 249–355 | 0.9861 | 0.7796 |
| Entrances | 356–451 | 2.5901 | 2.2131 |
| Turns | 452–550 | 2.9793 | 2.6082 |
| Lineup | 551–664 | 2.3421 | 2.1027 |
| Fade | 665–719 | 2.2401 | 1.8914 |
| Afterglow | 720–722 | 0.2772 | 0.2555 |
| Tail | 723–765 | 0.0000 | 0.0000 |

## Reproduce the measurements

Both sessions shared CPUs `2-5` on an AMD EPYC 9554P 64-Core Processor host. The benchmark commands ran serially in the order AB, BA, AB, BA. A is Rea Video. Other production renders used separate CPUs on the same virtual machine. Hardware, shared memory traffic, background activity, the input and the chosen routes can all affect the results. This single clip cannot establish a general speed ranking.

- [Rea Video at fc2879f92e](https://github.com/JuneYaooo/rea-video/tree/fc2879f92e7392311aa312bbba2fe5c1a7c30362)
- [Rea for Bloodshot at dbab619dcb](https://github.com/blooplabs-ai/rea-bloodshot/tree/dbab619dcb519d8910d68a04b02e96607b17be82)
- [Bloodshot at 96c4383426](https://github.com/anomalyco/bloodshot/tree/96c4383426c12df3f2dc7ea21c915391206dfa78)
- Silent input SHA-256 `c19c105d155b00bcbf5c36f822cb2daea95e9249c36a8372f62f32d1c18738b4`

The [run receipts](measurements/runs.json), [picture scores](measurements/film.json) and [motion observations](measurements/jump.json) contain no video. Follow the [production guide](README.md) to rebuild with the supplied input. Use this offline command from the repository root to regenerate the tables from the receipts.

```sh
uv run --no-project --no-config --offline --python /usr/bin/python3 python -IB films/friendship/checks/results.py --check
```
