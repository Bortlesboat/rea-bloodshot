# The Jump Test · 30 December 2026

The [31-second edit](source/edit.blood) opens with the two automatic drawings. The vertical cut puts the speed result first. Use `Uncut-Comparison-4K.mp4` to check both drawings through all 766 frames without an editorial hold. The movies and editable files are private. This directory contains the [source](source/), [measurements](README.md#release-benchmark) and [download checksums](evidence/downloads.sha256).

## Read the film

| Start in seconds | Picture |
| ---: | --- |
| 0.0 | Same lamp, same crop. Only the Cels drawing jumps. |
| 3.0 | The camera pulls back to two illustrated Rex sessions showing the tools and commands. |
| 5.7 | Both bars advance on one clock. Each of the four run pairs appears below. |
| 9.2 | Cels takes 31.31 s against 174.78 s, 5.58× as fast on this clip. |
| 11.5 | The stage breakdown shows where time went and where Cels used more memory. |
| 14.8 | The input rejoins the two drawings. Cels matches 71 visible changes in the jump crop. Stock Rea Video matches zero. |
| 17.8 | The error plot covers all 766 frames. Cels has lower mean absolute pixel error on 722 frames and ties on 44. |
| 20.9 | A close-up separates the actual vector fills from frame 213. |
| 23.5 | Six more lamps arrive. Both automatic outputs play in sync. |
| 26.1 | All three views hold frame 698, the largest Rea Video error. The [scores](evidence/frames.csv) also cover the other 765 frames. |
| 27.7 | The final clock gives the speed ratio and the reduction in mean error. |

[The benchmark](README.md#release-benchmark) ends at the first automatic silent MP4. The edit, 4K titles, procedural stereo effects, encoding of the comparison and final checks all happen later. The separate Bloodshot picture renders took 3,165.90 s for the 4K edit, 689.60 s for vertical and 1,347.36 s for the continuous comparison on a shared CPU host with concurrent jobs. Each used four temporal samples per frame and a 120° shutter.

## Delivery checks

H.264, 8-bit 4:2:0, BT.709, 48 kHz stereo AAC and fast start. The HD version keeps the 4K edit’s AAC packets. The solo Cels file keeps the timed drawing’s video packets and adds the effects. The [archive builder](checks/bundle.py) keeps both untouched silent files in `First-Renders.zip`. No music or reference audio is present.

| Film | Pixels | fps | Frames | MiB | LUFS | dBTP |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 4K | 3840 × 2160 | 60 | 1,860 | 118.81 | -16.69 | -2.01 |
| HD | 1920 × 1080 | 60 | 1,860 | 31.24 | -16.69 | -2.01 |
| Vertical | 1080 × 1920 | 60 | 720 | 11.07 | -16.72 | -1.93 |
| Uncut | 3840 × 2160 | 30 | 766 | 42.52 | -16.76 | -1.76 |
| Cels with effects | 3840 × 2160 | 30 | 766 | 6.02 | -18.43 | -1.92 |

[Checks](checks/package) covered 5,972 decoded frames across five files. All video packet times and stream durations matched. None of the files had flash violations, detected audio clicks or clipped samples. The table uses the native meter. The [delivery record](evidence/delivery.json) includes the independent EBU R128 measurements. At 256 kbps a clock impact in the first 4K export peaked at −0.6 dBTP and failed the audio check. Retesting at 384 kbps restored −1.9 dBTP on the EBU meter. Both meters passed on the delivered files.

The **4K60, HD and uncut comparisons** have zero picture warnings. Vertical has one low-motion advisory on frames 514–548 during the hold on input frame 698. None of the four comparisons has a flash warning.

The **standalone Cels drawing** has one small-area flash advisory on frames 215–216 in the moving lamp region. Both [the drawing](evidence/cels.audit.json) and [the input](evidence/input.audit.json) have the same low-motion spans at 280–309, 555–673 and 722–765, with a dark tail and 43 black frames at the end. The input has no flash advisory. These are zero-based frame numbers. The untouched drawing remains in the package to preserve the timed result.

The [alignment report](evidence/panels.json) compares each visible image region against a separately decoded original. On the uncut comparison the left and right mean absolute luma differences were 0.853 and 0.943 levels after area downsampling. Both panels matched best at zero offset. The checks also cover the 612 output frames containing comparisons in each landscape edit and 432 in portrait. Every panel with required motion matched best at zero offset. Static images alone cannot prove a time offset.

A second [check using only the downloads](README.md#check-the-comparison-without-the-upload) decoded both renders with the distribution build of FFmpeg 6.1.1. All 24 views matched. It rejected 60 injected faults across ten moving views, including shifts of one and two source frames in each direction, frozen playback and swapped inputs. The checker also rejected a truncated movie, a changed byte and a missing archive entry.

A separate run on [a02193a](https://github.com/blooplabs-ai/rea-bloodshot/commit/a02193a9b6445dd8409e318169722178852408be) fed the original AV1 upload directly to `./rea cels`. The geometry program, first MP4 and frame 213 SVG matched their lossless H.264 counterparts byte for byte. [The isolated replay](evidence/replay.json) produced the same first MP4 with only the two project files and the runtime.

## Verify a download

Save [downloads.sha256](evidence/downloads.sha256) beside the downloaded files. Keep the original filenames. On Linux, run this command to check every listed file present in that directory. For the entire release, omit `--ignore-missing`.

```sh
sha256sum --strict --check --ignore-missing downloads.sha256
```

The delivery record binds the movie hashes to the two tool revisions, the engine, the input and the speed calculation. `Verification.zip` includes the original sound and picture checks, per-stage timings, every frame score, the panel comparisons and a second checksum list. [Rebuild the experiment](README.md#reproduce) to run it with access to the private source.
