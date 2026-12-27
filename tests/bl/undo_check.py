"""Undo and side-effect check for every MeshForge operator. Run inside an isolated GUI Blender.

Undo needs a window context, and background mode disables it, so this runs as a GUI session:
blender-launcher.exe --factory-startup --python tests/bl/undo_check.py -- <log>
(the script finishes by itself and exits)

For each operator: snapshot the scene, run it, check what changed, undo (when the operator
is registered with UNDO), and check the snapshot matches the original again. Operators
without UNDO must leave the scene snapshot unchanged themselves.
"""
import os
import sys
import traceback

LOG = sys.argv[sys.argv.index("--") + 1]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_fh = open(LOG, "w", encoding="utf-8", buffering=1)
fails = []


def log(msg):
    _fh.write(str(msg) + "\n")


def check(cond, label):
    log(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails.append(label)


def snapshot(bpy):
    vl = bpy.context.view_layer
    objs = {}
    for o in bpy.data.objects:
        objs[o.name] = (
            o.type,
            o.data.name if o.data else None,
            tuple(round(v, 6) for v in o.location),
            tuple(round(v, 6) for v in o.scale),
            tuple(o.users_collection_names) if hasattr(o, "users_collection_names") else tuple(c.name for c in o.users_collection),
            tuple(s.material.name if s.material else "" for s in o.material_slots) if o.type == "MESH" else (),
        )
    return {
        "objects": objs,
        "meshes": sorted((m.name, len(m.vertices), m.users) for m in bpy.data.meshes),
        "materials": sorted(m.name for m in bpy.data.materials),
        "collections": sorted((c.name, tuple(sorted(o.name for o in c.objects))) for c in bpy.data.collections),
        "scene_children": sorted(c.name for c in bpy.context.scene.collection.children),
        "selected": sorted(o.name for o in vl.objects if o.select_get()),
        "active": vl.objects.active.name if vl.objects.active else None,
    }


def diff(a, b):
    out = []
    for k in a:
        if a[k] != b[k]:
            out.append(k)
    return out


def fixture(bpy):
    import bmesh
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    mat = bpy.data.materials.get("Undo") or bpy.data.materials.new("Undo")
    coll = bpy.context.scene.collection
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=1.0)
    base = bpy.data.meshes.new("Fix_mesh")
    bm.to_mesh(base)
    bm.free()
    base.materials.append(mat)
    for i in range(3):
        mesh = base.copy() if i else base
        o = bpy.data.objects.new(f"Fix_{i}", mesh)
        o.location = (i * 3.0, 0, 0)
        coll.objects.link(o)
    small = bpy.data.objects.new("Fix_small", bpy.data.meshes.new("small_mesh"))
    small.data.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    small.data.update()
    coll.objects.link(small)
    bpy.context.view_layer.objects.active = bpy.data.objects["Fix_0"]
    bpy.data.objects["Fix_0"].select_set(True)
    bpy.data.objects["Fix_1"].select_set(False)
    bpy.context.view_layer.update()
    # Save and reopen so the undo baseline is a real loaded file, like a user session.
    path = os.path.join(os.path.dirname(LOG), "undo_fixture.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)


def find_view3d(bpy):
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                return win, area, next(r for r in area.regions if r.type == "UI")
    raise RuntimeError("no 3D viewport in the session")


def undo_once(bpy):
    win, area, region = find_view3d(bpy)
    with bpy.context.temp_override(window=win, area=area, region=region):
        bpy.ops.ed.undo()


def push_baseline(bpy, label):
    win, area, region = find_view3d(bpy)
    with bpy.context.temp_override(window=win, area=area, region=region):
        bpy.ops.ed.undo_push(message=f"baseline {label}")


def run_op(bpy, label, call, undoable, setup=None, expect=None):
    fixture(bpy)
    if setup is not None:
        setup()
    if undoable:
        push_baseline(bpy, label)
    before = snapshot(bpy)
    try:
        result = call()
    except RuntimeError as exc:
        # Blender raises from bpy.ops when an operator reports ERROR; treat as cancelled.
        log(f"{label} reported error: {exc}")
        result = {"CANCELLED"}
    after = snapshot(bpy)
    changed = diff(before, after)
    log(f"{label}: result={result} changed={changed}")
    check(result == {"FINISHED"} or result == {"CANCELLED"}, f"{label} returns a known status")
    if expect is not None:
        check(result == expect, f"{label} result is {expect} (got {result})")
    if undoable:
        if result == {"FINISHED"}:
            check(changed != [], f"{label} made a change (test is meaningful)")
            log(f"DEBUG before-undo objects={sorted(after['objects'])}")
            undo_once(bpy)
            restored = snapshot(bpy)
            log(f"DEBUG after-undo objects={sorted(restored['objects'])} baseline={sorted(before['objects'])}")
            left = diff(before, restored)
            check(left == [], f"{label} undo restores scene, selection and data (left differing: {left})")
        else:
            check(changed == [], f"{label} cancelled and changed nothing")
    else:
        check(changed == [], f"{label} changed nothing (changed: {changed})")


def main():
    import addon_utils
    import bpy
    sys.path.insert(0, REPO)
    import meshforge  # noqa: F401
    import meshforge.bl.export  # noqa: F401
    meshforge.register()
    addon_utils.enable("io_scene_gltf2", default_set=False, persistent=False)
    log(f"BPY_VERSION {bpy.app.version_string}")

    out = os.path.dirname(LOG)
    run_op(bpy, "meshforge.analyze", lambda: bpy.ops.meshforge.analyze(), undoable=False)
    analyze = lambda: bpy.ops.meshforge.analyze()  # noqa: E731
    run_op(bpy, "meshforge.apply_links", lambda: bpy.ops.meshforge.apply_links(), undoable=True,
           setup=analyze)
    run_op(bpy, "meshforge.create_lods", lambda: bpy.ops.meshforge.create_lods(), undoable=True,
           setup=analyze)

    run_op(bpy, "meshforge.export_glb",
           lambda: bpy.ops.meshforge.export_glb(filepath=os.path.join(out, "undo_export.glb")),
           undoable=False, setup=lambda: bpy.ops.meshforge.create_lods(), expect={"FINISHED"})
    run_op(bpy, "meshforge.export_report", lambda: bpy.ops.meshforge.export_report(directory=out),
           undoable=False)
    meshforge.unregister()


def start():
    try:
        main()
    except Exception:
        fails.append("bootstrap")
        log("BOOTSTRAP ERROR\n" + traceback.format_exc())
    log(f"SUMMARY failures={len(fails)} {fails}")
    log("END_OK" if not fails else "FAILED")
    _fh.close()
    os._exit(0 if not fails else 1)


def watchdog():
    log("WATCHDOG timeout")
    _fh.close()
    os._exit(1)


import bpy  # noqa: E402
bpy.app.timers.register(start, first_interval=3.0)
bpy.app.timers.register(watchdog, first_interval=300)
