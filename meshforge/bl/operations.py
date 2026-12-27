"""Apply a link plan to a NEW output collection (bpy). UNVERIFIED in Blender.

Originals are never edited. Output copies share mesh datablocks where the plan
says so. On any failure the created output is removed and the error is raised.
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
        raise RuntimeError(f"collection '{OUTPUT_COLLECTION}' already exists; remove it first")

    out = bpy.data.collections.new(OUTPUT_COLLECTION)
    created: list = []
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
            copy = src.copy()
            copy.name = f"{name}_MF"
            copy.select_set(False)  # keep the user's selection unchanged
            if name in relink_map:
                canonical = bpy.data.objects.get(relink_map[name])
                if canonical is None or canonical.type != "MESH":
                    raise RuntimeError(f"canonical object '{relink_map[name]}' missing")
                copy.data = canonical.data
            out.objects.link(copy)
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
        for obj in created:
            bpy.data.objects.remove(obj, do_unlink=True)
        if out.name in bpy.data.collections:
            bpy.data.collections.remove(out)
        raise
