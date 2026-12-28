# Replacing a moving region

An animator can replace part of a flattened shot while keeping the original camera, cuts and presentation times. A **patch** is a video with one full-size image per source frame. Transparent pixels leave the recovered picture alone. Opaque pixels replace it. Intermediate alpha values soften a moving edge or add a shadow.

Rea handles timing, recovery, compositing and verification. The artist supplies the patch, including any scenery that was behind the old subject. No segmentation model or network service is required by the renderer.

## Make a take

Use local material you can edit. Give each attempt a new destination. Review the proposed cuts, adjust the labels and keys in `survey/review.json` and keep the source digest intact.

```sh
./rea survey input.mp4 -o survey
./rea decompose input.mp4 --review survey/review.json -o take
./rea verify take input.mp4 --bgra
./rea stage take --lint --json
./rea frame take 0 -o recovered.png
```

The verification command compares the saved evidence with an independent decode. Request native samples at import and use `--native` for an additional native-plane check. A decoded match at import does not prove a new render. Inspect the recovered output too.

## Read the cadence

`survey`, `decompose` and `remake` write `cadence.json`. An example candidate is shown below.

```json
{"period":5,"phase":1,"matches":151,"trials":151,"other_matches":18,"other_trials":592}
```

For zero-based index `i`, an index with `i % 5 == 1` usually has very little visual change from its predecessor. The animator can hold the pose there after visual confirmation. Keep a patch sample at every presentation time. Never copy a pose backward across a cut or delete a frame on the strength of this signal.

The estimator reuses the normalized RGB change measured during scanning. It skips comparisons across cuts, counts a change up to 1/255 as quiet and checks periods 2 through 12 in order. The first accepted phase needs eight comparisons in each group, at least 90% quiet in the phase and at most 10% quiet elsewhere. `candidate: null` means the evidence did not clear those thresholds. Compression, static subjects, subtle motion and local changes can confound this test. Frame equality still requires the full digest.

## Author the patch

For 3D work use the [Baku Blood scene workflow](baku.md). Keep the original mesh groups with their UVs, name each instance at export and check the returned face order before shading. A plain Baku document lacks the native mesh reader. Use `rea3d.scene()` in a direct film. Verify the pose at contact, in the middle of a fast movement and on a held exposure before drawing every frame.

Protect the swept area of lettering, including the edge of each shadow. Recheck that rectangle on every affected lossless frame. Keep exposure adjustments in a separate patch and reference the first master during the second audit. An edit can introduce new flashes even when the source already has them.

1. Keep the source untouched. Draw a background repair covering the entire departing silhouette. Inspect the repair by itself, including loose fibres, glints and cast shadows. Sample adjacent unobstructed frames and register them to the right depth plane wherever possible.
2. Animate against the source clock. Track contact with the floor, objects and other actors. Inspect hand contact and eye lines at full size. Use a foreground matte for passing scenery. A chroma key alone can bring parts of the outgoing subject back through a foreground edge.
3. Composite the replacement, shadows and repair together as **straight RGBA8**. Use zero coverage on untouched frames and protected titles. Deliver unassociated RGB values even at half opacity. Rea blends display bytes, so an artist who needs linear-light mixing should precompute that region and supply the finished opaque samples.
4. Use the source width, height, sample aspect ratio and relative presentation intervals. Encoding a 30 fps, square-pixel PNG sequence with a 1/15360 source time base is shown below. Change the clock to match the material. For a variable-rate source, preserve each original start and the final duration in the container.

```sh
ffmpeg -n -framerate 30 -start_number 0 -i 'patch/%d.png' -an \
  -vf setsar=1 -fps_mode passthrough -c:v qtrle -pix_fmt argb \
  -video_track_timescale 15360 actor.mov
./rea frame take 0 --edit --patch actor.mov -o changed.png
./rea render take --edit --patch actor.mov --silent -o changed.mov
./rea verify input.mp4 changed.mov --patch actor.mov > pixels.json
./rea compare input.mp4 changed.mov -o differences
```

Apply a patch once to a decomposed take with `render`, `frame` or a trusted compiled `film`. Rea uses the first video stream. The supported decoded formats are `rgba`, `argb`, `bgra` and `abgr`. Use matching display colours. A pixel-format name alone cannot establish whether the supplied colours were premultiplied. Any patch sound is ignored. Only the take supplies optional opted-in audio.

