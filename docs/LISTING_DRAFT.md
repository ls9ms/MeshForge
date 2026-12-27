# Blender Extensions listing draft (MeshForge)

Draft only. Not submitted. Every claim below is checked against the verification table in the README.

**Name:** MeshForge
**Tagline:** Inspect scenes against budgets; create optimized copies (55 characters)
**Type:** Add-on
**License:** GPL-3.0-or-later
**Maintainer:** MeshForge contributors

## Description

MeshForge reads a Blender scene and reports what would be expensive to ship: object count,
evaluated triangles, materials, textures, and exact duplicate geometry, checked against a
selectable budget profile.

From the N-panel (3D View > MeshForge tab):

- **Analyze Scene** reads the scene without changing it.
- **Create Optimized Copy** builds a `MeshForge_Optimized` collection. Exact duplicates share one new mesh in the copies. Originals are never edited.
- **Create LODs** builds LOD1-LOD3 decimated copies in `MeshForge_LODs`. Sources are never edited.
- **Export LODs as GLB** validates the LODs (negative scale, non-uniform scale, unsafe names, budget, name collisions) and exports GLB with a manifest. Blocking problems stop the export.
- **Write Report** writes JSON, CSV and HTML reports without file paths or machine identifiers.

Apply and LOD creation are undoable (Ctrl+Z) in the tested versions.

## Tested versions

Official Blender portable builds, Windows 11 x64 (see README for the exact status of each):

- Blender 4.2.23 LTS: integration checks, installed-package check, undo, GLB round trip, official build and validate.
- Blender 5.3.1: integration checks, installed-package check, undo, GLB round trip, official build and validate.
- Blender 4.5 LTS and 5.2 LTS: see README (status is listed there; do not claim support until it is).

Other operating systems: not tested.

## Limits (say these on the listing)

- glTF/GLB export only. Checked with Blender's own importer, not with any game engine.
- No texture atlasing or downscaling, no collision proxies, no FBX.
- Budget profiles are examples, not engine limits.
- Objects with modifiers, animation, shape keys, hierarchies, linked data or shared mesh data are skipped with a reason.

## Screenshots (to capture from an isolated test window only)

1. Analyze results in the N-panel (already captured: docs/evidence/meshforge_panel_visual_check.png).
2. Findings list with a duplicate-group finding and link plan summary.
3. Export validation error message.

Do not include window titles, file paths, or other people's Blender windows in any screenshot.

## Not included in the listing

- No claims about adoption, downloads, ratings, or performance in games.
- No claims about platforms or Blender versions not listed above.
