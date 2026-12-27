# 0.1 beta release checklist

Status: published as a public GitHub pre-release. Items marked **owner** were decided by the owner.

- [x] License: GPL-3.0-or-later applied (`LICENSE`), manifest matches.
- [x] Manifest: id `meshforge`, version `0.1.0`, `blender_version_min` `4.2.0`, tagline 64 characters or fewer.
- [x] Unit tests pass (54).
- [x] Blender integration suite passes (54 of 54), headless.
- [x] Undo check passes for Apply and LOD (exact restore) and for non-mutating operators (isolated GUI).
- [x] Installed ZIP enable/disable/re-enable passes in an isolated config.
- [x] GLB export round trip passes (build and verify in separate processes).
- [x] ZIP includes `LICENSE` at its root; build refuses if `LICENSE` is missing.
- [x] N-panel visual check passed: a person opened the MeshForge tab in an isolated Blender 5.3.1 window with the installed ZIP and a 15-object fixture, and saw the populated panel (Desktop (example) profile; Objects 15, Unique meshes 14, Evaluated tris 51,640, MF004, link plan 1 group / 10 objects, 3 skipped; all four buttons visible). Evidence: docs/evidence/meshforge_panel_visual_check.png (cropped to the panel; no title bar or path). Automated clicks had failed earlier because the startup splash was in front; the splash was dismissed by hand.
- [ ] Blender's own `extension validate` command: exited 1 with no output in this environment; manifest checked with a TOML parser instead.
- [ ] Blender 4.2 LTS and other versions: untested.
- [ ] macOS and Linux: untested.
- [x] History and secrets audit: no personal paths, owner email, or Elemental Arsenal references in tracked files, untracked files, or full git history diffs; author identity is generic.
- [x] **Owner:** release destination chosen: public GitHub repository ls9ms/MeshForge, pre-release https://github.com/ls9ms/MeshForge/releases/tag/v0.1.0-beta.
- [x] Publication: repository created as Public; audited commit bc35f43 pushed to main; pre-release v0.1.0-beta published with meshforge-0.1.0.zip, SHA-256 4b398c39df5852faf6ab23b40ead3da71b1340c7c69911d0e2f19aa104ccea94 (matches the local build).
- [x] **Owner:** copyright holder kept as "MeshForge contributors".
