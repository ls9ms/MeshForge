"""Headless scan/report benchmark on synthetic scenes. Run inside Blender.

blender-launcher.exe -b --factory-startup --python tests/bl/benchmark.py -- <outdir> <log>

Records wall time (median of REPEATS) for scan, evaluate, link plan and report writing,
plus process peak working set (Windows). Nothing is measured for GPU, FPS or engine cost.
"""
import ctypes
import json
import os
import platform
import statistics
import sys
import time

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUTDIR, LOG = ARGS[0], ARGS[1]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REPEATS = 3
SIZES = [("small", 200), ("medium", 2000), ("large", 5000), ("xlarge", 10000)]

_fh = open(LOG, "w", encoding="utf-8", buffering=1)


def log(msg):
    _fh.write(str(msg) + "\n")


def peak_working_set_mb() -> float:
    class PMC(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    psapi = ctypes.WinDLL("psapi")
    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(PMC), ctypes.c_ulong]
    ok = psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    if not ok:
        raise OSError("GetProcessMemoryInfo failed")
    return round(pmc.PeakWorkingSetSize / (1024 * 1024), 1)


def build_scene(bpy, count: int):
    """Half unique geometry, half exact duplicates of one of 20 shapes, so duplicate search is exercised."""
    import bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = bpy.data.materials.new("Bench")
    shapes = []
    for k in range(20):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0 + 0.05 * k)
        mesh = bpy.data.meshes.new(f"shape_{k}")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        shapes.append(mesh)
    coll = bpy.context.scene.collection
    for i in range(count):
        mesh = shapes[i % 20].copy() if i % 2 == 0 else shapes[i % 20]
        mesh.name = f"mesh_{i}"
        obj = bpy.data.objects.new(f"obj_{i}", mesh)
        obj.location = ((i % 100) * 2.5, (i // 100) * 2.5, 0.0)
        coll.objects.link(obj)
    bpy.context.view_layer.update()


def once(fn):
    """Time one run of a destructive operation (apply, LOD). Returns (seconds, result)."""
    t0 = time.perf_counter()
    result = fn()
    return time.perf_counter() - t0, result


def timed(fn, repeats=REPEATS):
    samples = []
    result = None
    for _ in range(repeats):
        t0 = time.perf_counter()
        result = fn()
        samples.append(time.perf_counter() - t0)
    return statistics.median(samples), result


try:
    import bpy
    sys.path.insert(0, REPO)
    import meshforge  # noqa: F401
    from meshforge.bl import operations, report as report_module, scan
    from meshforge.bl.lod import create_lods as lod_create, current_signature as lod_current_signature
    from meshforge.core.lod import plan_lods
    from meshforge.core.plan import plan_signature
    from meshforge.core.budget import get_profile
    from meshforge.core.plan import build_link_plan
    from meshforge.core.rules import evaluate
    from meshforge.core.metrics import summarize

    env = {
        "blender": bpy.app.version_string,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "repeats": REPEATS,
        "method": "median wall time (time.perf_counter) over repeats; scene built via bmesh/data API",
    }
    log("ENV " + json.dumps(env))
    rows = []
    for label, count in SIZES:
        build_scene(bpy, count)
        profile = get_profile("desktop")
        t_scan, objs = timed(lambda: scan.scan_objects(bpy.context))
        t_images, images = timed(scan.scan_images)
        t_eval, findings = timed(lambda: evaluate(objs, images, profile))
        t_plan, plan = timed(lambda: build_link_plan(objs))
        out_dir = os.path.join(OUTDIR, label)
        os.makedirs(out_dir, exist_ok=True)
        t_report, paths = timed(lambda: report_module.write_reports(bpy.context, out_dir, "desktop",
                                                                    timestamp_utc="2026-01-01T00:00:00Z"))
        size_kb = round(sum(os.path.getsize(p) for p in paths.values()) / 1024, 1)
        s = summarize(objs, images)
        row = {
            "size": label,
            "objects": count,
            "unique_meshes": s.unique_meshes,
            "evaluated_tris": s.evaluated_tris_total,
            "findings": len(findings),
            "link_groups": len(plan.operations),
            "scan_s": round(t_scan, 4),
            "images_s": round(t_images, 4),
            "evaluate_s": round(t_eval, 4),
            "plan_s": round(t_plan, 4),
            "report_s": round(t_report, 4),
            "report_kb": size_kb,
            "peak_working_set_mb": peak_working_set_mb(),
        }
        # Optimization timings, each on a fresh scene of this size (no leftover output between runs).
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build_scene(bpy, count)
        objs_o = scan.scan_objects(bpy.context)
        plan_o = build_link_plan(objs_o)
        t_apply, _ = once(lambda: operations.apply_link_plan(bpy.context, plan_o, plan_signature(objs_o)))
        apply_objs = len(bpy.data.collections[operations.OUTPUT_COLLECTION].objects)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build_scene(bpy, count)
        objs_l = scan.scan_objects(bpy.context)
        lod_plan = plan_lods(objs_l)
        lod_sig = lod_current_signature(bpy.context)
        t_lod, lod_results = once(lambda: lod_create(bpy.context, lod_plan, lod_sig))
        row["apply_s"] = round(t_apply, 4)
        row["apply_output_objects"] = apply_objs
        row["lod_s"] = round(t_lod, 4)
        row["lod_objects"] = len(lod_results)
        rows.append(row)
        log("ROW " + json.dumps(row))
        bpy.ops.wm.read_factory_settings(use_empty=True)
    log("RESULTS " + json.dumps(rows))
    log("END_OK")
except Exception:
    import traceback
    log("FAILED\n" + traceback.format_exc())

_fh.close()
os._exit(0)
