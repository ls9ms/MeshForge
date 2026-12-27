"""GLB export with a validation gate (bpy). Verified headless via tests/bl/lod_export_roundtrip.py.

The gate refuses to write when any error-level issue exists. Export uses the
built-in glTF exporter with an explicit object selection.
"""
from __future__ import annotations

import json
import os

import addon_utils
import bpy

from ..core.budget import get_profile
from ..core.export_check import blocking, validate_export
from ..core.metrics import triangles_from_face_sizes
from .scan import scan_objects


class ExportBlocked(RuntimeError):
    def __init__(self, issues):
        self.issues = issues
        super().__init__("; ".join(f"{i.rule_id} {i.object_name}: {i.message}" for i in issues))


def ensure_gltf() -> None:
    if not hasattr(bpy.ops.export_scene, "gltf"):
        addon_utils.enable("io_scene_gltf2", default_set=False, persistent=False)
    if not hasattr(bpy.ops.export_scene, "gltf"):
        raise RuntimeError("glTF exporter (io_scene_gltf2) is not available in this Blender")


def describe(obj) -> dict:
    """Record used for manifests and reimport comparison."""
    mesh = obj.data
    return {
        "name": obj.name,
        "triangles": triangles_from_face_sizes(p.loop_total for p in mesh.polygons),
        "dimensions": [float(v) for v in obj.dimensions],
        "location": [float(v) for v in obj.matrix_world.translation],
        "materials": sorted({m.name for m in mesh.materials if m}),
    }


def export_checked(context, names: list[str], filepath: str, profile_key: str) -> dict:
    """Validate the named objects against the whole scene scan, then export them as GLB."""
    if not names:
        raise ValueError("nothing selected to export")
    for n in names:
        obj = bpy.data.objects.get(n)
        if obj is None or obj.type != "MESH":
            raise ValueError(f"'{n}' is not a mesh object in this scene")
    profile = get_profile(profile_key)
    metrics = {m.name: m for m in scan_objects(context)}
    selected = [metrics[n] for n in names if n in metrics]
    issues = validate_export(selected, profile)
    blockers = blocking(issues)
    if blockers:
        raise ExportBlocked(blockers)

    ensure_gltf()
    objs = [bpy.data.objects[n] for n in names]
    # The glTF exporter reads the view layer's real selection; a temp_override is ignored.
    # Object mode is required for a clean selection state.
    active = context.view_layer.objects.active
    if active is not None and active.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    view_layer = context.view_layer
    prev_selected = [o for o in view_layer.objects if o.select_get()]
    prev_active = view_layer.objects.active
    try:
        for o in view_layer.objects:
            o.select_set(False)
        for o in objs:
            o.select_set(True)
        view_layer.objects.active = objs[0]
        # The exporter reads context.active_object, which is missing when this runs from a
        # Python-called operator; pass it explicitly. The selection set above is what gets exported.
        # The exporter also sets the window cursor, so it needs a window when one exists.
        window = context.window or next(iter(context.window_manager.windows), None)
        overrides = {"view_layer": view_layer, "active_object": objs[0], "selected_objects": objs}
        if window is not None:
            overrides["window"] = window
        with context.temp_override(**overrides):
            res = bpy.ops.export_scene.gltf(filepath=filepath, export_format="GLB", use_selection=True)
    finally:
        # Export must not change the user's selection or active object.
        for o in view_layer.objects:
            o.select_set(False)
        for o in prev_selected:
            if o.name in view_layer.objects:
                o.select_set(True)
        view_layer.objects.active = prev_active
    if res != {"FINISHED"}:
        raise RuntimeError(f"glTF export returned {res}")

    manifest = {
        "schema": 1,
        "file": os.path.basename(filepath),
        "profile": profile_key,
        "warnings": [f"{i.rule_id} {i.object_name}: {i.message}" for i in issues if i.severity == "warning"],
        "objects": [describe(bpy.data.objects[n]) for n in names],
    }
    with open(filepath + ".manifest.json", "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    return manifest
