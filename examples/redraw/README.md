# How close is the drawing?

Render an inspection film from `tests/redraw`. It plays the same frame number in all three panels and shows the error of each preview against that frame. The pan and fish tests can produce an empty third panel. Read the logs for the actual cause. Unpaired cases have no comparison score.

Use the local, installed Rea Video command for this optional comparison. The production renderer never needs it. From the top of the Rea for Bloodshot checkout, run the following with fresh output paths.

```sh
./rea setup
./rea setup-tools
./tests/corpus -o signals
./tests/redraw signals /absolute/path/to/rea-video sample
./rea direct examples/redraw --build-to "$PWD/sample/inspect"
(
    cd sample
    ./inspect --lint --json
    ./inspect --render comparison.mp4 --backend ffmpeg
)
./rea audit sample/comparison.mp4 --strict
```

For the two live cases, add `--live /path/to/Ex1402-dive11_fish.webm` to `tests/corpus`. This takes images from one [NOAA Ocean Exploration recording](https://commons.wikimedia.org/wiki/File:Ex1402-dive11_fish.webm). The generator checks the input hash and drops audio.

The source panel reads the lossless file that passed `verify --bgra` against the input. The middle panel plays the native layer timeline with its correction track off, encoded with H.264 at CRF 18. The right panel plays the default Rea Video code-remake MP4 when available. The review film itself is silent and plays one exposure every 1/24 second. For fractional-rate input this is a slight speed change.

A lower error means a closer pixel match. The chart shows mean absolute error across all four BGRA bytes per pixel on the original raster. Each test uses one vertical scale for both traces. The bars change color as the cursor reaches them. The numbers under the previews are means over the entire clip. The numbers beside the traces refer to the current frame. A zero after rounding cannot establish exact delivery. That separate verdict comes from the lossless file.

Keep the working directory private. It contains source pictures, local paths, code projects and complete replays. Share only the selected results you have permission to distribute. See the [verification report](../../docs/verification.md) for measurements and limitations.