## Check the result

For each requested frame, Rea checks the base drawing, restores detail and verifies its source hash before blending. With zero patch alpha, even RGB hidden by transparency survives. With partial alpha Rea uses straight source-over with a single rounding step. Overlays and burned captions are applied last. The patched master is an eight-bit display export.

The returned `matched_frames` and `exact` describe agreement with the **original**. Intentional edits usually produce `exact: false`. Before publishing a movie, Rea also checks the decoded output hashes against the complete set of intended edited hashes, the dimensions, frame count, sample aspect ratio, colour metadata, relative timestamps and final duration. A missing sample, stale base or incorrect encode leaves the destination unpublished.

For an independent production check, calculate the expected bytes from a separate source decode and the saved patch. Compare the independently calculated frame digests with the finished lossless master. For an opaque background and an eight-bit patch alpha `a`, each expected channel is `floor((source * (255 - a) + replacement * a + 127) / 255)`. Account for later overlays separately. Count changed pixels where coverage is zero and inspect frames before and after each transition. A lossy distribution encode needs a separate quality check.

Patches depend on the original composition. For base changes, use a separate edit pass and build a fresh take before applying a patch. For a portable editor of the finished composition, decompose the finished master and run `./rea timeline FINISHED_TAKE -o EDITOR`. Keep the original take, patch and performance source for revisions.

## Record a benchmark

The renderer’s source comparison answers a different question from a patch proof. If the old subject has changed, the original and revised pictures should differ. The independent verifier checks the result the artist actually intended.

For a **lossless edit before any later overlays or subtitles**, supply the three original files in this order.

```sh
./rea verify original.mp4 revised.mov --patch repair.mov > pixels.json
```

This command reads local videos directly. It checks each relative timestamp, duration, size and sample aspect ratio. It requires matching primaries and transfer between the original and edited pictures. It streams independent BGRA decodes, checks the rounding interval of each observed channel and counts changes once per pixel. It never reads the take, a frame ledger, a renderer hash or a GPU buffer. It checks the file digests again after decoding. Use a separate sound check for authorised audio. Pixel verification works with variable exposure durations too.

| Field | Interpretation |
| --- | --- |
| `matches_patch`, `matched_frames` | Each edited pixel matches the expected source-over result. |
| `unchanged_frames` | Complete pictures that still equal the original input. |
| `covered_pixels`, `changed_pixels` | Number of positions with positive patch alpha and number different from the original respectively. These can differ. |
| `unexpected_inside` | Covered positions that disagree with the intended blend. |
| `unexpected_outside` | Positions changed where the patch was transparent, including colour hidden under transparent pixels. |
| `first_mismatch` | First error in frame, row and column order. Coordinates start at zero. |

Any downstream resize, grade, additional overlay or lossy encode can invalidate this comparison. Check an unadorned intermediate first. Keep a second proof for a second pass. Treat a lossy distribution copy separately. Pixel verification cannot detect a poorly painted patch that the renderer applied faithfully.

For **constant-rate** inputs, the following command combines the proof with strict Bloodshot picture checks and retains the raw results. Omit `--delivery publish.mp4` when there is no distribution encode. Supply a new directory. All files stay local.

```sh
./tests/benchmark-recast original.mp4 repair.mov revised.mov evidence --delivery publish.mp4
jq . evidence/summary.json
```

The script requires Bash, jq and a prepared Rea checkout. It compares the master with the original and the optional delivery with the master. The report contains SHA-256 digests, counts and diagnostics. Keep it private until reviewed. A complete negative measurement returns 1 with a summary. Missing, malformed or inconsistent measurements cannot produce a passing summary. An interrupted run may leave partial evidence. Retry in a fresh directory.

### Check the actual delivery

A previous edit may have exactly the same clock and a clean picture audit. Check which images made it into the distribution file. After verifying the clock, the benchmark pairs the two streams by ordinal and measures every frame using FFmpeg’s eight-bit RGB structural similarity (SSIM). See `delivery.rgb_ssim` for the mean, minimum, frame count and first zero-based frame at the minimum. The `n` column in FFmpeg’s raw `ssim.txt` starts at one. Review the worst frame and its neighbours.

