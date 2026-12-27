"""Budget profiles.

Values are editable example defaults, NOT engine limits. They are plain data
so users can override them; they are not claims about any engine.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

SCHEMA_VERSION = 1


@dataclass(frozen=True)
class BudgetProfile:
    key: str
    label: str
    max_mesh_objects: int
    max_tris_per_object: int
    max_scene_tris: int
    max_texture_size: int
    max_material_slots: int

    def to_dict(self) -> dict:
        return asdict(self)


PROFILES: dict[str, BudgetProfile] = {
    p.key: p
    for p in (
        BudgetProfile("mobile", "Mobile (example)", 300, 20_000, 300_000, 1024, 4),
        BudgetProfile("desktop", "Desktop (example)", 1_500, 150_000, 3_000_000, 2048, 8),
        BudgetProfile("hero", "Hero props (example)", 500, 500_000, 10_000_000, 4096, 16),
    )
}


def get_profile(key: str) -> BudgetProfile:
    try:
        return PROFILES[key]
    except KeyError:
        raise ValueError(f"unknown budget profile: {key!r}") from None
