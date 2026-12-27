"""MeshForge Blender extension entry point.

No top-level bpy import here, so meshforge.core stays importable outside Blender.
"""


def register():
    from .bl import ui
    ui.register()


def unregister():
    from .bl import ui
    ui.unregister()
