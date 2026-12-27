# 0.1 beta release checklist

Status is as of the local release candidate. Items marked **owner** need the owner's decision.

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
- [ ] **Owner:** choose the final release destination. Nothing has been pushed, published, or uploaded.
- [ ] **Owner:** confirm the copyright holder name ("MeshForge contributors" is the current placeholder).
