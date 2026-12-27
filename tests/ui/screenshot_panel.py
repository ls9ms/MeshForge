"""Visual smoke test: MeshForge N-panel in an isolated GUI Blender session.

Runs with factory startup (no user preferences). Blender captures its own window with
bpy.ops.screen.screenshot. Python cannot change the sidebar tab (active_panel_category is
read-only), so the script takes a first screenshot, then waits for a flag file. The tester
clicks the MeshForge tab and creates the flag; the script takes the second screenshot.

blender-launcher.exe --factory-startup --python tests/ui/screenshot_panel.py -- <outdir> <log>
A watchdog exits the process after WATCHDOG_S seconds.
"""
import os
import sys
import traceback

import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUTDIR, LOG = ARGS[0], ARGS[1]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FLAG = os.path.join(OUTDIR, "continue.flag")
WATCHDOG_S = 300
_fh = open(LOG, "w", encoding="utf-8", buffering=1)
_state = {"view": None}


def log(msg):
    _fh.write(str(msg) + "\n")


def finish(code):
    log("END_OK" if code == 0 else "FAILED")
    _fh.close()
    os._exit(code)


def build_demo():
    """Demo scene: duplicated spheres, a shared instance, a plain cube and a modified object."""
    import bmesh
    # No read_factory_settings: reloading the file inside a GUI timer crashed Blender earlier.
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    mat = bpy.data.materials.new("Rock")
    coll = bpy.context.scene.collection
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=1.0)
    base = bpy.data.meshes.new("Rock_mesh")
    bm.to_mesh(base)
    bm.free()
    base.materials.append(mat)
    for i in range(12):
        mesh = base.copy() if i else base
        obj = bpy.data.objects.new(f"Rock_{i:02d}", mesh)
        obj.location = (i * 2.5, 0, 0)
        coll.objects.link(obj)
    inst = bpy.data.objects.new("Rock_instance", base)
    inst.location = (0, 5, 0)
    coll.objects.link(inst)
    bpy.ops.mesh.primitive_cube_add(location=(0, -5, 0))
    bpy.context.active_object.name = "Crate"
    bpy.context.active_object.data.materials.append(mat)
    bpy.ops.mesh.primitive_cube_add(location=(4, -5, 0))
    bev = bpy.context.active_object
    bev.name = "Crate_beveled"
    bev.modifiers.new("Bevel", "BEVEL")
    bpy.context.view_layer.update()


def find_view3d():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                region = next(r for r in area.regions if r.type == "UI")
                return win, area, region
    return None


def shot(win, area, region, name):
    path = os.path.join(OUTDIR, name)
    with bpy.context.temp_override(window=win, area=area, region=region):
        bpy.ops.screen.screenshot(filepath=path)
    ok = os.path.exists(path) and os.path.getsize(path) > 0
    log(f"SCREENSHOT {name} ok={ok} bytes={os.path.getsize(path) if ok else 0}")
    return ok


def start():
    log("GUI up; building demo scene")
    build_demo()
    log("demo built")
    found = find_view3d()
    if found is None:
        log("NO_VIEW3D")
        finish(1)
    win, area, region = found
    area.spaces.active.show_region_ui = True
    _state["view"] = (win, area, region)
    with bpy.context.temp_override(window=win, area=area, region=region):
        res = bpy.ops.meshforge.analyze()
    log(f"ANALYZE {res}")
    os.makedirs(OUTDIR, exist_ok=True)
    if os.path.exists(FLAG):
        os.remove(FLAG)
    shot(win, area, region, "panel_sidebar_before_click.png")
    log("WAITING_FOR_FLAG " + FLAG)


def poll():
    if _state["view"] is None:
        return 0.5
    if os.path.exists(FLAG):
        win, area, region = _state["view"]
        ok = shot(win, area, region, "meshforge_panel.png")
        finish(0 if ok else 1)
    return 0.5


def watchdog():
    log("WATCHDOG timeout")
    finish(1)


try:
    log(f"BPY_VERSION {bpy.app.version_string}")
    sys.path.insert(0, REPO)
    import meshforge
    meshforge.register()
    log("registered")
    bpy.app.timers.register(start, first_interval=3.0)
    bpy.app.timers.register(poll, first_interval=3.5)
    bpy.app.timers.register(watchdog, first_interval=WATCHDOG_S)
except Exception:
    log("BOOTSTRAP ERROR\n" + traceback.format_exc())
    finish(1)
