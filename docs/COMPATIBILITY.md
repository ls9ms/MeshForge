# Compatibility matrix (MeshForge 1.0.0 candidate)

This page records the 1.0.0 checks. For 1.0.2, see the [release notes](../RELEASE_NOTES.md).

Honest status. "Verified" means the listed checks were run on that exact Blender build on this
machine and passed. Anything not listed as verified is **untested**, and no support is claimed for it.

Machine: Windows 11 Pro 10.0.26300, AMD Ryzen 7 5800X (Zen 3), 32 GB RAM.

| Blender build | Source | Status | Checks run and passed |
|---|---|---|---|
| 4.2.23 LTS (Windows x64 portable) | mirror.blender.org, SHA-256 verified | **Verified** | integration 69/69; GUI undo (isolated); installed-ZIP 8/8; uninstall; GLB round trip; official `extension build` and `extension validate` (exit 0) |
| 5.3.1 (Windows Store build) | Microsoft Store | **Verified** | integration 69/69; GUI undo (isolated); installed-ZIP 8/8; GLB round trip; official `extension build` (same SHA-256 as 4.2 build) and `validate` (exit 0); N-panel visual check (see evidence) |
| 4.5.17 LTS (Windows x64 portable) | blender.org, SHA-256 verified | **Verified on GitHub CI only** | CI run 52172742236 (commit a7665322, `windows-latest`): every step passed (download and hash check, version check, official `extension build` and `validate`, headless checks, install, installed-package check, uninstall, archive). **On the test machine it does not start:** exit -1058471934 (0xC0E90002) on `--version`, no output. Not patched. |
| 5.2.5 LTS (Windows x64 portable) | blender.org, SHA-256 verified | **Verified on GitHub CI only** | CI run 52172742236: same steps, all passed. **On the test machine it does not start:** same exit code as 4.5.17. Not patched. |
| Any Blender below 4.2 | - | Not supported | Manifest declares `blender_version_min = "4.2.0"`. |
| Blender 4.2 / 4.5 / 5.2 on macOS or Linux | - | **Untested** | Pure-Python unit tests run on Linux and Windows in CI; macOS job was canceled (runner capacity), so it has not run. Blender checks are Windows only. |
| Blender 4.5 / 5.2 interactive GUI (undo, panel) | - | **Not verified** | CI runs headless checks only. GUI undo and panel checks were done on 4.2.23 and 5.3.1 only. |

Platforms: Windows 11 x64 is the only platform with Blender checks. macOS and Linux unit tests are not
verified for this release (Linux passed on CI; macOS was canceled).

### CI run 52172742236 (commit a7665322, GitHub Actions, read-only review)

| Job | Result |
|---|---|
| Blender 4.2.23 (Windows) | success, all steps |
| Blender 4.5.17 (Windows) | success, all steps |
| Blender 5.2.5 (Windows) | success, all steps |
| Unit tests, ubuntu-latest, Python 3.11 and 3.12 | success |
| Unit tests, windows-latest, Python 3.11 and 3.12 | success |
| Unit tests, macos-latest, Python 3.11 and 3.12 | **canceled** before any step (runner capacity) |

The run conclusion is `failure` only because the two macOS jobs were canceled. Artifacts uploaded (not expired):
`meshforge-checks-4.2.23` (240,309 bytes), `meshforge-checks-4.5.17` (240,162 bytes), `meshforge-checks-5.2.5` (240,407 bytes).
Contents and package checksums from CI were **not inspected here**: GitHub requires authentication to download
artifacts, and none was available to this session. The local 1.0.0 build is `fae46dcf…` (see checklist); the CI-built
ZIP hash must be read from the artifact before publishing.

## Measured performance (Blender 4.2.23, same machine)

Benchmark (`tests/bl/benchmark.py`), seconds, single run per step:

| Objects | Scan | Apply | Create LODs | Peak working set |
|---|---|---|---|---|
| 200 | 0.05 | 0.01 | 0.42 | 158 MB |
| 2,000 | 0.45 | 0.55 | 4.6 | 246 MB |
| 5,000 | 0.66 | 1.6 | 13.7 | 476 MB |
| 10,000 | 1.25 | 7.1 | 110.9 | 964 MB |

Create LODs grows faster than linearly: 2x objects took about 8x the time between 5,000 and 10,000.
A profile at 5,000 objects (15,000 LOD items) took 75 s; that run is not directly comparable to the benchmark row.
Cause not isolated. Two fixes were tried and reverted because they did not help (chunked decimation: 160 s; per-step timers showed cost spread across rename, material reset and linking).
Practical guidance: scenes above about 5,000 objects will spend minutes on Create LODs. Scan and Apply stay in seconds.

## What the checks cover

- Integration suite (`tests/bl/run_bl_tests.py`): scan, optimized copies, rollback on failure, stale-plan refusal, LOD creation, export validation, report writing, panel contract, repeated register cycles, hierarchy and animation skips, hidden flag, selection preservation, a 1500-object scene.
- GUI undo (`tests/bl/undo_check.py`): Apply and LOD restore scene, selection and data; analysis and export change nothing. Needs a display.
- Installed package (`tests/bl/check_installed_zip.py`): install, enable, operators, disable, re-enable.
- GLB round trip (`tests/bl/lod_export_roundtrip.py`): build and verify in separate processes.

## Not covered

- Engine imports (only Blender's own glTF importer is checked).
- Performance on hardware other than the test machine.
- Frame rate, GPU memory, and visual quality of decimated meshes beyond triangle counts and dimensions.
