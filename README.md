# MeshForge

Blender extension (proposed) for inspecting scenes against budget profiles and creating
optimized copies. **Status: early prototype. Not yet run inside Blender.**

## Status (honest)

| Area | State |
|---|---|
| Pure-Python core (metrics, budgets, fingerprints, rules, plans) | Implemented, 32 unit tests pass (`python -m unittest discover -s tests`) |
| Scene scan (`meshforge/bl/scan.py`) | Verified headless in Blender 5.3.1 (34 checks) |
| Apply link plan to a new collection (`meshforge/bl/operations.py`) | Verified headless in Blender 5.3.1, incl. rollback and stale-plan refusal |
| N-panel UI (`meshforge/bl/ui.py`) | Operators and register/unregister verified; panel drawing not visually checked |
| Extension ZIP (`tools/build_extension.py`) | Installed into an isolated Blender 5.3.1 config; enable/disable/re-enable and operators verified (8 checks) |
| LOD copies LOD1–3 (`meshforge/bl/lod.py`) | Verified headless: actual triangle counts, originals untouched, rollback |
| Export validation + GLB export (`meshforge/bl/export.py`) | Verified: blocking errors (negative scale, name collisions), GLB reimported in a separate process and matched against a manifest (triangles, dimensions, world location, materials) |
| Collision proxies, texture atlasing/downscaling, JSON/HTML reports, benchmarks, FBX/other engines | Not implemented |

Export is glTF/GLB only, checked against Blender's own importer. No engine import has been tested.

Target: Blender 4.2+ extension manifest. Blender 5.3.1 is the intended test version but was not available
on this machine when the prototype was built.

## What the prototype does

1. **Analyze** scans mesh objects in the current scene (read-only) and images.
2. Findings use stable IDs (MF001–MF008) with evidence. Nothing is estimated where it cannot be measured.
3. **Create Optimized Copy** builds `MeshForge_Optimized` from copies of the scanned objects.
   Exact duplicates (identical vertex order, quantized coordinates, face lists, and material slots) are
   re-pointed to one shared mesh in the copies. Originals are never edited. Stale plans are refused.

## Reports

Analyze → **Write Report** writes `meshforge_report.json`, `meshforge_report_objects.csv` and
`meshforge_report.html` to a folder you choose. Reports contain object, mesh, material and image names,
but no file paths or machine identifiers. HTML escapes all names; CSV neutralizes spreadsheet formulas.

## Benchmark (synthetic scenes)

Machine: Windows 11, 16 logical CPUs, 32 GB RAM, Blender 5.3.1 headless, Python 3.13.13.
Scenes: UV spheres (16×8), half unique meshes, half exact duplicates of 10 shapes, built via the data API.
Method: median of 3 wall-clock runs (`time.perf_counter`) in `tests/bl/benchmark.py`.
Peak memory is the whole Blender process working set (includes Blender startup), not scan-only.
Other Blender sessions were open on this machine during the run.

| Scene | Objects | Unique meshes | Evaluated tris | Scan (s) | Report incl. rescan (s) | Report size (KB) | Peak working set (MB) |
|---|---|---|---|---|---|---|---|
| small | 200 | 110 | 44,800 | 0.08 | 0.10 | 121 | 214 |
| medium | 2,000 | 1,010 | 448,000 | 1.28 | 1.15 | 1,194 | 291 |
| large | 5,000 | 2,510 | 1,120,000 | 4.58 | 5.46 | 2,989 | 429 |

Scan cost is roughly 0.9 ms per object here, dominated by per-object evaluated-mesh conversion.
Not measured: frame rate, GPU memory, engine load time.

## Limits

- Duplicates with different vertex order are not detected (conservative; no false merges).
- Objects with modifiers, animation, shape keys, hierarchy, library links, or already-shared mesh data are skipped.
- Shared mesh data in the copies means editing one copy in edit mode edits all copies that share it.
- Budget profiles are example defaults, not engine limits.
- Triangle counts are not frame-rate measurements.

## Build

```powershell
python -m unittest discover -s tests -v
python tools/build_extension.py
```

Outputs `dist/meshforge-<version>.zip` and a `.sha256` file.

## License

Manifest declares `SPDX:GPL-3.0-or-later` as a proposal. A LICENSE file has not been added yet and needs your approval.
