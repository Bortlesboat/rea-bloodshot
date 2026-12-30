# Friendship Day

Seven desk lamps, one locked camera and 766 pictures at 30 fps. These are hand-authored motion keys measured against a privately supplied version of the Friendship Day intro. The clip, its soundtrack and all extracted artwork stay outside Git.

The [private screening](release.md) includes the [comparison run](results.md), a shorter edit and a [135 second cut](#full-screen-performances) that plays all three reels. The film separates the measured, untouched outputs from the two performances we animated after timing.

## Editing a performance

Each row in [keys.json](keys.json) holds ten numbers, in order.

| Columns | Meaning |
| --- | --- |
| 1 | Frame number starting at zero |
| 2–3 | Centre of the foot at the floor |
| 4 | Roll of the foot in degrees, clockwise positive |
| 5–6 | Middle of the elbow |
| 7–8 | Shade centre |
| 9 | Yaw in degrees, zero facing camera and 90 to the right |
| 10 | Pitch in degrees, positive looking down |

The drawing space measures 1600 by 900 with its origin at top left. Keep the yaw unwrapped to avoid an extra spin as the shade looks past the camera. The order is pearl, scarlet, cobalt, ice, rose, vermilion and green. A lamp is off stage before its first key. The final pose holds as the stage dims. Scalar readings from the unlit part of the wall determine the falloff, including held exposures. The power switch opens between frames 719 and 720.

## How to read the results

See the [eight timed runs, per-frame measurements and jump test](results.md), [verify a download](release.md) or [rebuild the extended film](#extended-premiere).

The four-trial benchmark measures both unmodified automatic workflows on the same silent picture. Directed remakes use these additional pose measurements. Keep the directed movies separate from the two automatic previews and never present the timing or score of one as the other's.

## Preserve the time base

This study uses one specific 4K AV1 upload. `checks/normalize` makes the same input for both tools. It ignores sound, converts to lossless 4:2:0 H.264 and checks all decoded YUV hashes and presentation times against the upload. In the pinned environment the resulting file has SHA-256 `c19c105d155b00bcbf5c36f822cb2daea95e9249c36a8372f62f32d1c18738b4`. The readers use this digest to prevent mixing different cuts or benchmark inputs.

```sh
films/friendship/checks/normalize "$UPLOAD" "$INPUT_FOLDER"
export MOVIE="$INPUT_FOLDER/Friendship.mp4"
```

## Native drawing

Start with a checked Rea for Bloodshot installation and the Python environment for the paired test. Set `REA_VIDEO_ROOT` to that Rea Video checkout, `MOVIE` to the supplied local reference or lossless silent input, and `STAGE` to a new private folder outside Git. Run these commands from the Rea for Bloodshot root.

```sh
film="$PWD/films/friendship"
uv run --offline --no-config --no-project --python "$REA_VIDEO_ROOT/.venv/bin/python" \
    python -IB "$film/checks/measure.py" "$MOVIE" "$STAGE"
cp "$film/keys.json" "$STAGE/"
./rea direct "$film/source" --test
./rea direct "$film/source" --build-to "$STAGE/draw"
cd "$STAGE"
./draw --size 3840x2160 --shutter-samples 4 --shutter-deg 144 --shutter-kernel box \
    --stills checks --at f24,f176,f204,f240,f319,f423,f474,f570,f708
./draw --size 3840x2160 --shutter-samples 4 --shutter-deg 144 --shutter-kernel box \
    --no-audio --backend ffmpeg --crf 13 --render drawing.mp4
```

The measurement tool checks the recording identity and reads an empty stage at frame 23. It measures the colour of the cyclorama at 238 locations and traces the lettering as vector outlines with holes. The set, poses and compiled program are sufficient for rendering with the pinned host libraries. The program has no video decoder input. The original clip and automatic previews are never staged in the drawing directory.

Bloodshot generates seven indexed surfaces of revolution. Blood projects their geometry with orthographic shading, draws the articulated linkages and handles the independent swivel, foot roll, floor lighting and letter contacts. Bloodshot supplies timing, shutter integration, compositing and output. The analytical lighting model approximates the reflections. This is a new drawing, and it will differ from the studio original.

## Second directed render and sound

The upstream Rea Video project produces an editable `code/render.py` and `code/spec.json`. The adapter checks the measured renderer revision and copies it into a **new** project. It adds a 2D vector scene handler using the same OpenCV toolkit, frame loop and H.264 encoder. The source repository, generated automatic cutouts and measured movies stay untouched. The illustration, projection and lighting on this side are implemented separately from the Bloodshot renderer. Blood exports the common exposure sheet. Both projects also share the stage measurements, wordmark paths, and effects.

Set `TAKE` to the `video-1/take` folder from the unmodified paired run, and `film` and `STAGE` as above. From the stage directory run the following.

```sh
./draw --blocking >poses.json
./draw --mix >mix.json
jq -e '.passed and .frames==1225600 and .sample_rate==48000' mix.json
ffmpeg -nostdin -v error -i foley.wav -map 0:a -c:a aac -b:a 256k -ar 48000 \
    -movie_timescale 48000 -movflags +faststart foley.m4a
uv run --offline --no-config --no-project --python "$REA_VIDEO_ROOT/.venv/bin/python" \
    python -IB "$film/checks/video_project.py" "$TAKE" "$STAGE" "$STAGE/illustration"
uv run --offline --no-config --no-project --python "$REA_VIDEO_ROOT/.venv/bin/python" \
    python -IB illustration/render.py -o illustrated.mp4
"$film/checks/tag-video" illustrated.mp4 marked.mp4
./draw --exposures >order.json
./draw --matched-blocking >presentation.json
"$film/checks/hold" ./draw drawing.mp4 locked-bloodshot.mp4
"$film/checks/hold" ./draw marked.mp4 locked-video.mp4
"$film/checks/mux" locked-bloodshot.mp4 foley.m4a Bloodshot.mp4
"$film/checks/mux" locked-video.mp4 foley.m4a Rea-Video.mp4
```

The directed Rea Video export keeps the generated frame loop and uses an explicit limited-range BT.709 conversion with CRF 13 for the final encode. For raw RGB inputs, FFmpeg can omit the transfer and primaries even when the matrix is specified. `checks/tag-video` sets the two H.264 flags and verifies that all encoded slice bytes are identical. Only the editable copy receives the new lighting curves, joints and encoder settings. Benchmark runs always use the untouched renderer.

The 4K Bloodshot master takes additional shutter samples in fast sections. Add `--shutter-range 27..100:8 --shutter-range 158..245:12 --shutter-range 361..430:8 --shutter-range 529..551:8` to the drawing command for that export. The HD master and Rea Video use four samples. The 2D adapter may reuse a rendered frame during a perfectly stationary hold. Use `--size 1920` on the staging command for HD.

The stereo track contains 1,225,600 samples per channel. Each footfall combines contact, a second mechanical stop, and a spring joining the next movement. The entrance pans follow the horizontal position of each lamp. The larger shade strikes use a longer decay. The relay sound leads the loss of light at frame 720. The mix is generated entirely in Blood with Bloodshot's sound effects library. No audio is extracted from the reference.

The two directed runtimes include different degrees of manual work and may overlap other renders. Only the serialized benchmark of the unmodified tools is suitable for reporting automatic performance.

### Returning to the original cadence

The 30 Hz file holds every fifth pose through the performance. The first timing pass followed a continuous spline. Comparing the area around the lamp revealed 89 changes across the jump, versus 71 in the supplied film. [The exposure sheet](source/exposure.blood) now selects 130 holds between frames 25 and 671. The two performances share exactly the same choices. The frame at 240 preserves the landing. The fade, switch and tail keep their existing keys.

The post-render pass reads only the newly painted frames. It preserves native YUV samples, identifies the BT.709 matrix at both ends of the raw pipe, and uses the same H.264 picture parameters as the title animation. A single x264 zone grants all 766 pictures a bitrate multiplier of 1.8 at CRF 13. Keeping the parameter sets identical lets the longer edit reuse each compressed picture directly. Use `checks/exposures.py` to test the decoded movie against the selected input on every frame. A complete check catches unrequested matrix conversion as well as dropped or extra exposures.

At the apex, check the tilt of the base and reflector against the rig. At the other end of the shot inspect the receding pool of light and the bulbs on frames 720–722. The set falls dark before the warm filaments cool. The OpenCV painter and [Blood scene](source/afterlight.blood) each draw this short afterglow.

## Side by side

The inspector in [duet.blood](../two-renders/source/duet.blood) mounts two complete movies above three matched crops. All five images advance together. The centre crop comes from the submitted reference. A single smoothed camera follows the white lamp and opens up for the group. The counter is zero based, from 0 through 765.

Set `PAIR` to a checked result directory from [the paired test](../../tests/paired-run), `STAGE` to the working folder above and `GATE` to a new private directory. Install DejaVu Serif and Noto Sans Mono or point `REA_ROMAN` and `REA_MONO` to those font files. Run from the repository root.

```sh
film="$PWD/films/friendship"
./rea direct films/two-renders/source --test
"$film/checks/prepare" "$PAIR" "$STAGE/presentation.json" "$STAGE/Rea-Video.mp4" \
    "$STAGE/Bloodshot.mp4" "$GATE"
./rea direct films/two-renders/source --build-to "$GATE/show"
cd "$GATE"
sha256sum --check inputs.sha256
export REA_FRIENDSHIP_DUET=directed
size=1920x1080
if [ "$(cat width)" = 3840 ]; then size=3840x2160; fi
./show --size "$size" --lint --json >layout.json
jq -e '.clean and .frames==766' layout.json
./show --size "$size" --shutter-samples 4 --shutter-deg 135 --shutter-kernel box \
    --no-audio --backend ffmpeg --crf 13 --render both.mp4
"$film/checks/mux" both.mp4 "$STAGE/foley.m4a" comparison.mp4
REA_FRIENDSHIP_DUET=automatic ./show --size 1920x1080 --shutter-samples 4 \
    --shutter-deg 135 --shutter-kernel box --no-audio --backend ffmpeg --crf 13 \
    --render first-pass.mp4
```

Keep the automatic split silent. The sound effects are timed to the directed performances. A remux with `-movie_timescale 48000` retains all picture packets when the original container rounds the last exposure to milliseconds. The inspector rejects incomplete clocks before projecting any images.

## The comparison film

[feature.blood](../two-renders/source/feature.blood) uses one 30 Hz clock for the entire 1,786-picture edit. It plays the same jump in the finished animation, the reference and the first automatic drafts. The two Rex windows are a time-compressed illustration of the recorded stages, with abbreviated commands, repository names and revisions. At frame 231 of the input, the lamp is airborne. Both automatic drawings miss that pose. The motion diagram shows the actual coordinates fed to the two custom productions.

| Edit frames, inclusive | Picture |
| --- | --- |
| 0–89 | Both hand-keyed lamps in motion |
| 90–209 | Pull back to two Rex sessions |
| 210–299 | The same 90 source frames |
| 300–404 | First automatic drawing methods |
| 405–494 | Automatic playback and the frame-error traces |
| 495–734 | Time to MP4, then mean error and structural similarity |
| 735–839 | One matched view of source frame 231 |
| 840–959 | The joint positions and the projected mesh |
| 960–1725 | Both completed remakes at 1× with the source in the centre crop |
| 1726–1785 | End mark |

Use `tests/paired-run "$MOVIE" "$TRIALS" all` for a single-machine repeat. The two-session run used the same [individual steps](../../tests/paired), a shared CPU set, and a baton between the two runners so the trials never overlapped. `tests/paired-summary` already checks run order, tool revisions, input, route, timing receipts and picture clocks. A single-pair rehearsal is useful for framing. Only the four-trial report can render the production results or pass the final assembly.

For the complete film, stage a fresh gate with `checks/prepare` and build `show` as above. Use the full-size directed masters, the same fonts and the stereo WAV produced by `draw --mix`. Keep `STAGE`, `GATE` and `PARTS` as absolute paths. The commands below run in the gate.

```sh
unset REA_FRIENDSHIP_DUET
export REA_FRIENDSHIP_FEATURE=1
cp "$film/keys.json" .
cp "$STAGE/foley.wav" lamps.wav
./show --plan >feature-plan.json
./show --mix >feature-mix.json
sha256sum lamps.wav foley.wav feature-mix.json >soundtrack.sha256
jq -e '.passed and .frames==2857600 and .sample_rate==48000' feature-mix.json
./show --size 1920x1080 --lint --json >feature-lint.json
jq -e '.clean and .frames==1786' feature-lint.json
mkdir "$PARTS"
for index in 0 1 2 3 4 5 6; do
    "$film/checks/roll" "$GATE" "$PARTS" "$index" "$(cat width)" render
done
"$film/checks/assemble" "$GATE" "$PARTS" "$GATE/Two-Renders.mp4"
"$film/checks/mux" "$PARTS/5.mp4" "$STAGE/foley.m4a" "$GATE/Side-by-Side.mp4"
```

The chapter boundaries come from the Bloodshot scene. Splitting long jobs keeps the same 30 Hz time base and allows the data-independent sections to render while other trials run. Each reel has a signature covering the binary, typography and relevant footage, measurements and settings. A changed input invalidates that reel. Assembly checks all 1,786 encoded picture packets, their decoded frame dates and every AAC packet. The separate comparison uses the same encoded pictures as the full film.

## Inspect the pictures

Use the Rea Video environment with NumPy and OpenCV. These commands are independent readback only. The first two use the same full-resolution reader as the paired test and export no times. The panel check decodes every projected frame and tests detail positions, label order and one-frame slips. Its motion test rejects whole-frame luma offsets so the fade cannot be mistaken for spatial motion. The absolute layout measurement still includes the fade.

```sh
inspect_friendship() {
    local module=$1
    shift
    uv run --offline --no-config --no-project --python "$REA_VIDEO_ROOT/.venv/bin/python" \
        python -IB "$film/checks/$module.py" "$@"
}
A="$STAGE/Rea-Video.mp4"
B="$STAGE/Bloodshot.mp4"
inspect_friendship score "$MOVIE" video "$A" "$GATE/ink-score"
inspect_friendship score "$MOVIE" bloodshot "$B" "$GATE/mesh-score"
inspect_friendship panels "$GATE/Side-by-Side.mp4" "$A" "$MOVIE" "$B" "$STAGE/presentation.json"
inspect_friendship exposures "$STAGE/marked.mp4" "$A" "$STAGE/order.json"
inspect_friendship exposures "$STAGE/drawing.mp4" "$B" "$STAGE/order.json"
inspect_friendship viewer "$PAIR" "$A" "$B" "$GATE/ink-score" "$GATE/mesh-score" "$GATE/review" \
    --poses "$STAGE/presentation.json"
```

Open `Friendship-Day-Frame-Review.html` locally to compare either version against the input. The two tabs preserve the frame number. Arrow keys step frame by frame. Drag the divider for a two-film wipe. The offline preview uses one 640 × 360 inspection image per film per frame. The optional 3× view crops all three 4K decodes around the same tracked position before resizing. The accompanying CSV and plotted scores use all 3840 × 2160 pixels. Keep all media, review pages, generated artwork, encodes and local run folders private and outside Git.

On machines with spare memory, add `--parallel` to inspect the hand-keyed and automatic versions concurrently. With `--await-release` you can supply a verified rehearsal directory to prepare the pictures early. Pipe the absolute path of the finished four-run pair to the viewer on standard input once it is ready. It checks the three movies, clocks and both complete frame logs against the earlier inputs, rebuilds all timing fields from the measured release and refuses any change in the pictures, scores or revisions.

## Extended premiere

The extended film runs for 2,566 pictures or 85.533 seconds. It keeps the original fourteen seconds of the [opening](../two-renders/source/titles.blood) in two pieces, moving the last two seconds to the end. Its first twelve seconds cover the Rex pullback, the alternating order of the four rounds and the purpose of aligning frames. The picture clock selects every other frame from that 60 Hz animation. All live action in the lamps remains on the 30 Hz clock throughout.

| Start frame | What to watch |
| --- | --- |
| 0 | The same jump on two sets |
| 90 | Opening film with both repositories, four clocks and the frame counter |
| 450 | Source excerpt, how the tools drew it, and both automatic previews |
| 735 | Median import, median render and peak resident memory |
| 885 | Median time to MP4 and whole-frame error |
| 1125 | The missed jump at frame 231 |
| 1230 | Joint diagram and mesh projection |
| 1350 | Rea Video’s entrance |
| 1470 | Bloodshot’s reunion |
| 1590 | Complete remakes and matched details, uninterrupted |
| 2356 | Movement near the lamp, with full-film scores for the directed edits |
| 2506 | Closing title |

Set `SHOW` to a fresh absolute directory next to `PARTS`. The private `OPENING` is the 3840 × 2160 60 Hz master of the prologue, and `EFFECTS` is its 48 kHz stereo WAV. Rebuild both with [the title renderer](../two-renders/). As above, retain the checked 4K `GATE`, `PAIR`, `A` and `B`. Run these commands from the repository root.

```sh
mkdir "$SHOW"
./rea direct films/two-renders/source --build-to "$SHOW/extras"
cp "$STAGE/draw" "$SHOW/cut"
cp "$GATE"/*.ttf "$GATE/lamps.wav" "$SHOW/"
cp "$OPENING" "$SHOW/original.mp4"
cp "$EFFECTS" "$SHOW/opening.wav"
"$film/checks/records" "$PAIR" "$A" "$B" "$GATE/ink-score" "$GATE/mesh-score" "$SHOW"
cd "$SHOW"
sha256sum original.mp4 opening.wav >original.sha256
REA_LAMP_PREMIERE=solo ./extras --plan >plan.json
REA_LAMP_PREMIERE=solo ./extras --mix >mix.json
sha256sum opening.wav lamps.wav extras *.ttf mix.json foley.wav plan.json >edit.sha256
for part in opening seal;do
    "$film/checks/trim" ./cut original.mp4 "$part" "$part.mp4"
done
"$film/checks/trim" ./cut "$PARTS/1.mp4" route route.mp4
sha256sum cut original.mp4 opening.mp4 seal.mp4 route.mp4 "$PARTS/1.mp4" >cuts.sha256
for scene in stages solo retake;do
    "$film/checks/chapter" "$GATE" "$SHOW" "$scene" render
done
"$film/checks/assemble" "$GATE" "$PARTS" "$SHOW/Premiere.mp4" "$SHOW"
```

The chapter draws from the measurements, never handwritten leaderboard values. `checks/readings.py` independently recomputes the labels from the command receipts and picture logs. The score for movement uses a fixed 864 × 1440 luma crop at (768, 96) over the 89 adjacent pairs in frames 159–248. A pair counts when at least one pixel in 400 changes by at least 12 luma steps. The report includes 8- and 20-step sensitivity checks and a separate luma error across every pixel in that region over all 90 frames. A moving reflection can trigger the test too. Inspect geometry in the viewer before interpreting the count.

### Resume a long render

The split and the short solo edit can each be assembled from two independent Bloodshot ranges. This helps after a stop if the first file closed cleanly. Check the partial MP4 with `ffprobe`, use its reported frame count to choose the next range, and keep the same program, fonts, inputs, dimensions, encoder and shutter settings. An unfinished MP4 without a working index needs a fresh render.

For example, the split spans `[960, 1726)`. If the first part has 426 complete pictures, start the second at `f1386`. The solo spans `[0, 240)`, so its second range starts at the count of the first. Use a new `RANGES` directory for each build and an absolute path to that directory. The solo check expects the two staged directed MP4s in `SHOW`. Keep the first-file digest from the interruption for comparison before recording both file hashes.

```sh
cd "$RANGES"
sha256sum paired-first.mp4 paired-last.mp4 >paired.sha256
sha256sum solo-first.mp4 solo-last.mp4 >solo.sha256
"$film/checks/roll" "$GATE" "$PARTS" 5 3840 join "$RANGES"
"$film/checks/chapter" "$GATE" "$SHOW" solo join "$RANGES"
```

The join checks all encoded pictures against the two input files, verifies packet times and checks every displayed image against the expected performances. The normal `verify` and `assemble` steps still apply. The report gives the split point and the measured panel errors. For ordinary single-pass builds use `render` as shown above.

## Full-screen performances

This edit keeps the first 45 seconds of the premiere, including the benchmarks, and gives each complete performance its own showing. A 64-frame iris opens before each reel. All entries in this table refer to the first displayed frame of a chapter. Chapter labels and optional English sound descriptions are in the MP4.

| At 30 fps | Time | Picture |
| ---: | ---: | --- |
| 1350 | 00:45.000 | First projector |
| 1414 | 00:47.133 | Rea Video, full screen |
| 2180 | 01:12.667 | Second projector |
| 2244 | 01:14.800 | Rea for Bloodshot, full screen |
| 3010 | 01:40.333 | Both projectors |
| 3074 | 01:42.467 | Synchronized comparison with reference detail |
| 3840 | 02:08.000 | Movement and image scores |
| 3990 | 02:13.000 | Closing title |

Follow the premiere steps through assembly, then set `CINEMA` to a new absolute path. The input `SPLIT` is the MP4 with stereo effects made from `$PARTS/5.mp4`. The two directed inputs `A` and `B` may include their soundtracks. The master must have matching picture packets for all 2,298 performance frames. The new mix follows the same edit list and includes the three projector starts.

```sh
mkdir "$CINEMA"
cp "$SHOW"/*.ttf "$SHOW/lamps.wav" "$SHOW/opening.wav" "$CINEMA/"
cp "$SHOW/extras" "$CINEMA/projector"
"$film/checks/marquee" "$CINEMA" render
"$film/checks/assemble" "$GATE" "$PARTS" "$CINEMA/full.mp4" "$SHOW" "$CINEMA"
cd "$CINEMA"
cinema_check() {
    uv run --offline --no-project --no-config --python /usr/bin/python3 python -IB \
        "$film/checks/cinema.py" "$@"
}
cinema_check Cinema.mp4 --build full.mp4 plan.json Cinema.en.srt --reels "$A" "$B" "$SPLIT"
cinema_check Cinema.mp4 --reels "$A" "$B" "$SPLIT"
"$film/checks/screen" full.mp4 hd.mp4 1920
cinema_check Cinema-HD.mp4 --build hd.mp4 plan.json Cinema-HD.en.srt
cmp Cinema.en.srt Cinema-HD.en.srt
cinema_check Cinema.mp4 --reels "$A" "$B" "$SPLIT" \
    --premiere "$SHOW/Premiere.mp4" --copies Cinema-HD.mp4
```

Use `3840` with `checks/screen` for a smaller 4K file. Always feed it the clean `full.mp4` and add navigation after encoding. `checks/cinema.py` verifies playback clocks, chapter titles, 55 sound cues and all video and audio packet hashes before publishing either file. The caption track starts switched off.

To include the extended film in the offline viewer, use the `--cinema` flag and the chaptered 1080p export. You can pause on any of the 766 frames and switch between both full-screen takes and their side-by-side presentation. The **Jump** and **All seven** controls land on frames 231 and 570. The left and right buttons step by one frame within the current take.

```sh
uv run --offline --no-config --no-project --python /usr/bin/python3 python -IB \
    "$film/checks/pack.py" "$SHOW" "$GATE/review" "$CINEMA/Cinema-HD.mp4" \
    "$SHOW/print/f0.png" "$CINEMA/Cinema.zip" --board "$GATE/scoreboard/f0.png" --cinema
```

## Watch, scrub and verify

Use a media player for the 4K premiere. To inspect the automatic take and the two hand-keyed drawings together, extract the private review ZIP. Open `Index.html` and choose a chapter. Open **Inspect all 766 frames** to drag the comparison divider, follow the reflector at 3× or use the arrow keys. The CSV and both score tables use the full 4K picture. Both HTML files work offline.

To build this package, first run the extended edit and viewer commands. Keep `SHOW`, `film` and `GATE` set to absolute paths. The two cover images show the same directed frame with a wide crop and a close crop. The movie in the ZIP uses the wide cover and the 1080p viewing copy. Each MP4 preserves the verified stereo effects packets from the 4K export.

```sh
cd "$SHOW"
REA_LAMP_PREMIERE=poster ./extras --size 3840x2160 --shutter-samples 8 --stills print --at f0,f1
"$film/checks/screen" Premiere.mp4 Premiere-HD.mp4 1920
"$film/checks/screen" Premiere.mp4 Premiere-mail.mp4 1280
uv run --offline --no-config --no-project --python /usr/bin/python3 python -IB \
    "$film/checks/pack.py" "$SHOW" "$GATE/review" Premiere-HD.mp4 print/f0.png Review.zip
```

The optional [English effects track](effects.en.srt) describes the 34 sound cues and can be enabled from the player’s caption menu. The builder compares the edit plan, measurements and every CSV field with the receipts. It reads back each ZIP entry against its SHA-256 before making the archive available. Run `sha256sum --check SHA256SUMS.txt` inside the extracted folder to check it again. Keep the package private because the frame inspector includes reference imagery.

### The five-film scorecard

Build a 4K PNG showing frame 231 beside the performance and fidelity figures from the measured run. All five crops use the same window. Run from the 4K gate after assembling the extended film.

```sh
cd "$GATE"
sha256sum --check --status inputs.sha256
cmp film.json "$SHOW/records/film.json"
(cd "$SHOW" && sha256sum --check --status numbers.sha256)
cp "$SHOW/measurements.json" .
REA_LAMP_PREMIERE=scores "$SHOW/extras" --size 3840x2160 --shutter-samples 8 --stills scoreboard --at f0
```

Pass `--board "$GATE/scoreboard/f0.png"` to `checks/pack.py` to include the scorecard in the ZIP. The 4K scorecard and the frame viewer contain reference imagery. Distribute them only with the private review.
