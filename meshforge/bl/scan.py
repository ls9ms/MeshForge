"""Scene scanning (bpy). UNVERIFIED: not yet executed in Blender.

Read-only: never writes bpy data. Uses the evaluated depsgraph for evaluated
triangle counts and frees each temporary evaluated mesh immediately.
"""
from __future__ import annotations

import os

import bpy

from ..core.fingerprint import mesh_fingerprint
from ..core.metrics import ImageInfo, ObjectMetrics, triangles_from_face_sizes

DEGENERATE_AREA = 1e-12


def _ineligible_reason(obj) -> str:
    if obj.library is not None or (obj.data is not None and obj.data.library is not None):
        return "linked from a library"
    if obj.override_library is not None:
        return "library override"
    if obj.modifiers:
        return "has modifiers"
    if obj.animation_data is not None:
        return "has animation data"
    if obj.parent is not None or obj.children:
        return "part of a hierarchy"
    if obj.data.shape_keys is not None:
        return "has shape keys"
    if obj.data.users > 1:
        return "mesh data is already shared"
    return ""


def scan_objects(depsgraph_owner_context) -> list[ObjectMetrics]:
    """Scan mesh objects of the context's scene. Fingerprints are cached per mesh datablock."""
    context = depsgraph_owner_context
    depsgraph = context.evaluated_depsgraph_get()
    fp_cache: dict[str, tuple[str | None, int]] = {}
    results: list[ObjectMetrics] = []

    for obj in context.scene.objects:
        if obj.type != "MESH" or obj.data is None:
            continue
        mesh = obj.data
        face_sizes = [p.loop_total for p in mesh.polygons]

        if mesh.name not in fp_cache:
            try:
                fp = mesh_fingerprint(
                    [tuple(v.co) for v in mesh.vertices],
                    [tuple(p.vertices) for p in mesh.polygons],
                )
            except ValueError:
                fp = None
            degen = sum(1 for p in mesh.polygons if p.area <= DEGENERATE_AREA)
            fp_cache[mesh.name] = (fp, degen)
        fp, degen = fp_cache[mesh.name]

        eval_obj = obj.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        try:
            eval_tris = triangles_from_face_sizes(p.loop_total for p in eval_mesh.polygons)
        finally:
            eval_obj.to_mesh_clear()

        reason = _ineligible_reason(obj)
        if fp is None and not reason:
            reason = "non-finite coordinates"
        materials = tuple(s.material.name if s.material else "" for s in obj.material_slots)

        results.append(ObjectMetrics(
            name=obj.name,
            mesh_name=mesh.name,
            source_tris=triangles_from_face_sizes(face_sizes),
            evaluated_tris=eval_tris,
            material_slots=len(materials),
            material_key=materials,
            fingerprint=fp,
            degenerate_faces=degen,
            hidden=obj.hide_viewport or obj.hide_get() or obj.hide_render,
            eligible=not reason,
            ineligible_reason=reason,
            scale=tuple(obj.scale),
        ))
    return results


def scan_images() -> list[ImageInfo]:
    infos: list[ImageInfo] = []
    for img in bpy.data.images:
        if img.type != "IMAGE" or img.source not in {"FILE", "SEQUENCE", "MOVIE", "TILED"}:
            continue
        if img.source == "FILE" and img.filepath:
            path = bpy.path.abspath(img.filepath)
            missing = not os.path.exists(path)
        else:
            missing = False
        w, h = (img.size[0], img.size[1]) if not missing else (0, 0)
        infos.append(ImageInfo(name=img.name, width=int(w), height=int(h), missing=missing))
    return infos
