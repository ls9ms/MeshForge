"""Prepare an isolated, idle GUI Blender window for the manual N-panel visual proof.

Installs nothing itself: run it in an isolated config where the tested ZIP is already installed.
It builds the demo fixture, saves it as a uniquely named file (so the window title identifies
this test window), runs Analyze, and opens the 3D View sidebar. It then stays idle and does
not exit, so the window can be inspected and clicked by hand.

blender-launcher.exe --factory-startup --python tests/ui/prepare_visual_test.py -- <outdir> <log>
"""
import os
import sys
import traceback

import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUTDIR, LOG = ARGS[0], ARGS[1]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BLEND_NAME = "MF_PANEL_TEST_fixture.blend"
_fh = open(LOG, "w", encoding="utf-8", buffering=1)


def log(msg):
    _fh.write(str(msg) + "\n")


def build_demo():
    import bmesh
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
                return win, area, next(r for r in area.regions if r.type == "UI")
    return None


def start():
    try:
        import addon_utils
        mod = addon_utils.enable("bl_ext.user_default.meshforge", default_set=True, persistent=True)
        loaded = mod is not None
        log(f"ENABLE_INSTALLED loaded={loaded}")
        if not loaded:
            raise RuntimeError("installed meshforge extension did not enable")
        build_demo()
        os.makedirs(OUTDIR, exist_ok=True)
        path = os.path.join(OUTDIR, BLEND_NAME)
        bpy.ops.wm.save_as_mainfile(filepath=path)
        log(f"SAVED {path}")
        found = find_view3d()
        if found is None:
            raise RuntimeError("no 3D viewport")
        win, area, region = found
        area.spaces.active.show_region_ui = True
        with bpy.context.temp_override(window=win, area=area, region=region):
            res = bpy.ops.meshforge.analyze()
        log(f"ANALYZE {res}")
        log("READY_IDLE")
    except Exception:
        log("PREP ERROR\n" + traceback.format_exc())
    # Deliberately no exit: the window stays open and idle for the manual check.


try:
    log(f"BPY_VERSION {bpy.app.version_string}")
    bpy.app.timers.register(start, first_interval=3.0)
except Exception:
    log("BOOTSTRAP ERROR\n" + traceback.format_exc())
