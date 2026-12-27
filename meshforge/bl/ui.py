"""MeshForge N-panel and operators (bpy). Verified headless and in an isolated GUI session (Blender 4.2 LTS, 5.3.1).

Analysis results are kept in a module-level cache of plain Python records
(never bpy datablocks or evaluated meshes).
"""
from __future__ import annotations

import bpy
from bpy.props import EnumProperty, StringProperty
from bpy.types import Operator, Panel
from bpy_extras.io_utils import ExportHelper

from ..core.budget import PROFILES, get_profile
from ..core.metrics import summarize
from ..core.plan import build_link_plan, plan_signature
from ..core.rules import evaluate
from . import lod as lod_module
from . import operations, scan

_cache: dict = {}


_PROFILE_ITEMS = tuple((k, p.label, "") for k, p in PROFILES.items())


class MeshForgeSettings(bpy.types.PropertyGroup):
    profile: EnumProperty(name="Budget", items=_PROFILE_ITEMS, default="desktop")


class MESHFORGE_OT_analyze(Operator):
    bl_idname = "meshforge.analyze"
    bl_label = "Analyze Scene"
    bl_description = "Scan mesh objects and images in this scene (read-only)"
    bl_options = {"REGISTER"}

    def execute(self, context):
        profile = get_profile(context.scene.meshforge.profile)
        objects = scan.scan_objects(context)
        images = scan.scan_images()
        _cache.clear()
        _cache.update(
            profile=profile,
            summary=summarize(objects, images),
            findings=evaluate(objects, images, profile),
            plan=build_link_plan(objects),
            objects=objects,
        )
        self.report({"INFO"}, f"{len(_cache['findings'])} finding(s)")
        return {"FINISHED"}


