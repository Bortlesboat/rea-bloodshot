# Three endings

The X cut is the original lesson. It ends on “Was.” The other cuts let that joke land, then open an iris from the crown and bring the bat back to visit Bloop.

| Version | Last spoken sentence | Frames | Time | Cues |
| --- | --- | ---: | ---: | ---: |
| YouTube | Subscribe for more science you can see. | 4,896 | 81.600 s | 100 |
| Instagram | Follow for more science you can see. | 4,896 | 81.600 s | 100 |
| X | “Was.” | 4,693 | 78.217 s | 98 |

## Render the invitations

Run these commands from the extracted film root. Use the `REA` environment variable and the full output of `./render pair final` from the main README. Use fresh directories for each print. For a fast timing check, substitute `preview` for `pair` and skip assembly. The preview contains just the final 203 frames at 540 × 960.

```sh
./endings/render youtube pair youtube
./endings/render instagram pair instagram
for channel in youtube instagram; do
    for size in 1080p 4K; do
        ./endings/assemble "$channel" "$size" "final/$size.mp4"
    done
done
```

Each size directory holds `release.mp4`, `release.en.srt`, `audit.json` and `verify.json`. The assembly directory uses symlinks to the two films for verification. The output MP4 is self-contained. Both sizes of a given cut use one subtitle file and one continuous stereo mix. The English text is already part of the artwork.

For the single-view HD review, render the clean 1080p print in the main README first. The following example checks one invitation at the same resolution and packages a new viewing copy. Use a separate staging directory for Instagram.

```sh
./endings/render youtube native review-youtube
./endings/assemble review-youtube 1080p native.mp4
```

## Edit the tail

* `finale.blood` draws every new frame, starting at the exact animation time of the podium. `render` imports the pen, cast, fonts, camera and spatial sampling from the same film. It leaves the original film source untouched.
* `driver.blood` selects one take from `invitations.wav`, a dry synthetic male voice. YouTube starts at zero. Instagram starts at 3.5 seconds. A short movement, two pops and a spark come from three of the original effect recordings. The mix uses no music.
* The first 4,693 exposures and all original 3,754,400 stereo sample pairs stay intact before delivery encoding. The voice and effects occupy 162,400 more sample pairs. Bloodshot writes a single 24-bit stereo 48 kHz track. There are exactly 800 stereo sample pairs to each picture.
* The Blood packaging command uses the FFmpeg backend to copy the two sets of H.264 packets and encode the joined PCM as AAC once. The first video timestamp stays at zero despite AAC priming on the unused input tracks. No text, image or sound effect is added during packaging.
* `verify.py` checks the compatible headers, both source recordings, each compressed picture packet and both of its timestamps. It also checks the full decoded clock, exact SRT text, audio sample count and start of the file. Rea separately scans each finished movie for visual holds, flash thresholds, loop continuity and audio defects.

## Inspect a standalone copy

```sh
uv run --no-project python endings/verify.py inspect 4K youtube \
  /path/to/Bloop-How-Does-an-LLM-Work-YouTube-4K.mp4 \
  How-Does-an-LLM-Work-YouTube.en.srt
"$REA" audit /path/to/Bloop-How-Does-an-LLM-Work-YouTube-4K.mp4 --strict --loop --sound
```

Choose the matching channel and size. Use `check.py` in the root for the clean X version. To confirm file identity, use the SHA-256 manifest for the actual delivery in addition to these checks.
