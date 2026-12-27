"""Headless Blender integration tests. Run inside Blender only.

blender-launcher.exe -b --factory-startup --python tests/bl/run_bl_tests.py -- <log path>

The Store launcher prints nothing, so results go to the log file. The last line
is either END_OK or FAILED. The add-on is imported from the repo folder without
being installed into user preferences.
"""
import os
import sys
import traceback

LOG_PATH = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(os.getcwd(), "meshforge_bl_test.log")
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_log = open(LOG_PATH, "w", encoding="utf-8", buffering=1)


def log(msg):
    _log.write(str(msg) + "\n")


failures = []
passes = 0


def check(cond, label):
    global passes
    if cond:
        passes += 1
        log(f"PASS {label}")
    else:
        failures.append(label)
        log(f"FAIL {label}")


def run_case(fn):
    try:
        fn()
    except Exception:
        failures.append(fn.__name__)
        log(f"ERROR {fn.__name__}\n{traceback.format_exc()}")


try:
    import bpy
    log(f"BPY_VERSION {bpy.app.version_string}")
    log(f"PYTHON {sys.version}")
    sys.path.insert(0, REPO)
    import meshforge  # noqa: E402
    from meshforge.core.plan import build_link_plan, plan_signature  # noqa: E402
    from meshforge.bl import operations, scan  # noqa: E402
    from meshforge.bl import ui  # noqa: E402
    from meshforge.core.budget import get_profile  # noqa: E402
    from meshforge.core.rules import evaluate  # noqa: E402

    def fresh_scene():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        return bpy.context

    def make_cube(name, location, mesh=None, material=None):
        if mesh is None:
            bpy.ops.mesh.primitive_cube_add(location=location)
            obj = bpy.context.active_object
            obj.name = name
            obj.data.name = name + "_mesh"
        else:
            obj = bpy.data.objects.new(name, mesh)
            bpy.context.scene.collection.objects.link(obj)
            obj.location = location
        if material is not None:
            if not obj.data.materials:
                obj.data.materials.append(material)
        return obj

    def link(obj):
        if obj.name not in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.link(obj)

    # --- registration cycles ---
    def case_register_cycles():
        for _ in range(3):
            meshforge.register()
            check(hasattr(bpy.types.Scene, "meshforge"), "register adds scene property")
            check(hasattr(bpy.ops.meshforge, "analyze"), "register adds analyze operator")
            meshforge.unregister()
            check(not hasattr(bpy.types.Scene, "meshforge"), "unregister removes scene property")
        meshforge.register()
    run_case(case_register_cycles)

    # --- scan and plan on a synthetic scene ---
    def case_scan_and_plan():
        fresh_scene()
        mat_a = bpy.data.materials.new("MatA")
        mat_b = bpy.data.materials.new("MatB")
        base = make_cube("Rock_A", (0, 0, 0), material=mat_a)
        make_cube("Rock_B", (3, 0, 0), mesh=base.data, material=mat_a)  # instance: shared data
        make_cube("Rock_C", (6, 0, 0), material=mat_a)                  # exact copy, own data
        bpy.context.view_layer.update()
        dup = bpy.data.meshes.new("Rock_Dup_mesh")
        dup.from_pydata([v.co for v in base.data.vertices], [], [tuple(p.vertices) for p in base.data.polygons])
        dup.update()
        make_cube("Rock_D", (9, 0, 0), mesh=dup, material=mat_b)       # same geometry, other material
        mod_obj = make_cube("Rock_E", (12, 0, 0), material=mat_a)
        mod_obj.modifiers.new("Bevel", "BEVEL")                         # ineligible: modifier
        objs = scan.scan_objects(bpy.context)
        by_name = {o.name: o for o in objs}
        check(len(objs) == 5, "scan finds 5 mesh objects")
        check(by_name["Rock_A"].source_tris == 12, "cube source tris == 12")
        check(by_name["Rock_E"].eligible is False and "modifier" in by_name["Rock_E"].ineligible_reason,
              "object with modifier is ineligible")
        check(by_name["Rock_A"].fingerprint == by_name["Rock_C"].fingerprint, "exact copies share fingerprint")
        check(by_name["Rock_A"].fingerprint != by_name["Rock_D"].fingerprint or
              by_name["Rock_A"].material_key != by_name["Rock_D"].material_key,
              "different material not grouped")
        plan = build_link_plan(objs)
        flat = [(op.canonical, op.relink) for op in plan.operations]
        log(f"PLAN {flat} skipped={plan.skipped}")
        # Rock_A's mesh is instanced by Rock_B, so it is ineligible: no group is planned.
        # This is the conservative choice; the test asserts it, not a merge.
        check(plan.operations == (), "no link group when canonical mesh is already shared")
        check(any("already shared" in s for s in plan.skipped), "shared mesh reported as skipped")
        check(by_name["Rock_E"].ineligible_reason in plan.skipped[-1] or
              any("Rock_E" in s for s in plan.skipped), "modifier object reported as skipped")
    run_case(case_scan_and_plan)

    # --- apply: originals preserved, output created, undo-able ---
    def case_apply_preserves_originals():
        fresh_scene()
        mat = bpy.data.materials.new("Shared")
        a = make_cube("Crate_A", (0, 0, 0), material=mat)
        c = make_cube("Crate_C", (4, 0, 0), material=mat)
        base_src_mesh = a.data.name
        c_mesh_before = c.data.name
        objs = scan.scan_objects(bpy.context)
        plan = build_link_plan(objs)
        check(len(plan.operations) == 1, "crate plan has one group")
        sig = plan_signature(objs)
        result = operations.apply_link_plan(bpy.context, plan, sig)
        log(f"APPLY {result}")
        check(result["created"] == 2, "apply creates two output copies")
        out = bpy.data.collections.get(operations.OUTPUT_COLLECTION)
        check(out is not None and len(out.objects) == 2, "output collection has 2 objects")
        check(bpy.data.objects["Crate_C"].data.name == c_mesh_before, "original Crate_C keeps its mesh")
        check(bpy.data.objects["Crate_A"].data.name == base_src_mesh, "original Crate_A keeps its mesh")
        out_c = bpy.data.objects["Crate_C_MF"]
        out_a = bpy.data.objects["Crate_A_MF"]
        check(out_c.data is not a.data and out_c.data is not c.data, "output copy never shares an original mesh")
        check(out_a.data is out_c.data, "duplicate output copies share one new output mesh")
        check(out_c.data.name.endswith("_MF"), "output mesh is a new _MF datablock")
        check(a.data.name == base_src_mesh and len(a.data.vertices) == len(out_c.data.vertices),
              "output mesh matches the source geometry")
        check(tuple(out_c.matrix_world.translation) == tuple(c.matrix_world.translation),
              "output copy keeps world location")
        check(result["unique_meshes_before"] == 2 and result["unique_meshes_after"] == 1,
              "unique mesh count 2 -> 1 in output")
    run_case(case_apply_preserves_originals)

    # --- stale plan refused, nothing created ---
    def case_stale_plan_refused():
        fresh_scene()
        mat = bpy.data.materials.new("M")
        make_cube("P1", (0, 0, 0), material=mat)
        p2 = make_cube("P2", (3, 0, 0), material=mat)
        objs = scan.scan_objects(bpy.context)
        plan = build_link_plan(objs)
        p2.location.x += 0  # no-op edit
        make_cube("P3", (6, 0, 0), material=mat)  # scene changed after analysis
        objs2 = scan.scan_objects(bpy.context)
        try:
            operations.apply_link_plan(bpy.context, plan, plan_signature(objs2))
            check(False, "stale plan must raise")
        except operations.StalePlanError:
            check(True, "stale plan raises StalePlanError")
        check(bpy.data.collections.get(operations.OUTPUT_COLLECTION) is None,
              "stale plan creates no output collection")
    run_case(case_stale_plan_refused)

    # --- failure mid-apply cleans up partial output ---
    def case_failure_rolls_back():
        fresh_scene()
        mat = bpy.data.materials.new("R")
        make_cube("Q1", (0, 0, 0), material=mat)
        make_cube("Q2", (3, 0, 0), material=mat)
        objs = scan.scan_objects(bpy.context)
        plan = build_link_plan(objs)
        broken = plan.__class__(plan.signature, plan.operations, plan.skipped)
        op = broken.operations[0]
        from meshforge.core.plan import LinkOperation
        broken = plan.__class__(plan.signature, (LinkOperation(op.op_id, "DoesNotExist", op.relink, "", ""),), ())
        try:
            operations.apply_link_plan(bpy.context, broken, plan_signature(objs))
            check(False, "broken plan must raise")
        except RuntimeError:
            check(True, "broken plan raises RuntimeError")
        check(bpy.data.collections.get(operations.OUTPUT_COLLECTION) is None,
              "failed apply removes output collection")
        check(bpy.data.objects.get("Q2_MF") is None, "failed apply removes partial copies")
    run_case(case_failure_rolls_back)

    # --- operators run through the real UI registration ---
    def case_operators():
        fresh_scene()
        mat = bpy.data.materials.new("O")
        make_cube("Op1", (0, 0, 0), material=mat)
        make_cube("Op2", (3, 0, 0), material=mat)
        res = bpy.ops.meshforge.analyze()
        check(res == {"FINISHED"}, "analyze operator finishes")
        res2 = bpy.ops.meshforge.apply_links()
        check(res2 == {"FINISHED"}, "apply_links operator finishes")
        check(bpy.data.collections.get(operations.OUTPUT_COLLECTION) is not None,
              "apply_links operator creates output collection")
    run_case(case_operators)

    # --- LOD and export through operators (UI entry points) ---
    def case_lod_export_operators():
        fresh_scene()
        mat = bpy.data.materials.new("Op")
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, location=(4, 0, 0))
        sph = bpy.context.active_object
        sph.name = "OpSphere"
        sph.data.materials.append(mat)
        res = bpy.ops.meshforge.create_lods()
        check(res == {"FINISHED"}, "create_lods operator finishes")
        coll = bpy.data.collections.get("MeshForge_LODs")
        check(coll is not None and len(coll.objects) == 3, "create_lods makes 3 LOD objects")
        out = os.path.join(os.path.dirname(LOG_PATH), "operator_export.glb")
        if os.path.exists(out):
            os.remove(out)
        res = bpy.ops.meshforge.export_glb(filepath=out)
        check(res == {"FINISHED"}, "export_glb operator finishes")
        check(os.path.exists(out) and os.path.getsize(out) > 0, "export_glb writes a GLB file")
    run_case(case_lod_export_operators)

    # --- report files: parse, escaping, CSV row count ---
    def case_reports():
        import csv as csvmod
        import json as jsonmod
        fresh_scene()
        mat = bpy.data.materials.new("Mat<b>")
        make_cube("<i>Name</i>", (0, 0, 0), material=mat)
        make_cube("=Evil", (3, 0, 0), material=mat)
        from meshforge.bl import report as report_module
        out_dir = os.path.dirname(LOG_PATH)
        paths = report_module.write_reports(bpy.context, out_dir, "desktop", timestamp_utc="2026-01-01T00:00:00Z")
        data = jsonmod.load(open(paths["json"], encoding="utf-8"))
        check(data["summary"]["mesh_objects"] == 2, "report JSON counts 2 mesh objects")
        check(data["blender_version"] == bpy.app.version_string, "report records the running Blender version")
        json_text = open(paths["json"], encoding="utf-8").read()
        check(out_dir not in json_text and "C:\\" not in json_text, "JSON contains no absolute paths")
        html_text = open(paths["html"], encoding="utf-8").read()
        check("<i>Name</i>" not in html_text and "&lt;i&gt;Name&lt;/i&gt;" in html_text, "HTML escapes object names")
        check("Mat&lt;b&gt;" in html_text, "HTML escapes material names")
        rows = list(csvmod.reader(open(paths["csv"], encoding="utf-8")))
        check(len(rows) == 3, "CSV has header + 2 object rows")
        check("'=Evil" in [r[0] for r in rows[1:]], "CSV neutralizes formula-like names")
        check(os.path.isfile(paths["json"]) and os.path.isfile(paths["html"]), "report files written")
        try:
            report_module.write_reports(bpy.context, os.path.join(out_dir, "no_such_dir"), "desktop")
            check(False, "missing folder must raise")
        except ValueError:
            check(True, "missing folder raises ValueError")
    run_case(case_reports)

    # --- panel contract: real draw() code runs and shows the expected items (not a visual check) ---
    def case_panel_contract():
        import types
        p = ui.MESHFORGE_PT_panel
        check(p.bl_space_type == "VIEW_3D" and p.bl_region_type == "UI" and p.bl_category == "MeshForge",
              "panel registered in VIEW_3D sidebar under MeshForge tab")

        class RecLayout:
            def __init__(self):
                self.items = []

            def _rec(self, kind, **kw):
                self.items.append((kind, kw))

            def label(self, text="", icon=None):
                self._rec("label", text=text)

            def prop(self, data, name, **kw):
                self._rec("prop", name=name)

            def operator(self, idname, icon=None, text=None):
                self._rec("operator", idname=idname)

            def separator(self):
                self._rec("separator")

            def box(self):
                return self

            def column(self, align=False):
                return self

        fresh_scene()
        mat = bpy.data.materials.new("Panel")
        make_cube("PanelA", (0, 0, 0), material=mat)
        make_cube("PanelB", (3, 0, 0), material=mat)

        ui._cache.clear()  # earlier cases leave results cached; this check needs the pre-Analyze state
        before = types.SimpleNamespace(layout=RecLayout())
        p.draw(before, bpy.context)
        labels = [kw.get("text") for k, kw in before.layout.items if k == "label"]
        check("Analyze to see findings." in labels, "panel before Analyze shows the prompt")

        bpy.ops.meshforge.analyze()
        after = types.SimpleNamespace(layout=RecLayout())
        p.draw(after, bpy.context)
        kinds = [k for k, _ in after.layout.items]
        labels = [kw.get("text") or "" for k, kw in after.layout.items if k == "label"]
        ops = [kw.get("idname") for k, kw in after.layout.items if k == "operator"]
        check(any(t.startswith("Objects:") for t in labels), "panel shows object totals after Analyze")
        check(any(t.startswith("Evaluated tris:") for t in labels), "panel shows evaluated triangles")
        check(any(t.startswith("Findings") for t in labels), "panel shows findings header")
        check(set(ops) == {"meshforge.analyze", "meshforge.apply_links", "meshforge.create_lods",
                           "meshforge.export_glb", "meshforge.export_report"},
              "panel exposes all five operators")
        check("prop" in kinds, "panel shows the budget profile selector")
    run_case(case_panel_contract)

    # --- hierarchy, animation, hidden flag: skipped or flagged, never edited ---
    def case_hierarchy_animation_hidden():
        fresh_scene()
        mat = bpy.data.materials.new("H")
        parent = make_cube("Parent", (0, 0, 0), material=mat)
        child = make_cube("Child", (3, 0, 0), material=mat)
        child.parent = parent
        anim = make_cube("Animated", (6, 0, 0), material=mat)
        anim.animation_data_create()
        twin_a = make_cube("TwinA", (9, 0, 0), material=mat)
        twin_b = make_cube("TwinB", (12, 0, 0), material=mat)
        twin_b.hide_viewport = True
        objs = scan.scan_objects(bpy.context)
        by = {o.name: o for o in objs}
        check(by["Child"].eligible is False and "hierarchy" in by["Child"].ineligible_reason,
              "child in a hierarchy is skipped")
        check(by["Parent"].eligible is False and "hierarchy" in by["Parent"].ineligible_reason,
              "parent in a hierarchy is skipped")
        check(by["Animated"].eligible is False and "animation" in by["Animated"].ineligible_reason,
              "animated object is skipped")
        check(by["TwinB"].hidden is True, "hidden object is flagged hidden")
        plan = build_link_plan(objs)
        planned = {n for op in plan.operations for n in (op.canonical, *op.relink)}
        check(not (planned & {"Parent", "Child", "Animated"}), "skipped objects are not in any link group")
        check(child.parent is parent and parent.location.x == 0, "hierarchy left unchanged by analysis")
    run_case(case_hierarchy_animation_hidden)

    # --- apply keeps the user's selection and active object ---
    def case_apply_keeps_selection():
        fresh_scene()
        mat = bpy.data.materials.new("S")
        a = make_cube("Sel_A", (0, 0, 0), material=mat)
        b = make_cube("Sel_B", (3, 0, 0), material=mat)
        make_cube("Sel_C", (6, 0, 0), material=mat)
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        a.select_set(True)
        b.select_set(True)
        bpy.context.view_layer.objects.active = b
        objs = scan.scan_objects(bpy.context)
        plan = build_link_plan(objs)
        operations.apply_link_plan(bpy.context, plan, plan_signature(objs))
        selected = sorted(o.name for o in bpy.context.view_layer.objects if o.select_get())
        check(selected == ["Sel_A", "Sel_B"], f"selection unchanged after apply (got {selected})")
        check(bpy.context.view_layer.objects.active.name == "Sel_B", "active object unchanged after apply")
    run_case(case_apply_keeps_selection)

    # --- large scene: 1500 objects, 10 shapes, scan and plan stay correct ---
    def case_large_scene():
        import time
        fresh_scene()
        coll = bpy.context.scene.collection
        verts = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                 (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
        faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        mat = bpy.data.materials.new("Bulk")
        shapes = []
        for k in range(10):
            # Shape k: a cube whose top is pushed up by k * 0.1 (distinct geometry per shape).
            v = [(x, y, z + (0.1 * k if z > 0 else 0)) for x, y, z in verts]
            shapes.append(v)
        for i in range(1500):
            mesh = bpy.data.meshes.new(f"Bulk_{i:04d}")
            mesh.from_pydata(shapes[i % 10], [], faces)
            mesh.update()
            mesh.materials.append(mat)
            obj = bpy.data.objects.new(f"Bulk_{i:04d}", mesh)
            obj.location = (i * 2.5, 0, 0)
            coll.objects.link(obj)
        t0 = time.perf_counter()
        objs = scan.scan_objects(bpy.context)
        t1 = time.perf_counter()
        plan = build_link_plan(objs)
        t2 = time.perf_counter()
        log(f"LARGE scan={t1 - t0:.2f}s plan={t2 - t1:.2f}s objects={len(objs)} groups={len(plan.operations)}")
        check(len(objs) == 1500, "all 1500 objects scanned")
        check(len(plan.operations) == 10, "10 distinct shapes give 10 link groups")
        check(sum(len(op.relink) for op in plan.operations) == 1490, "1490 duplicates relinked")
        check(t1 - t0 < 60, "large scan finishes within 60 s")
    run_case(case_large_scene)

    # --- repeated enable/disable cycles, no stale state ---
    def case_repeat_cycles():
        for _ in range(3):
            meshforge.unregister()
            meshforge.register()
        fresh_scene()
        check(bpy.ops.meshforge.analyze() == {"FINISHED"}, "analyze works after cycles")
    run_case(case_repeat_cycles)

    meshforge.unregister()

except Exception:
    failures.append("bootstrap")
    log("BOOTSTRAP ERROR\n" + traceback.format_exc())

log(f"SUMMARY passes={passes} failures={len(failures)} {failures}")
log("END_OK" if not failures else "FAILED")
_log.close()
os._exit(0 if not failures else 1)
