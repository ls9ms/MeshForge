"""Regression: LODs keep per-face material assignments and object-linked slot materials.

Run inside Blender (headless). Last log line is END_OK or FAILED.
blender -b --factory-startup --python tests/bl/lod_material_regression.py -- <outdir> <log>
Nothing is installed into user preferences. Source objects are checked unchanged.
"""
import os
import sys
import traceback

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUTDIR, LOG = ARGS[0], ARGS[1]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.makedirs(OUTDIR, exist_ok=True)
_fh = open(LOG, "w", encoding="utf-8", buffering=1)
fails: list[str] = []


def log(msg):
    _fh.write(str(msg) + "\n")


def check(cond, label):
    log(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails.append(label)


def material_histogram(obj):
    counts = {}
    for p in obj.data.polygons:
        counts[p.material_index] = counts.get(p.material_index, 0) + 1
    return counts


def main():
    import bpy
    sys.path.insert(0, REPO)
    import meshforge  # noqa: F401
    from meshforge.bl import lod, scan
    from meshforge.core.lod import plan_lods

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = [bpy.data.materials.new(f"Band{i}") for i in range(3)]

    # Sphere with three material bands assigned per face by height (object-level slots).
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, location=(0, 0, 0))
    multi = bpy.context.active_object
    multi.name = "Multi_Sphere"
    multi.data.name = "Multi_Sphere_mesh"
    for m in mats:
        multi.data.materials.append(m)
    for p in multi.data.polygons:
        z = p.center.z
        p.material_index = 0 if z < -0.4 else (1 if z < 0.4 else 2)

    # Object with an OBJECT-linked slot: object-level material, mesh slot left empty.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(4, 0, 0))
    linked = bpy.context.active_object
    linked.name = "Linked_Sphere"
    linked.data.name = "Linked_Sphere_mesh"
    linked.data.materials.append(None)
    linked.material_slots[0].link = "OBJECT"
    linked.material_slots[0].material = mats[1]

    src_hist = {n: material_histogram(o) for n, o in (("Multi_Sphere", multi), ("Linked_Sphere", linked))}
    src_tris = {n: len(o.data.polygons) for n, o in (("Multi_Sphere", multi), ("Linked_Sphere", linked))}
    src_mat_names = {n: [s.material.name if s.material else None for s in o.material_slots]
                     for n, o in (("Multi_Sphere", multi), ("Linked_Sphere", linked))}

    objects = scan.scan_objects(bpy.context)
    plan = plan_lods(objects)
    check(len(plan.items) > 0, "plan has LOD items")
    results = lod.create_lods(bpy.context, plan, lod.current_signature(bpy.context))
    check(len(results) == len(plan.items), "every planned LOD created")

    for name in ("Multi_Sphere", "Linked_Sphere"):
        for label in ("LOD1", "LOD2", "LOD3"):
            obj = bpy.data.objects.get(f"{name}_{label}")
            check(obj is not None, f"{obj and obj.name or name + '_' + label} exists")
            if obj is None:
                continue
            hist = material_histogram(obj)
            check(set(hist) <= {0, 1, 2} and len(hist) >= 1, f"{obj.name} face material indices valid")
            if name == "Multi_Sphere":
                check(len(hist) == 3 and all(v > 0 for v in hist.values()),
                      f"{obj.name} keeps all three material bands: {sorted(hist.items())}")
            lod_mat_names = [s.material.name if s.material else None for s in obj.material_slots]
            check(lod_mat_names == src_mat_names[name], f"{obj.name} slot materials match source")
            if name == "Linked_Sphere":
                check(obj.material_slots[0].link == "OBJECT", f"{obj.name} keeps OBJECT link")
                check(obj.material_slots[0].material is mats[1], f"{obj.name} object-level material kept")

    # Source objects untouched.
    for name, o in (("Multi_Sphere", multi), ("Linked_Sphere", linked)):
        check(len(o.data.polygons) == src_tris[name], f"{name} source triangle count unchanged")
        check(material_histogram(o) == src_hist[name], f"{name} source face materials unchanged")


try:
    main()
except Exception:
    log("EXC " + traceback.format_exc())
    fails.append("exception")
log("END_OK" if not fails else "FAILED " + "; ".join(fails))
_fh.close()
