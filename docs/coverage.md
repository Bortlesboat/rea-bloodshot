# What carries over from Rea Video

This comparison uses the [Rea Video command list](https://github.com/JuneYaooo/rea-video/blob/fc2879f92e7392311aa312bbba2fe5c1a7c30362/rea_video/cli.py) and [user guide](https://github.com/JuneYaooo/rea-video/blob/fc2879f92e7392311aa312bbba2fe5c1a7c30362/docs/en/cli.md) at `fc2879f`. It covers all 31 command names. Options, project formats, evidence and model semantics differ. See the [production guide](production.md) for runnable examples and [verification](verification.md) for observed results.

**Where the work happens.** Each of the 31 commands has a local Blood entry point. Bloodshot renders the scenes and Baku evaluates authored 3D through its Blood SDK. Blood owns the project, shot decisions, tracking, clocks, diagnostics, production and reports. FFmpeg and FFprobe handle codecs and independent decoding. The PDF uses Cairo and Pango. HTML controls use JavaScript.

The core command set works without a Python environment. Speech recognition needs local [whisper.cpp](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.9.6) and weights. OCR needs Tesseract and language data. The optional `setup-tools` environment provides YuNet landmarks, the older faster-whisper adapter, YAML labels, an external VIDEO.md validator and fixture generators. `./tests/help` checks the native command surface. The [verification report](verification.md) names the behaviors tested and the limitations.

The reference also offers a [Gemini audio reader](https://github.com/JuneYaooo/rea-video/blob/fc2879f92e7392311aa312bbba2fe5c1a7c30362/rea_video/gemini.py). Rea keeps listening local. Use the word timings, pause spans, optional review excerpts and supplied script to check the soundtrack. No adapter sends a film to a model provider. Both sides of the [timing comparison](verification.md#timing) omit remote model calls.

The reference can ask a [video model](https://github.com/JuneYaooo/rea-video/blob/fc2879f92e7392311aa312bbba2fe5c1a7c30362/rea_video/camera.py) to interpret ambiguous camera moves. Rea measures adjacent transforms on the presentation clock, reports gaps, and marks sustained [direction changes](production.md#read-the-camera-path) for review. A moving subject and a moving camera can produce the same image displacement.

## Inspect and document a source

| Upstream operation | Rea for Bloodshot | Boundary |
| --- | --- | --- |
| `survey` | Stream one pass for shot boundaries and representatives. For a trusted authored film, `direct --shot-map` reads explicit scene cuts and beats. `--marks-only` skips the pictures. The default writes a portable `VIDEO.md` package, an HTML shot book, timing, palette and motion evidence, and paginated boards. Optional sound and captions use the presentation clock. `--scrub` opens up every presentation for frame stepping, splitting, merging, key selection and export via an offline HTML editor. | Background changes, flashes and continuous motion can fool the detector. Review the marks before import. |
| `decompose` | Fit graphics, layers, held pictures, camera transforms and typography candidates. Write per-frame evidence, Blood source and an offline report. `--measure-only` discards recovery payloads after measuring them. Add [`--preview`](production.md#review-an-uncorrected-mp4) to encode a silent drawing during import. | No hosted vision model or automatic assertion of who created a shot. Use `study` for optional speech, print and human annotations. |
| `probe` | The native probe resolves the display raster, metadata, aspect and presentation clock. Native `provenance` inspects container clues. | A tag cannot authenticate authorship or certify provenance. |
| `summary` | Summarize timing, editability, recovery bytes and included audio from a take. | Reads a project directory. |
| `tiles` | Blood samples by picture number, time, interval or range and produces labeled sheets. Optional tenths stay in original-frame coordinates after cropping. | The source must match a take. Only thumbnails are resized. |
| `frames` | Export full-resolution PNGs with exact sample numbers, presentation times and exposure ends. | Keyframes default to source shot representatives. Shape fitting runs at import. No automatic inference of a web application's source code. |
| `face-clip` | Blood searches for a frontal face with a pinned Haar cascade. A smaller analysis frame can speed detection while retaining full-size crops. Optional YuNet landmarks require `--model` and `setup-tools`. | Check subject selection and missed observations. The detector supplies no identity, emotion label or lip synchronization score. |
| `sight` | Bloodshot draws a short randomized perception test. Blood scores the reported order and audio pulse count. | The challenge only checks what the reviewer could see and hear in that session. |

## Story, dialogue and decisions

| Upstream operation | Rea for Bloodshot | Boundary |
| --- | --- | --- |
| `review` | Collect edits in a folder with optional video or a single `--standalone` file. `--speech` includes word timing. `--audio-previews` adds a local player for each sound attack and disputed group of words. | Each excerpt can include voices. Reviewers supply intent, cause, action, subject and confidence. |
| `moments` | Link evidence to exact frames, audio events, captions, holds and reviewed story beats. | A motion peak is evidence of change. Calling it a payoff requires editorial judgment. |
| `apply-review` | Apply revision-checked answers and regenerate the package in a new directory. | Recutting changes the shot ranges and requires reimport. |
| `correct` | Apply a scoped decision using the shot's stable start-frame ID. | Changes stay in the chosen review history. |
| `prefs` | Store named preferences in a specified private workspace. | No global profile is created implicitly. |
| `memory` | Inspect local corrections and their history. | There is no background training or cross-client memory. |
| `asr` | Use a cached local Whisper model with word timing, optional supplied speaker turns and conservative transcript alignment. | Acoustic groups are provisional. Onset-only words do not provide a reliable duration. |
| `stems` | Accept an aligned voice stem or estimate a center channel, then check the sum of the split signals. | A center estimate can contain effects and instrumental sound. It is unsuitable as evidence of clean vocal isolation. |

## Interchange

| Upstream operation | Rea for Bloodshot | Boundary |
| --- | --- | --- |
| `videomd` | Blood writes `VIDEO.md` during survey and import. Use `index` for a revised book with full-size stills, or `videomd --check` for the pinned validator and consistency checks. | A valid package can still contain private words or images. |
| `pdf` | Produce a local printable shot book with optional font and resolution controls. | The print layout is purpose-built and omits interactive media. |
| `clean-paths` | Export a new allowlisted summary without original paths, words, pictures or audio. | The summary contains timing and source digests. The complete take stays untouched. |
| `capsule` | Write one local analysis JSON file. | No screenplay or provider job is generated. |
| `capsule-draft` | Write a local draft and breakdown. Opt in to source-derived preview evidence. | Check against the intended consumer. This path does not publish a Capsule or invoke a hosted renderer. |

## Rebuild and verify

| Upstream operation | Rea for Bloodshot | Boundary |
| --- | --- | --- |
| `code-remake` | Produce a Bloodshot editor, uncorrected movie and quality evidence. Use `--preview` for a silent MP4 of the uncorrected drawing. [Sampled discs and translucent silhouettes](production.md#edit-a-subject-behind-a-post) retain editable fills in Blood. | An exact replay may still need corrections. A fitted outline can only predict the part hidden behind a post. |
| `compare` | Compare every available exposure, display hashes, native planes when requested by the source format, image error, sampled SSIM and optional ink bounds. `diagnose` links crops to shot, track, caption and sound evidence. | A shift or overlap can suggest a cause. Confirm it with an edit and another render. |
| `drive` | Select a fitted track, a reviewed actor or a Bloodshot motion path. Place timed artwork, transfer hue, relight a fill or pin a prop. Require a verified mask for textured replacements. | No automatic depth recovery or generative inpainting. Supply hidden surfaces explicitly. A patch proof cannot establish artistic intent. |
| `models` | Inspect local pins, adapters and cached speech models. Fetching speech weights is explicit. | No paid generation catalog. |
| `plan` | Blood freezes dependencies, source and clock for shapes, layers, tracked plates, Baku, typography or a manual route. | Route suggestions describe an editing approach. A source's provenance remains unverified. |
| `remake-plan` | Freeze local jobs with input hashes and exact, edit or base mode. | There is no remote work queue. |
| `remake-run` | Estimate storage, render shots in isolated native processes, reuse checked work, resume or ingest approved replacements. | Hosts use local CPU and GPU resources. Keep caches private. |
| `assemble` | Validate the section manifest and join the original exposure intervals with included sound. | Reject retimed or incompatible parts. No frame fabrication to cover an absent result. |
| `remake` | Import a local source, author the scene, recover detail and verify a lossless master. | Exactness refers to decoded samples and presentation intervals. Optional `--copy-aac` preserves a supported AAC track’s packets. Pixels cannot recover the original video bitstream, hidden geometry or production history. |
| `eval` | Score existing takes against labels by split. `benchmark` imports each source and checks delivery. Both write offline HTML, Markdown and JSON. | Label quality, coverage and independence matter. The test suite cannot establish universal performance. |

## Where to invest next

1. Collect independently annotated dialogue, sports, screens and live-action material spanning more creators, languages and aspect ratios. Freeze the labels and group related inputs. Record manual review time as an observed value.
2. Increase the proportion of useful pre-correction geometry on complex illustrations. Compare a redraw against the original after turning off detail recovery. Measure how well the layers survive an edit.
3. Evaluate difficult occlusions and speaker transitions with separate human references. Record identity switches, unobserved spans, false speaker assignments and the number of reseeds. Avoid guessing at missing evidence.

The verified build host is Linux x86-64. A delivered movie can be reviewed on another device. The native build on macOS has not been validated here.
