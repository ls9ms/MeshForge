"""Pure metric helpers and data records. No bpy imports."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field


@dataclass
class ObjectMetrics:
    name: str
    mesh_name: str
    source_tris: int = 0
    evaluated_tris: int = 0
    material_slots: int = 0
    material_key: tuple[str, ...] = ()
    fingerprint: str | None = None
    degenerate_faces: int = 0
    hidden: bool = False
    eligible: bool = True
    ineligible_reason: str = ""
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0)


@dataclass
class ImageInfo:
    name: str
    width: int = 0
    height: int = 0
    channels: int = 4
    bytes_per_channel: int = 1
    missing: bool = False


@dataclass
class SceneSummary:
    mesh_objects: int
    unique_meshes: int
    source_tris_total: int
    evaluated_tris_total: int
    unique_materials: int
    unique_images: int
    missing_images: int
    texture_bytes_estimate: int
    hidden_objects: int


def triangles_from_face_sizes(sizes: Iterable[int]) -> int:
    """Triangle count of a polygon soup: an n-gon fans into n-2 triangles."""
    return sum(n - 2 for n in sizes if n >= 3)


def texture_bytes(width: int, height: int, channels: int = 4,
                  bytes_per_channel: int = 1, mipmaps: bool = True) -> int:
    """Decoded (uncompressed) size estimate. Full mip chain adds about one third."""
    if width <= 0 or height <= 0:
        raise ValueError("texture dimensions must be positive")
    base = width * height * channels * bytes_per_channel
    return base * 4 // 3 if mipmaps else base


def summarize(objects: list[ObjectMetrics], images: list[ImageInfo]) -> SceneSummary:
    """Scene totals. Instanced objects count once in unique_meshes, every time in evaluated tris."""
    unique_images = [i for i in images if not i.missing]
    materials: set[str] = set()
    for o in objects:
        materials.update(m for m in o.material_key if m)
    return SceneSummary(
        mesh_objects=len(objects),
        unique_meshes=len({o.mesh_name for o in objects}),
        source_tris_total=sum(o.source_tris for o in objects),
        evaluated_tris_total=sum(o.evaluated_tris for o in objects),
        unique_materials=len(materials),
        unique_images=len(images),
        missing_images=sum(1 for i in images if i.missing),
        texture_bytes_estimate=sum(
            texture_bytes(i.width, i.height, i.channels, i.bytes_per_channel)
            for i in unique_images if i.width > 0 and i.height > 0
        ),
        hidden_objects=sum(1 for o in objects if o.hidden),
    )
