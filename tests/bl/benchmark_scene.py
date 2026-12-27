"""Synthetic scene builder shared by benchmark and profiling. Run inside Blender."""
import sys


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
