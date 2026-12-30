# Working in Rea

Use this repository's `./rea` and [the /rea-bloodshot skill](skills/rea-bloodshot/SKILL.md) for video. Read the installed Blood guide for the language. Keep one stack for new work.

- Write scenes, motion and production logic in [Blood](https://github.com/anomalyco/blood).
- Model 3D with Bloodshot's Geometry3D, Mesh3D, Transform3D and Scene3D. Keep motion a function of scene time and verify reverse seeks. [Fold](examples/fold/) is the minimal 3D film.
- Use [Bloodshot](https://github.com/anomalyco/bloodshot) for the film clock, rendering, recovery, editing and verification. Use the codec tools for media input, output and independent readback.
- Run `./rea doctor`, `./rea setup` and `./rea stack`. Keep compiler selection local. Resolve a missing pin or failed check before rendering.
- For upgrades follow [the verified stack procedure](docs/engine.md). Preserve the upstream checkouts. Include a small regression for each reproducible defect. Keep private media, credentials, local paths and generated binaries out of commits.
