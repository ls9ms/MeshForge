"""Apply a link plan to a NEW output collection (bpy).

Originals are never edited and never share mesh data with the output: every output
mesh is a new datablock. Duplicate output objects share one new mesh per link group
(so editing one of them in Edit Mode changes all of them, but never an original).
On any failure the created output and meshes are removed and the error is raised.
"""
from __future__ import annotations

import bpy

from ..core.plan import Plan

OUTPUT_COLLECTION = "MeshForge_Optimized"


class StalePlanError(RuntimeError):
    pass


def apply_link_plan(context, plan: Plan, current_signature: str) -> dict:
    if plan.signature != current_signature:
        raise StalePlanError("scene changed since analysis; re-run Analyze")
    if not plan.operations:
        return {"created": 0, "relinked": 0, "unique_meshes_before": None, "unique_meshes_after": None}

    scene = context.scene
    if OUTPUT_COLLECTION in bpy.data.collections:
        raise RuntimeError(f"'{OUTPUT_COLLECTION}' already exists. Delete or rename it, then run Create Optimized Copy again")

    out = bpy.data.collections.new(OUTPUT_COLLECTION)
    created: list = []
    created_meshes: list = []
    group_meshes: dict[str, object] = {}
    try:
        scene.collection.children.link(out)
        relink_map: dict[str, str] = {}
        for op in plan.operations:
            for name in op.relink:
                relink_map[name] = op.canonical

        source_names = set()
        for op in plan.operations:
            source_names.add(op.canonical)
            source_names.update(op.relink)

        for name in sorted(source_names):
            src = bpy.data.objects.get(name)
            if src is None:
                raise RuntimeError(f"object '{name}' vanished during apply")
            group = relink_map.get(name, name)
            source_obj = bpy.data.objects.get(group)
            if source_obj is None or source_obj.type != "MESH":
                raise RuntimeError(f"canonical object '{group}' missing or not a mesh")
            if group not in group_meshes:
                new_mesh = source_obj.data.copy()  # new datablock; original mesh untouched
                new_mesh.name = f"{source_obj.data.name}_MF"
                group_meshes[group] = new_mesh
                created_meshes.append(new_mesh)
            copy = src.copy()  # shares the original mesh until replaced below
            copy.name = f"{name}_MF"
            copy.data = group_meshes[group]
            out.objects.link(copy)
            copy.select_set(False)  # after linking: only linked objects have a selection state
            created.append(copy)

        before = len({bpy.data.objects[n].data.name for n in source_names})
        after = len({o.data.name for o in created})
        return {
            "created": len(created),
            "relinked": plan.relinked_count,
            "unique_meshes_before": before,
            "unique_meshes_after": after,
        }
    except Exception:
        bpy.data.batch_remove([o for o in created if o.name in bpy.data.objects])
        bpy.data.batch_remove([m for m in created_meshes if m.name in bpy.data.meshes and m.users == 0])
        if out.name in bpy.data.collections:
            bpy.data.collections.remove(out)
        raise
