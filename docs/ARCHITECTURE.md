# Architecture

```
meshforge/
  __init__.py           extension entry point (register/unregister; no top-level bpy import)
  blender_manifest.toml extension manifest (Blender 4.2+ schema 1.0.0)
  core/                 pure Python, no bpy; unit-tested outside Blender
    budget.py           BudgetProfile records (editable example defaults)
    metrics.py          ObjectMetrics, ImageInfo, triangle and texture math, summaries
    fingerprint.py      quantized mesh hashes (exact match only)
    rules.py            findings MF001–MF008 with evidence and severity
    plan.py             link plans and plan signatures for stale-plan detection
    lod.py              LOD plans (targets only; actual counts come from Blender)
    export_check.py     export validation (EX001–EX005), errors block export
    report.py           JSON / CSV / HTML generation with escaping
  bl/                   Blender layer (bpy); verified headless and in isolated GUI
    scan.py             read-only scan: bulk mesh reads, cached per mesh, depsgraph only when needed
    operations.py       link plan apply into MeshForge_Optimized, with rollback
    lod.py              decimated copies in MeshForge_LODs, with rollback
    export.py           validation gate, GLB export through the built-in glTF exporter, manifest
    report.py           report writer
    ui.py               N-panel and operators; results cached as plain Python records only
tests/
  test_core.py, test_report.py      unit tests (python -m unittest discover -s tests)
  bl/run_bl_tests.py                integration suite inside Blender (headless)
  bl/lod_export_roundtrip.py        export in one process, reimport in a second
  bl/check_installed_zip.py         enable/disable/re-enable an installed ZIP in an isolated config
  bl/benchmark.py, profile_scan.py  synthetic scene timing and profiling
  ui/screenshot_panel.py            GUI capture harness (see README visual status)
tools/build_release.py              official `extension build` + `extension validate`, SHA-256
```

## Principles

- Analyze never writes scene data. Every change goes to a new collection.
- Plans carry a signature of the scene they were built from. Apply refuses stale plans.
- Every apply creates its output inside one try block and removes partial output on failure.
- No bpy datablocks or evaluated meshes are kept between operator calls.
- No network access, no telemetry, no required services.
