"""Fair comparison: native Blender instancing vs MeshForge optimized copies vs MeshForge LODs.

Run inside Blender, headless, one scenario per process, on a quiet machine:
  blender -b --factory-startup --python tests/bl/benchmark_compare.py -- <scenario> <count> <outdir>

Scenarios (all built from the same seeded generator, no downloads):
  dense_sphere   : one UV sphere, very high triangle count
  hard_surface   : subdivided cube with three material bands, multi-material
  linked_slots   : object-linked material slots
Variants per scenario:
  independent    : <count> objects, each with its own mesh copy (the baseline users criticised)
  instanced      : <count> objects sharing ONE mesh datablock (native instancing / linking)
  optimized      : independent meshes after MeshForge "Create Optimized Copy" link plan
  lod            : MeshForge LOD1-3 of the source (one per source, not per instance)

Reported, never estimated: per-object triangles measured in isolation, unique mesh
datablocks, total unique triangles, and wall time of each MeshForge step. No FPS or render
claims are made here. Output: <outdir>/<scenario>_<count>.json (plus a log). Nothing is installed.
"""
import json
import os
import random
import sys
import time

ARGS = sys.argv[sys.argv.index("--") + 1:]
SCENARIO, COUNT, OUTDIR = ARGS[0], int(ARGS[1]), ARGS[2]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.makedirs(OUTDIR, exist_ok=True)
SEED = 20260101
random.seed(SEED)


def tris(me):
    return sum(max(p.loop_total - 2, 0) for p in me.polygons)


def build_source(bpy, scenario):
    """Return one source mesh datablock (seeded, deterministic)."""
    if scenario == "dense_sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128)
    elif scenario == "hard_surface":
        bpy.ops.mesh.primitive_cube_add()
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.subdivide(number_cuts=20)
        bpy.ops.object.mode_set(mode="OBJECT")
        for i in range(3):
            bpy.context.active_object.data.materials.append(bpy.data.materials.new(f"Band{i}"))
        for p in bpy.context.active_object.data.polygons:
            z = p.center.z
            p.material_index = 0 if z < -0.33 else (1 if z < 0.33 else 2)
    elif scenario == "linked_slots":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64)
        obj = bpy.context.active_object
        obj.data.materials.append(None)
        obj.material_slots[0].link = "OBJECT"
        obj.material_slots[0].material = bpy.data.materials.new("ObjectLevel")
    else:
        raise SystemExit(f"unknown scenario {scenario}")
    obj = bpy.context.active_object
    obj.name = "Source"
    return obj


def variant_stats(bpy, objs):
    meshes = {o.data.name: o.data for o in objs if o.type == "MESH"}
    per_obj = {o.name: tris(o.data) for o in objs if o.type == "MESH"}
    return {
        "objects": len(objs),
        "unique_mesh_datablocks": len(meshes),
        "unique_triangles": sum(tris(m) for m in meshes.values()),
        "triangles_per_object_min": min(per_obj.values()) if per_obj else 0,
        "triangles_per_object_max": max(per_obj.values()) if per_obj else 0,
    }


def main():
    import bpy
    sys.path.insert(0, REPO)
    import meshforge  # noqa: F401
    from meshforge.bl import lod, scan
    from meshforge.core.lod import plan_lods
    from meshforge.core.plan import build_link_plan
    from meshforge.bl.operations import apply_link_plan

    bpy.ops.wm.read_factory_settings(use_empty=True)
    report = {"scenario": SCENARIO, "count": COUNT, "seed": SEED, "variants": {}, "timings_s": {}}
    src = build_source(bpy, SCENARIO)
    src_mesh = src.data
    report["source_triangles"] = tris(src_mesh)

    def spawn(name, mesh, i):
        o = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(o)
        o.location = ((i % 20) * 2.5, (i // 20) * 2.5, 0.0)
        return o

    # independent: each object its own mesh copy
    indep = []
    for i in range(COUNT):
        indep.append(spawn(f"Ind_{i:03d}", src_mesh.copy(), i))
    report["variants"]["independent"] = variant_stats(bpy, indep)

    # instanced: every object shares one mesh datablock
    for o in indep:
        bpy.data.objects.remove(o, do_unlink=True)
    shared = []
    for i in range(COUNT):
        shared.append(spawn(f"Inst_{i:03d}", src_mesh, i))
    report["variants"]["instanced"] = variant_stats(bpy, shared)
    for o in shared:
        bpy.data.objects.remove(o, do_unlink=True)

    # optimized: MeshForge "Create Optimized Copy" actually applied to the independent copies.
    # Output lives in MeshForge_Optimized; originals stay in place and are not counted here.
    indep = [spawn(f"Ind_{i:03d}", src_mesh.copy(), i) for i in range(COUNT)]
    t0 = time.time()
    metrics = scan.scan_objects(bpy.context)
    plan = build_link_plan(metrics)
    report["timings_s"]["scan"] = round(time.time() - t0, 3)
    report["link_plan_ops"] = len(plan.operations)
    t0 = time.time()
    result = apply_link_plan(bpy.context, plan, lod.current_signature(bpy.context))
    report["timings_s"]["apply_optimized"] = round(time.time() - t0, 3)
    report["apply_result"] = result
    out = bpy.data.collections.get("MeshForge_Optimized")
    out_objs = [o for o in out.objects if o.type == "MESH"] if out else []
    report["variants"]["optimized"] = variant_stats(bpy, out_objs)
    for o in out_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    for o in indep:
        bpy.data.objects.remove(o, do_unlink=True)

    # lod: LODs of the single source (shared meshes get no LODs by design)
    t0 = time.time()
    lod_plan = plan_lods(scan.scan_objects(bpy.context))
    lods = lod.create_lods(bpy.context, lod_plan, lod.current_signature(bpy.context)) if lod_plan.items else []
    report["timings_s"]["create_lods"] = round(time.time() - t0, 3)
    report["variants"]["lod"] = [{"object": r["object"], "actual_tris": r["actual_tris"],
                                  "target_tris": r["target_tris"]} for r in lods]

    with open(os.path.join(OUTDIR, f"{SCENARIO}_{COUNT}.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print("BENCH_DONE", SCENARIO, COUNT)


main()
