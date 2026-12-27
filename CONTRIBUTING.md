# Contributing to MeshForge

Thanks for helping. This project is early and changes quickly.

## Setup

- Python 3.12+ for the pure core and unit tests.
- Blender 5.3.1 for integration tests (the tests locate the launcher from `tests/bl/*`, see below).

## Run the tests

```powershell
python -m unittest discover -s tests -v
```

Blender integration (headless, one job at a time):

```powershell
blender -b --factory-startup --python tests/bl/run_bl_tests.py -- dist\logs\suite.log
```

Check the last line of the log: `END_OK` or `FAILED`. The Blender launcher prints nothing on Windows Store installs, so the log is the only result.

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

By contributing you agree your change is licensed the same way as the project (see `docs/LICENSE_PROPOSAL.md`; the final license is not yet applied).
