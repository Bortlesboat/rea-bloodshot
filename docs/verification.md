# Verification

Ran on Ubuntu 24.04 x86-64 with software Vulkan, FFmpeg 8.1.4, Blood 0.0.23 and unmodified Bloodshot `d3585dc2473cb2bb86b89c405bec1aa82001fc01`. The fixtures are generated locally. No user footage is checked into the repository.

## Application checks

* `./rea check` succeeded and `./rea lint` reported zero findings.
* `./rea test` and `./rea test --release` each passed 78 of 78 tests.
* The integration harness checks every decoded BGRA8 frame with a separate FFmpeg SHA-256 pass, then compares the rational presentation clock and final duration using FFprobe and [timing.jq](../tests/timing.jq). Native exports get an additional decode in the reference sample layout.
* Failure cases include a one-tick timing error, changed duration, a missing frame, a different 16-bit sample with the same display color, broken residuals, stale reviews, unsafe overwrites and a changed project clock.
* The audio fixtures use PCM impulses and silence. The harness checks a gap and both signs of stream offset. It also checks Greek text, timed captions, a 4 × 4 edit over alpha and out-of-order stills after moving a take without the source or master.

## Transit

[Transit](../examples/transit.blood) is a separately authored 640 × 360, 24 fps Bloodshot film. Its four shots exercise text and moving disks, staggered panels, repeated occlusion and concentric circles. Import gets only the flattened movie. The optional review supplies human-readable shot names and keys. The integration test detects cuts automatically.

| Measurement | Observed |
| --- | --- |
| Frames and shot starts | 96 frames, starts at 0, 24, 48 and 72 |
| Recovered scene | 72 shape-only frames, 24 animated foregrounds over one still |
| Painter before corrections | 28 of 96 frames exact, 88,952 differing pixels across the film |
| Painter correction files | 277,832 compressed bytes |
| Rebuilt MOV and compiled Blood replay | 96 of 96 frames, zero presentation errors |
| Picture-based native cut | 96 of 96 pre-encode GPU hashes matched |
| Independent editor layers | 167,444 of 22,118,400 pixels needed replacement, about 0.76% |
| Corrected native timeline | 96 of 96 pre-encode GPU hashes matched |

The native generator compositor rasterizes edges separately from the painter. Its correction track has binary alpha with zero color in every unused pixel. An independent check counted all 96 masks and compared them to `proof.json`. A moved copy of the editor folder rendered using just one background PNG, the transparent movie and the project JSON. The simple moving rectangle test needed zero corrected pixels in either renderer.

The offline report was checked at widths of 320, 390, 768, 810 and 1,330 CSS pixels. The peak control selected frame 94, where the amplified canvas contained the same 3,428 changed pixels reported by the independent comparison. Shot navigation retained edited review fields.

## Upstream checks

Bloodshot’s separate Linux integration proof passed. The full stock `./rea engine check` suite also exercises optional renderers and platform-specific paths. It is not green on this host. The first run passed 1,855 of 1,911 cases. A repeat passed 1,854, with 49 failed cases and eight timeouts. Failures include volumetrics, path tracing, GPU and text cases. No upstream assertions were disabled or modified.
