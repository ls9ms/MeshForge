"""LOD planning. Pure logic: no bpy imports.

A plan lists which objects get which LOD levels and the triangle target.
Targets are requests for the decimator, not guarantees. The Blender layer
reports actual triangle counts after decimation.
"""
from __future__ import annotations

from dataclasses import dataclass

from .metrics import ObjectMetrics
from .plan import plan_signature

LOD_LEVELS: tuple[tuple[str, float], ...] = (("LOD1", 0.5), ("LOD2", 0.25), ("LOD3", 0.1))
MIN_SOURCE_TRIS = 200  # below this, decimation rarely helps and is skipped


@dataclass(frozen=True)
class LodItem:
    source: str
    lod_name: str
    ratio: float
    source_tris: int
    target_tris: int


@dataclass(frozen=True)
class LodPlan:
    signature: str
    items: tuple[LodItem, ...]
    skipped: tuple[str, ...]


def plan_lods(objects: list[ObjectMetrics],
              levels: tuple[tuple[str, float], ...] = LOD_LEVELS,
              min_source_tris: int = MIN_SOURCE_TRIS) -> LodPlan:
    items: list[LodItem] = []
    skipped: list[str] = []
    for o in sorted(objects, key=lambda x: x.name):
        if not o.eligible:
            skipped.append(f"{o.name}: {o.ineligible_reason}")
            continue
        if o.evaluated_tris < min_source_tris:
            skipped.append(f"{o.name}: under {min_source_tris} triangles")
            continue
        for label, ratio in levels:
            items.append(LodItem(
                source=o.name,
                lod_name=f"{o.name}_{label}",
                ratio=ratio,
                source_tris=o.source_tris,
                target_tris=max(1, round(o.source_tris * ratio)),
            ))
    return LodPlan(plan_signature(objects), tuple(items), tuple(skipped))
