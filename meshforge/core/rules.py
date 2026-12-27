"""Finding rules. Pure logic over ObjectMetrics / ImageInfo records."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .budget import BudgetProfile
from .metrics import ImageInfo, ObjectMetrics

SEVERITY_RANK = {"critical": 3, "warning": 2, "info": 1}


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str  # "critical" | "warning" | "info"
    title: str
    objects: tuple[str, ...]
    evidence: str
    suggestion: str
    risk: str
    est_tris_saved: int | None = None  # None = not estimable; never guessed


def evaluate(objects: list[ObjectMetrics], images: list[ImageInfo],
             profile: BudgetProfile) -> list[Finding]:
    findings: list[Finding] = []
    n = len(objects)

    if n > profile.max_mesh_objects:
        findings.append(Finding(
            "MF001", "warning", "Too many mesh objects", (),
            f"{n} mesh objects, profile limit {profile.max_mesh_objects}",
            "Combine static, compatible pieces or reuse repeated props as instances.",
            "Fewer objects reduce picking/editing granularity and can hurt culling.",
        ))

    over = sorted(o.name for o in objects if o.evaluated_tris > profile.max_tris_per_object)
    if over:
        findings.append(Finding(
            "MF002", "warning", "Object over triangle budget", tuple(over),
            f"{len(over)} object(s) above {profile.max_tris_per_object:,} evaluated triangles",
            "Review the mesh. Reduce only after checking silhouette and detail.",
            "Simplification can remove intended detail; it is not applied automatically.",
        ))

    total = sum(o.evaluated_tris for o in objects)
    if total > profile.max_scene_tris:
        findings.append(Finding(
            "MF003", "critical", "Scene over triangle budget", (),
            f"{total:,} evaluated triangles, profile limit {profile.max_scene_tris:,}",
            "Start with the largest objects in the object-level findings.",
            "Triangle count alone does not determine frame rate.",
        ))

    groups: dict[tuple, list[str]] = defaultdict(list)
    for o in objects:
        if o.eligible and o.fingerprint is not None:
            groups[(o.fingerprint, o.material_key)].append(o.name)
    dup_groups = [sorted(names) for names in groups.values() if len(names) > 1]
    if dup_groups:
        dup_objs = tuple(sorted(name for g in dup_groups for name in g))
        extra = sum(len(g) - 1 for g in dup_groups)
        findings.append(Finding(
            "MF004", "info", "Exact duplicate geometry", dup_objs,
            f"{len(dup_groups)} group(s); {extra} mesh datablock(s) could be shared",
            "Link duplicates to one mesh in an optimized copy (MeshForge plan).",
            "Shared mesh data: editing one object in edit mode edits all of them.",
        ))

    slots = sorted(o.name for o in objects if o.material_slots > profile.max_material_slots)
    if slots:
        findings.append(Finding(
            "MF005", "info", "Many material slots", tuple(slots),
            f"{len(slots)} object(s) above {profile.max_material_slots} material slots",
            "Check whether slots can share a material.",
            "Merging materials changes shading; review visually.",
        ))

    big = sorted(
        (i for i in images if not i.missing and max(i.width, i.height) > profile.max_texture_size),
        key=lambda i: i.name,
    )
    if big:
        findings.append(Finding(
            "MF006", "warning", "Texture larger than profile", tuple(i.name for i in big),
            ", ".join(f"{i.name} {i.width}x{i.height}" for i in big),
            "Downscale only a copy after reviewing texel density.",
            "Lower resolution loses detail; normal maps need care.",
        ))

    missing = sorted(i.name for i in images if i.missing)
    if missing:
        findings.append(Finding(
            "MF007", "warning", "Missing image files", tuple(missing),
            f"{len(missing)} image path(s) do not exist on disk",
            "Relink or repack the images before optimizing.",
            "Optimization cannot verify textures it cannot read.",
        ))

    degen = sorted(o.name for o in objects if o.degenerate_faces > 0)
    if degen:
        findings.append(Finding(
            "MF008", "warning", "Degenerate faces", tuple(degen),
            "zero-area faces detected", "Dissolve or repair in edit mode.",
            "Some zero-area faces are intentional; verify before removing.",
        ))

    findings.sort(key=lambda f: (-SEVERITY_RANK[f.severity], f.rule_id))
    return findings
