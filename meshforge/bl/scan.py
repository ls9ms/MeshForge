"""Scene scanning (bpy). Read-only: never writes bpy data.

Speed strategy (see README benchmark):
- Mesh-level data (fingerprint, source triangles, degenerate faces) is computed once per
  mesh datablock and bulk-read with foreach_get instead of per-element Python access.
- Evaluated triangles equal source triangles unless the object can change its geometry
  (modifiers, particle systems, instancing). Only those objects are converted through the
  depsgraph, and each temporary evaluated mesh is freed immediately.
"""
from __future__ import annotations

import os

import bpy

from ..core.fingerprint import mesh_fingerprint_flat
from ..core.metrics import ImageInfo, ObjectMetrics, triangles_from_face_sizes

DEGENERATE_AREA = 1e-12


def _parent_names() -> set[str]:
    """Names of every object that is someone's parent. One pass over bpy.data.

    Object.children is a Python property that scans all objects, so calling it per object is O(n^2).
    """
    return {o.parent.name for o in bpy.data.objects if o.parent is not None}


def _ineligible_reason(obj, parent_names: set[str]) -> str:
    if obj.library is not None or (obj.data is not None and obj.data.library is not None):
        return "linked from a library"
    if obj.override_library is not None:
        return "library override"
    if obj.modifiers:
        return "has modifiers"
    if obj.animation_data is not None:
        return "has animation data"
    if obj.parent is not None or obj.name in parent_names:
        return "part of a hierarchy"
    if obj.data.shape_keys is not None:
        return "has shape keys"
    if obj.data.users > 1:
        return "mesh data is already shared"
    return ""


def _mesh_stats(mesh) -> dict:
    """Bulk-read mesh data once. Returns fingerprint, source triangles and degenerate faces."""
    n_verts = len(mesh.vertices)
    n_polys = len(mesh.polygons)
    n_loops = len(mesh.loops)

    coords = [0.0] * (3 * n_verts)
    mesh.vertices.foreach_get("co", coords)

    loop_start = [0] * n_polys
    loop_total = [0] * n_polys
    mesh.polygons.foreach_get("loop_start", loop_start)
    mesh.polygons.foreach_get("loop_total", loop_total)
    loop_vertex = [0] * n_loops
    mesh.loops.foreach_get("vertex_index", loop_vertex)
    corner_indices = [i for s, t in zip(loop_start, loop_total) for i in loop_vertex[s:s + t]]

    areas = [0.0] * n_polys
    mesh.polygons.foreach_get("area", areas)
    degenerate = sum(1 for a in areas if a <= DEGENERATE_AREA)

    # Face material assignment and UVs are part of the fingerprint: meshes that differ only
    # there must not be linked, or the canonical object's materials/UVs would spread to the others.
    material_index = [0] * n_polys
    mesh.polygons.foreach_get("material_index", material_index)
    uv_layers = []
    for layer in mesh.uv_layers:
        uv = [0.0] * (2 * n_loops)
        layer.data.foreach_get("uv", uv)  # loop order == corner order (loops are contiguous per face)
        uv_layers.append(uv)

    try:
        fingerprint = mesh_fingerprint_flat(coords, loop_total, corner_indices,
                                            material_indices=material_index, uv_layers=uv_layers)
    except ValueError:
        fingerprint = None

    return {
        "fingerprint": fingerprint,
        "source_tris": triangles_from_face_sizes(loop_total),
        "degenerate": degenerate,
    }


def _needs_depsgraph(obj) -> bool:
    """True when the evaluated mesh can differ from the source mesh."""
    return bool(obj.modifiers) or bool(obj.particle_systems) or obj.instance_type != "NONE"


def scan_objects(context) -> list[ObjectMetrics]:
    """Scan mesh objects of the context's scene."""
    depsgraph = None
    mesh_cache: dict[str, dict] = {}
    results: list[ObjectMetrics] = []
    parent_names = _parent_names()

    for obj in context.scene.objects:
        if obj.type != "MESH" or obj.data is None:
            continue
        mesh = obj.data
        stats = mesh_cache.get(mesh.name)
        if stats is None:
            stats = _mesh_stats(mesh)
            mesh_cache[mesh.name] = stats

        if _needs_depsgraph(obj):
            if depsgraph is None:
                depsgraph = context.evaluated_depsgraph_get()
            eval_obj = obj.evaluated_get(depsgraph)
            eval_mesh = eval_obj.to_mesh()
            try:
                eval_tris = _eval_tris(eval_mesh)
            finally:
                eval_obj.to_mesh_clear()
        else:
            eval_tris = stats["source_tris"]

        reason = _ineligible_reason(obj, parent_names)
        if stats["fingerprint"] is None and not reason:
            reason = "non-finite coordinates"
        materials = tuple(s.material.name if s.material else "" for s in obj.material_slots)

        results.append(ObjectMetrics(
            name=obj.name,
            mesh_name=mesh.name,
            source_tris=stats["source_tris"],
            evaluated_tris=eval_tris,
            material_slots=len(materials),
            material_key=materials,
            fingerprint=stats["fingerprint"],
            degenerate_faces=stats["degenerate"],
            hidden=obj.hide_viewport or obj.hide_get() or obj.hide_render,
            eligible=not reason,
            ineligible_reason=reason,
            scale=tuple(obj.scale),
        ))
    return results


def _eval_tris(eval_mesh) -> int:
    counts = [0] * len(eval_mesh.polygons)
    eval_mesh.polygons.foreach_get("loop_total", counts)
    return triangles_from_face_sizes(counts)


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
