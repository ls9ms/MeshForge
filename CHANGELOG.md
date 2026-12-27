# Changelog

## 0.1.0 (beta, release candidate, local only)

- Scene analysis: object, mesh, material, image and triangle metrics with budget profiles (example defaults).
- Findings MF001–MF008 with evidence, severity and suggestion.
- Exact-duplicate link plan into `MeshForge_Optimized`, with stale-plan refusal and rollback.
- LOD copies LOD1–3 in `MeshForge_LODs`, reporting actual triangle counts.
- Export validation (EX001–EX005) and GLB export with a validation gate and manifest.
- JSON, CSV and HTML reports without file paths; escaped HTML and formula-safe CSV.
- Scan speed-up: quadratic child lookup removed, bulk mesh reads, cached per mesh.

- Licensed GPL-3.0-or-later (`LICENSE`), approved by the owner.

Verification: unit tests, Blender 5.3.1 headless integration (suite, export round trip, installed ZIP). Visual panel check pending (see README).
