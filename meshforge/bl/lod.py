"""LOD creation (bpy). Verified headless in Blender 5.3.1 via tests/bl/lod_export_roundtrip.py.

Each LOD is a NEW mesh datablock decimated on a temporary copy. Source meshes
are never modified. Results report ACTUAL triangle counts, not the target.
"""
from __future__ import annotations

import bpy

from ..core.lod import LodPlan
from ..core.metrics import triangles_from_face_sizes
from ..core.plan import plan_signature
from .operations import StalePlanError

COLLECTION = "MeshForge_LODs"
_TMP_NAME = "_meshforge_lod_tmp"


def create_lods(context, plan: LodPlan, current_signature: str) -> list[dict]:
    if plan.signature != current_signature:
        raise StalePlanError("scene changed since analysis; re-run Analyze")
    if not plan.items:
        return []
    if COLLECTION in bpy.data.collections:
        raise RuntimeError(f"collection '{COLLECTION}' already exists; remove it first")
    for item in plan.items:
        if item.lod_name in bpy.data.objects:
            raise RuntimeError(f"object name already in use: {item.lod_name}")

    coll = bpy.data.collections.new(COLLECTION)
    context.scene.collection.children.link(coll)
    created_objs: list = []
    created_meshes: list = []
    results: list[dict] = []
    try:
        for item in plan.items:
            src = bpy.data.objects.get(item.source)
            if src is None or src.type != "MESH":
                raise RuntimeError(f"source object '{item.source}' missing")

            tmp_mesh = src.data.copy()
            tmp_obj = bpy.data.objects.new(_TMP_NAME, tmp_mesh)
            context.scene.collection.objects.link(tmp_obj)
            try:
                mod = tmp_obj.modifiers.new("MF_Decimate", "DECIMATE")
                mod.decimate_type = "COLLAPSE"
                mod.ratio = item.ratio
                mod.use_collapse_triangulate = True
                context.view_layer.update()
                depsgraph = context.evaluated_depsgraph_get()
                lod_mesh = bpy.data.meshes.new_from_object(tmp_obj.evaluated_get(depsgraph))
            finally:
                bpy.data.objects.remove(tmp_obj, do_unlink=True)
                bpy.data.meshes.remove(tmp_mesh)

            lod_mesh.name = item.lod_name
            created_meshes.append(lod_mesh)
            # new_from_object already carries materials; reset to the source list exactly.
            lod_mesh.materials.clear()
            for mat in src.data.materials:
                lod_mesh.materials.append(mat)
            lod_obj = bpy.data.objects.new(item.lod_name, lod_mesh)
            lod_obj.matrix_world = src.matrix_world.copy()
            coll.objects.link(lod_obj)
            lod_obj.select_set(False)  # after linking: only linked objects have a selection state
            created_objs.append(lod_obj)

            actual = triangles_from_face_sizes(p.loop_total for p in lod_mesh.polygons)
            results.append({
                "object": lod_obj.name,
                "source": item.source,
                "ratio": item.ratio,
                "source_tris": item.source_tris,
                "target_tris": item.target_tris,
                "actual_tris": actual,
            })
        return results
    except Exception:
        for obj in created_objs:
            bpy.data.objects.remove(obj, do_unlink=True)
        for mesh in created_meshes:
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
        if coll.name in bpy.data.collections:
            bpy.data.collections.remove(coll)
        raise


def current_signature(context) -> str:
    from .scan import scan_objects
    return plan_signature(scan_objects(context))
