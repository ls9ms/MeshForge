# Contributing to MeshForge

Thanks for helping. This project is early and changes quickly.

## Setup

- Python 3.12+ for the pure core and unit tests.
- Official Blender portable builds for integration tests: 4.2 LTS and 5.3.1 are verified. Download them from blender.org and check the published SHA-256 before use. Keep them outside any folder you use for your own Blender.

## Run the tests

```powershell
python -m unittest discover -s tests -v
```

Blender checks, one Blender at a time, in isolated settings (no changes to your own Blender profile):

```powershell
python tools/run_blender_checks.py "<path-to-blender.exe>" <name> --zip dist\release\meshforge-1.0.0.zip
```

This runs the integration suite, the GLB round trip, and (with `--zip`) installs the ZIP into a fresh config, runs the installed-package check, and removes it. Logs go to `dist/checks/<name>/`. The GUI undo check needs a display and runs separately: `tests/bl/undo_check.py`.

Release ZIP (uses Blender's own builder and validator, and includes `LICENSE`):

```powershell
python tools/build_release.py "<path-to-blender.exe>"
```

Check the last line of each log: `END_OK` or `FAILED`. The Blender Store launcher prints nothing, so logs are the only result.

## Rules for changes

- Keep `meshforge.core` free of `bpy` imports.
- Any operator that writes data must create new data, handle failure with rollback, and have an integration test.
- Do not claim support for a feature that has no test. Update the README status table with every change.
- Keep rule IDs stable. Add new IDs rather than renumbering.
- No new dependencies without checking their license and reporting it in `docs/LICENSE_PROPOSAL.md`.

## Pull requests

- One logical change per PR. Describe what was verified and how.
- Include the test output you ran. Do not mark a check passed unless it was run.
- Commit messages: imperative subject, body with the verification summary.

By contributing you agree your change is licensed the same way as the project (GPL-3.0-or-later, see `LICENSE`).
