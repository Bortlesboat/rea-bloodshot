# Rea · Bloodshot

Turn a local reference video into editable Blood source, a shot breakdown and an independently checked lossless master. The analysis, painter, tracking, corrections, timeline and replay logic run in Blood. FFmpeg handles media interchange and an independent decode. No account, model download or hosted inference is needed to process footage.

```sh
./rea setup
./rea remake input.mp4 -o take
./rea verify input.mp4 take/master.mov
./rea frame take 0 -o first.png
```

Use a new destination for each command. The importer leaves the original untouched. Files inside a take can contain recoverable source pixels, captions and sound. Treat the whole folder as private.

## What gets reconstructed

1. Probe every video presentation timestamp, including holds. Normalize rotation into display pixels. The temporary lossless decode uses a fixed ordinal clock for random access through Bloodshot. The exported master uses the original rational presentation intervals.
2. Estimate cuts, fit editable geometry and track the remaining imagery. A shot can mix panels and disks with moving key pictures. Bloodshot supplies the timeline, anchors, video plates, painter, GPU capture, layout checks and image measurements.
3. Render and compare the scene at every frame. Store compressed differences only where the prediction missed pixels. Complex footage can need substantial image data. The breakdown records how much came from drawing, key pictures and corrections.
4. Publish a MOV of independent PNG samples after decoding it again. Compare every BGRA8 channel including alpha, frame count, size, relative timestamps, final duration, sample aspect ratio, transfer function and primaries. One changed pixel or tick fails the exact export.

A rendered movie cannot uniquely identify its original objects, layers, fonts or offscreen content. The generated scene is an editable reconstruction. The verified contract covers decoded BGRA8 video in the specified FFmpeg environment. It excludes original encoded bytes, higher-depth native samples, transport offsets, dynamic HDR metadata and the original production process.

## Work with a take

| Command | Purpose |
| --- | --- |
| `./rea decompose in.mov -o take` | Analyze without exporting a master |
| `./rea remake in.mov -o take --cuts 0,45,120` | Supply zero-based shot starts instead of detection |
| `./rea remake in.mov -o take --threshold 0.09` | Tune the cut detector |
| `./rea summary take` | Print compact measured totals |
| `./rea render take -o replay.mov` | Rebuild from the take without the original or master |
| `./rea render take --base -o geometry.mov` | Inspect raw geometry and tracked plates |
| `./rea film take --edit -o revised.mov` | Compile an edited, trusted `film.blood` |
| `./rea frame take 12 --edit -o check.png` | Inspect the thirteenth frame from `scene.json` |
| `./rea verify take revised.mov` | Get an explicit verdict and the first mismatches |

`scene.json` is the data-only edit path. `film.blood` compacts linear shape runs into loops and exposes tracked plate placement. Only the explicit `film` command loads executable code from the take. Inspect that file before compiling third-party projects. The generated code applies after scene loading. Use `render` to use only the JSON edits.

For example, append the following object to `overlays` in `scene.json` for a clip with at least 24 frames. Render with `--edit`. Motion uses the source clock. The last included frame reaches the final position.

```json
{"kind":"rect","start":0,"end":24,"x":16,"y":20,"width":32,"height":32,"dx":48,"rgb":16753920}
```

Overlays accept `rect`, `circle` and `text`. Text uses `text` and `size`. Bounds and motion use pixels, colors are packed 24-bit RGB, opacity is 0 to 1 and ranges exclude the end. Overlays composite after the restored image. If the underlying drawing or camera transform changes, edit mode skips the old correction for that frame. Exact mode rejects changed pixels. Inspect both the edited frame and its neighbors.

Read `VIDEO.md`, the shot notes, `breakdown.json`, `bloodshot-qa.json` and `verification.json` together. A visual quality warning can coexist with exact reconstruction of a source that contains the original defect. Verification compares the first video stream. Exit codes are 0 for success, 1 for failed verification or processing, and 2 for CLI errors.

Sound delivery defaults to silent. Add `--sound` only for supplied speech or sound effects. The first audio stream becomes time-aligned PCM24 with a checked sample hash. Gaps become silence. Use `--silent` on a later export to omit sound. The first supported embedded text track or an explicit `--srt FILE` produces timed SRT and ASS sidecars. No transcription or visual recognition service is called.

## Build and test

The tested host is Ubuntu 24.04 x86-64 with Bash, Git, curl, unzip, xz, APT indexes including Universe, GCC host libraries, the usual X11/Wayland, Mesa Vulkan, text and image runtime libraries, and Fontconfig. A Vulkan software device works. Use `jq` for end-to-end tests. Setup stages Clang 20, wgpu-native 29.0.1.1, FFmpeg 8.1 shared and development headers under `target/`. The release archives are checksum-checked. The pinned [Bloodshot](https://github.com/anomalyco/bloodshot) checkout supplies Blood 0.0.23 and its packages. Setup needs network access and performs no system installation.

```sh
./rea build
./rea check
./rea test --release
./rea e2e --film
REA_VALIDATE_VIDEOMD=1 ./rea e2e --keep
```

The last command also checks each generated package against videomd 1.2.0 using uv. All fixtures are generated locally. To supply compatible paths, see `scripts/environment`. The default driver uses `target/bloodshot` pinned by `scripts/BLOODSHOT_REV`. A matching checkout can be selected with `BLOODSHOT_ROOT`. Run `./rea engine help` for upstream commands.

The engine limits the canvas to 7,680 pixels per axis and 35,389,440 pixels in area. Media must have a decodable first video stream, usable dimensions and strictly increasing timestamps. Unsupported or inconsistent inputs fail explicitly. Leave room on disk for a temporary lossless decode, any plate reel, corrections and the PNG master. Keep the same rendering environment for deterministic replay.
