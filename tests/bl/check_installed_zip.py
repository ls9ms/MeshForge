"""Check that the built extension ZIP, installed into an isolated Blender config, enables and works.

Run after `extension install-file` with BLENDER_USER_* pointed at a throwaway folder.
Log path is the argument after "--". END_OK or FAILED is the final line.
"""
import os
import sys
import traceback

LOG = sys.argv[sys.argv.index("--") + 1]
_fh = open(LOG, "w", encoding="utf-8", buffering=1)
_fh.write("START\n")
fails = []


def log(msg):
    _fh.write(str(msg) + "\n")


def check(cond, label):
    log(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails.append(label)


try:
    import bpy
    log("imported bpy")
    import addon_utils
    log("imported addon_utils")
    log(f"BPY_VERSION {bpy.app.version_string}")
    module = "bl_ext.user_default.meshforge"
    log("enabling " + module)
    addon_utils.enable(module, default_set=True, persistent=False)
    log("enable returned")
    mod = sys.modules.get(module)
    check(mod is not None, "extension module imported after enable")
    check(hasattr(bpy.types.Scene, "meshforge"), "scene property registered")
    check(bpy.ops.meshforge.analyze.poll() is not None, "analyze operator registered")

    # Not read_factory_settings: that resets preferences and disables the extension under test.
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    mat = bpy.data.materials.new("Z")
    for i in range(2):
        bpy.ops.mesh.primitive_cube_add(location=(i * 3, 0, 0))
        bpy.context.active_object.data.materials.append(mat)
    check(bpy.ops.meshforge.analyze() == {"FINISHED"}, "analyze runs on installed build")
    check(bpy.ops.meshforge.apply_links() == {"FINISHED"}, "apply_links runs on installed build")
    check(bpy.data.collections.get("MeshForge_Optimized") is not None, "optimized collection created")

    addon_utils.disable(module, default_set=True)
    check(not hasattr(bpy.types.Scene, "meshforge"), "disable unregisters cleanly")
    addon_utils.enable(module, default_set=True, persistent=False)
    check(hasattr(bpy.types.Scene, "meshforge"), "re-enable registers again")
    addon_utils.disable(module, default_set=True)
except Exception:
    fails.append("bootstrap")
    log("BOOTSTRAP ERROR\n" + traceback.format_exc())

log(f"SUMMARY failures={len(fails)} {fails}")
log("END_OK" if not fails else "FAILED")
_fh.close()
os._exit(0 if not fails else 1)
