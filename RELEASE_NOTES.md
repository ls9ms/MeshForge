# MeshForge 0.1.0 beta: release notes

**0.1.0 beta: public GitHub pre-release.** https://github.com/ls9ms/MeshForge/releases/tag/v0.1.0-beta

Asset `meshforge-0.1.0.zip`, SHA-256 `4b398c39df5852faf6ab23b40ead3da71b1340c7c69911d0e2f19aa104ccea94`.

## What it does

- Analyze a scene read-only: budgets, duplicates, materials, textures, findings MF001-MF008.
- Create an optimized copy: copies objects into `MeshForge_Optimized`, sharing one mesh for exact duplicates. Originals are not edited.
- Create LODs: LOD1-LOD3 copies (50%, 25%, 10% triangles) in `MeshForge_LODs`.
- Export LODs as GLB with validation and a manifest; blocking errors stop the export.
- Write JSON, CSV, and HTML reports with no file paths or machine identifiers.

## Tested

- Blender 5.3.1 (Microsoft Store build), Windows 11.
- 54 unit tests, 54 headless Blender integration checks, undo check in an isolated GUI session, installed-ZIP enable/disable check (8 of 8), GLB round trip.

## Not tested or not done

- Blender 4.2 LTS and later other than 5.3.1 (declared minimum 4.2.0 is untested).
- macOS and Linux.
- Visual check of the N-panel passed in Blender 5.3.1 (see README evidence image).
- No texture atlasing, no collision proxies, no engine formats beyond glTF/GLB.

## Known limits

- Duplicates with different vertex order are not merged.
- Objects with modifiers, animation, shape keys, hierarchy, library links, or shared mesh data are skipped.
- Shared mesh data in the copies means editing one copy in edit mode edits all copies that share it.
- Budget profiles are example defaults.
