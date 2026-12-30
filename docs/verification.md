# Verification

This is the historical test ledger. For the current engine and supported commands, start with the [engine guide](engine.md). Historical dependency versions describe the checkouts that produced the recorded measurements.

## The Jump Test, 30 December 2026

The [release benchmark](../films/head-to-head/#release-benchmark) measures the first automatic 4K MP4 on one fixed-camera animation. It uses [Rea Bloodshot 2b66ea2](https://github.com/blooplabs-ai/rea-bloodshot/commit/2b66ea22ac99e4798afb9e2ee42a2cf8c9898348), [Bloodshot 0644528](https://github.com/anomalyco/bloodshot/commit/06445288c85eda4ed9cca72636174b2d3c7916fc), Blood 0.0.26 and [Rea Video fc2879f](https://github.com/JuneYaooo/rea-video/commit/fc2879f92e7392311aa312bbba2fe5c1a7c30362). Both tested workflows were local. A native Bloodshot scene also reproduced the seven articulated lamps in a separate [authored animation](../films/friendship/). Hand animation and the edit of the benchmark film are outside the clock.

| Check | Outcome |
| --- | --- |
| Four paired trials | The median was 174.775 s for Rea Video and 31.310 s for Rea Bloodshot Cels. The [raw records](../films/head-to-head/evidence/runs.json) include both stages of every run. |
| Pixel and movement checks | Mean absolute BGRA error fell from 6.0791 to 0.9743. Cels matched 71 of 71 changes in the fixed jump crop, with no extras. [All 766 frame scores](../films/head-to-head/evidence/frames.csv) match both earlier series. |
| Source-free replay | The [offline check](../films/head-to-head/evidence/replay.json) mounted a two-file project and runtime with no home folder, source footage or network. The first MP4 and replay were byte-identical. A second run from the ZIP also reproduced frame 213 as SVG. |
| Upstream | One of 3,424 tests failed on 9be9c1b. After [the Linux crop fix](https://github.com/anomalyco/bloodshot/commit/06445288c85eda4ed9cca72636174b2d3c7916fc), all 3,437 tests and nine frame parity checks passed on the CPU host. |
| [Delivered movies](../films/head-to-head/release.md) | All 5,972 frames across five files passed. The comparison films had no flash warnings. The standalone Cels render has one localized advisory. Independent checks using the downloads matched 24 views and rejected all 60 injected faults. |
| Rea | The [release checks](../tests/release) passed all 203 tests in both build modes, validated 46 VIDEO.md files and independently decoded 896 frames across 46 masters. The [film code](../films/head-to-head/source/) passed three tests and lint. |

Check the recorded timings, command lines, frame scores, controls and replication without downloading any movie. From the repository root, run

```sh
uv run --offline --no-config --no-project --python /usr/bin/python3 python -IB films/head-to-head/checks/receipts.py
uv run --offline --no-config --no-project --python /usr/bin/python3 python -IB films/head-to-head/checks/receipts_test.py
```

The second command deliberately alters copies of the measurements and requires the checker to reject them. These checks establish internal consistency. To measure your own machine or check the pictures directly, follow [Reproduce](../films/head-to-head/#reproduce).

### Motion on the data screens

The first portrait export passed its sound and picture checks with four low-motion warnings. The original HD edit had ten. A second lighting pass added a moving reflection to the background and a highlight for each row of stage costs. The displayed values, panel pictures, camera windows and sound were unchanged. The 480 × 270, single-sample preview flagged small areas in the terminal and magnified fill sequence. At 1920 × 1080 with four samples, the 162-frame terminal and 156-frame detail sequences both passed the decoded check with zero warnings.

## Opening and renderer checks, 30 December 2026

The [opening](../films/two-renders/README.md#render-the-opening) is a separate 14-second film about the test method. It has no source video, benchmark results or imported sound. The [first opening](https://github.com/blooplabs-ai/rea-bloodshot/tree/d1c8cc9c0be5b788c0492eabd537c5f9eed7464e/films/two-renders) uses Bloodshot `f537a73`.

We checked [Bloodshot `96c4383`](https://github.com/anomalyco/bloodshot/commit/96c4383426c12df3f2dc7ea21c915391206dfa78) in a separate Linux x86-64 checkout on the same AMD EPYC host with software Vulkan. We reused the installed native dependencies, Baku host and [Blood 0.0.26](https://github.com/anomalyco/blood/releases/tag/v0.0.26) compiler. The upstream installer fetched its own SDK and compiler. The [video reader change](https://github.com/anomalyco/bloodshot/commit/3450ead3737c6634fc58fa854c0282d75497def9) made it important to check both repeated playback and backward seeks.

| Check | Result |
| --- | --- |
| [First opening](../films/two-renders/source/titles.blood) | All 840 frames of the 960 × 540 preview and its AAC track matched the original MP4 byte for byte. Ten PNGs at each of 1920 × 1080 and 3840 × 2160 matched when rendered in reverse order. The 24-bit WAV matched on both channels, 672,000 samples each. |
| [Screening edit](../films/two-renders/source/edit.blood) | We replayed the existing Transit pair at 480 × 270. Comparing decoded frames across the earlier edit, the title refactor and the new reader gave 2,280 exact matches. The complete stereo WAV also matched. |
| [Upstream suite](../tests/engine) | All 3,330 tests and eight movie integration checks passed. |
| [Rea](../tests/e2e) | Both build profiles passed 201 tests. Native Baku, private builds, [timed patch](../tests/timed-patch), [quick start](../tests/quickstart), [input checks](../tests/seed) and compiled film integration tests passed. The quick start produced a byte-identical Transit MP4. Independent decodes checked 455 frames across 29 test movies. |

### Final opening

The initial 4K encode had two low-motion warnings on frames 428–479 and 684–719. Increasing the encoding quality from CRF 13 to 6 left both warnings in place. In the [revised opening](https://github.com/blooplabs-ai/rea-bloodshot/tree/8a1c3cef8b4ad26488468164e7c87c9801590ab4/films/two-renders/source) a soft reflection moves across the glass while the counters settle. The two affected ranges passed at 4K with the original settings and the stereo WAV stayed identical. We retained the same strict audit for both deliveries.

| Delivery | Decoded frames | Film length | SHA-256 |
| --- | ---: | ---: | --- |
| 1920 × 1080 | 840 | 14 s | `07bd54a4f789f29cbd26d1180bf261537e20cc061a076ff8da3ba3b2ef4e1bfc` |
| 3840 × 2160 | 840 | 14 s | `9767e29ce93ac611e1be710f9a12f34db478b3789e06d257691527b5b0331484` |

Both exports use 60 fps, H.264 with BT.709 color and stereo AAC at 48 kHz. The checker confirmed every presentation timestamp, the end of each stream, four audio sections, ten reverse seeks per file and the exact same AAC stream in both sizes. The delivery hashes identify the checked files. The benchmark uses separate recordings.

## Clean installation of Bloodshot f537a73

We tested [Bloodshot `f537a73`](https://github.com/anomalyco/bloodshot/commit/f537a731ac1806e0c0f5402ea04cbc076f132366) in a fresh checkout with an empty home directory and cache. The separate [Rea Video checkout](https://github.com/JuneYaooo/rea-video/commit/fc2879f92e7392311aa312bbba2fe5c1a7c30362) used Python 3.12, the [locked packages](../films/two-renders/checks/reference-requirements.txt) and two verified models. Rustup warned about the temporary home path. Installation still completed without a previous toolchain. The build and first checks took 22 minutes on a shared CPU host.

| Check | Observed result |
| --- | --- |
| [Quick start](../README.md#run-the-included-example) | Four shots and 96 verified frames. The Transit input and both uncorrected MP4s matched the earlier bytes. |
| [Both tools on a new example](../films/two-renders/README.md#try-the-whole-workflow-without-private-artwork) | Each tool ran automatically. A 38-second, 720p rehearsal passed 2,280 presentation timestamps, picture and audio checks. No external artwork was present. Rehearsal times are excluded from the comparison. |
| [Frozen HD run](../films/two-renders/results.md#run-conditions) | Using the archived pair, the clean installation rendered all 2,280 frames. The MP4, stereo WAV, cover and delivery audit matched the original bytes. The eleven stills matched the `80508bc` check images. |
| [Director’s copy](../films/two-renders/notes/README.md) | A new analysis of the delivered HD MP4 reproduced the same ten-page PDF and decision history. |
| [Upstream](../tests/engine) | 3,278 of 3,278 tests and eight frame checks passed. |
| [Local release](../tests/release) | Both build profiles passed all 201 tests. Both speech paths, wide color checks and 46 `VIDEO.md` packages passed. Independent decodes verified 896 frames across 46 masters. |
| [Drawing preview](production.md#review-an-uncorrected-mp4) | The 66 encoded previews and 7,488 frame measurements agreed with the film renderer. |

## Screening a supplied clip

The [screening edit](../films/two-renders/README.md#screen-your-own-clip) was checked against two separate inputs. The measurements below describe these inputs only.

* **Transit** used the same silent 640 × 360 recording in two Rex sessions. Each tool ran four timed trials on logical CPUs 2–5 after a warmup. The median elapsed time was 6.16 seconds for [Rea Video](https://github.com/JuneYaooo/rea-video/tree/fc2879f92e7392311aa312bbba2fe5c1a7c30362) and 4.29 seconds for [Rea for Bloodshot](https://github.com/blooplabs-ai/rea-bloodshot/tree/89215a9ccc71e43ef63cfeb8004e13f90e31ad20). The uncorrected movies scored 0.87071 and 0.99036 YUV SSIM respectively. Every input frame was measured. The 38-second preview passed 2,280 timestamp checks, 1,200 picture checks and 11 reverse seeks. Its unpacked review page and delivery report matched the independent copies.
* **A square test recording** supplied 75 pictures at exactly 29.97 fps. The 60 Hz edit passed 1,924 timestamp checks, 755 picture comparisons across five views and 11 reverse seeks. The decoded stereo effects correlated above 0.99 in all ten sections. The original and the recovered native samples matched for all 75 frames. The review archive was unpacked and checked against the source and the edited movie.

A different trial exposed an export changing `30000/1001` fps to `2997/100`. The benchmark rejected that trial before scoring. The [clock tests](../films/two-renders/checks/README.md#test-the-screening-clock) cover both rates as separate inputs. A source mismatch also stopped compilation before the output folder was created.

## Production check, 29 December 2026

This run used [Blood 0.0.26](https://github.com/anomalyco/blood/releases/tag/v0.0.26), [Bloodshot `d6b6e12`](https://github.com/anomalyco/bloodshot/tree/d6b6e12f60047de4d49b16e6f19fad0795b903d5), the [compiler compatibility patch](../scripts/blood-0.0.26.patch) and [Baku `cb5f5b7`](https://github.com/anomalyco/baku/tree/cb5f5b730f49598cbdf38acc45c0702b3e728755). The host was Ubuntu 24.04 x86-64 with software Vulkan. These are engineering checks on known material. See the [two-command test plan](../films/two-renders/production.md) for the separate comparison with Rea Video.

| Check | Observed result |
| --- | --- |
| Installation | A new cache and checkout built the toolchain at Bloodshot `7e6d4b0`. The same isolated installation upgraded to `d6b6e12` and evaluated three poses, including an out-of-order seek. |
| [First render](../README.md#run-the-included-example) | The exact README recipe produced four shots, 96 matches, no timing errors, an offline report and a PNG. |
| [Native checks](../tests/release) | No lint findings. All 200 cases passed in each build profile. Separate groups of 31 camera, comparison and residual tests and seven foreground and shape tests passed under AddressSanitizer and UndefinedBehaviorSanitizer. The [help check](../tests/help) exercised each of the 31 reference command names. |
| [Complete upstream suite](../tests/engine) | 3,217 of 3,217 Bloodshot tests and eight frame-integration checks passed. The five simulations that exceed the newer VM's step budget also passed unchanged with the original compiler. See [scheduling and compiler details](commands.md#reproduce-the-checks). |
| Release with both speech flags | The native and optional local speech checks, OCR, timed edits, lossless delivery, malformed inputs and codec tests passed. Independent decodes checked 896 frames across 46 masters. All 46 `VIDEO.md` files validated. |
| [Motion](#motion-before-recovery) | The camera pass improved mean error on 38 clips without adding keys. The [foreground pass](#foreground-motion-on-a-stationary-background) improved two more cases relative to the camera pass, adding five keys. All 66 shot lists held. A corrupt digest on a held exposure fails the preview instead of silently reusing the picture. |
| [Comparison rehearsal](../films/two-renders/) | Both commands received the same four-second, 960 × 540 source. Before encoding, 14 of 96 Bloodshot drawings matched it exactly. In a separate recovery run, all 96 display frames and all 96 native YUV frames matched. The preview made from that full project matched the timed drawing MP4 byte for byte. |

Run `REA_TEST_NATIVE_ASR=1 REA_TEST_ASR=1 ./tests/release` and `./tests/engine` to repeat the software checks. The [guide check](../tests/guide.py) reads local paths, sections and shell examples in the checkout. It rejected deliberately broken links and caught a truncated CPU affinity command in the comparison setup. We ran the corrected `taskset` command on the test host. A clean directory test exercised the top-level help, nine setup and authoring help topics and an offline doctor pass without installing anything.

An early scroll test left eight pixels to recover in an editable strip. The revised scroll fit passed the independent editor check. A proposed shortcut suppressed three genuine motion changes on one clip. We removed it before repeating the 66-clip run. A first version of the held-frame test put `--preview` before the output option. The corrected invocation is exercised by [the anchor tests](../tests/anchors).

Two release runs needed different correction byte counts on the 301-frame fixture. Four repetitions of the raw generator agreed. With two x264 threads, three compressed streams agreed and the fourth differed. All four single-thread encodes agreed. Feeding the same file to both renderer revisions produced identical scene and measurement data. We pinned one encoder thread for the five large test inputs and repeated all five, including the long clip. All 317 decoded and native pictures verified. Production trials still use the same four-CPU set per tool and reject a change in output bytes.

The first 720p edit held the end of its opening shot still for 32 frames. The revised move passed strict picture and sound checks with no frozen spans or flash violations. The audit still flagged two small regions on moving reflections. Editing the launcher during that export interrupted manifest creation after the audit. We repeated the checks on the same MP4, verified the original audit bytes and changed the launcher to read the full export block before starting. The [delivery check](../films/two-renders/checks/README.md#check-the-export) compared 1,200 projected views, checked 11 reverse seeks and rejected swapped panels, reversed stereo and a one-frame audio delay in separate fault tests. The procedural Sprout rehearsal also passed from source generation through the encoded delivery checks, without private artwork.

### Upstream compatibility

On [Bloodshot `80508bc`](https://github.com/anomalyco/bloodshot/commit/80508bcc1a9d791729a62fbba409c00eff12d86f), all 3,264 upstream tests and eight frame checks passed. The first release run then failed on the 10-bit PQ fixture. The new color-aware reader rejected inherited HDR tags on our comparison bytes. We also reproduced a second transfer conversion on sRGB and wide SDR inputs.

The [importer](../src/media.blood) now keeps the source tags on the project and omits them from the temporary RGB measurement stream. The [color checks](../tests/direct-input) verify the transfer, primaries, matrix, pixel format, decoded pictures and native planes on PQ, HLG, sRGB and BT.2020 SDR sources. The checks passed on both pins. This measures preservation. Dynamic HDR metadata and a graded SDR version are outside this test.

The second release run on `80508bc` passed both 201-case profiles and both speech paths. It verified 896 frames and 46 delivery packages. Across 66 development clips, all 7,488 preview-frame measurements and all 66 encoded previews agreed with `d6b6e12`. The two versions did produce small differences in the comparison film itself. The HD cover and stereo WAV matched. Seven of eleven check images matched. Across the four remaining images, 61 pixels differed by at most one code value per channel. We rendered the complete 38-second HD film again on `80508bc`. The eleven check images repeated exactly on that revision. The resulting MP4 matched all 52,295,279 bytes of the original `d6b6e12` delivery, and the decoded quality audit matched as well. Keep the renderer revision with the film.

An isolated upgrade test of Bloodshot [`c6153d6`](https://github.com/anomalyco/bloodshot/commit/c6153d6d360e50c261dfdaf18f337de43ef71a17) passed all 3,223 upstream tests. With the earlier 189-case client it also passed the release suite and both speech paths. We kept `d6b6e12` for the film so the source, drawing and final export use the same renderer.

### Comparison input and delivery

See the [timed comparison](../films/two-renders/results.md) for the measured exports from both commands on Transit and two native renders of Seed. The [published table check](../films/two-renders/checks/table.py) recomputes the figures from the command receipts and per-frame measurements.

A fresh 720p export of the initial rehearsal reproduced the original MP4, the stereo effects and all 11 reference frames byte for byte. The 38-second composition passed. A separate audit of the unscaled four-second input found one local flash violation during a pair of crossing highlights. On the first HD input it spanned frames 28 through 34. We retired the input before production timing.

We tested six versions of the ring movement and finish. The rings now travel along the shorter arcs. The guide light comes up after the fast camera move. [Input inspection](../films/two-renders/README.md#1-render-or-supply-the-source) checks the original at its native size. The [regression test](../tests/seed) accepts a moving control and rejects a localized flash, a freeze, a missing frame, a different transfer function and an extra audio stream. The revised procedural rehearsal input passed with zero flash flags or freezes.

The first production HD export passed the audio check but failed the picture check. The last title moved too slowly after compression. Bloodshot marked frames 2,237–2,268 as a freeze. We revised the camera move and sent two highlights along the curves of the closing mark. The same strict check passed all 120 closing frames at 720p, HD and 4K. [Check the ending](../films/two-renders/README.md#2-measure-and-check) before a full render with `render check PAIR NEW_DIRECTORY --ending`.

We re-rendered the whole HD edit and compared it with the rejected version. The four playback stills, input, timing records, uncompressed effects and cover remained byte-identical. The new master passed all 2,280 timestamps, 1,200 projected picture comparisons and 11 checks against the authored frames. The measured effects peak landed 3,084 ms into all four playbacks. There were no freeze or flash warnings.

### Director’s copy

The first attempt to change a selected still on a measurement-only take failed. We added an explicit [original-file check](production.md#change-a-key-without-storing-a-recovery-stream) for picture exports. A renamed source passed. An appended metadata change and a forged pixel digest each failed without producing a package.

Two exports of the [HD director’s copy](../films/two-renders/notes/README.md) matched byte for byte. Reimporting the finished MP4 in a fresh directory reproduced the PDF and the reviewed decisions again. We extracted all ten embedded images, matched their full 1920 × 1080 BGRA frames against the take, checked the first, key and last PNG in each shot, and verified 32 cues. We also caught three duplicate rows at the edge of each PDF image. The new print path clamps sampling only while shrinking a bitmap, leaving the embedded picture at the original dimensions. The [regression test](../tests/notebook) now changes the chosen key to an interior frame with a unique marker. It decompresses the embedded PDF image and compares all 6,220,800 RGB bytes with an independent decode of that exposure.

### Reading the comparison on different screens

In addition to HD and Transit, five short comparison rehearsals aligned at their actual rates. These covered 45 portrait frames at 30 fps, 31 square at 24, 96 portrait at 24, 230 landscape at 60 and 47 landscape at 2997/100. On a sixth input, Rea Video changed 30000/1001 to 2997/100. We retained the failed run and excluded it from scoring.

We checked the offline page at phone and desktop widths. A browser comparison checked pixels in the three-panel view and all three wipes. Alternating forward and reverse seeks covered all 288 exposures across Seed 4K, Seed HD and Transit. We checked 72 composites and divider positions against decoded image strips. Switching recordings during playback stopped the clock and retained the divider and selected frame. The viewer kept at most 16 image strips active. We found that a delayed decode could leave the final picture on screen while the player advanced from the beginning. The updated player requests nearby pictures before it waits. Its clock restarts from the picture that actually decoded. In a browser test with a 171 ms delay on each decode, all 96 pictures played after restarting from the final exposure. A separate test blocked the first decode through 12 animation callbacks and confirmed that holding Space cannot toggle playback repeatedly.

## Motion before recovery

The [motion ledger](benchmarks/motion.jsonl) covers the same 66 short development inputs as the [cut test](benchmarks/transitions.jsonl). Join by `sha256`. All three passes ran `decompose --measure-only --bgra` on the same source bytes with identical shot starts. These figures compare three versions of Rea for Bloodshot. They do not measure Rea Video. The inputs were available during development.

| Method | Image keys | Identical drawings on changed frames | Exact drawings | Mean absolute error ↓ | Sampled SSIM ↑ | Keys + estimated detail |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original tracker | 146 | 3,641 | 750 | 16.3890 | 0.6585 | 645,213,196 B |
| Additional keys | 624 | 2,502 | 1,233 | 6.2796 | 0.8594 | 633,137,569 B |
| Additional keys, nearby picture selection and local motion | 624 | 1,024 | 1,233 | 5.2301 | 0.8937 | 677,297,278 B |

Each of 7,488 frames has equal weight. Mean absolute error includes the alpha byte of each BGRA8 pixel. Sampled SSIM compares RGB grids. The hold count compares consecutive SHA-256 pairs across the entire clip, including cuts and subtle compression changes. A hold is a diagnostic, not necessarily a visible freeze. The last column sums `plates.mov` bytes and compressed differences estimated in memory. It excludes project files, the mesh coordinates, a finished movie and any native plane corrections. The last row uses 5.0% more bytes by that measure than the original tracker.

On the 36 moving sequence edits alone (3,960 frames), identical drawings on changes fell from 2,556 to 5 and mean error from 22.9267 to 8.3223. None of the 66 clips had higher mean error than the first pass. Many frames still depend on the original image. Inspect [key selection, local motion and the largest errors](production.md#what-happens-when-tracking-fails) before choosing how to edit them.

### Keeping the camera inside the frame

A rehearsal revealed black wedges when tracking a rapid pullback. The [camera pass](../src/framing.blood) can now track backward from a wider key in the same shot or hold the perimeter in place while the interior moves. Early tests found two problems. Storing camera adjustments as independent pins lost the original motion, and malformed meshes reported the wrong error. The final version preserves the transform, records `lock_border` separately and validates user pins first.

The [paired measurements](benchmarks/framing.jsonl) repeat the last method above and change only the reconstruction code. Both builds used three logical CPUs. All 624 image keys, all cuts and all key file sizes matched between runs. Fifteen key files had different byte counts between the earlier and current processor settings. Their combined size shifted by 3,545 bytes. We used the repeated control to measure the storage change.

| Method | Exact drawings | Identical drawings on changes | Mean absolute error ↓ | Sampled SSIM ↑ | Keys + estimated detail |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prior camera with local motion | 1,233 | 1,024 | 5.2301 | 0.8937 | 677,293,733 B |
| With reverse tracking and a fixed perimeter when useful | 1,233 | 1,024 | 4.5649 | 0.8993 | 689,445,462 B |

The production binary reproduced all 66 per-clip measurements. In the [ledger](benchmarks/framing.jsonl), `motion` counts 2,212 camera fits, including the 1,380 with `locked` borders. `mesh` counts separate local fits. Mean error fell on 38 clips and held even on 28. The worst frame's error fell on 26 clips. The [same storage estimate](#motion-before-recovery) rose 1.8%. Sampled SSIM rose on 36 clips and fell slightly on `city-continuous` (0.8387 to 0.8377) and `ice-dissolve` (0.8814 to 0.8804). This pass selects for absolute error, so a lower error cannot guarantee better structure.

The 960 × 540 *Seed* rehearsal also informed development. With the same 14 keys, 13 drawings improved and the other 83 tied. Before encoding, mean error fell from 3.4561 to 2.8387 and the worst frame fell from 17.3485 to 8.5707. A saved take from before the change generated the same drawing MP4 byte for byte. Keep these development observations separate from the timed workflows.

### Foreground motion on a stationary background

The camera sometimes tracked a still background accurately while missing a moving subject. On the [compressed Transit exercise](../films/two-renders/checks/README.md#try-both-on-transit), 29 drawings repeated through a source change. The [key selector](../src/relock.blood) now checks for sustained local changes even if the tracker has many inliers. A [color check](../src/fit.blood) can also recover shapes when a compression artifact creates a false third color at a boundary.

| Transit, 96 frames at 640 × 360 | Earlier | Revised |
| --- | ---: | ---: |
| Source pictures | 3 | 4 |
| Drawings containing shapes | 45 | 69 |
| Identical drawings on changed frames | 29 | 1 |
| First export, mean absolute BGRA error | 6.0826 | 2.0372 |
| First export, YUV SSIM | 0.9512 | 0.9904 |

These [first-export results](benchmarks/foreground.json) include H.264 encoding. The second frame still repeats the first drawing. The biggest gain was in frames 48–71, where the disc behind the grille now uses adjustable shapes in all 24 frames. The corrected master and editor recovered all 96 displayed frames. Native YUV also matched. Transit was a development input, as was the Seed rehearsal.

On the same 66 inputs used in the [camera test](#keeping-the-camera-inside-the-frame), `cover` and `cue-only` improved and 64 records stayed unchanged. The [foreground ledger](benchmarks/foreground.json) gives the two replacement records. Across all 7,488 frames this brought mean error to 4.4884 and sampled SSIM to 0.9000. With 629 keys the pass achieved 1,238 identical first drawings and held through 1,005 changes. Keys plus estimated detail totaled 689,117,292 bytes. The 960 × 540 Seed rehearsal kept the same 14 keys and 2.8387 mean error before encoding.

### Preview from the import

The [import preview](production.md#review-an-uncorrected-mp4) sends the final drawing in each measurement batch directly to the encoder. A [separate replay](../src/drawing_preview.blood) reconstructs the drawing from the project and checks every expected hash.

We ran both paths on the same 66 clips. For all 7,488 frames, the import retained the previous cut lists, key choices and recorded measurements. Each of the 66 encoded movies matched its replay byte for byte. The previews totaled 18,733,404 bytes. On the 1920 × 1080 Seed input and the 640 × 360 Transit example, the import preview also matched the earlier two-command benchmark output for that input. These comparisons use the same encoder build and CPU settings. Repeated output from another encoder build may have different bytes.

[Preview checks](../tests/preview) cover odd geometry, non-square pixels, silence with an authorized audio import, a broken encoder pipe, a failed close and an incomplete but playable output. [Motion checks](../tests/anchors) exercise local deformations, stationary holds, a fractional clock, native recovery and variable-duration rejection. The [README test](../tests/quickstart) compares the four-shot import with a replay and verifies the pre-encode match count. The benchmark still times a separate import and checked replay.

### Pixel arithmetic

The [pixel pass](../src/detail.blood) works on groups of four BGRA pixels. [Motion scoring](../src/proof.blood) reduces bounded blocks into a 64-bit sum. Tests exercise unaligned slices, incomplete groups, long spans and sums above the 32-bit limit. The existing difference format still works in both directions.

[Process records](benchmarks/pixels.json) isolate this arithmetic change **before** the new camera pass. We warmed each binary once, then alternated four runs per binary on CPUs 2–5. Each run used a fresh home, networking disabled and the retired four-second HD source. A background source render used the other four CPUs. The direct commands were `decompose --measure-only --bgra` and `code-remake --preview`. Checksums matched for all eight tracked outputs on every run.

The median total elapsed time was 33.48 s before and 33.11 s after. Median CPU time was 66.835 s and 66.15 s. The ranges overlap. These timings cannot establish a general speed advantage or predict the result of comparing the two repositories.

## Gradual edits and shot boundaries, 29 December 2026

The [per-clip ledger](benchmarks/transitions.jsonl) binds each test to a SHA-256 and records expected cuts, allowed intervals, each set of proposed boundaries, misses by subtraction and extras. The old detector used Rea `3b9c907`. The [reference CLI](https://github.com/JuneYaooo/rea-video/tree/fc2879f92e7392311aa312bbba2fe5c1a7c30362) and old detector columns reuse the earlier runs on hash-matched inputs. The new run used `survey --marks-only`. These are development measurements. All 75 cases were available while tuning the heuristics.

| Inputs | Labeled boundaries | Rea before / extra | Rea now / extra | Rea Video / extra |
| --- | ---: | ---: | ---: | ---: |
| 30 controlled graphics clips | 25 | 14 / 0 | 25 / 0 | 22 / 5 |
| 36 edits of 12 silent [Xiph test sequences](https://media.xiph.org/video/derf/y4m/) | 24 | 12 / 3 | 24 / 0 | 19 / 3 |
| 9 authored Bloop films | 97 | 94 / 9 | 94 / 9 | 83 / 15 |

Count a hard cut only on the labeled frame. Count a gradual edit once inside its inclusive labeled interval, consuming the nearest available boundary. The proposed span in `cadence.json` instead has an exclusive stop. All 22 gradual edits registered. Seventeen hit the labeled midpoint exactly. Three were one frame early and two were one frame late. All 66 short clips had identical shot starts and cadence records in survey and full picture measurement. Run `./tests/soft-cuts` for a self-contained test of both paths including manual decisions, an explicit threshold, a returning pulse and a pan.

On all nine longer films, the full picture pass also reproduced the survey's shot starts and cadence records. All nine extra detections and three missing boundaries were on the 4,693-frame LLM lesson. Providing its own Bloodshot shot map recovered all 18 intended cuts. That assisted pass is excluded from the automatic scores. Neighboring clips share imagery, particularly the three edits of each moving sequence. These counts cannot predict performance on unrelated live action.

## Production workflow, 28–29 December 2026

The [command comparison](coverage.md) covers the 31 operations in the [reference CLI](https://github.com/JuneYaooo/rea-video/blob/fc2879f92e7392311aa312bbba2fe5c1a7c30362/rea_video/cli.py). Each has a Blood entry point. The [production guide](production.md) explains how to inspect pictures, fit an editable scene, check a change and verify a recovered master. The checks below distinguish the editable base from the finished pixels.

| Component | Tested version |
| --- | --- |
| [Blood](https://github.com/anomalyco/blood/releases/tag/v0.0.26) | 0.0.26, build `9278c48e`, standard store `33f2e756`. [Checksums](../scripts/verify-stack) cover the installed compiler and standard store. |
| [Bloodshot](https://github.com/anomalyco/bloodshot/commit/d6b6e12f60047de4d49b16e6f19fad0795b903d5) | `d6b6e12` with the [compatibility patch](../scripts/blood-0.0.26.patch). Its pristine package and test baseline use the upstream compiler. |
| Earlier measurements | The older workflow measurements used [`a0e34e9`](https://github.com/anomalyco/bloodshot/commit/a0e34e959f83c9c9d247c6f54af42f0af7d05e93). The first client build used [`42cafd5`](https://github.com/anomalyco/bloodshot/commit/42cafd5c05f8cd4dd032bab538492c7f4bffd48c). The comparison films and initial restoration used Blood 0.0.25. With the new compiler, the first restoration check reproduced the master of *The Last Light* on [`a9178bf`](https://github.com/anomalyco/bloodshot/commit/a9178bfee39cf7964733a990a3072edc510b8f4f). |
| [Baku](https://github.com/anomalyco/baku/commit/cb5f5b730f49598cbdf38acc45c0702b3e728755) | `cb5f5b7`. Its standalone CLI uses Blood 0.0.23 in isolation. Rea uses the SDK with 0.0.26. |
| [Rea Video](https://github.com/JuneYaooo/rea-video/commit/fc2879f92e7392311aa312bbba2fe5c1a7c30362) | `fc2879f`. Used only by the external comparison runner. |
| Host | Ubuntu 24.04 x86-64 on an eight-vCPU AMD EPYC 9554P guest. The media environment reported FFmpeg `n8.1.4-49-gaa9f7a5289`. |

### What to inspect

1. In a recoverable take, open `report.html` and compare the **base** render with the source. Use the difference view to find a representative mistake. A matching recovered movie alone tells you little about independent layers.
2. For a fast shot book, run `./rea survey INPUT -o book` and open `book/notebook.html`. For a recut use `./rea survey INPUT --scrub -o trim` and open `trim/cuts.html`. Edit a boundary, export and reimport the review. For trusted Bloodshot source, `direct --shot-map` reads the actual cuts and named beats.
3. Test a change against a declared mask and check both sides of its edge. Then run `./rea verify` on the lossless result. A lossy delivery needs separate quality checks.

### Nine production films

You can reproduce every count and inspect the missed and extra frames with the [scoring script](../tests/film-report.jq). It checks the source digests for formatting and uniqueness, validates the ordered frame lists against each duration and scores the alternate setup definition separately. It reads labels and predictions only. Verifying the input bytes again requires the original local files.

```sh
jq -f tests/film-report.jq docs/benchmarks/film-cuts.json
```

The [frame lists](benchmarks/film-cuts.json) record both tools’ predictions on the same nine HD files (18,549 pictures). Rea used `survey --marks-only` with no boundary input. Rea Video used `decompose --lang en --no-stems --no-ocr --no-asr --no-vlm --workers 1`. Each list excludes the start at zero. A hit must be on the exact display frame. An early or late prediction counts as one extra and one miss.

| Film group | Reference cuts | Rea for Bloodshot hits / extra / missed | Rea Video hits / extra / missed |
| --- | ---: | ---: | ---: |
| Five used in tuning | 52 | 52 / 0 / 0 | 48 / 2 / 4 |
| Four additional checks | 45 | 42 / 9 / 3 | 35 / 13 / 10 |
| Total | 97 | 94 / 9 / 3 | 83 / 15 / 14 |

This gives **91.3% precision and 96.9% recall** for Rea for Bloodshot and **84.7% precision and 85.6% recall** for Rea Video. Entire cut lists matched on eight and two films respectively. The seven related shorts use camera and stage switches from production scripts. They exclude text animation, accent flashes and changes in pose within a shot. Two authored films use the cut lists in their Bloodshot scenes. The LLM lesson originally had 17 labeled visual setup changes. Its scene declares one additional cut at frame 921 inside a setup. Both definitions are retained. Counting only the 17 setup changes gives Rea 14 hits, 10 extras and 3 misses on this lesson. Rea Video has 10 hits, 12 extras and 7 misses on that definition.

With all 18 declared edits, the automatic Bloodshot detector missed frames 1247, 1817 and 3741 in the lesson and proposed nine extra cuts. **Importing the authored timelines** preserved all 18 cuts and 28 named beats in the lesson and all 20 cuts and 32 named beats in *The Last Light*. These map imports are separate from the pixel comparison. A matching time grid does not prove that two pictures show the same scene.

The labels for five additional films were recorded before their initial run. Two of those films later informed the small-area detector and count in the tuning group above. One regression came from requiring a larger motion spike just below an eighth of the image. Rounding one sample across that threshold lost a real cut. The revised rule interpolates across that range. All nine films come from one team. The extra four are related checks, with no independently timed human review. Treat them as a local regression set.

### Restoration and intentional edits

- *The Last Light* spans 3,660 frames at 1080 × 1920 and 60 fps. The original file SHA-256 is `7946c9d47b0ba073ea1e473fa67f1e141f8b18850df0b4ee706a63f295420b2f`. The initial PCM24 master SHA-256 is `38b01d9fdadaa9bd2cbef5d3ca6d47aa5a58c45af7c5a97227885feab74ae3fd`. This build preserved all decoded sound samples. The AAC decoder returned 640 extra samples per channel after the last playable sample, extending the PCM export by 13.33 ms.
- The `--copy-aac` master SHA-256 is `b3c970a0dbce33bde8bc0c9a082b9e3c98297435c6abe8b7d470e489de93514c`. Both streams end at 61.000 seconds. The stricter `verify --native --aac` check matched all display frames, native YUV420 pictures, presentation times, PCM24 samples and 2,861 AAC packets. A separate framehash pass also matched 3,660 frames in both pixel formats. It checked each timestamp against a 60,000 Hz clock and compared all packet payload digests, priming and durations. The last packet plays 384 samples at 48 kHz, yielding a total of 2,928,000 per channel.
- The reconstruction of *The Last Light* uses 42 image keys. Only 11 pictures matched before detail recovery. Corrections touched 6,655,770,722 of 7,589,376,000 pixel positions (87.7%). The 181.6 MB input initially produced an 11.94 GB take. Encoding dense display corrections as four color planes reduced those files from 8.61 GB to 5.17 GB. The new take uses about 8.50 GB including the 1.66 GB master. A separate compact study retained about 89 MB and requires the source for a rebuild. Sizes are decimal.
- *How does an LLM work?* supplied a second 1080 × 1920, 60 fps film. The master SHA-256 is `4aca1453660b0ad7db1079f48ea4dd5872cd018d3b5d91432795dfafc0f4503c`. All 4,693 display frames, 4,693 native pictures, presentation times, decoded samples and 3,668 AAC packets matched. The source used a 1,000 Hz movie clock. Retaining it preserved the endpoint at 3,754,368 samples even though decoding returned 3,755,008. The base needed 48 keys and matched 13 frames before correction. The archive used about 6.66 GB.
- In a separate 95-frame edit, a manually selected starting region and color limits guided a blue recolor. Bloodshot tracked the subject. An independent HSV and connected-component check compared all 196,992,000 pixel positions. It found 15,945,407 changes in the expected mask, zero changes outside it and zero missing changes inside. The [inspection film](../examples/inspect) plays these 95 exposures at 24 fps for review. It is silent.
- An offline review exercised 21 shots, 63 full-size stills, story annotations and the 21-page PDF. A cut moved from 95 to 96 and survived export and reimport. A separate variable-rate case preserved a 440 ms hold. The acting and story notes are AI-assisted editorial judgments. The native survey notebook used all 21 reviewed intervals and 32 subtitle cues. Its 63 full-resolution stills matched the full import byte for byte.
- The first local transcription of *The Last Light* repeated a word. The native pipeline using the `base.en` weights matched all 156 script words, with one onset lacking an end time. All 111 short caption intervals matched the authored frames. Raw OCR matched 109 strings. It joined two words in one interval and added a stray mark in another. Alignment with the supplied script recovered all 111 strings. These are assisted results.
- On the delivered LLM mix, the local decoder produced 198 words. Alignment matched 191 of 201 script words. Seven recognized words needed review. Seven onsets had no reliable duration. The 19-page shot book preserves the discrepancies. There were 32 review excerpts with 933,600 samples per channel. Timings are estimates, and the mix includes sound effects.
- Combining decoder and attention timing reduced the mean absolute offset from the authored captions for 111 matched starts in *The Last Light* from 131 to 103 ms, and for 92 matched starts in the LLM film from 134 to 101 ms. Caption display times are not an acoustic ground truth. These checks measure agreement with those two scripts.

### Controlled inputs

```sh
./rea setup
./rea setup-tools
./tests/corpus -o signals --live /path/to/Ex1402-dive11_fish.webm
./rea benchmark signals/cases.json -o measured --strict
```

Omit `--live` to generate the seven original signals alone. The two additional cases are treatments of the same [NOAA recording](https://commons.wikimedia.org/wiki/File:Ex1402-dive11_fish.webm), with input SHA-256 `e25df6d8186b8f332c134e981ae00a08746964f31edf9b422318a654625c4cbe`. The generator reads a local copy and uses only the images. No original production footage is needed for the seven cases.

The [per-case file](benchmarks/recovery.json) includes input hashes, corrected pixel counts, disk amplification, decoded delivery checks and the exact labels that were missed. To reproduce this compact record, use `jq 'del(.cases[].corrections)' measured/evaluation.json` to omit the frame-by-frame correction lists. `manual_seconds` is null when no person timed a review. Missing timing is never reported as zero.

| Case | Frames exact before recovery | Changed area | Exact on delivery |
| --- | ---: | ---: | ---: |
| Scrolling screen | 120 | 0% | 120 / 120 |
| Pan | 120 | 0% | 120 / 120 |
| Layered graphics | 120 | 0% | 120 / 120 |
| Cards | 120 | 0% | 120 / 120 |
| Live fish | 5 | 93.67% | 240 / 240 |
| Live insert | 100 | 54.65% | 240 / 240 |
| Still pictures | 96 | 0% | 96 / 96 |
| Moving actor | 96 | 0% | 96 / 96 |
| Moving texture | 2 | 22.50% | 96 / 96 |
| **Total** | **779** | | **1,248 / 1,248** |

All ten internal cut points matched their labels. Both tracked shapes in the actor case met their tolerances on all 192 observations. Five category labels matched. The [editor](../examples/layers) preserves handles for occlusion, fill and path changes. Fitting the disk edge and the translucent silhouette raised the exact base count from 566 to 779. The layer editor matched 659 of the same frames. Color blending differs between working spaces. Live fish show the limits of redrawing complex textures with very few keys.

### Timing

The [raw timing records](benchmarks/timing.jsonl) contain six trials per method, for ten inputs, with hashes, CPU seconds, peak process RSS in KiB, output bytes, actual cuts and exit codes. Read them with the same [summary program](../tests/speed-report.jq) that checks the runs.

```sh
jq -s -f tests/speed-report.jq docs/benchmarks/timing.jsonl
taskset -c 4-7 ./tests/speed signals/cases.json /absolute/path/to/rea-video new-timings
```

The command reruns the nine public or generated cases. The tenth timing case adds a local 3,660-frame proxy of *The Last Light*. Tests used installed, warm builds on four of the eight guest CPUs, with two software GPU threads, one BLAS thread and no speech, OCR, language model or separation jobs. Other development jobs used the other CPUs. Rea Video used one CLI worker. Each clip ran in all six possible method orders. Each method ran first, second and third twice. The median is the mean of the two central observations. File caches, CPU frequency and activity on the shared host can affect short runs.

- **Survey** produces a cut list, timing evidence, full-sized stills, contact sheets, a script-free visual shot book, and a `VIDEO.md` package. It omits scene fitting, correction and master rendering.
- **Reconstruction** uses `decompose --measure-only`. It writes a Bloodshot scene and visual report, independently checks display hashes and measures compressed display corrections. It skips storing the corrections, preserving native planes and building a master.
- **Rea Video** uses the same `decompose` command as the production cut comparison. Its package contents and fitting work differ. Elapsed times include each program's startup. They measure user workflows on the same inputs, with different outputs.

Times are medians in seconds. All ten Rea inputs matched the labeled cuts in every survey and reconstruction.

| Clip | Survey | Reconstruction | Rea Video | Exact cuts in Rea Video |
| --- | ---: | ---: | ---: | --- |
| Scrolling screen | 0.625 | 2.795 | 3.625 | Yes |
| Pan | 0.970 | 1.840 | Failed | No result |
| Layered graphics | 1.170 | 3.225 | 8.285 | Yes |
| Cards | 1.035 | 2.465 | 5.380 | Yes |
| Live fish | 2.310 | 4.615 | 6.825 | Yes |
| Live insert | 1.675 | 3.575 | 7.320 | Yes |
| Still pictures | 0.460 | 1.230 | 2.715 | No |
| Moving actor | 0.395 | 1.000 | 2.420 | Yes |
| Moving texture | 0.520 | 1.065 | 2.470 | Yes |
| Film proxy | 6.315 | 36.140 | 33.205 | No |

The survey finished sooner in **9 of 9** completed comparisons. The reconstruction finished sooner in **8 of 9**. In the seven cases where both tools returned exactly the expected cuts, the sum of the individual medians was 7.730 s for survey, 18.740 s for reconstruction and 36.325 s for Rea Video. Comparing these sums gives each millisecond equal weight. This is a small sample, and the programs produce different artifacts.

The proxy is the exception for reconstruction. Rea spent 36.140 s on a 3,660-frame film at 270 × 480, including a fitted scene and a correction estimate. Rea Video took 33.205 s and added a cut at frame 3313. It missed frames 24 and 48 on the still sequence. On the pan, all six reference runs ended with `OverflowError: math range error` in the classifier's sigmoid calculation. Failed runs are excluded from paired timings.

These measurements used Rea `c0aa064` and Bloodshot `016e904`. Later builds added private audio review, updated rigid-body contact and particle access, and advanced the renderer’s layer effects. The separate cutout timings below use the two renderer revisions given for that test. The full release checks use the newer pin. The numbers above remain attached to the code that was timed.

### Repeat on the release checkout, 29 December 2026

We repeated the same 180 runs with [Rea `bf3b424`](https://github.com/blooplabs-ai/rea-bloodshot/commit/bf3b4240121e807c25b882e09ed4eb73c980c892) and Bloodshot `a0e34e9`. The [second set of timings](benchmarks/timing-release.jsonl) uses the same 10 inputs, six execution orders, labels and four guest CPUs. The input digests, returned cuts and exit codes match the earlier run in all 180 rows. Rea Video again failed on the pan in every order. The table gives medians in seconds.

| Clip | Survey | Reconstruction | Rea Video |
| --- | ---: | ---: | ---: |
| Scrolling screen | 0.595 | 2.970 | 3.225 |
| Pan | 0.930 | 1.885 | Failed |
| Layered graphics | 1.035 | 2.540 | 7.350 |
| Cards | 0.735 | 2.335 | 5.000 |
| Live fish | 1.815 | 3.865 | 5.610 |
| Live insert | 1.535 | 3.285 | 6.285 |
| Still pictures | 0.545 | 1.210 | 2.125 |
| Moving actor | 0.335 | 1.200 | 1.860 |
| Moving texture | 0.495 | 1.090 | 2.175 |
| Film proxy | 4.675 | 28.280 | 25.860 |

Survey finished sooner on **9 of 9** completed inputs. Reconstruction finished sooner on **8 of 9**. The longer proxy still favored the reference for elapsed time. Its extra cut remained at frame 3313. These runs check the release on the same material. They add no new films to the evaluation.

```sh
jq -s -f tests/speed-report.jq docs/benchmarks/timing-release.jsonl
```

### Direct input with Bloodshot

On [Rea `b31dac0`](https://github.com/blooplabs-ai/rea-bloodshot/commit/b31dac09a9b805e495d617971e360aa1de1cad8d), importing a compressed film first wrote a temporary movie. We compared that build with [the reader](../src/import_reader.blood) that opens compatible H.264 films directly. The two builds use the same Bloodshot and Blood revisions. The table reports median filesystem output blocks from GNU time (`%O`) and median CPU seconds (user plus system time). The last column counts all files in one finished project.

| Source and command | Prior blocks | Direct blocks | Reduction | Prior CPU (s) | Direct CPU (s) | Matching files |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 95 frames, 1080 × 1920, `remake --native` | 2,053,928 | 514,920 | 74.9% | 27.855 | 29.500 | 217 |
| 302 frames, 1080 × 1920, `decompose --measure-only` | 1,301,364 | 42,176 | 96.8% | 70.595 | 63.380 | 28 |
| 3,660 frames, 270 × 480, `decompose --measure-only` | 3,790,984 | 85,200 | 97.8% | 58.510 | 63.135 | 105 |

The two HD excerpts hold the first 95 and 302 frames of *The Last Light*. We copied the compressed packets up to a keyframe without re-encoding and verified each native sample and timestamp against the original. The second excerpt crosses Rea’s 2 GiB threshold for uncompressed frames. The earlier reader wrote a temporary QTRLE movie of 644,694,417 bytes for it. We also used the full film proxy from the timing study. Four runs of each method used order A B B A B A A B, reversing which method started for the proxy. The command summaries and every file in the resulting projects matched byte for byte, including the HD master. The two `--measure-only` jobs omit the master. [Raw observations](benchmarks/reader.jsonl) include input hashes and the fingerprint of each file list.

These runs shared four logical CPUs with a render. Their elapsed times are unsuitable for a speed comparison. The direct reader used less CPU time on the longer HD sample and more on the shorter one and on the proxy. Output blocks measure writes charged to the processes. Use a separate estimate for peak space or SSD wear.

The [input test](../tests/direct-input) exercises 24000/1001 timing, B frames, rotation, a variable interval and lossless replay after the original moves. A one-time error in the independent decode triggered a single successful retry. Repeated errors left no output. During testing two concurrent processes occasionally logged their actions in reverse order. We exercised both orders. The test now checks the initial mismatch, the retry count, which frame failed and the absence of a partial project.

In 11 further fixtures (231 frames), all project bytes matched the earlier reader. Six went directly through Bloodshot and five used normalization. Two MOV files had the same frame rate. One had a total duration rounded down by 13 ticks in a 30000 Hz clock. Rea used normalization for that file. A separate program using `bloodshot.edit.Timebase` reproduced the expected picture numbers and display hashes on 3,660 sequential reads of the proxy and 192 out-of-order seeks across the proxy and both HD films.

### H.264 print reproducibility

On the same Linux machine, we rendered the 3,660 frames of *The Last Light* again with four logical CPUs available. With automatic settings, x264 used six encoding threads and one lookahead thread. The approved eight-CPU build used twelve and two. In both HD and 4K, all 2,861 AAC packets and all picture presentation times matched. Every decoded picture differed at one or more samples. Both files passed the timing and flash checks. Neither was a byte match.

The [build patch](../scripts/blood-0.0.26.patch) sets eight filter threads, twelve x264 threads and two lookahead threads for software H.264 exports with `print_roll` enabled. It preserves the approved thread settings even on a smaller CPU allocation. This can oversubscribe a small host. Keep the compiler, fonts, encoder and renderer versions fixed for a reproducibility check.

Run [`./tests/print-roll`](../tests/print-roll) with at least two logical CPUs available. The test draws 48 frames using Bloodshot, first with the current CPU allocation and then with one CPU. It checks the complete MP4, the encoded settings, the frame count and the clock. The earlier build differed at byte 635. The patched build gave identical files using four CPUs and one CPU on the test host. The [release suite](../tests/release) includes this test.

### Export and assembly

Four runs of each method on the same four CPUs used order A B B A B A A B. Each row below gives the observed elapsed times for that version, in order. Each pair of versions produced byte-identical output for its fixture. Import time is excluded.

| Operation | Rea commit | Wall time in seconds | Median |
| --- | --- | --- | ---: |
| Export via temporary display movie | `4cb8d99` | 11.60, 12.53, 12.15, 11.68 | 11.915 |
| Stream the display into native recovery | `08b45a7` | 9.82, 9.05, 8.78, 9.32 | 9.185 |
| Assemble by decoding edited sections | `a4a158d` | 22.14, 21.43, 23.62, 22.02 | 22.080 |
| Reuse verified PNG packets | `79feed3` | 6.32, 6.23, 6.68, 5.88 | 6.275 |

The export used 120 frames at 1080 × 1920 and 60 fps, from 26 to 28 seconds in *The Last Light*. Rea recovered the native YUV420 samples as it read the Bloodshot output. All eight files had SHA-256 `d45147091f44601ac3fcbce32c62d058eb9b74af027398defbac340bd9cd4cfb`. Median elapsed time fell 22.9%. The median count of filesystem output blocks from GNU time `%O` fell from 777,160 to 220,864 (71.6%). **The busiest process used more memory.** Median maximum RSS for one process rose from 273,074 KiB to 329,746 KiB. This measure does not capture the sum of simultaneous child processes. Separate profiling samples are unsuitable for a general memory claim.

The section assembly case used the 95-frame masked edit. Rea checked the packet data and the edit clock. Eligible image packets went directly into the output. The median time fell 71.6%. All eight movies had SHA-256 `8634ba567bc52ddfe83794c1f411f033d28ccef8cdb4e47c51fd0487ae538d69`. These are timings for selected operations. Rebuilding the film and recomputing the mask take additional time.

### Picture selection and cut clocks

We compared `08b45a7` with `c0aa064` on the same four CPUs. Each tool first had to pass an output comparison. With two runs of each version per operation, the midpoint is a small-sample observation. Both versions are compiled Blood.

| Request | Earlier seconds | Updated seconds | Midpoint speedup |
| --- | --- | --- | ---: |
| Seven full-size LLM pictures | 77.90, 76.21 | 4.18, 4.27 | 18.24× |
| 3,660-picture cut scan | 47.26, 45.10 | 14.63, 15.74 | 3.04× |

The picture test ran earlier, updated, updated, earlier. It selected all seven flagged onsets in the LLM film by frame number. Each output contained identical PNGs and timing data. Rea checks the file digest, clock and recorded decoder before attempting sparse selection. A direct seek must return both the right timestamp and a matching picture digest. The cut scan of *The Last Light* reversed that order. Its `--marks-only` exports matched both `cadence.json` and `review.json` byte for byte. Validating the grid decoder’s timestamps before remapping avoids an additional full probe on compatible media.

### Listening and frame checks

For each film, the standalone review and the folder export produced the same shot records. A separate decoder and byte comparison verified 120 full-size PNGs, 47 WAV excerpts, 47 sample offsets and 4,512 individual peak readings. Those excerpts contain 933,600 samples per channel for the lesson and 288,000 for *The Last Light*. The latter retained its 21 reviewed shots, 15 sound attacks and saved direction notes. Its PDF and answers stayed byte-identical.

The lesson includes an estimate starting on frame 716 with separate uncertain readings at frames 794 and 849. The estimate “flu” overlaps a caption containing “flew.” The later estimate “swapped” overlaps “Now swap.” A first-match lookup used to hide the second player. Both appear in the exported page. A new fixture checks two excerpts in one sentence. Another checks several closely spaced words sharing one waveform, including a word at the exact end of the recording. A silent review carries no audio payload. The [test](../tests/study) also verifies that two template delimiters inside a supplied title are inert.

The two single-file reviews passed 4,480 browser assertions across widths of 320, 390, 738 and 1,366 CSS pixels. The two folders passed another 1,120 on a narrow display. The checks decoded each full-size picture, played all 47 excerpts muted, compared duration to the PCM count, sought and rewound each excerpt, and checked the painted playhead against the range control. They also checked stopping other audio, moving between shots and jumping to each group of disputed words. An early assertion read the audio clock before the next paint. The repeat waits for both to advance, then compares their positions.

To reproduce the two-player case on a synthetic recording, build the CLI, run `./tests/study --save-review "$PWD/check-words.html"` with a new filename and open the result locally. Evaluate [the browser check](../tests/review-browser.js) on that page. The one-shot fixture returned four excerpts, two script checks, one line with both words and 43 passed assertions. The same script passed on the two film folders. It plays sound muted, writes no files and makes no network requests.

### Compositing a transparent character

The [sticker scene](../examples/sticker/) decodes a local RGBA cutout, converts to premultiplied BGRA in linear light, trims half a pixel, draws an 11.5 px white rim and adds a soft navy shadow. The two builds used the same Blood scene with [Bloodshot `3942ce1`](https://github.com/anomalyco/bloodshot/commit/3942ce1aaeccad78dc9d7179ea95bd63806da70e) and [`a0e34e9`](https://github.com/anomalyco/bloodshot/commit/a0e34e959f83c9c9d247c6f54af42f0af7d05e93). The latter parallelizes the Linux matte operation and drop shadow. Use `./tests/sticker` to check a generated image crossing a 256 px tile boundary, with transparent corners, an opaque interior, a fractional edge and two independent shadow samples. Repeated output must match. A blank cutout, flattened drawing or attempted overwrite must fail.

On the 2,160 × 2,160 Bloop artwork, a separate FFmpeg decode confirmed that all 4,665,600 output pixels matched across the two versions. Every source pixel with opaque coverage at the center and its four direct neighbors kept its color and alpha. That test covered 1,604,698 interior pixels. An independent check also found 66,636 new fully white pixels over transparent areas, with zero coverage touching the outermost four-pixel strip.

- Input SHA-256 `05dbb07e4e65e449d61c4e994e0c54d5e7e13485448176e66501a7b5ec50bf3b`.
- Output SHA-256 `e0f80cc187217d6eebf5ef8c026c4dc7d05c16e8543849d65d93ebefae3e8dac`.

On this image the median composite fell from **7.555 s to 0.310 s** (24.4×). The time for the compiled program, including process startup, image loading, color conversion and PNG output, fell from **7.890 s to 0.649 s** (12.1×). All 18 files were identical. This measures a single static effect stack on Linux. A movie spends time drawing, animating and encoding other layers.

The [raw nanosecond timings](benchmarks/sticker.jsonl) include a warmup for each program in trial zero. The eight measured pairs alternated order, starting with the earlier renderer. Both programs ran on CPUs 4–7 while other film checks used CPUs 0–3 on the same guest. The layer call used its own timer. The process timer surrounded the executable and excluded compilation. The new version finished sooner in all eight pairs on both measures.

```sh
jq -s '
def median8: sort | if length == 8 then (.[3] + .[4]) / 2 else error("expected 8 trials") end;
map(select(.trial > 0)) | group_by(.revision) | map({
  revision: .[0].revision,
  composite_ms: (map(.composite_ns / 1000000) | median8),
  elapsed_ms: (map(.wall_ns / 1000000) | median8)
})
' docs/benchmarks/sticker.jsonl
```

### What the 4K delivery kept

We drew *The Last Light* directly in Bloodshot at 1080 × 1920 and 2160 × 3840. This test uses the original Blood scenes. It needs no video reconstruction or pixel corrections. The [100 observations](https://github.com/blooplabs-ai/bloop-clips/blob/3716a8515e0b8972c2b3f76f6e5fc307b9515af2/studies/observations.json) plus frames 23, 2090, 0, 3659, 3218, 839, 2557 and 239 made up a fixed sample of 108 instants. The renderer received them out of display order. Bloodshot `3942ce1` and `a0e34e9` produced identical PNGs at both sizes on all 108 instants.

We then compared the approved H.264 files with their respective uncompressed inputs, using the same limited-range BT.709 conversion as the print path. The [comparison](https://github.com/blooplabs-ai/bloop-clips/blob/3716a8515e0b8972c2b3f76f6e5fc307b9515af2/qa/plates.py) reports SSIM over all three planes on each native grid. The values describe each encode separately.

| Picture size | Mean SSIM | Lowest SSIM | Lowest PSNR |
| --- | ---: | ---: | ---: |
| 1080 × 1920 | 0.997107 | 0.994527 | 45.20 dB |
| 2160 × 3840 | 0.998687 | 0.997110 | 49.75 dB |

The gears at frame 3,225 (53.75 s) ranked lowest on both metrics at both sizes. To compare detail on a common grid, the [edge check](https://github.com/blooplabs-ai/bloop-clips/blob/3716a8515e0b8972c2b3f76f6e5fc307b9515af2/qa/detail.py) finds adjacent pixels in the uncompressed 4K drawing whose luma differs by at least 32 levels. For each of 15,914,757 pairs we compare the signed change with the same pair in each movie. Mean absolute error was **2.17 luma levels in 4K** and **33.01 in HD enlarged with Lanczos4**. The native 4K result was closer on all 108 sampled pictures. These measurements describe these files before any platform processing.

### Restoring a production project

We kept two private HD sources, their declared shot boundaries, captions, speech timings and review settings alongside a standalone Git bundle. The restore command checks the inputs, builds both timelines and verifies the outputs against expected file digests. A separate verification command checks the decoded samples and clocks again. The package also includes a checksum for the guide and restore script. It has no third-party reference films.

The checkout at `41884ab` used Bloodshot `a0e34e9`. It reused a verified Baku installation. The source checks, all 8,353 display and native pictures and 6,529 AAC packets matched across the two films. Both self-contained reviews and both study packages matched their recorded hashes. These are tests of recovery from completed movies. The 4K measurements above use the original scenes.

An independent restore at `65641d3` installed the stack in a new working directory and compiled Baku from source. Its build and verification took 98 minutes 50 seconds. Rechecking both films separately took 5 minutes 32 seconds. This run used Bloodshot `3942ce1`. It reproduced the same master and review hashes. Release checkout `bf3b424` then passed the complete automated suite below with the larger shot books and a recheck of the portable review.

### How to repeat the checks

```sh
./rea setup
REA_TEST_NATIVE_ASR=1 REA_TEST_ASR=1 ./tests/release
./tests/engine
```

The release script builds local fixtures, runs both native test profiles, checks the pinned Baku host, exercises isolated Studio workflows and renders generated clips. The command above includes the local speech decoder and the optional Studio adapter. Cache the adapter’s `base.en` model first. Omit the two variables to run without model weights. The engine script exercises the optional Linux movie inspector, including H.264, B-frames, AAC priming, variable timing and rotation. It requires the Ubuntu 24.04 package indexes or a prepared host. These are local results. No private footage is included in the automated fixtures.

| Check | Observed result |
| --- | --- |
| Clean installation | Reinstalled the Linux compiler, font packages, codec libraries, GPU runtime and Studio tools below an empty working tree. A checkout from the Git bundle reused the verified Baku host and fetched the pinned Bloodshot source. The stack check evaluated three mesh poses, including a reverse seek. |
| Native build | Both Rea test profiles passed **182 of 182**, including the two direct input checks. The earlier release passed 180 in each profile. Type checks and lint were clean. The direct film and data-only renders matched. The large shot books matched the reference on all 768 sparsely selected and 771 sequentially read images. |
| Engine | Bloodshot passed **2,746 of 2,746** core tests from 672 files with the compatibility changes below. The upstream compiler also passed the five original scheduling-sensitive cases. Eight movie integration tests passed. The graph check found 585 cross-directory edges and zero backward edges. The pinned upstream checkout passed its own Python-file and inline-invocation scan. That scan applies to the upstream engine. Rea includes optional Studio tools written in Python. |
| Portable package | Four new native books passed `videomd 1.2.0`. A revised interior key rendered from a recoverable take with both source and master removed. A corrupted shot range, missing source, wrong digest, unsupported key and out-of-package still failed their respective checks. |
| Motion and masks | The timed replacement tests covered simultaneous edits, a foreground bar, crossing, alpha edges, isolated light, missing coverage and deliberately injected single-pixel errors on both sides of the mask. |
| Studio | All nine groups plus the helper and fixture checks passed, including speech and OCR. Caption-only changes rebuilt one of four shots. Corrupt cache entries triggered a selective render. Stale or damaged assemblies were rejected. |
| Film suite | Independent decoders checked 896 frames in 46 masters, including rotated input, variable exposures, large images, high bit depth, text, audio and archival replay. All 46 packages passed the pinned validator. |
| Archived lesson | Verified 79 source-file checksums. The clean lesson has 4,693 frames, 28 beats, 201 words and 98 caption cues. Seven tests passed. The sweep exercised 23,465 views. Frames 2224 through 2227 rendered in paired 2160 × 3840 and 1080 × 1920 H.264 copies at 60 fps. |
| Client film | Bloop Clips `251cbaf` passed 55 project tests, 31 native tests in both profiles, 18,300 swept views and seven 1080 × 1920 stills. Its full paired H.264 build took 190 minutes 10 seconds on this machine. Both the 1080p and 4K movies matched the original releases byte for byte. Independent checks also matched 3,660 native pictures and 2,861 AAC packets in each file. A later run with Bloodshot `a0e34e9` and [the updated companion guides](https://github.com/blooplabs-ai/bloop-clips/commit/60a85bed304eaf1f6411ebe59d7a6b6b3b951d6a) repeated all 55 checks, both 31-test runs and the 18,300-view sweep. All seven new PNGs matched the earlier ones byte for byte. The 190-minute run used the earlier renderer. The table above reports the larger comparison of uncompressed images. |
| Scope | This host uses Linux x86-64 with CPU video decode and software Vulkan. Hardware, other codecs and macOS builds require their own measurements. The release does not establish universal speed, meaning, hidden object recovery or the number of minutes a human editor would need. |

### What failed during development

- Blood 0.0.26 initially refused the upstream UI package. The compatibility patch declares the `Storable` bound on two generic methods. Five physics simulations also exceeded the compiler VM’s fixed instruction budget. The [engine check](../tests/engine) now runs those five unchanged on the bundled 0.0.23 compiler. It compares the test files before the full 0.0.26 run, where only the scheduling provider changes to `PoolTasks` for these simulations. The source inputs, iteration counts and assertions stay fixed. The 0.0.26 VM limit remains.
- One simultaneous engine build failed to start the native linker. The same build and movie checks passed separately. The first streaming export trial used an ambiguous FFmpeg input alias. It now uses explicit pipe descriptors. The [stream tests](../tests/native-stream) also inject truncated and excessive output and an unsuccessful converter exit. Each must leave the output unpublished.
- A mixed Latin and Japanese title initially drifted by about 19 px. Measurement and drawing used different fallback glyphs. The Linux host now adds a second font slot for missing glyphs. The original two-pixel alignment tolerance remains in place. Older installs receive the missing font during setup.
- The upstream suite initially skipped movie integration. After the media headers became available, the C compiler probe started a linker and touched the watched movie source directory. The wrapper now recognizes the no-input query. A regression check verifies the contents and timestamp of an existing `a.out` and its parent directory. The original race check stays active.
- An integration suite reused an output name from another test. Isolating the suites exposed a second dependency on a tracking fixture in the diagnostics group. Each group now starts from the same small input set, and diagnostics creates a separate cropped, silent candidate.
- The native interchange index initially wrote still references that depended on the optional Studio exporter. The native command now exports the pictures and resolves newly selected keys itself. The validator checks IDs, ranges, keys, coverage and local file paths.
- An AAC test with an intentionally extended last packet matched every decoded sample. It failed the stricter duration check as intended. A scratch test run failed when the script changed mid-run. Repeating it on a clean archive passed at 44.1 and 48 kHz. A comparison with an older benchmark file also reported the new nullable packet verdict field. The strict nine-case run itself passed. The recorded verdict distinguishes an untested stream from a failed one.
- A local Bloop Clips check tried to parse the entire test log as JSON. The test suite prints status messages before the final scene object. Reading its final line confirmed the clean scene. The still render and checks then passed.
- A manual patch check on a bare upstream archive lacked the UI package that the setup script installs. Setup populated it and applied every hunk without relaxing context matching. A first stitching experiment put `--edit` before the output path and was rejected. The command now accepts both orders and tests duplicate and missing output flags.
- A test preview tried to combine a forced output rate with timestamp passthrough. FFmpeg rejected those contradictory settings. The comparison now uses a numbered presentation clock for its constant-cadence previews and rejects an unequal frame count. The lossless result must still pass the original, unmodified exposure clock.
- The initial standalone page showed only one excerpt for a line with multiple disputed words. The player now visits every clip in onset order, and each grouped recording appears once. During a separate export, omitting the saved shot decisions changed the PDF. Repeating the build with `--reviewed` restored all of the notes and the original PDF.
- A variable-rate test initially rounded the last exposure at 1,000 Hz. The test now covers both rejection of the rounded clock and a valid 24,000 Hz movie. The [fault checks](../tests/picture-clock) inject a missing packet, a changed timestamp, a failed seek, a seek that yields no picture, and a seek that yields the wrong pixels. They also change a picture outside the requested range. Rea refuses the last file and uses validated fallbacks where the underlying input is intact.
- An FFmpeg selection expression worked for 100 terms and reported an allocation failure at 101. A 108-picture comparison exposed the problem, which we reproduced in the native shot book. The selector now uses a balanced tree, combines consecutive ordinals and limits the sparse path to 768 roles. The [notebook checks](../tests/notebook) compare all 768 roles from 256 shots and all 771 roles from 257 shots with an independent decode of 1,024 distinct images. The second case exercises sequential reading. [Bloop Clips](https://github.com/blooplabs-ai/bloop-clips/commit/3716a8515e0b8972c2b3f76f6e5fc307b9515af2) uses the same strategy for its comparison and frame tools.
- We tested whether a moving camera could reuse an 8-bit key picture with Bloodshot’s standalone layer compositor. The first moved frame in the 270 × 480 film proxy differed from the full scene render at 31,259 pixels, by up to two channel levels. We rejected that path. The [renderer](../src/scene.blood) reuses a previous draw only for an eligible stationary plate. It draws transformed pictures through `SceneReader`.

## Native Baku and Bloodshot, 28 December 2026

Tested [Baku f7d63dc](https://github.com/anomalyco/baku/commit/f7d63dcab9dda23f044940eb6e2dded764909d66) with [Bloodshot 3894a0c](https://github.com/anomalyco/bloodshot/commit/3894a0c3a6b49308cd407c9b5f72e5c6596698a4) and [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) on Linux x86-64. See [the build and scene guide](https://github.com/blooplabs-ai/rea-bloodshot/blob/0a43101ff716d0099c8cd48db2d2df7c93950b08/docs/baku.md).

| Check | Observed result |
| --- | --- |
| Bloodshot update | The new source layout moved the plate reader, and a private preset field sealed the blur configuration. Updated the build-copy patch, fixed the constructor call and checked the archived film input manifest. All 97 prior tests passed on the new pin. |
| SDK integration | The combined Rea and direct-film workspaces type-checked and linted cleanly. A native build linked to the pinned Baku library passed all 99 Rea tests. |
| Mesh evaluation | Both Y-up and Y-down samples matched after seeking to frame 4, then 0, then 2. A moved object transformed to the expected artboard position. Invalid units and reversed corner order were rejected. |
| Host build inputs | The first sparse build stopped at the CLI changelog reader. Setup now includes the changelog, patches and public release key and checks them before invoking Cargo. |
| Private benchmark | The original recovery matched all 752 native frames. The replacement and separate lighting pass each matched independent verification at 1,559,347,200 pixel locations. All nine shot starts and 151 expected quiet transitions were present in the encoded delivery. |
| Delivery check | The original-contrast replacement master triggered 11 flash violations. The revised master and the H.264 delivery both returned zero violations and zero warnings under the same strict checks. The actual encode averaged 98.02 VMAF against the matching delivery-color reference. |
| Private host and SDK | A native host build was interrupted during compilation. A retry used the per-package settings in the [build guide](https://github.com/blooplabs-ai/rea-bloodshot/blob/0a43101ff716d0099c8cd48db2d2df7c93950b08/docs/baku.md#recover-a-slow-native-build). Setup, the stack check, the host regression and all 99 release tests passed. The actor and lighting packages passed 24 and 2 tests respectively. |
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

That release used [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25), standard store `e480e909`, and [Bloodshot 1d59912](https://github.com/anomalyco/bloodshot/commit/1d59912a6bc881ed4fc8e35cdc9ce81bfc7edc42). The Linux compiler archive matched SHA-256 `0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84`. The [compatibility patch](https://github.com/blooplabs-ai/rea-bloodshot/blob/4daedf239719117935ba2fd3edc5217cb1f2d6e1/scripts/blood-0.0.25.patch) has the same content as the 0.0.24 patch. Its digest is `8dc26cf62e546e6a80257ead65a7a0aed4b40f5e274d3e0ba1b6e1d1e41edfc9`. Setup changes only Rea's build copy and verifies the workspace toolchain. The tests used Linux x86-64, software Vulkan and FFmpeg n8.1.4.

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

The native [counting lesson](../examples/original/) is a separate 180-frame, 60 fps example. Its count changes on the exact contact frame for each bead. A first version introduced two underlines abruptly, then whole-pixel text tracking made the last move jitter. Easing the entry and using Bloodshot's automatic text glide cleared the scene verifier. The original encode passed the strict picture check with one small-patch advisory at frames 156–173. The revised lesson keeps the counter stationary and raises the tray 18 pixels during the recap. All 180 frames passed the delivery check with zero warnings. The example is silent.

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
