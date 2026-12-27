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
- [ ] N-panel visual check: pending. Automated sidebar clicks did not switch to the MeshForge tab.
- [ ] Blender 4.2 LTS and other versions: untested.
- [ ] macOS and Linux: untested.
- [x] History and secrets audit: no personal paths, owner email, or Elemental Arsenal references in tracked files, untracked files, or full git history diffs; author identity is generic.
- [ ] **Owner:** choose the final release destination. Nothing has been pushed, published, or uploaded.
- [ ] **Owner:** confirm the copyright holder name ("MeshForge contributors" is the current placeholder).
