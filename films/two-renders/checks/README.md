# Compare the two drawing commands

This is a single-source test of local CLI paths. [Rea Video](https://github.com/JuneYaooo/rea-video/tree/fc2879f92e7392311aa312bbba2fe5c1a7c30362) can also plan shoots and call generation services. Those paths are outside this test. The visual comparison uses the two delivered H.264 files. Both renderers can derive images from the source. Never substitute a corrected movie in the comparison.

## Prepare the reference

Use a fresh sibling checkout for Rea Video. Run from the Rea for Bloodshot root on Linux with Git, uv, Python 3.12, jq, GNU time at `/usr/bin/time`, `taskset` and unprivileged user and network namespaces. A host that forbids the namespaces will stop before the measurement.

```sh
./rea doctor
./rea setup
./rea stack
git clone https://github.com/JuneYaooo/rea-video.git ../rea-video
git -C ../rea-video checkout --detach fc2879f92e7392311aa312bbba2fe5c1a7c30362
uv venv --python 3.12 ../rea-video/.venv
ref=../rea-video/.venv/bin/python
uv pip install --python "$ref" -r films/two-renders/checks/reference-requirements.txt ../rea-video
uv run --no-project --no-config --offline --python "$ref" python -IB -c '
from rea_video import faces, face_mesh
if not (faces._ensure_model() and face_mesh._ensure_model()):
    raise SystemExit("Reference model preparation failed")
'
```

The last step can download the two public face models from locations pinned in the reference checkout. The comparison verifies the installed package against the selected source and both weights against their upstream hashes. Set `REA_VIDEO_ROOT` and `REA_VIDEO_MODELS` for other locations. Use an existing prepared checkout by skipping the clone and installation.

## Run

Use a flattened, authorized, silent, square-pixel H.264 YUV420P clip with even dimensions and a uniform frame duration. Use the same free CPU set for both tools. This command needs a new output directory.

```sh
export REA_PAIR_CPUS=2-5
./tests/paired-run input.mp4 target/trials all
pair=target/trials/pair
films/two-renders/render pixels "$pair"
(cd "$pair" && sha256sum -c SHA256SUMS)
uv run --no-config --offline --no-project --python /usr/bin/python3 python -IB \
    films/two-renders/checks/reject.py "$pair"
```

For two visible Rex sessions use `./tests/paired-run --help` to list phases. Substitute the phase for `all`, use the same directory and wait for each exit. Jobs take the directory lock. A declined automatic pass is recorded when and only when the reference identifies no code-rendered shots. The assisted run then uses its native `correct --shots all --label code_render`. The time for that command counts. A decline carries no timing score, no picture and no artificial quality penalty.

- **Isolation.** Each launch uses an empty home, new decision memory, a network namespace and the same CPU affinity. The two checkouts, local model weights and codec binaries are preinstalled. No optional model service, sound, caption or effect is involved.
- **Timing.** [The runner](../../../tests/paired) measures process wall time from launch to return, including CLI startup, using GNU time to 0.01 s. One warm run per side is followed by A/B, B/A, A/B, B/A in sequence. A is Rea Video. B is Rea for Bloodshot. A result is the median of the four sums of stage times. Also retain all individual times. Peak RSS is the largest GNU time per-process reading. It excludes aggregate process memory.
- **Boundaries.** Time `decompose`, any routing command and `code-remake` through the delivered MP4. A uses its bundled renderer with `--reset --no-compare`. B uses `--measure-only --bgra` and `--preview`. B measures the cost of recovery and checks each base drawing, without writing the recovery movie or editor. Both encode BGR24 to 4:2:0 using libx264 at CRF 18. Setup, the automatic routing probe, warmups, extra verification, full recovery and production of the comparison film are excluded.
- **Picture.** The [independent reader](../../../tests/paired_summary.py) requires byte-identical deliveries across attempts for each tool, so each distinct movie needs one score. It checks every relative PTS and the final duration with rational arithmetic. It averages absolute error over decoded BGRA8 bytes including opaque alpha. FFmpeg separately measures SSIM on all native YUV frames. Read `clocks.json` for color tags. Untagged exports can differ from the tagged input. Report encoded results as delivered and retain the source unchanged.
- **Evidence.** `pair/film.json` drives the comparison. `runs.json` contains process receipts. `clocks.json` records each exposure and stream metadata. `*-frames.json` records every error. `source.mp4`, `video.mp4` and `bloodshot.mp4` are byte-for-byte copies. Check `SHA256SUMS` before rendering. Keep the individual take directories and raw logs private. Any changed tool, mixed CPU set, overwritten stage, missing picture or timing mismatch needs investigation and a new folder.

The `rehearsal` phase of `tests/paired-run` runs only the automatic routing probe and a single pass on each side. It passes `--rehearsal` to the summary. The `--rehearsal` option of `tests/paired-summary` accepts one development run of each command and the automatic probe. A rehearsal can use uncommitted code. The resulting `film.json` is marked accordingly. Do not publish those timings.

## Verify a handoff

From the Rea for Bloodshot checkout, run the following commands on a `pair` directory. The reference virtual environment supplies NumPy for the independent pixel count. No code from either renderer runs during that count. Use the staged FFmpeg version so the clock metadata and color conversions agree.

```sh
pair=target/trials/pair
films/two-renders/render pixels "$pair"
```

[The checker](check_pair.py) verifies all eight file digests, aligns the three streams, checks the routing record, recomputes the median, range inputs, frame selection and both score summaries, then decodes the three MP4s one picture at a time. Its independent pixel pass checks the mean and maximum absolute BGRA error and the count of changed pixels in every frame. Both measurements use the same FFmpeg decoder. This catches arithmetic and reporting mistakes. It does not test decoder agreement across different FFmpeg versions.

For a 96-frame, 16:9 clip at 24 fps, run `films/two-renders/render review "$pair" target/review.html` to run the same pixel checks and export a [self-contained viewer](../README.md#compare-every-frame). Pick a new filename. The viewer includes downsampled images and results for every exposure, including all trial times and the recording hashes. It has no external scripts or network dependencies.

The [negative tests](reject.py) change copies of the receipts and edit data in memory. Each altered record must fail. Hashes can detect an accidental change within a handoff. For distribution, keep the agreed SHA-256 of the exported package separately so a reviewer can also verify the handoff itself.
