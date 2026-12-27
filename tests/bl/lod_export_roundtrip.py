"""Headless LOD + GLB export round trip. Run inside Blender, two separate processes.

  build : make synthetic scene, LODs, validation gate, GLB export + manifest
  verify: fresh Blender, import the GLB, compare against the manifest

blender-launcher.exe -b --factory-startup --python tests/bl/lod_export_roundtrip.py -- <mode> <outdir> <log>
Last log line is END_OK or FAILED. Nothing is installed into user preferences.
"""
import json
import os
import sys
import traceback

ARGS = sys.argv[sys.argv.index("--") + 1:]
MODE, OUTDIR, LOG = ARGS[0], ARGS[1], ARGS[2]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GLB = os.path.join(OUTDIR, "meshforge_lods.glb")
MANIFEST = GLB + ".manifest.json"

_fh = open(LOG, "w", encoding="utf-8", buffering=1)
fails: list[str] = []


def log(msg):
    _fh.write(str(msg) + "\n")


def check(cond, label):
    log(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails.append(label)


def build():
    import addon_utils
    import bpy
    sys.path.insert(0, REPO)
    import meshforge  # noqa: F401
    from meshforge.bl import export, lod, operations, scan
    from meshforge.core.budget import get_profile
    from meshforge.core.export_check import validate_export, blocking
    from meshforge.core.lod import plan_lods
    from meshforge.core.plan import plan_signature

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("io_scene_gltf2", default_set=False, persistent=False)
    log(f"BPY_VERSION {bpy.app.version_string}")
    export.ensure_gltf()
    check(hasattr(bpy.ops.export_scene, "gltf"), "glTF exporter available")

    mat = bpy.data.materials.new("Stone")
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, location=(5, 0, 0))
    sphere = bpy.context.active_object
    sphere.name = "Rock_Sphere"
    sphere.data.name = "Rock_Sphere_mesh"
    sphere.data.materials.append(mat)
    sphere.scale = (2.0, 2.0, 2.0)
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0))
    small = bpy.context.active_object
    small.name = "Crate_Small"
    small.data.materials.append(mat)
    bpy.ops.mesh.primitive_cube_add(location=(-5, 0, 0))
    mod = bpy.context.active_object
    mod.name = "Modded"
    mod.modifiers.new("Bevel", "BEVEL")
    bpy.context.view_layer.update()

    objs = scan.scan_objects(bpy.context)
    before = {o.name: o.source_tris for o in objs}
    sphere_mesh_name = bpy.data.objects["Rock_Sphere"].data.name
    sphere_location = tuple(bpy.data.objects["Rock_Sphere"].matrix_world.translation)
    plan = plan_lods(objs, min_source_tris=200)
    log(f"PLAN items={len(plan.items)} skipped={plan.skipped}")
    check(len(plan.items) == 3, "3 LOD levels planned for the sphere")
    check(any("Crate_Small" in s for s in plan.skipped), "small cube skipped (under 200 tris)")
    check(any("Modded" in s and "modifier" in s for s in plan.skipped), "modified object skipped")

    # stale signature refused, and nothing created
    try:
        lod.create_lods(bpy.context, plan, "stale")
        check(False, "stale LOD plan must raise")
    except operations.StalePlanError:
        check(True, "stale LOD plan raises StalePlanError")
    check(bpy.data.collections.get(lod.COLLECTION) is None, "stale plan creates no LOD collection")

    results = lod.create_lods(bpy.context, plan, plan_signature(objs))
    for r in results:
        log(f"LOD {r}")
    check(len(results) == 3, "3 LOD objects created")
    actual = [r["actual_tris"] for r in results]
    check(all(a > 0 for a in actual), "all LODs have triangles")
    check(actual[0] > actual[1] > actual[2], "LOD triangle counts decrease LOD1 > LOD2 > LOD3")
    check(all(r["actual_tris"] < before["Rock_Sphere"] for r in results), "every LOD below source")
    check(bpy.data.objects["Rock_Sphere"].data.name == sphere_mesh_name, "source mesh name unchanged")
    after = {o.name: o.source_tris for o in scan.scan_objects(bpy.context) if o.name in before}
    check(after["Rock_Sphere"] == before["Rock_Sphere"], "source triangle count unchanged")
    lod1 = bpy.data.objects["Rock_Sphere_LOD1"]
    check(tuple(lod1.matrix_world.translation) == sphere_location, "LOD keeps world location")
    check([m.name for m in lod1.data.materials if m] == ["Stone"], "LOD keeps material")
    check(lod1.data.name != sphere_mesh_name, "LOD has its own mesh datablock")

    # validation gate: negative scale blocks export
    lod1.scale.x = -1.0
    lod_objs = scan.scan_objects(bpy.context)
    issues = validate_export([o for o in lod_objs if o.name.startswith("Rock_Sphere_LOD")], get_profile("desktop"))
    check(any(i.rule_id == "EX001" for i in issues), "negative scale flagged EX001")
    check(len(blocking(issues)) >= 1, "negative scale is blocking")
    try:
        export.export_checked(bpy.context, ["Rock_Sphere_LOD1"], os.path.join(OUTDIR, "blocked.glb"), "desktop")
        check(False, "export must be blocked for negative scale")
    except export.ExportBlocked:
        check(True, "export blocked for negative scale")
    check(not os.path.exists(os.path.join(OUTDIR, "blocked.glb")), "blocked export wrote no file")
    lod1.scale.x = 2.0

    names = [r["object"] for r in results]
    manifest = export.export_checked(bpy.context, names, GLB, "desktop")
    check(os.path.exists(GLB) and os.path.getsize(GLB) > 0, "GLB file written")
    check(os.path.exists(MANIFEST), "manifest written")
    check(len(manifest["objects"]) == 3, "manifest has 3 objects")
    log(f"EXPORTED {GLB} bytes={os.path.getsize(GLB)}")


def verify():
    import addon_utils
    import bpy
    sys.path.insert(0, REPO)
    from meshforge.bl import export
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("io_scene_gltf2", default_set=False, persistent=False)
    export.ensure_gltf()
    manifest = json.load(open(MANIFEST, encoding="utf-8"))
    bpy.ops.import_scene.gltf(filepath=GLB)
    imported = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
    log(f"IMPORTED {sorted(imported)}")
    expected = sorted(r["name"] for r in manifest["objects"])
    check(sorted(imported) == expected, f"GLB contains exactly the manifest objects {expected}")
    for rec in manifest["objects"]:
        obj = imported.get(rec["name"])
        check(obj is not None, f"reimported {rec['name']}")
        if obj is None:
            continue
        got = export.describe(obj)
        check(got["triangles"] == rec["triangles"],
              f"{rec['name']} triangles {got['triangles']} == {rec['triangles']}")
        check(all(abs(a - b) < 1e-4 for a, b in zip(got["dimensions"], rec["dimensions"])),
              f"{rec['name']} dimensions match")
        check(all(abs(a - b) < 1e-4 for a, b in zip(got["location"], rec["location"])),
              f"{rec['name']} world location matches")
        check(got["materials"] == rec["materials"], f"{rec['name']} materials match {got['materials']}")


try:
    if MODE == "build":
        build()
    elif MODE == "verify":
        verify()
    else:
        fails.append("unknown mode")
except Exception:
    fails.append("bootstrap")
    log("BOOTSTRAP ERROR\n" + traceback.format_exc())

log(f"SUMMARY mode={MODE} failures={len(fails)} {fails}")
log("END_OK" if not fails else "FAILED")
_fh.close()
os._exit(0 if not fails else 1)
