# MeshForge user guide

## Install

1. Build or download `meshforge-<version>.zip` and its `.sha256` file. Verify the hash first.
2. Install the ZIP from disk: Preferences → Get Extensions → install from disk. Verified headlessly in 4.2.23 and 5.3.1 with the same ZIP; the exact menu path was not checked in the GUI. Blender 4.5 and 5.2 are not verified (see docs/COMPATIBILITY.md).
3. Enable **MeshForge**. The panel appears in the 3D Viewport sidebar (press N), tab **MeshForge**.

Tested: Blender 5.3.1 (Windows 11). Blender 4.2+ is the declared minimum but not tested.

## Quickstart

1. Choose a **Budget** profile. Profiles are example defaults, not engine limits.
2. Press **Analyze Scene**. It reads mesh objects and images. It never edits the scene.
3. Read the metric block and the findings. Each finding has an ID (MF001–MF008) and evidence.
4. Optional actions, each creates new data and leaves originals untouched:
   - **Create Optimized Copy**: copies of exact-duplicate objects that share one mesh, in `MeshForge_Optimized`.
   - **Create LODs**: decimated copies LOD1–3 in `MeshForge_LODs`. Targets are requests; the panel reports actual counts.
   - **Export LODs as GLB**: checks the LOD objects first and writes a `.glb` plus a `.manifest.json`.
   - **Write Report**: JSON, CSV and HTML of the scene, with no file paths.

The optimized-copy and LOD operators are registered with Blender's undo flag. Ctrl+Z restores the scene, selection, and data after Apply and Create LODs (verified with an isolated GUI check in Blender 4.2.23 LTS and 5.3.1; see docs/COMPATIBILITY.md).

## What is never changed automatically

- Original objects, meshes and materials.
- Objects with modifiers, animation, shape keys, parent/child hierarchy, library links, or shared mesh data are skipped with a reason.
- Source textures on disk.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| "scene changed since analysis" | Plans are tied to the scene at analysis time. Press Analyze again. |
| Export blocked (EX001) | An object has a negative scale. Apply or fix the mirror before exporting. |
| Export blocked (EX005) | Two names become the same after replacing unsafe characters. Rename one. |
| "Create LODs first" | Export needs objects in `MeshForge_LODs`. |
| "not a folder" in report | Choose an existing folder. |
| Panel missing | Confirm the add-on is enabled and the viewport sidebar is open (N). |

## FAQ

**Does triangle count mean FPS?** No. Triangle counts are a budget signal. Frame rate depends on the engine, draw calls, materials and GPU.

**Why was my duplicate not linked?** Duplicates must match in vertex order and material slots, and their mesh must not already be shared. Anything else is skipped on purpose.

**Is my data sent anywhere?** No. MeshForge makes no network requests and has no telemetry.

**Can it atlas textures or create collision meshes?** Not yet. See the README's status table.
