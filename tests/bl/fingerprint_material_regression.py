"""Regression: Optimized Copy must not link meshes that differ only in face materials or UVs.

Run inside Blender (headless). Last log line is END_OK or FAILED.
blender -b --factory-startup --python tests/bl/fingerprint_material_regression.py -- <outdir> <log>
"""
import os
import sys
import traceback

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUTDIR, LOG = ARGS[0], ARGS[1]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.makedirs(OUTDIR, exist_ok=True)
_fh = open(LOG, "w", encoding="utf-8", buffering=1)
fails: list[str] = []


def log(msg):
    _fh.write(str(msg) + "\n")


def check(cond, label):
    log(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails.append(label)


def main():
    import bpy
    sys.path.insert(0, REPO)
    import meshforge  # noqa: F401
    from meshforge.bl import scan
    from meshforge.core.plan import build_link_plan

    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Deterministic geometry: explicit cube (from_pydata), not a primitive op, so loop order
    # and UVs are identical in every run. Loop-index UVs avoid any dependence on vertex order.
    verts = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]

    def make(name, face_mat=0, uv_shift=0.0):
        me = bpy.data.meshes.new(name + "_mesh")
        me.from_pydata(verts, [], faces)
        me.update()
        for m in ("M1", "M2"):  # shared datablocks: object-level slot names must match for a link
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        for p in me.polygons:
            p.material_index = face_mat
        uv = me.uv_layers.new(name="UVMap")
        for i in range(len(me.loops)):
            uv.data[i].uv = ((i * 0.37) % 1.0 + uv_shift, (i * 0.61) % 1.0)
        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)
        return obj

    # same geometry; A and C identical; B differs in face material; D differs in UV only
    a = make("A")
    c = make("C")
    c.location = (5, 0, 0)
    b_obj = make("B", face_mat=0)
    for p in b_obj.data.polygons[:3]:
        p.material_index = 1
    b_obj.location = (10, 0, 0)
    d = make("D", uv_shift=0.25)
    d.location = (15, 0, 0)

    metrics = {m.name: m for m in scan.scan_objects(bpy.context) if m.name in ("A", "B", "C", "D")}
    check(len(metrics) == 4, "all four objects scanned")
    fa, fb, fc, fd = (metrics[n].fingerprint for n in ("A", "B", "C", "D"))
    check(fa is not None and fa == fc, "identical objects share a fingerprint")
    check(fb != fa, "face material difference changes fingerprint")
    check(fd != fa, "UV difference changes fingerprint")

    plan = build_link_plan(list(metrics.values()))
    groups = [tuple(sorted((op.canonical,) + tuple(op.relink))) for op in plan.operations]
    check(("A", "C") in groups, "A and C are linked")
    check(all("B" not in g and "D" not in g for g in groups), "B and D are not linked to A")

    log("END_OK" if not fails else "FAILED " + "; ".join(fails))
    _fh.close()


try:
    main()
except Exception:
    log("FAILED exception: " + traceback.format_exc())
    _fh.close()
    raise
