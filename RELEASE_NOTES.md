# MeshForge 1.0.2: release notes

Bug-fix release for **Blender 4.2 LTS and later, tested on Windows x64**. Release ZIP SHA-256: `5ef42384c0983e8a863a0cc0d2219236c35b7578bef516ccef22da968eb95f72` (`meshforge-1.0.2.zip`).

## Fixed in 1.0.2

- LOD copies keep per-face material assignments and object-linked slot materials. Before, every face was reset to the first material slot.
- Optimized Copy no longer links meshes that have the same geometry but different face materials or UVs. Before, copies could get the wrong materials or UVs. Original objects were never changed.

If you made LODs or optimized copies of multi-material objects with an earlier version, delete those copies and create them again.

## Verified for 1.0.2

- **Blender 4.2.23, 4.5.17 and 5.2.5**, Windows x64, in [CI run 53287708489](https://github.com/ls9ms/MeshForge/actions/runs/53287708489): `extension build` and `extension validate`, integration 69/69, GLB round trip, LOD material and fingerprint regressions, install, installed-package check, uninstall. All three builds produced the same ZIP hash as the published file.
- **Blender 4.2.23** also passed the same checks locally on the exact published ZIP.
- **Unit tests**: Windows and Ubuntu, Python 3.11 and 3.12.
- **Not run for 1.0.2**: macOS (the CI jobs never got a runner), Blender on Linux, Blender 5.3.1, and the GUI undo check.

1.0.1 was a packaging-only release; see the [changelog](CHANGELOG.md).

---

# MeshForge 1.0.0: release notes

Stable release for **Blender 4.2 LTS and later, tested on Windows x64**. Release ZIP SHA-256: `fae46dcfd5f9c39f0641d41a21ab3b5d70c6843aa64286b9396d8392b447fd36` (`meshforge-1.0.0.zip`).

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

- **Blender 4.2.23 LTS** (official portable, SHA-256 checked), Windows x64: on the final 1.0.0 ZIP, `extension build` and `extension validate` (exit 0), integration 69/69, installed ZIP check, uninstall, GLB round trip. GUI undo was checked on the earlier 1.0.0 build with identical source. Checked on the final ZIP: headless suite and installed package only.
- **Blender 4.5.17 LTS and 5.2.5 LTS** (official portable, SHA-256 checked): GitHub Actions on `windows-latest` (run 52172742236) passed every step: build, validate, integration checks, install, installed-package check, uninstall. **These builds do not start on the maintainer's test machine** (exit -1058471934), so that result comes from CI only.
- **Blender 5.3.1** (Store build): integration 69/69, GUI undo, installed ZIP 8/8, GLB round trip, validate on an earlier 1.0.0 build (before the reproducible-timestamp fix). Not re-run on the final ZIP.

## Not verified

- **macOS and Linux Blender**: not tested. Pure-Python unit tests ran on Linux (CI). The macOS unit job was canceled by the CI runner before it started, so it did not run.
- **GUI checks on 4.5 and 5.2**: not run.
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
