# MeshForge

MeshForge is a Blender extension for inspecting a scene against a triangle budget and creating
optimized copies. Every mutating action is an explicit button press, leaves the originals untouched,
and is registered with Blender's undo system.

**Status: 1.0.2.** Download: [meshforge-1.0.2.zip](https://github.com/ls9ms/MeshForge/releases/download/v1.0.2/meshforge-1.0.2.zip) (SHA-256 in the release's `meshforge-1.0.2.zip.sha256`).
Release page: https://github.com/ls9ms/MeshForge/releases/tag/v1.0.2. Previous: [v1.0.1](https://github.com/ls9ms/MeshForge/releases/tag/v1.0.1), [v1.0.0](https://github.com/ls9ms/MeshForge/releases/tag/v1.0.0). Earlier beta: [v0.1.0-beta](https://github.com/ls9ms/MeshForge/releases/tag/v0.1.0-beta).

## Install

1. Download `meshforge-1.0.2.zip` from the [v1.0.2 release](https://github.com/ls9ms/MeshForge/releases/tag/v1.0.2) and check its SHA-256.
2. In Blender 4.2 LTS or later, open Edit > Preferences > Get Extensions, use the menu arrow, choose "Install from Disk", and pick the ZIP.
3. Open the 3D Viewport sidebar (N) and select the **MeshForge** tab.

Full workflow and troubleshooting: [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

## What it does

- **Analyze Scene** (read-only): mesh objects, evaluated triangles, materials, textures, and findings
  MF001-MF008 (object count, per-object and scene budgets, exact duplicate groups, material slots,
  oversized textures, missing images, degenerate faces).
- **Create Optimized Copy**: copies objects into `MeshForge_Optimized`. Exact duplicates share one new
  mesh in the copies. Originals are never edited. Stale plans (scene changed since Analyze) are refused.
- **Create LODs**: LOD1-LOD3 copies at 50%, 25% and 10% of triangles in `MeshForge_LODs`. Sources are never edited.
- **Export LODs as GLB**: checks EX001-EX005 (negative or non-uniform scale, unsafe names, over budget,
  name collisions). Blocking problems stop the export. Writes a `.glb` and a `.manifest.json`.
- **Write Report**: JSON, CSV and HTML. No file paths or machine identifiers.

Budget profiles (mobile, desktop, hero) are example defaults, not engine limits.

## Demo (synthetic scene, measured)

Reproduce with one headless run (no GUI, no assets): see [docs/demo/README.md](docs/demo/README.md).
Measured log: [docs/demo/measured_run_log.txt](docs/demo/measured_run_log.txt). Script: [docs/demo/measure_demo.py](docs/demo/measure_demo.py).

| Step | Result |
|---|---|
| Before | 200 objects, **105 mesh datablocks**, 44,800 triangles |
| Optimized copies | **100 eligible** objects in 5 groups of 20; **100 copies** share **5 mesh datablocks** (95 relinked); originals unchanged |
| LODs | **300 LOD objects** (19,000 triangles total); 100 shared-mesh sources skipped with a reason |

These are geometry counts only. They are not frame-rate, GPU, or game-engine measurements.

![MeshForge N-panel after Analyze Scene (0.1.0 build, 15-object fixture, cropped to the panel)](docs/evidence/meshforge_panel_visual_check.png)

The screenshot is from the 0.1.0 build in an isolated Blender 5.3.1 window, cropped to the panel. It is not a 1.0.0 capture.

## Verification (1.0.2)

| Check | Result |
|---|---|
| Blender 4.2.23, 4.5.17 and 5.2.5, Windows x64 ([CI run 53287708489](https://github.com/ls9ms/MeshForge/actions/runs/53287708489)) | Build, `extension validate`, integration suite (69/69), GLB round trip, LOD material and fingerprint regressions, install, installed-package check, uninstall all pass |
| Unit tests (`python -m unittest discover -s tests`) | Pass on Ubuntu and Windows in CI, Python 3.11 and 3.12 |
| macOS and Linux Blender | **Not tested.** The macOS unit-test jobs were canceled before they ran because no CI runner was available |
| Blender 5.3.1, GUI undo check | Not re-run for 1.0.2; see the 1.0.0 results below |

## Verification (1.0.0)

| Check | Result |
|---|---|
| Blender 4.2.23 LTS, official portable build, Windows x64 | Build, `extension validate`, integration suite (69/69), installed-package check, uninstall, GLB round trip all pass on the final ZIP |
| Blender 4.5.17 LTS, 5.2.5 LTS, Windows x64 (GitHub Actions only) | All CI steps pass (build, validate, integration, install, installed check, uninstall). These builds do not start on the maintainer's local machine, so the result comes from CI only |
| Blender 5.3.1 (Store build), Windows 11 | Integration 69/69, undo, installed package, GLB round trip, on an earlier 1.0.0 build |
| Unit tests (`python -m unittest discover -s tests`) | Pass on Ubuntu and Windows in CI, Python 3.11 and 3.12 |
| macOS and Linux Blender | **Not tested.** The macOS unit-test jobs were canceled by the CI runner before they ran |

Exact matrix and measured performance: [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

## Limits

- Export is glTF/GLB only. The GLB is checked with Blender's own importer, not with any game engine.
- No texture atlasing or downscaling, no collision proxies, no FBX or other engine formats.
- Objects with modifiers, animation, shape keys, hierarchy, library links, or already-shared mesh data are skipped with a reason.
- Duplicate copies share one new mesh, so editing one of them edits all of them. Originals never share mesh data with the copies.
- LOD creation still takes longer on large scenes. A 4.2.23 test of 6,000 LOD items improved from 76.8 s to 6.6 s after the v1.0 fixes (see [release notes](RELEASE_NOTES.md)); the earlier 5,000- and 10,000-object benchmark predates that fix.
- Triangle counts are not frame-rate measurements.

## Feedback and contributing

Bug reports, compatibility reports (Blender version and OS, with what you ran) and questions are welcome
as [GitHub issues](https://github.com/ls9ms/MeshForge/issues). Start with [CONTRIBUTING.md](CONTRIBUTING.md).

If MeshForge saves you time, a star on the repository helps other people find it. No pressure, and thanks for trying it.

## Documentation

- [User guide](docs/USER_GUIDE.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Compatibility](docs/COMPATIBILITY.md)
- [Contributing](CONTRIBUTING.md), [Code of conduct](CODE_OF_CONDUCT.md), [Changelog](CHANGELOG.md)
- [Release notes](RELEASE_NOTES.md), [Release checklist](docs/RELEASE_CHECKLIST.md)

## Tests

```powershell
python -m unittest discover -s tests -v
```

Blender tests need Blender and run through the scripts in `tools/` and `tests/bl/` (see [CONTRIBUTING.md](CONTRIBUTING.md)).

Release build (uses Blender's own builder and validator; pass the Blender executable):

```powershell
python tools/build_release.py "<path-to-blender.exe>"
```

## License

GNU General Public License v3.0 or later (`LICENSE`). The manifest declares `SPDX:GPL-3.0-or-later`.
Copyright: MeshForge contributors. Dependencies are the Python standard library and `bpy`; none are bundled.
