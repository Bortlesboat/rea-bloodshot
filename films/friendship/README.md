# Friendship Day

Seven desk lamps, one locked camera and 766 pictures at 30 fps. These are hand-authored motion keys measured against a privately supplied version of the Friendship Day intro. The clip, its soundtrack and all extracted artwork stay outside Git.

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

The drawing space measures 1600 by 900 with its origin at top left. Keep the yaw unwrapped to avoid an extra spin as the shade looks past the camera. The order is pearl, scarlet, cobalt, ice, rose, vermilion and green. A lamp is off stage before its first key. After the last turn, the lamps hold their pose while the studio lights fade and the filaments cool.

## How to read the results

The four-trial benchmark measures both unmodified automatic workflows on the same silent picture. Directed remakes use these additional pose measurements. Keep the directed movies separate from the two automatic previews and never present the timing or score of one as the other's.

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

Baku evaluates the seven turned reflectors. Blood projects their geometry with orthographic shading, draws the articulated linkages and handles the independent swivel, foot roll, floor lighting and letter contacts. Bloodshot supplies timing, shutter integration, compositing and output. The analytical lighting model approximates the reflections. This is a new drawing, and it will differ from the studio original.