Use `--delivery publish.mp4 --min-ssim 0.94` to require that every measured frame meet an example floor of 0.94. Choose a value for the actual material and encoder. Scores are reported to six decimal places. Without a floor the measurement is informational and its `passed` field is null. The neighbouring `delivery.passed` belongs to the picture audit. The top-level result includes every requested check. A single bad frame can fail a requested floor even when the mean looks excellent.

This diagnostic scores displayed RGB, including errors introduced during colour conversion. It ignores audio and the alpha channel, and reduces high-precision inputs to bytes. It cannot prove that two edits are identical. Use the lossless proof before encoding and separate native, colour-managed or sound checks as appropriate. For a codec-only measurement convert a reference into the intended distribution colour space first.

### Inspect the flash report

```sh
./rea audit revised.mov --strict --reference original.mp4 > audit.json
jq '{passed, current:.picture.flash_spans, earlier:.reference.picture.flash_spans, flash_frames}' audit.json
```

The reference and candidate must have equivalent frame timing, pixel aspect and size. Each receives the same picture thresholds. The candidate determines the exit status even when both files fail. A failed check can still return a useful JSON report. `flash_frames` partitions the union of violation spans on the frame clock. It counts a frame once even if several areas were flagged. Intervals are inclusive. `both` means the two files were flagged at the same times. It makes no claim about where in the frame the triggers were or what caused them. A span can reflect earlier transitions in a rolling window. Include the preceding second in diagnosis.

Small-area warnings remain in each picture report. Review them even when the strict check passes. The comparison covers the linear picture pass. With `--loop`, the candidate’s seam is checked separately. With `--sound`, the candidate’s sound is checked separately. For a different lighting treatment, keep the benchmark master and use a separate revision. Recheck decoded output, the delivered encode and any loop. A scanner pass cannot guarantee viewer safety.

## Review the performance

1. Mark the precise start, hold and release of every contact. Follow eye lines, feet, weight transfer, shadows and camera blur one exposure at a time. Include every cut and at least one picture on either side. For a held drawing keep the same pose, even when compression leaves a slight difference between frames.
2. Disable the new actor. Look at edges, gaps between limbs, reflections, detached strands and the area behind fast exits. Measure coverage over the old matte’s interior, then inspect the outer rim separately. A clean core can miss a fine strand. Use an adjacent clean view when it exists. Record where the scenery had to be inferred.
3. Compare foreground, subject and distant scenery motions. A single global transformation can line up the eyes and still leave a sliding seam in the background. Track features on each depth plane independently. Check the continuity of long edges across the repair boundary. Hold the camera transform and the new pose on duplicate exposures.
4. Inspect the isolated actor and its shadows, then restore the foreground. Preserve occlusion order as leaves, branches and hands pass the new silhouette. Protect existing titles across their full animated bounds, including any shadow or rotation. Check the pose on either side of full occlusion.
5. Decode the full master, read the frame and pixel counts and compare again after moving the project. Verify an out-of-order selection against the same expected frames. Test both `render` and `film` for a trusted authored project. Validate the native editor and report how many pixels depend on its correction track. Keep the performance source and alpha layers for future animation edits.

Record defects as a small generated fixture when possible. Retain a private example for a visual failure, the exact frame numbers, the reason an existing check missed it, the change and an independent recheck. Archive the first failing evidence separately. A completed render, pixel agreement, creative review and release approval are distinct results.

## Reproduce the checks

```sh
./rea check
./rea lint
./rea test
./tests/timed-patch --film
./rea e2e --film
```

The small [moving patch fixture](../tests/timed-patch) draws the expected colours directly, compares every RGBA byte, then checks replay and overlay order. The [integration suite](../tests/e2e) covers variable durations, hidden colour, random access, drift, missing alpha, duplicate flags and stale bases. It also tests tracked background bleed, the untracked clipping control, held drawings and a linked engine checkout whose path contains spaces.

Keep source material, edited takes, masks, reference images and credentials out of shared test fixtures. A reproducible bug report needs the toolchain revisions, a minimal generated input, expected and observed behaviour, the exact failing command and the verification result.