class MESHFORGE_OT_apply_links(Operator):
    bl_idname = "meshforge.apply_links"
    bl_label = "Create Optimized Copy"
    bl_description = "Create MeshForge_Optimized with duplicate objects sharing one mesh. Originals untouched"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        plan = _cache.get("plan")
        if plan is None:
            self.report({"ERROR"}, "Run Analyze first")
            return {"CANCELLED"}
        objects = scan.scan_objects(context)
        from ..core.plan import plan_signature
        try:
            result = operations.apply_link_plan(context, plan, plan_signature(objects))
        except (operations.StalePlanError, RuntimeError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        if result["created"] == 0:
            self.report({"WARNING"}, "No exact duplicates to link; nothing created")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Created {result['created']} object(s) in MeshForge_Optimized")
        return {"FINISHED"}


class MESHFORGE_OT_create_lods(Operator):
    bl_idname = "meshforge.create_lods"
    bl_label = "Create LODs"
    bl_description = "Create decimated LOD copies (LOD1-3) in MeshForge_LODs. Sources untouched"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from ..core.lod import plan_lods
        from . import lod
        objects = scan.scan_objects(context)
        plan = plan_lods(objects)
        if not plan.items:
            self.report({"WARNING"}, "No eligible objects for LODs (see Skipped in the scan)")
            return {"CANCELLED"}
        try:
            results = lod.create_lods(context, plan, plan_signature(objects))
        except (operations.StalePlanError, RuntimeError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        _cache["lod_results"] = results
        self.report({"INFO"}, f"Created {len(results)} LOD object(s)")
        return {"FINISHED"}


class MESHFORGE_OT_export_glb(Operator, ExportHelper):
    bl_idname = "meshforge.export_glb"
    bl_label = "Export LODs as GLB"
    bl_description = "Validate MeshForge_LODs objects and export them as GLB (blocked on errors)"
    filename_ext = ".glb"
    filter_glob: StringProperty(default="*.glb", options={"HIDDEN"})

    def execute(self, context):
        from . import export
        coll = bpy.data.collections.get(lod_module.COLLECTION)
        if coll is None or not coll.objects:
            self.report({"ERROR"}, "Create LODs first (nothing in MeshForge_LODs)")
            return {"CANCELLED"}
        names = sorted(o.name for o in coll.objects if o.type == "MESH")
        try:
            manifest = export.export_checked(context, names, self.filepath, context.scene.meshforge.profile)
        except export.ExportBlocked as exc:
            self.report({"ERROR"}, f"Export blocked: {exc}")
            return {"CANCELLED"}
        except (ValueError, RuntimeError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Exported {len(manifest['objects'])} object(s)")
        return {"FINISHED"}


class MESHFORGE_OT_export_report(Operator):
    bl_idname = "meshforge.export_report"
    bl_label = "Write Report"
    bl_description = "Write JSON, CSV and HTML reports of the current scene to a folder"
    bl_options = {"REGISTER"}
    directory: StringProperty(name="Folder", subtype="DIR_PATH")

    def execute(self, context):
        from . import report as report_module
        try:
            paths = report_module.write_reports(context, self.directory, context.scene.meshforge.profile)
        except (ValueError, OSError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Wrote {len(paths)} report files")
        return {"FINISHED"}


class MESHFORGE_PT_panel(Panel):
    bl_label = "MeshForge"
    bl_idname = "MESHFORGE_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "MeshForge"

    def draw(self, context):
        layout = self.layout
        layout.prop(context.scene.meshforge, "profile")
        layout.operator(MESHFORGE_OT_analyze.bl_idname, icon="VIEWZOOM")
        if not _cache:
            layout.label(text="Analyze to see findings.")
            return
        s = _cache["summary"]
        box = layout.box()
        box.label(text=f"Objects: {s.mesh_objects}  Unique meshes: {s.unique_meshes}")
        box.label(text=f"Evaluated tris: {s.evaluated_tris_total:,}")
        box.label(text=f"Materials: {s.unique_materials}  Images: {s.unique_images} (missing {s.missing_images})")
        box.label(text=f"Hidden objects: {s.hidden_objects}")
        layout.label(text="Findings (highest severity first):")
        for f in _cache["findings"][:12]:
            col = layout.column(align=True)
            col.label(text=f"[{f.severity}] {f.rule_id} {f.title}", icon="ERROR" if f.severity == "critical" else "INFO")
            col.label(text=f"  {f.evidence}")
        plan = _cache["plan"]
        layout.separator()
        layout.label(text=f"Link plan: {len(plan.operations)} group(s), {plan.relinked_count} object(s)")
        if plan.skipped:
            layout.label(text=f"Skipped ineligible: {len(plan.skipped)}")
        layout.operator(MESHFORGE_OT_apply_links.bl_idname, icon="DUPLICATE")
        layout.separator()
        layout.operator(MESHFORGE_OT_create_lods.bl_idname, icon="MOD_DECIM")
        layout.operator(MESHFORGE_OT_export_glb.bl_idname, icon="EXPORT")
        layout.operator(MESHFORGE_OT_export_report.bl_idname, icon="TEXT")


_classes = (MeshForgeSettings, MESHFORGE_OT_analyze, MESHFORGE_OT_apply_links,
            MESHFORGE_OT_create_lods, MESHFORGE_OT_export_glb, MESHFORGE_OT_export_report,
            MESHFORGE_PT_panel)


def register():
    registered = []
    try:
        for cls in _classes:
            bpy.utils.register_class(cls)
            registered.append(cls)
        bpy.types.Scene.meshforge = bpy.props.PointerProperty(type=MeshForgeSettings)
    except Exception:
        # Roll back partial registration so a retry starts clean.
        for cls in reversed(registered):
            try:
                bpy.utils.unregister_class(cls)
            except RuntimeError:
                pass
        raise


def unregister():
    if hasattr(bpy.types.Scene, "meshforge"):
        del bpy.types.Scene.meshforge
    _cache.clear()
    for cls in reversed(_classes):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass  # not registered (e.g. a failed earlier register)
