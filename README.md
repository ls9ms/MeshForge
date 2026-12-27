# MeshForge

MeshForge is a Blender extension for inspecting a scene against a triangle budget and creating
optimized copies. Every mutating action is an explicit button press, leaves the originals untouched,
and is registered with Blender's undo system.

**Status: 0.1.0 beta, public GitHub pre-release.** Repository: https://github.com/ls9ms/MeshForge. Pre-release: https://github.com/ls9ms/MeshForge/releases/tag/v0.1.0-beta

Release asset `meshforge-0.1.0.zip`, SHA-256 `4b398c39df5852faf6ab23b40ead3da71b1340c7c69911d0e2f19aa104ccea94`.

## Tested versions

| Item | Tested | Declared but not tested |
|---|---|---|
| Blender | 5.3.1 (Microsoft Store build), Windows 11 | 4.2 LTS and later (`blender_version_min = "4.2.0"`) |
| Python in Blender | 3.13.13 | - |
| Other OS | none | macOS, Linux |

All automated tests ran headless or in an isolated GUI session with a separate user config folder,
never in a user's normal Blender profile.

## Features

- **Analyze Scene** (read-only): mesh objects, evaluated triangle counts, materials, hidden objects,
  texture sizes, and findings MF001-MF008 (object count, per-object and scene triangle budgets,
  exact duplicate groups, material slot count, oversized textures, missing images, degenerate faces).
- **Create Optimized Copy**: copies scanned objects into a new `MeshForge_Optimized` collection and
  points exact duplicates at one shared mesh in the copies. Stale plans (scene changed since Analyze)
  are refused. Failed runs remove partial output.
- **Create LODs**: adds `LOD1`/`LOD2`/`LOD3` copies (50%, 25%, 10% triangles) with a Decimate
  modifier applied to a temporary copy, in a `MeshForge_LODs` collection. Small objects (under 200
  triangles) and objects with modifiers, animation, shape keys, hierarchy, or library links are skipped
  with a reason.
- **Export LODs as GLB**: validates the objects (EX001-EX005: negative scale, non-uniform scale, unsafe
  names, over-budget, name collisions). Blocking errors stop the export. Writes a `.glb` and a
  `.manifest.json` next to it. Exports only the selected objects; the selection is restored afterwards.
- **Write Report**: `meshforge_report.json`, `meshforge_report_objects.csv`, `meshforge_report.html`.
  No file paths or machine identifiers. HTML escapes all names; CSV neutralizes spreadsheet formulas.

Budget profiles (mobile, desktop, hero) are example defaults, not engine limits.

## Verification (1.0.0 candidate; see docs/COMPATIBILITY.md for the exact matrix)

| Check | Result |
|---|---|
| Unit tests (`python -m unittest discover -s tests`) | 54 pass |
| Blender integration suite (`tests/bl/run_bl_tests.py`, headless) | 54 of 54 pass |
| Undo check (`tests/bl/undo_check.py`, isolated GUI session) | Apply and LOD undo restore the scene, selection, and data exactly; Analyze, GLB export, and report export change nothing |
| Installed ZIP (`tests/bl/check_installed_zip.py`, isolated config) | Install, enable, operators, disable, re-enable: 8 of 8 pass |
| GLB round trip (`tests/bl/lod_export_roundtrip.py` build + verify, separate processes) | Object set, triangles, dimensions, world location, and materials match the manifest |
| Visual check of the N-panel (isolated Blender 5.3.1 window, fixture with 15 objects) | **Passed.** A person opened the MeshForge tab and saw the populated panel: Analyze Scene, summary, MF004 finding, link plan (1 group, 10 objects, 3 skipped), and the Create Optimized Copy, Create LODs, Export LODs as GLB, and Write Report buttons. No operator was clicked. Evidence: [docs/evidence/meshforge_panel_visual_check.png](docs/evidence/meshforge_panel_visual_check.png) (cropped to the panel) |

## Benchmark (synthetic scenes)

Machine: Windows 11, 16 logical CPUs, 32 GB RAM, Blender 5.3.1 headless, Python 3.13.13.
Scenes: UV spheres (16x8), half unique meshes, half exact duplicates of 10 shapes, built via the data API.
Method: median of 3 wall-clock runs (`time.perf_counter`) in `tests/bl/benchmark.py`.
Peak memory is the whole Blender process working set (includes Blender startup), not scan-only.
Other Blender sessions were open on this machine during the run.

| Scene | Objects | Unique meshes | Evaluated tris | Scan (s) before -> after | Report incl. rescan (s) | Report size (KB) | Peak working set (MB) |
|---|---|---|---|---|---|---|---|
| small | 200 | 110 | 44,800 | 0.08 -> 0.03 | 0.04 | 121 | 214 |
| medium | 2,000 | 1,010 | 448,000 | 1.28 -> 0.30 | 0.34 | 1,194 | 293 |
| large | 5,000 | 2,510 | 1,120,000 | 4.58 -> 0.74 | 0.85 | 2,989 | 435 |

The scan speed-up came from two changes, found with cProfile (`tests/bl/profile_scan.py`):
- `Object.children` is a Python property that scans every object, so calling it per object was quadratic.
  Parent names are now collected in one pass.
- Mesh data is read once per datablock with bulk `foreach_get`, and the fingerprint hashes integer arrays
  instead of formatting every vertex as text. Fingerprints are only compared within one run.

Not measured: frame rate, GPU memory, engine load time.

## Install

1. Build the package with Blender's own builder, which also validates it: `python tools/build_release.py <path-to-blender.exe>` (writes `dist/release/meshforge-1.0.0.zip` and a `.sha256`).
2. In Blender, open Preferences > Get Extensions, use the menu arrow, choose "Install from Disk", and
   pick the ZIP. The install menu path is not verified in 5.3.1 and may differ.
3. Open the 3D Viewport sidebar (N) and select the **MeshForge** tab.

See [docs/USER_GUIDE.md](docs/USER_GUIDE.md) for the full workflow and troubleshooting.

## Limits

- Export is glTF/GLB only. The GLB is checked by Blender's own importer, not by any game engine.
- No texture atlasing or downscaling, no collision proxies, no FBX or other engine formats.
- Duplicates with different vertex order are not detected (conservative; no false merges).
- Objects with modifiers, animation, shape keys, hierarchy, library links, or already-shared mesh data are skipped.
- Originals never share mesh data with the optimized copies, so editing a copy in Edit Mode never changes an original. Duplicate copies share one new mesh, so editing one of them edits all of them.
- Triangle counts are not frame-rate measurements.
- Untested on macOS, Linux, and Blender versions other than 5.3.1.

## Documentation

- [User guide](docs/USER_GUIDE.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Contributing](CONTRIBUTING.md), [Code of conduct](CODE_OF_CONDUCT.md), [Changelog](CHANGELOG.md)
- [Release notes](RELEASE_NOTES.md), [Beta checklist](docs/RELEASE_CHECKLIST.md)

## Tests

```powershell
python -m unittest discover -s tests -v
```

Blender tests need Blender and are run through the launcher (see [CONTRIBUTING.md](CONTRIBUTING.md)).

Release build (uses Blender's own builder and validator; pass the Blender executable):

```powershell
python tools/build_release.py "<path-to-blender.exe>"
```

## License

GNU General Public License v3.0 or later (`LICENSE`). The manifest declares `SPDX:GPL-3.0-or-later`.
Copyright: MeshForge contributors. Dependencies are the Python standard library and `bpy`; none are bundled.
