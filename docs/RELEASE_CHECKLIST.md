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

## 1.0.0 (stable candidate, local only; nothing published)

- [x] Version 1.0.0 in manifest and report generator; changelog entry.
- [x] Official package built with `tools/build_release.py` (4.2.23): three identical builds after the fixed-mtime change; current local SHA-256 `fae46dcfd5f9c39f0641d41a21ab3b5d70c6843aa64286b9396d8392b447fd36`. Earlier 5.3.1 checks were on the pre-pin build `372e019e…`; re-run 5.3.1 on the final ZIP before publishing (not done).
- [x] `extension validate` exit 0 on the 1.0.0 ZIP (4.2.23 locally; 4.2.23, 4.5.17 and 5.2.5 in CI run 52172742236).
- [ ] CI-built ZIP and `.sha256` from artifact `meshforge-checks-*`: not yet read (artifact download needs GitHub auth). Confirm its hash before publishing.
- [x] LICENSE included at the ZIP root; no `__pycache__` or `.pyc` entries.
- [x] Integration 69/69 on 4.2.23 and 5.3.1.
- [x] GUI undo check passes on 4.2.23 and 5.3.1 (isolated).
- [x] Installed ZIP: 8/8 on 4.2.23 and 5.3.1; uninstall verified on 4.2.23.
- [x] GLB round trip on 4.2.23 and 5.3.1.
- [x] Compatibility matrix written (docs/COMPATIBILITY.md) with verified and untested rows.
- [x] Blender 4.5.17 LTS and 5.2.5 LTS: all CI steps passed on GitHub (run 52172742236). **Still not verified on the test machine:** both exit at startup there (exit -1058471934). Not patched.
- [ ] macOS unit tests: canceled in CI (runner capacity), never ran. Linux and Windows unit tests passed.
- [ ] Linux: unit tests passed in CI; no Blender checks on Linux.
- [x] Fixtures are generated in code; no proprietary or external assets; tracked binary is only the cropped panel screenshot.
- [x] Accessibility review of the panel: every operator has a tooltip; findings carry severity as text.
- [ ] Owner: approve publishing the stable release (none done).
- [ ] Owner: approve CI runs on GitHub (see gate below).
- [ ] Owner: confirm the copyright holder name stays "MeshForge contributors".

### CI matrix (repaired, local only)

`.github/workflows/ci.yml`: one row per exact official build, each with its own mirror.blender.org URL and SHA-256 from the official checksum file: 4.2.23, 4.5.17, 5.2.5 (Windows x64 ZIP). Per row: verified download (before extraction), `blender --version` must report the exact version (startup failure, timeout and version mismatch are logged distinctly; `tools/verify_blender_build.py`), official `extension build` and `validate`, headless checks, install, installed-package check, uninstall. Logs and the package are archived; Blender binaries are not. Local evidence: the 4.2.23 row ran end to end; 4.5.17 and 5.2.5 fail at version check with exit 0xC0E90002 on this machine, as before. Whether GitHub runners start those builds is unknown until CI runs.

### Gate status (after CI run 52172742236, commit a7665322)

Done: CI on GitHub for the three Blender rows (all steps passed) and Linux/Windows unit tests.

Still open. Each item needs an explicit owner yes.

1. **macOS unit tests (optional before stable):** the two macOS jobs were canceled (runner capacity) and have never run. They cover pure Python only, not Blender. Rerunning needs a new workflow run (a push or a manual dispatch); a rerun is not required for the Windows Blender result but is needed to claim macOS unit tests pass.
2. **Read the CI-built ZIP and `.sha256`** from artifact `meshforge-checks-4.2.23` (or the others). Needs a GitHub-authenticated download; confirm the SHA-256 matches the candidate before publishing.
3. **Publish** the 1.0.0 ZIP as a GitHub release (not a pre-release). Requires the SHA-256 of the exact published asset to match the verified ZIP.
