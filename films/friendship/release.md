# Two Renders · Friendship Day

Start with **Two-Renders-Cinema-4K.mp4**. The 2 minute 15 second film shows the two Rex sessions as condensed graphical replays, measures the automatic exports, then plays each complete hand-keyed performance and a synchronized comparison. The [eight trials](results.md) measure only the automatic workflows. Neither one reproduced the jump on its own.

| Time | What to look for |
| ---: | --- |
| 00:03.000 | Two sessions, two repositories and the run order |
| 00:15.000 | The input and the automatic drafts |
| 00:24.500 | Import, drawing, memory, total time, image error and SSIM |
| 00:37.500 | Why high similarity can hide a missing jump |
| 00:41.000 | The rig and its 365 shared poses |
| 00:47.133 | Rea Video with a custom OpenCV scene |
| 01:14.800 | Rea for Bloodshot with articulated lamps in Blood and Baku |
| 01:42.467 | Both renders and a matching detail from the supplied film |
| 02:08.000 | Motion counts and the final picture scores |

The master has 4,050 frames, 15 chapters and 55 [optional sound captions](cinema.en.srt). Each performance runs 766 frames at 30 fps. The mix has original stereo effects and no music. All 4K movies are 3840 × 2160 H.264, limited-range Rec. 709.

## Choose a viewing copy

- **Two-Renders-Cinema-1080p.mp4** carries the same chapters, captions and AAC audio as the Cinema master. The 720p copy is small enough for email.
- **Two-Renders-Cinema-Review.zip** contains the HD film and an offline player. Extract the whole folder, open `Index.html` and use **Jump** or **All seven**. Switch between takes to compare the same instant. **Inspect all 766 frames** also shows the automatic drafts. Preview images are smaller. Measurements use the full 4K frames.
- **Two-Renders-Friendship-Day-4K.mp4** is the 85.533 second edit with four-second excerpts of each take. At 00:53.000 the entire comparison begins. Its [34 sound captions](effects.en.srt) are separate.
- The two individual remakes and **Friendship-Day-Side-by-Side-4K.mp4** share the same stereo effects. **Friendship-Day-Automatic-1080p.mp4** is silent because its motion differs from the directed performances.

Keep the review private. Some views contain imagery from the supplied clip. The repository contains source code, numerical results and checksums. The [earlier screening](https://github.com/blooplabs-ai/rea-bloodshot/tree/b094b5b09d31d1f8b6b2f7b201f554a91d3c3b2f/films/friendship) has its own hashes. This edition refines the base and shade angles, floor light and three-frame filament afterglow. Frame 419 still shows the largest full-frame error in both drawings.

## Check the delivered files

Set `film` to the absolute path to this directory. From a folder containing the downloads, match them to the [23 published SHA-256 values](release.sha256). Omit `--ignore-missing` if you have the entire set. The downloadable Markdown report uses absolute links, so its checksum differs from the copy in Git.

```sh
sha256sum --strict --ignore-missing --check "$film/release.sha256"
```

Each extracted review folder also has a `SHA256SUMS.txt`. Run `sha256sum --strict --check SHA256SUMS.txt` inside that folder. The [build instructions](README.md#full-screen-performances) describe the 4K master, smaller exports and the offline package.

For an independent comparison of the two edits, use the following with the twelve MP4 files, FFmpeg and Python 3.11 or newer. To check a single Cinema file, call `cinema.py` with just its filename.

```sh
check_movie() {
    local script="$film/checks/$1"
    shift
    uv run --offline --no-config --no-project --python /usr/bin/python3 python -IB "$script" "$@"
}
check_movie edition.py "$film/measurements" \
    Two-Renders-Friendship-Day-4K.mp4 Two-Renders-Friendship-Day-1080p.mp4 \
    Two-Renders-Friendship-Day-720p.mp4 Friendship-Day-Side-by-Side-4K.mp4 \
    Friendship-Day-Rea-Video-4K-Release.mp4 Friendship-Day-Bloodshot-4K-Release.mp4 \
    Friendship-Day-Automatic-1080p.mp4 --stream Two-Renders-Friendship-Day-4K-Stream.mp4
check_movie cinema.py Two-Renders-Cinema-4K.mp4 --premiere Two-Renders-Friendship-Day-4K.mp4 \
    --reels Friendship-Day-Rea-Video-4K-Release.mp4 Friendship-Day-Bloodshot-4K-Release.mp4 \
    Friendship-Day-Side-by-Side-4K.mp4 --copies Two-Renders-Cinema-1080p.mp4 \
    Two-Renders-Cinema-720p.mp4 Two-Renders-Cinema-4K-Stream.mp4
```

## What the checks found

The [screening record](measurements/screening.json) includes hashes, frame ranges and the complete list of Cinema picture warnings.

- The Cinema master retained the compressed pictures for all 2,298 frames of the three reels. The two 4K edits share 2,326 pictures across the opening, full comparison and closing. All 6,330 AAC packets match across the four Cinema exports.
- The five panels showed no suspected one-frame leads or lags across 724 changing pairs. In the short edit, both 120-frame inserts matched the expected render regions at mean luma SSIM 0.99912 and 0.99861. These checks establish timing and placement. For visual fidelity to the supplied film, use the [four sets of scores](results.md#what-changed-on-screen).
- The Cinema mix measured −17.01 LUFS and −1.25 dBTP. The short edit measured −17.00 LUFS and −1.69 dBTP. The audio tests detected zero clicks and zero clipped samples. The Cinema timeline presents 6,480,000 samples per channel at 48 kHz. The raw AAC decoder includes an extra 896 samples of end padding.
- The Cinema picture audit reported 19 low-motion intervals, four very dark intervals and six small-area flash warnings. The titles, held poses and lights-out endings account for the still and dark intervals. The flash warnings occur on the moving joints and the tracking details. The audit reported zero flash violations. This automated check cannot certify safety for all viewers.

### Encoding quality

Each score compares the decoded copy with its own master resized to the same dimensions using Lanczos. The 4K comparisons use the native raster. The table reports mean FFmpeg YUV SSIM over every frame.

| Version | Compact 4K | 1080p | 720p |
| --- | ---: | ---: | ---: |
| Cinema, 4,050 frames | 0.99772 | 0.99864 | 0.99528 |
| Short, 2,566 frames | 0.99782 | 0.99813 | 0.99524 |

```sh
for cut in Cinema Friendship-Day; do
    check_movie copies.py "Two-Renders-$cut-4K.mp4" "Two-Renders-$cut-4K-Stream.mp4" \
        "Two-Renders-$cut-1080p.mp4" "Two-Renders-$cut-720p.mp4"
done
```
