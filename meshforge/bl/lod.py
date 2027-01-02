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
_TMP_COLL = "_meshforge_lod_tmp_coll"


def create_lods(context, plan: LodPlan, current_signature: str) -> list[dict]:
    if plan.signature != current_signature:
        raise StalePlanError("scene changed since analysis; re-run Analyze")
    if not plan.items:
        return []
    if COLLECTION in bpy.data.collections:
        raise RuntimeError(f"collection '{COLLECTION}' already exists; remove it first")
    existing_names = set(bpy.data.objects.keys())
    for item in plan.items:
        if item.lod_name in existing_names:
            raise RuntimeError(f"object name already in use: {item.lod_name}")

    coll = bpy.data.collections.new(COLLECTION)
    context.scene.collection.children.link(coll)
    created_objs: list = []
    created_meshes: list = []
    results: list[dict] = []
    # One scene evaluation for all items (not one per item): evaluating the whole scene per
    # LOD made creation scale with objects x scene size.
    tmp_coll = bpy.data.collections.new(_TMP_COLL)
    context.scene.collection.children.link(tmp_coll)
    tmp_items: list = []
    try:
        for item in plan.items:
            src = bpy.data.objects.get(item.source)
            if src is None or src.type != "MESH":
                raise RuntimeError(f"source object '{item.source}' missing")
            tmp_mesh = src.data.copy()
            tmp_obj = bpy.data.objects.new(f"{_TMP_NAME}_{len(tmp_items)}", tmp_mesh)
            tmp_coll.objects.link(tmp_obj)
            mod = tmp_obj.modifiers.new("MF_Decimate", "DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.ratio = item.ratio
            mod.use_collapse_triangulate = True
            tmp_items.append((item, src, tmp_obj, tmp_mesh))

        context.view_layer.update()
        depsgraph = context.evaluated_depsgraph_get()
        evaluated = [(item, src, tmp_obj.evaluated_get(depsgraph)) for item, src, tmp_obj, _ in tmp_items]
        lod_meshes = [(item, src, bpy.data.meshes.new_from_object(ev)) for item, src, ev in evaluated]
        # batch_remove: one removal per datablock is super-linear in scene size (measured).
        bpy.data.batch_remove([t[2] for t in tmp_items])
        bpy.data.batch_remove([t[3] for t in tmp_items])
        tmp_items = []
        context.scene.collection.children.unlink(tmp_coll)
        bpy.data.collections.remove(tmp_coll)
        for item, src, lod_mesh in lod_meshes:
                lod_mesh.name = item.lod_name
                created_meshes.append(lod_mesh)
                # new_from_object already carries the mesh-level slot list. Do NOT clear it:
                # clearing can reset per-face material_index to slot 0 (fixed in 1.0.2).
                if len(lod_mesh.materials) != len(src.data.materials):
                    raise RuntimeError(f"LOD material slots differ from source: {item.source}")
                n_slots = len(lod_mesh.materials)
                for poly in lod_mesh.polygons:
                    if poly.material_index >= n_slots:
                        poly.material_index = 0
                lod_obj = bpy.data.objects.new(item.lod_name, lod_mesh)
                lod_obj.matrix_world = src.matrix_world.copy()
                coll.objects.link(lod_obj)
                # Object-linked slots keep their object-level material and link type.
                for lod_slot, src_slot in zip(lod_obj.material_slots, src.material_slots):
                    lod_slot.link = src_slot.link
                    if src_slot.link == "OBJECT":
                        lod_slot.material = src_slot.material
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
        live_tmp = [t for t in tmp_items if t[2].name in bpy.data.objects]
        bpy.data.batch_remove([t[2] for t in live_tmp])
        bpy.data.batch_remove([t[3] for t in tmp_items if t[3].users == 0 and t[3].name in bpy.data.meshes])
        if tmp_coll.name in bpy.data.collections:
            bpy.data.collections.remove(tmp_coll)
        bpy.data.batch_remove([o for o in created_objs if o.name in bpy.data.objects])
        bpy.data.batch_remove([m for m in created_meshes if m.name in bpy.data.meshes and m.users == 0])
        if coll.name in bpy.data.collections:
            bpy.data.collections.remove(coll)
        raise


def current_signature(context) -> str:
    from .scan import scan_objects
    return plan_signature(scan_objects(context))
