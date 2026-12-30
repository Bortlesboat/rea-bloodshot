# Two Renders · private screening

The [full-screen performances](README.md#full-screen-performances) and [latest scores](results.md) cover the revised lighting, jump and afterglow. For the checks below, use the [first screening and its original measurements](https://github.com/blooplabs-ai/rea-bloodshot/tree/b094b5b09d31d1f8b6b2f7b201f554a91d3c3b2f/films/friendship).

## First screening

The [film](README.md#extended-premiere) runs 85.533 seconds. The stage breakdown starts at 24.5 seconds. At 53 seconds, the two finished performances play together at the source frame rate for all 766 frames. The opening and closing use the original Rex title sequence. The two sessions are shown as condensed graphical replays. The [timing and picture report](results.md) separates the automatic exports from the hand-keyed motion.

The 4K master has 2,566 pictures, each 3840 × 2160, with a 30 Hz clock and limited-range Rec. 709 colour. The stereo effects mix runs for 4,105,600 presentation samples per channel at 48 kHz. The automatic comparison is silent. Its movement does not match the cues for the directed take.

## Verify a download

[Release hashes](release.sha256) identify the files in this screening. The Markdown download expands relative links to GitHub. Its bytes differ from the repository copy. Run the following in a folder containing the desired files, with `film` set to the absolute path to this directory.

```sh
sha256sum --strict --ignore-missing --check "$film/release.sha256"
```

The hashes identify these exports. Re-encoding can change the bytes. A repeat compact 4K encode produced 82,910,501 bytes against 82,950,885 in the transfer, with the same clock and audio. The check ignores absent files. To verify the whole delivery, remove `--ignore-missing`. To validate the movie clocks, hashes of the two scored draws and packet contents independently, use all eight MP4s. The checker compares the entire comparison reel against pictures 1590–2355 of the master, checks the AAC packets across sizes, and checks that both individual remakes and the split share the same effects.

```sh
uv run --offline --no-config --no-project --python /usr/bin/python3 python -IB \
    "$film/checks/edition.py" "$film/measurements" \
    Two-Renders-Friendship-Day-4K.mp4 Two-Renders-Friendship-Day-1080p.mp4 \
    Two-Renders-Friendship-Day-720p.mp4 Friendship-Day-Side-by-Side-4K.mp4 \
    Friendship-Day-Rea-Video-4K-Release.mp4 Friendship-Day-Bloodshot-4K-Release.mp4 \
    Friendship-Day-Automatic-1080p.mp4 --stream Two-Renders-Friendship-Day-4K-Stream.mp4
```

The [manual](README.md#watch-scrub-and-verify) covers the full review and smaller encodes. For the size-limited transfer, use the following after building the premiere, viewer and scorecard. The reduced ZIP keeps the same HD movie, captions, poster, scorecard, CSV, chapter timing and all 3,064 preview images. Only the preview images change codec. Both archives include reference crops and need to remain private.

```sh
cd "$SHOW"
"$film/checks/screen" Premiere.mp4 Premiere-Stream.mp4 3840
uv run --offline --no-config --no-project --python /usr/bin/python3 python -IB \
    "$film/checks/light_viewer.py" "$GATE/review" compact-view --quality 73
uv run --offline --no-config --no-project --python /usr/bin/python3 python -IB \
    "$film/checks/pack.py" "$SHOW" compact-view Premiere-HD.mp4 print/f0.png Compact.zip \
    --board "$GATE/scoreboard/f0.png"
```

## Checks on the delivered edit

- The panel test inspected both full performances, two matching details and the reference detail across all 766 pictures. Among 705 changing pairs it flagged no possible one-frame leads or lags. This tests synchronisation. It cannot establish exact reconstruction.
- Both solo sections lasted 120 frames. Their image regions matched their corresponding takes at mean luma SSIM 0.99917 and 0.99910.
- The 4K audit measured −17.00 LUFS and −1.69 dBTP, zero clicks and zero clipped samples. It reported nine low-motion spans and seven small-area flash warnings, with zero flash violations. The warnings remain visible in the audit record.
- Relative to the master at the matching resolution, average SSIM was 0.99784 for the compact 4K copy, 0.99814 at 1080p and 0.99519 at 720p. These values describe encoding loss and do not measure how closely the drawings match the reference.
- Extracting each package and checking its manifest validates the private review independently. On desktop and mobile layouts we exercised chapter seeking, switching between automatic and hand-keyed frames, detail tracking and the comparison divider.
