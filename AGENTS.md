# Working in Rea

Use this repository's `./rea` and [the Rea skill](skills/rea/SKILL.md) for video. Read the installed Blood guide for the language. Keep one stack for new work.

- Write scenes, motion and production logic in [Blood](https://github.com/anomalyco/blood).
- Author and evaluate 3D in [Baku](https://github.com/anomalyco/baku) with its Blood SDK. Run native scene files with `./rea baku run scene.blood`. In a direct film use `baku` and `rea3d`. Keep those sources editable.
- Use [Bloodshot](https://github.com/anomalyco/bloodshot) for the film clock, rendering, recovery, editing and verification. Use the codec tools for media input, output and independent readback.
- Run `./rea setup` and `./rea stack`. Keep compiler selection local. Resolve a missing pin or failed evaluation before continuing. Never substitute Blender, a legacy scene language, an unpinned `ba` or a different video framework.
- For upgrades follow [the verified stack procedure](docs/baku.md). Preserve the upstream checkouts. Include a small regression for each reproducible defect. Keep private media, credentials, local paths and generated binaries out of commits.
