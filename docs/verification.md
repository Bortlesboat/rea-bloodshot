# Verification

## Native Baku and Bloodshot, 28 December 2026

Tested [Baku f7d63dc](https://github.com/anomalyco/baku/commit/f7d63dcab9dda23f044940eb6e2dded764909d66) with [Bloodshot 3894a0c](https://github.com/anomalyco/bloodshot/commit/3894a0c3a6b49308cd407c9b5f72e5c6596698a4) and [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) on Linux x86-64. See [the build and scene guide](baku.md).

| Check | Observed result |
| --- | --- |
| Bloodshot update | The new source layout moved the plate reader, and a private preset field sealed the blur configuration. Updated the build-copy patch, fixed the constructor call and checked the archived film input manifest. All 97 prior tests passed on the new pin. |
| SDK integration | The combined Rea and direct-film workspaces type-checked and linted cleanly. A native build linked to the pinned Baku library passed all 99 Rea tests. |
| Mesh evaluation | Both Y-up and Y-down samples matched after seeking to frame 4, then 0, then 2. A moved object transformed to the expected artboard position. Invalid units and reversed corner order were rejected. |
| Host build inputs | The first sparse build stopped at the CLI changelog reader. Setup now includes the changelog, patches and public release key and checks them before invoking Cargo. |
| Private benchmark | The original recovery matched all 752 native frames. The replacement and separate lighting pass each matched independent verification at 1,559,347,200 pixel locations. All nine shot starts and 151 expected quiet transitions were present in the encoded delivery. |
| Delivery check | The original-contrast replacement master triggered 11 flash violations. The revised master and the H.264 delivery both returned zero violations and zero warnings under the same strict checks. The actual encode averaged 98.02 VMAF against the matching delivery-color reference. |
| Private host and SDK | A native host build was interrupted during compilation. A retry used the per-package settings in the [build guide](baku.md#recover-a-slow-native-build). Setup, the stack check, the host regression and all 99 release tests passed. The actor and lighting packages passed 24 and 2 tests respectively. |
| Performance replay | All 512 distinct Baku drawings matched the performance ledger byte for byte. Reassembling all 752 frames including holds and empty exposures reproduced the original SHA-256 of the transparent movie. A separate Baku workbench import produced a nonblank 768 × 768 image with no clipped pixels. |
| Encoded picture | RGB SSIM against the reduced-flash master averaged 0.984776. The lowest value was 0.975500 at frame 172. All 752 frames exceeded the requested 0.94 floor. This measures delivery compression only. |

Keep the losses separate. A re-encode can change the RGB values throughout the image. Verify an edit against its lossless input before encoding, then measure delivery quality against its own master. A shared source warning never waives a strict delivery failure. A software flash check is a screen for further review.

## Moving replacements, 28 December 2026

The first [timed patch workflow](timed-patch.md) checks used the 27 December toolchain below. All shared fixtures are generated locally. The original footage and artwork stay private.

| Check | Observed result |
| --- | --- |
| `./rea check`, `./rea lint`, `./rea test`, `./rea test --release` | The type check passed with zero lint findings. All 97 tests passed in both modes. |
| `./tests/timed-patch` | All 1,474,560 RGBA bytes across 24 frames matched a separate construction of the expected pictures. The unmodified take replayed exactly. An overlay remained above the replacement. |
| Intentional corruption | The verifier found one bad pixel outside the edit at frame 4 and one inside at frame 8. The first mismatch was at x=3, y=4. A failing report was retained. An existing destination was refused. |
| Delivery substitution | Scoring the correct master against itself returned 1.0 for all 24 frames. Substituting an earlier cut passed the same clock and flash checks, then failed the requested 0.9999 RGB SSIM floor on exactly 23 frames. One frame really was unchanged. |

## Production toolchain, 27 December 2026

Rea uses [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25), standard store `e480e909`, and [Bloodshot 1d59912](https://github.com/anomalyco/bloodshot/commit/1d59912a6bc881ed4fc8e35cdc9ce81bfc7edc42). The Linux compiler archive matched SHA-256 `0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84`. The [compatibility patch](../scripts/blood-0.0.25.patch) has the same content as the 0.0.24 patch. Its digest is `8dc26cf62e546e6a80257ead65a7a0aed4b40f5e274d3e0ba1b6e1d1e41edfc9`. Setup changes only Rea's build copy and verifies the workspace toolchain. The tests used Linux x86-64, software Vulkan and FFmpeg n8.1.4.

| Check | Observed result |
| --- | --- |
| `./rea setup`, `./rea check`, `./rea lint` | Checksum verified, build and type check passed, no lint findings |
| `./rea test` and `./rea test --release` | 88 passed in each mode |
| `./tests/direct-private` | Paths with spaces work. Collision and symlink controls passed. The scene passed lint. |
| `REA_TEST_LARGE=1 REA_TEST_CODECS=1 REA_TEST_OCR=1 REA_VALIDATE_VIDEOMD=1 ./rea e2e --keep --film` | Independent decodes verified 878 frames across 45 masters. Summing the 45 per-project verification records confirmed native checks for 568 of those frames across 33 masters. All 45 passed VIDEO.md validation. The installed Rea skill also authored and audited 180 animation frames, including out-of-order stills. |
| [The Last Light](https://github.com/blooplabs-ai/bloop-clips) | Holding the inputs fixed during the upgrade, the entire 3,660-frame preview, the mix, 11 paired HD and UHD single-frame encodes, the cover and all 666 calibration pictures matched the previous build byte for byte. |

The production edit then changed the effects balance and two shots. Bloop Clips also uses the engine's dialogue and effects measurement. See its [film study](https://github.com/blooplabs-ai/bloop-clips/blob/main/docs/short-film-study.md) for the editorial decisions and tests.

## Earlier run on Blood 0.0.24

This build used [Blood 0.0.24](https://github.com/anomalyco/blood/releases/tag/v0.0.24) with standard store `e480e909` and [Bloodshot 0647eb4](https://github.com/anomalyco/bloodshot/commit/0647eb4b59b00fddae32811fc3ebd73a003b89e0). The test host ran Ubuntu 24.04.5 LTS x86-64, software Vulkan and FFmpeg n8.1.4. The download check for the new compiler passed. The Git checkout of Bloodshot remained clean. Rea patched only its build copy using [this diff](https://github.com/blooplabs-ai/rea-bloodshot/blob/97acf08aa8157fe171855c061aa704766322b3d3/scripts/blood-0.0.24.patch), SHA-256 `8dc26cf62e546e6a80257ead65a7a0aed4b40f5e274d3e0ba1b6e1d1e41edfc9`, and selected 0.0.24 in that copy's manifest.

| Check | Observed result |
| --- | --- |
| `./rea setup`, `./rea check`, `./rea lint` | Compiler installed and built, check passed and zero lint findings |
| `./rea test` and `./rea test --release` | 88 of 88 passed in each mode |
| `REA_TEST_LARGE=1 REA_TEST_CODECS=1 REA_TEST_OCR=1 REA_VALIDATE_VIDEOMD=1 ./rea e2e --keep --film` | Independent decodes verified 878 frames across 45 masters, including 568 native sample checks across 33 clips. All 45 packages passed external VIDEO.md validation. |
| Independent film inside the same run | The installed Rea skill checked, built, rendered and audited an original 180-frame counting lesson. An out-of-order still agreed with a separate render of that frame. |
| `./tests/direct-private` | Built into a new path containing spaces. Rejected an existing file, directory, dangling symlink, absent parent, empty name and extra argument. Preserved the first program's checksum. Its scene lint passed. |
| [Bloop Clips](https://github.com/blooplabs-ai/bloop-clips) production proof | The 61-second story passed its own 11 native tests in each build mode and scene lint. The sweep checked 18,300 views across 3,660 instants. Peak geometry was 26,190 triangles at frame 839, below the configured limit of 32,768. |

The fixture suite concerns reconstruction. The Bloop proof concerns a new, original film. Its artistic comparison with five unrelated stories is documented separately in the companion project.

---

# Earlier verification on Blood 0.0.23

Ran on Ubuntu 24.04 x86-64 with software Vulkan, FFmpeg 8.1.4, Blood 0.0.23 and unmodified Bloodshot `d3585dc2473cb2bb86b89c405bec1aa82001fc01`. The fixtures are generated locally. No user footage is checked into the repository.

## Application checks

* `./rea check` succeeded and `./rea lint` reported zero findings.
* `./rea test` and `./rea test --release` each passed 88 of 88 tests.
* `REA_TEST_LARGE=1 REA_TEST_CODECS=1 REA_TEST_OCR=1 REA_VALIDATE_VIDEOMD=1 ./rea e2e --keep --film` verified **878 of 878 frames across 45 clips** in both the take masters and independent standalone editor exports, with zero presentation errors. All 45 VIDEO.md packages passed the external validator. Native planes matched on 568 of 568 frames across 33 clips.
* The integration harness checks every decoded BGRA8 frame with a separate FFmpeg SHA-256 pass, then compares the rational presentation clock and final duration using FFprobe and [timing.jq](../tests/timing.jq). Native exports get an additional decode in the reference sample layout.
* Failure cases include a one-tick timing error, changed duration, a missing frame, a different 16-bit sample with the same display color, broken residuals, stale reviews, unsafe overwrites and a changed project clock.
* The audio fixtures use PCM impulses and silence. Both the take and the standalone editor retain PCM24 and the source audio offset for a gap and both signs of stream offset. Explicitly muted exports contain no audio. Swapped sound and a modified WAV fail validation. It also checks Greek text, timed captions, a 4 × 4 edit over alpha and out-of-order stills after moving a take without the source or master.
* A separate scale check reconstructed and verified 12 frames of 1,920 × 1,080 at 24,000/1,001 fps and four frames of 3,840 × 2,160 BT.709 at 30,000/1,001 fps. Both included the native sample check. A random-access 4K still matched the source at frame 3.
* A fresh clone and empty Blood cache built with `./rea setup`. An isolated copy of Transit without its source or master regenerated a byte-identical lossless MOV. The separately moved native editor matched all 96 reference hashes.

## Standalone editor

Across the 45 fixtures, the editor replaced 13,300,248 of 140,211,193 color pixels. Ten clips needed no color corrections. Three used separate opacity files. These counts describe this synthetic test suite, which includes an 8K frame of flat colors. They do not predict the correction cost of camera footage.

A separate packaging check extracted only the Pan and Transit editor folders. A source archive built with the previously downloaded toolchains reproduced both display movies byte for byte, without the reference, analysis or master. An edited layer color appeared in the exported movie in edit mode. Altering a finished layer or changing the saved clock failed exact export.

The original 4K editor proof failed on frame 1. Texture sampling at sharp boundaries changed 138 channel values by one level. Repeating each correction texel in a 2 × 2 square restored exact agreement. The retry runs only after a failed comparison. Full HD and UHD passed the second GPU comparison and independent decode.

An 8K frame placed a rectangle across horizontal and vertical view boundaries. On software Vulkan, six views reproduced all 33,177,600 pixels in both the painter and the standalone editor before corrections. This is a single-frame check.

The 65 × 33 alpha test and the 9 × 7 minimum-size test regenerated byte-identical display masters. Removing one opacity file stopped export and left no partial movie. For alpha and padding, Rea compares the final assembled image after verifying the native view hashes.

Five additional RGBA clips used a 4∶3 sample aspect ratio and sizes of 1 × 1, 1 × 73, 69 × 1, 107 × 201 and 640 × 361. Both render paths matched the source on all 25 frames. In the last clip, the color of every pixel changed on every frame. The native editor needed 924,160 corrected color pixels, the entire area of the four frames after the key picture. Opacity was checked separately.

## Lettering and delivery

A 73-frame test at 30,000/1,001 fps uses 65 plates followed by a flat layout with two held text regions. Earlier builds exhausted Bloodshot's 64 still-image slots. Rea now uses a lossless frame bank and holds on the correct sample, including at fractional rates. All 73 display frames matched with zero corrected color pixels. The optional OCR pass produced two editable labels. It kept the color boundary in a two-word line. The separate three-clip type draft passed project validation and rendered a still in Vulkan. The recognition test measures this fixture only.

The native [counting lesson](../examples/original/) is a separate 180-frame, 60 fps example. Its count changes on the exact contact frame for each bead. A first version introduced two underlines abruptly, then whole-pixel text tracking made the last move jitter. Easing the entry and using Bloodshot's automatic text glide cleared the scene verifier. The encoded movie passed the strict picture check with one advisory for a small moving patch. The example is silent.

The delivery test checks a short loop in a second scanner so the join contributes no extra frames to the original report. The harness also rejects a rapidly alternating signal, a variable-rate picture audit and repeated flags. It checks sound at 48 kHz and keeps the original sample rate for preservation.

## Panning camera

A 320 × 180 camera pans 34 pixels horizontally and 17 vertically over a textured background. With only the first view, the native compositor needed 105,753 corrected pixels over 18 pictures. Joining the revealed area and using power-of-two texture dimensions eliminated every correction on this host. The result uses one PNG and two translation keys per axis. Both directions matched all 18 frames in both renderers without a correction movie.

Changing one overlapping pixel in frame 11 rejected the joint background. In a two-shot version the unaffected shot retained its panorama. Both versions still passed exact verification.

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

Bloodshot’s separate Linux integration proof passed. The full stock `./rea engine check` suite also exercises optional renderers and platform-specific paths. It is not green on this host. The first run passed 1,855 of 1,911 cases. A repeat passed 1,854, with 49 failed cases and eight timeouts. An uncached run with a 180-second timeout and two software rendering threads passed **1,861 of 1,911** with 50 failures and no timeouts. The failing cases were grouped under GPU (25), transport (12), cryo (9), macOS hardening (1), particles (1), text animation (1) and the project generator (1). No upstream assertions were disabled or modified.
