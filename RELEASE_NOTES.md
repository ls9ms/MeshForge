# MeshForge 1.0.0: release notes (stable candidate, local only)

**Not published.** Versions and checksums below refer to the local build.

## What it does

- **Analyze Scene** (read-only): objects, evaluated triangles, materials, textures, findings MF001-MF008, budget profiles.
- **Create Optimized Copy**: copies objects into `MeshForge_Optimized`. Exact duplicates share one new mesh. Originals are never edited and never share mesh data with the copies.
- **Create LODs**: LOD1-LOD3 copies (50%, 25%, 10% triangles) in `MeshForge_LODs`. Sources are never edited.
- **Export LODs as GLB**: validation (EX001-EX005) with a manifest; blocking problems stop the export. Selection is restored afterwards.
- **Write Report**: JSON, CSV, HTML. No file paths or machine identifiers.

## Fixed since 0.1.0 beta

- Optimized copies could share mesh data with the originals (editing a copy in Edit Mode could change an original). Fixed.
- Optimized copies and LODs came out selected, changing the user's selection. Fixed.
- LOD creation was super-linear (scene evaluated once per item; one-at-a-time datablock removal). Measured on 4.2.23 at 6,000 LOD items: 76.8 s → 6.6 s. Still slightly super-linear.
- GLB export failed when run from a Python-called operator. Fixed.
- Release ZIP was built by a script that could omit `LICENSE`. Now built by Blender's `extension build`, which includes `LICENSE`.

## Verified

See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) for the exact matrix. In short:

- Blender 4.2.23 LTS (official portable, SHA-256 checked): integration 69/69, GUI undo, installed ZIP 8/8, uninstall, GLB round trip, official build and validate.
- Blender 5.3.1 (Store build): integration 69/69, GUI undo, installed ZIP 8/8, GLB round trip, official build and validate (identical archive to the 4.2 build). N-panel visual check (passed on the 0.1.0 build, same panel layout).

## Not verified

- **Blender 4.5.17 LTS and 5.2.5 LTS**: both official portable builds exit at startup on the test machine (exit -1058471934, no output). Not patched. Not claimed.
- **macOS and Linux**: untested. A CI workflow exists but has not been run.
- Blender below 4.2: not supported.
- Engine imports, performance on other hardware, visual quality beyond triangle counts and dimensions.

## Known limits

- glTF/GLB export only.
- No texture atlasing, no collision proxies, no FBX.
- Duplicates with different vertex order are not merged.
- Objects with modifiers, animation, shape keys, hierarchies, library links, or shared mesh data are skipped with a reason.
- Duplicate copies share one new mesh, so editing one in Edit Mode edits all of them (never an original).
- Budget profiles are examples, not engine limits.

## Install

Install the ZIP from disk in Blender (Preferences → Get Extensions → install from disk). Open the 3D Viewport sidebar (N) and select the **MeshForge** tab.
