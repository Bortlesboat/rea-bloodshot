# The Bloodshot engine

[Bloodshot](https://github.com/anomalyco/bloodshot) is the single renderer for Rea. The CLI, scene code, mesh builders and motion are written in [Blood](https://github.com/anomalyco/blood). Both packages use the same pinned engine and compiler. The launcher no longer installs a separate geometry service. The optional speech and editorial adapters operate on local files.

## Install and verify

```sh
./rea doctor
./rea setup
./rea stack
./tests/geometry
```

The doctor can run before installation. Setup verifies the compiler and standard store, imports the upstream package snapshot, applies the compiler compatibility patch to a private build tree and stages the codec and GPU libraries. The stack command verifies the pins and constructs a native sphere. The geometry test checks the fold in reverse exposure order and compares two independent renders of the same pose.

Use a current Ubuntu 24.04 x86-64 machine with a working Vulkan driver or software Vulkan. See [dependencies and environment variables](commands.md#host-and-packages) for details. Keep `target/` disposable. Store source recordings and irreplaceable output elsewhere. Warm installs with the same package versions can build and run offline. Nothing changes a system compiler.

## Check what renders the movie

The [CLI builder](../scripts/build) and the [film builder](../scripts/direct) copy the selected Bloodshot source and packages into separate build directories. The [geometry test](../tests/geometry) checks each copy against the pinned engine and rejects extra workspace members. The ordinary film workspace replaces the upstream tools entry with `film`. The CLI workspace uses `rea`.

The [Cels path](cels.md) reads frames through Bloodshot and paints the drawing into [Bloodshot’s encoder](../src/cel_replay.blood). The [authored lamp film](../films/friendship/) builds its rigs from native meshes. Neither path launches a separate geometry process. Bloodshot uses codec libraries and FFmpeg for media I/O. Rea also uses FFmpeg for independent readback and Pango/Cairo for [PDF reports](../src/paper.blood).

## Author a mesh

[Fold](../examples/fold/main.blood) uses one rounded slab twice. A time-indexed transform rotates each leaf about its spine. A separate pin, two lights, a camera and a curved floor complete the scene. The geometry belongs to the scene and survives out-of-order reads.

```sh
./rea direct examples/fold --test
./rea direct examples/fold --size 640x360 --stills poses --at f0,f12,f24
./rea direct examples/fold --size 960x540 --backend ffmpeg --render fold.mp4
```

For a custom surface, populate a `bloodshot.Mesh3D` with positions, UVs and consistently wound triangles. Recompute normals before adding it to the scene. Use [the seven reflector profiles](../films/friendship/source/model.blood) for a revolved surface and [Seed](../films/two-renders/seed/botany.blood) for shape changes. Keep every deformation a function of the sample time. Check the first frame, a contact, a partial turn and the same frame after a reverse seek.

## Update deliberately

1. Inspect the upstream commit and compare it to [the current pin](../scripts/BLOODSHOT_REV). Check the required compiler against [BLOOD_VERSION](../scripts/BLOOD_VERSION).
2. Change the pin only after reviewing the upstream diff. Adjust the compatibility patch against an exported snapshot when needed. Keep the upstream checkout clean. The engine directory key includes the engine revision, compiler and compatibility patch digest.
3. Exercise `./rea setup`, `./rea stack`, `./tests/geometry`, `./tests/quickstart` and `./tests/release`. Retain the old receipts with their original revisions. Rerun benchmarks when inputs, code, CPU limits or libraries change.
4. Use the [comparison guide](../films/two-renders/checks/README.md) for offline isolation, CPU assignment and reporting. Separate automatic outputs from authored animation.
