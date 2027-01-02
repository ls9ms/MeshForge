# Changelog

## 1.0.2

Release: public GitHub release v1.0.2, built with Blender's `extension build` and validated.

- Fixed: LOD copies keep per-face material assignments and object-linked slot materials (previously reset to slot 0).
- Fixed: Optimized Copy no longer links meshes that differ only in face material assignment or UV coordinates.
- Added: regression tests for LOD material preservation (Blender headless) and material/UV fingerprints (pure Python).
- Added: benchmark script comparing independent copies, native instancing, applied optimized copies and LODs.

## 1.0.1

- Packaging only: manifest declares file access for GLB export and report writing ([permissions] files). No runtime behavior change.

## 1.0.0 (stable)

- Fixed: optimized copies never share mesh data with originals (previously could).
- Fixed: optimized copies and LODs no longer come out selected; user selection unchanged.
- Fixed: LOD creation was super-linear (whole-scene evaluation per item; one-at-a-time datablock removal). Now one evaluation and bulk removal.
- Fixed: GLB export failed when run from a Python-called operator (context fix).
- Fixed: LOD and apply rollback leave no partial output.
- Changed: release ZIP built with Blender's official `extension build`, validated with `extension validate`, and includes LICENSE.
- Changed: clearer messages for "nothing to link" and an existing output collection.
- Added: integration regression checks (hierarchy, animation, hidden flag, selection, 1500-object scene); isolated runner; benchmark with apply and LOD timings; CI workflow (not run).
- Verified: see docs/COMPATIBILITY.md. Windows CI passed Blender 4.2.23, 4.5.17 and 5.2.5; 4.5 and 5.2 do not start on the maintainer test machine. macOS and Linux Blender: untested.

## 0.1.0 (beta, public GitHub pre-release)

- Scene analysis: object, mesh, material, image and triangle metrics with budget profiles (example defaults).
- Findings MF001–MF008 with evidence, severity and suggestion.
- Exact-duplicate link plan into `MeshForge_Optimized`, with stale-plan refusal and rollback.
- LOD copies LOD1–3 in `MeshForge_LODs`, reporting actual triangle counts.
- Export validation (EX001–EX005) and GLB export with a validation gate and manifest.
- JSON, CSV and HTML reports without file paths; escaped HTML and formula-safe CSV.
- Scan speed-up: quadratic child lookup removed, bulk mesh reads, cached per mesh.

- Licensed GPL-3.0-or-later (`LICENSE`), approved by the owner.

Verification: unit tests, Blender 5.3.1 headless integration (suite, export round trip, installed ZIP). Visual panel check pending (see README).
