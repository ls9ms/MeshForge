"""Synthetic demo measurement: 200 objects, before/after Create Optimized Copy and Create LODs.

Run from the repository root with an official Blender 4.2 LTS (or later) binary, headless.
Write the log outside the repository so the tracked baseline is not overwritten:

    blender -b --factory-startup --python-exit-code 1 --python docs/demo/measure_demo.py -- <log-file-outside-repo>

Without a log path the script writes to the system temp folder. The scene is built in code (UV
spheres, no external assets). Every metric is asserted against the expected values below; any
mismatch, exception, or failure to write the log exits with code 1. Geometry counts only: no frame
rate, GPU, or engine measurement.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COUNT = 200
SHAPES = 10

# Expected values (from docs/demo/measured_run_log.txt). Every metric is asserted.
EXPECTED = {
    "scene_objects": 200,
    "mesh_datablocks_used_by_objects": 105,
    "triangles_total": 44800,
    "evaluated_tris_summary": 44800,
    "unique_meshes_summary": 105,
    "eligible_objects": 100,
    "group_sizes": [20, 20, 20, 20, 20],
    "created": 100,
    "relinked": 95,
    "output_objects": 100,
    "output_mesh_datablocks": 5,
    "output_triangles_summed_per_object": 22400,
    "originals_triangles_after": 44800,
    "lod_objects": 300,
    "lod_results": 300,
    "lod_triangles_by_level": {"LOD1": 11200, "LOD2": 5600, "LOD3": 2200},
    "lod_triangles_total": 19000,
    "skipped_sources": 100,
}

_argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
LOG = _argv[0] if _argv else os.path.join(tempfile.gettempdir(), "meshforge_demo_log.txt")
_lines = []


def emit(line):
    _lines.append(line)
    print(line, flush=True)


def finish(code):
    """Write the log and exit. A log that cannot be written is a failure (exit 1)."""
    try:
        with open(LOG, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(_lines) + "\n")
    except OSError as exc:
        print(f"FAILED could not write log: {type(exc).__name__}", file=sys.stderr, flush=True)
        code = 1
    sys.stdout.flush()
    os._exit(code)


def build_scene(bpy):
    import bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = bpy.data.materials.new("Demo")
    shapes = []
    for k in range(SHAPES):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0 + 0.1 * k)
        mesh = bpy.data.meshes.new(f"shape_{k}")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        shapes.append(mesh)
    coll = bpy.context.scene.collection
    for i in range(COUNT):
        # Even objects get their own mesh copy; odd objects reuse a shape mesh (shared data).
        mesh = shapes[i % SHAPES].copy() if i % 2 == 0 else shapes[i % SHAPES]
        mesh.name = f"demo_mesh_{i}"
        obj = bpy.data.objects.new(f"demo_{i:03d}", mesh)
        obj.location = ((i % 20) * 2.5, (i // 20) * 2.5, 0.0)
        coll.objects.link(obj)
    bpy.context.view_layer.update()


def tris_of(objs):
    return sum(len(o.data.loop_triangles) for o in objs if o.type == "MESH")


def main():
    import bpy
    sys.path.insert(0, REPO)
    from meshforge.bl import operations, scan
    from meshforge.bl.lod import create_lods, current_signature as lod_sig
    from meshforge.core.lod import plan_lods
    from meshforge.core.metrics import summarize
    from meshforge.core.plan import build_link_plan, plan_signature

    build_scene(bpy)
    scene_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    before = {
        "scene_objects": len(scene_objs),
        "mesh_datablocks_used_by_objects": len({o.data.as_pointer() for o in scene_objs}),
        "triangles_total": tris_of(scene_objs),
    }
    objs = scan.scan_objects(bpy.context)
    summary = summarize(objs, scan.scan_images())
    before["evaluated_tris_summary"] = summary.evaluated_tris_total
    before["unique_meshes_summary"] = summary.unique_meshes
    emit("BEFORE " + json.dumps(before, sort_keys=True))

    plan = build_link_plan(objs)
    groups = [len(o.relink) + 1 for o in plan.operations]
    eligible = sum(1 for o in objs if o.eligible)
    emit("PLAN " + json.dumps({"eligible_objects": eligible, "group_sizes": groups}, sort_keys=True))
    if eligible != 100 or groups != [20] * 5:
        raise RuntimeError(f"unexpected plan: eligible={eligible} groups={groups}")

    res = operations.apply_link_plan(bpy.context, plan, plan_signature(objs))
    out = bpy.data.collections[operations.OUTPUT_COLLECTION]
    out_objs = [o for o in out.objects if o.type == "MESH"]
    apply_stats = {
        "output_objects": len(out_objs),
        "output_mesh_datablocks": len({o.data.as_pointer() for o in out_objs}),
        "output_triangles_summed_per_object": tris_of(out_objs),
        "created": res.get("created"),
        "relinked": res.get("relinked"),
        "originals_triangles_after": tris_of(scene_objs),
    }
    emit("APPLY " + json.dumps(apply_stats, sort_keys=True))

    build_scene(bpy)
    objs_l = scan.scan_objects(bpy.context)
    lod_plan = plan_lods(objs_l)
    lod_results = create_lods(bpy.context, lod_plan, lod_sig(bpy.context))
    lod_coll = bpy.data.collections.get("MeshForge_LODs")
    lod_objs = [o for o in lod_coll.objects if o.type == "MESH"] if lod_coll else []
    by_level = {}
    for o in lod_objs:
        level = o.name.rsplit("_", 1)[-1]
        by_level[level] = by_level.get(level, 0) + len(o.data.loop_triangles)
    lod_stats = {
        "lod_objects": len(lod_objs),
        "lod_results": len(lod_results),
        "lod_triangles_by_level": dict(sorted(by_level.items())),
        "lod_triangles_total": tris_of(lod_objs),
        "skipped_sources": len(lod_plan.skipped) if hasattr(lod_plan, "skipped") else None,
    }
    emit("LOD " + json.dumps(lod_stats, sort_keys=True))

    observed = {}
    observed.update(before)
    observed["eligible_objects"] = eligible
    observed["group_sizes"] = groups
    observed.update(apply_stats)
    observed.update(lod_stats)
    # Every expected key must be present and equal; a missing metric is a failure.
    bad = {}
    for key, want in EXPECTED.items():
        got = observed.get(key, "<missing>")
        if got != want:
            bad[key] = {"expected": want, "got": got}
    if bad:
        raise RuntimeError("metric mismatch: " + json.dumps(bad, sort_keys=True))
    emit("END_OK")


if __name__ == "__main__":
    try:
        main()
        code = 0
    except SystemExit:
        raise
    except BaseException as exc:  # report and fail loudly; never exit 0 on error
        import traceback
        emit("FAILED " + type(exc).__name__)
        emit("".join(traceback.format_exception(exc)).replace(REPO, "<repo>"))
        code = 1
    finish(code)
