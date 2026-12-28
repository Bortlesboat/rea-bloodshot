# Authoring 3D with Baku and Bloodshot

Rea builds the native [Baku Blood host](https://github.com/anomalyco/baku/tree/f7d63dcab9dda23f044940eb6e2dded764909d66/blood) and includes its SDK in both the application and direct films. Use Baku for scene geometry, motion, deformation and camera studies. Keep the final clock, composition, rendering and pixel checks in Bloodshot.

## Install once

Run the commands in a Linux x86-64 checkout. The first build downloads toolchains and compiles the native library. Expect a longer initial setup than a film rebuild. See [the host requirements](../README.md) for the graphics and media libraries. The build also needs Git, a host C and C++ toolchain, a linker, `flock`, `tar`, `sha256sum` and `curl`. A local installation of Rust 1.100.1 is reused when available. Otherwise setup provisions a private Rust toolchain under `target`. Cargo builds the native library against the committed lockfile. Baku's CLI and daemon are Blood programs.

```sh
./rea setup
./rea stack
./tests/baku
```

| Component | Pin and role |
| --- | --- |
| [Blood](https://github.com/anomalyco/blood) | [0.0.25](../scripts/BLOOD_VERSION) runs Rea, direct films, the Baku SDK inside them and the renderer. |
| [Bloodshot](https://github.com/anomalyco/bloodshot) | [Exact revision](../scripts/BLOODSHOT_REV) supplies the renderer, project engine and matching packages. [The compatibility patch](../scripts/blood-0.0.25.patch) applies to a build copy. |
| [Baku](https://github.com/anomalyco/baku) | [Exact revision](../baku/revision) supplies its Blood CLI, daemon, scene SDK and native library. The standalone scene compiler is the [0.0.23 release required by Baku](https://github.com/anomalyco/baku/blob/f7d63dcab9dda23f044940eb6e2dded764909d66/tools/blood-toolchain.toml). |

`./rea stack` verifies both compilers and standard stores, the prepared renderer identity and the Baku install manifest. Then it seeks an animated triangle to the end, start and middle and checks the geometry returned to Bloodshot. A matching version string alone cannot demonstrate that the evaluator or the package link works.

Use `./rea baku doctor` to check just the native host. `./rea baku setup` builds that portion independently. Keep any custom `REA_BAKU_SOURCE` at the exact clean commit with the build inputs present. The CLI embeds the changelog and release public key at compile time. The default sparse checkout includes both. A previously interrupted Cargo build can resume from its build directory. Never edit a generated checksum file to approve a changed library. Move the affected install aside and rebuild from the pinned source.

## Start a native scene

[Fold](../examples/fold/main.blood) is a two-panel sheet with a keyed hinge, a camera, a light and a floor. Run files or pipe Blood into an open session.

```sh
./rea baku run examples/fold/main.blood --session fold-study
./rea baku run - --session fold-study <<'BLOOD'
use baku;
pub fn run(s: baku.Scene) needs { baku.Baku } fails { baku.BaError } {
    s.frame(13)?
    let wing = s.object("Port")?.read_evaluated_mesh()?
    if wing.info.points != 4 { fail baku.BaError { status: baku.BA_ENGINE } }
}
BLOOD
./rea baku --session fold-study session.shutdown
```

The wrapper fixes the executable, library, daemon, SDK and compiler locations even when another installation is on the path. Session state is separate from a global Baku session. Set `REA_BAKU_RUNTIME` to a short, private absolute directory for an isolated run. Use the same directory for every command on that session. Keep the session name unique. No worker, cloud account or graphics editor is needed for the mesh check.

## Evaluate a pose in a direct film

Use `./rea direct DIRECTORY`. The launcher supplies the `film` package and the dependencies `baku`, `rea3d` and `bloodshot`. At a program or test entry point provide `{ baku.Baku, bloodshot.FilmHost }`. Pass the services through `needs` on helpers. Keep failed scene evaluations visible to the caller.

```blood
namespace film

pub fn sample(mut mesh: bloodshot.Mesh3D, target: [bloodshot.V3], k: u32)
    needs { baku.Baku, std.sys.Fs, std.sys.Env } fails { baku.BaError } {
    let scene = rea3d.scene()?
    defer scene.close()?
    let space = rea3d.Space {}
    let obj = rea3d.attach(scene,"Wing",mesh,space)?
    let bend = obj.shape_key("Fold",rea3d.points(target,space)?)?
    let _ = bend.key(1,0.0)?.key(25,1.0)?
    scene.frame(k)?
    rea3d.evaluate(obj,space,mut mesh)?
}
```

Use a fresh base mesh for a new shot. For repeated samples attach it once, then change the frame and evaluate. Preserve immutable authoring coordinates for the keys. Inspect frames in both directions. See [the executable probe](../src/stack.blood) and [the adapter](../baku/rea3d/mesh.blood).

- A plain `baku.Scene.new()` creates a document. The native evaluated mesh reader requires an engine scene. `rea3d.scene()` uses Baku's own snapshot and native open calls in a fresh private directory. The directory is released before the handle reaches the caller. No external 3D program runs.
- Bloodshot Y-up coordinates in metres map to Baku `(x, -z, y)`. For a drawing with downward Y use `rea3d.Space { y_down: true, units_per_metre: 512.0 }` when 512 drawing units span one metre. The reflection reverses the face winding. A power of two preserves the scale conversion for ordinary binary floats.
- Baku returns local positions and a column-major world transform. The adapter transforms positions once, checks corner-to-point order before mutating the destination, retains UVs and recomputes normals after deformation. A topology-changing modifier needs a new mesh, material bindings and UVs. Split hard edges before attaching. Preserve smooth normals on unmodified meshes.
- A held drawing and its timestamps are separate. Evaluate the pose on the drawing's frame, reuse it for a hold and composite on each original picture. Keep a lighting change separate from a subject replacement so each pass can be verified. Follow [the timed patch procedure](timed-patch.md).

## Recover a slow native build

If the Rust compiler stalls on a large host command crate, keep the completed dependency cache. On the benchmark machine the first build stopped during `ba-commands`. The following optional settings in the build's private `CARGO_HOME/config.toml` allowed the retry to finish. Setup provisions `target/baku-tools/cargo` when it needs its own Rust installation. When using an existing installation, scope the change to a private Cargo home for this build. Keep any unrelated configuration intact.

```toml
[profile.release.package.ba-commands]
opt-level = 0
codegen-units = 128

[profile.release.package.ba-daemon]
opt-level = 0
codegen-units = 128

[profile.release.package.ba-cli]
opt-level = 0
codegen-units = 128

[profile.release.package.ba-host-bridge]
opt-level = 0
codegen-units = 128
```

The four overrides trade native host optimization for shorter builds. Leave the geometry crates at the normal release settings. Retry `./rea setup` and run `./rea stack`, `./tests/baku` and a representative scene before reusing the host. The Blood programs, SDK revisions and asset checks stay the same.

## Update deliberately

Check the official repositories. Keep the old and proposed revisions in separate workspaces until their results are comparable. Review the Blood release checksum, the standard store, both SDK manifests, the renderer patch and the host build inputs. Run the installer without a global scene compiler. Use the reverse-seek checks above and the tests below before adopting a changed pin.

```sh
./rea check
./rea lint
./rea test
./rea test --release
./tests/direct-private
./tests/timed-patch --film
./rea e2e --film
```

Record the exact versions, inputs, tested host and any failures in [verification](verification.md). A successful build alone says little about a film. Compare the actual export to its ledger, inspect contact and occlusion at full size and audit the actual encoded delivery.
