"""Deterministic optimization plans. Pure logic.

A plan never mutates anything. It describes what an apply step would do.
The signature lets apply refuse a plan made against a scene that has changed.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from .metrics import ObjectMetrics

OP_LINK_DUPLICATE_MESH = "MF-OP-LINK-MESH"


@dataclass(frozen=True)
class LinkOperation:
    op_id: str
    canonical: str            # object whose mesh becomes the shared mesh
    relink: tuple[str, ...]   # output copies that will use the canonical mesh
    reason: str
    risk: str


@dataclass(frozen=True)
class Plan:
    signature: str
    operations: tuple[LinkOperation, ...]
    skipped: tuple[str, ...]

    @property
    def relinked_count(self) -> int:
        return sum(len(op.relink) for op in self.operations)


def plan_signature(objects: list[ObjectMetrics]) -> str:
    """Hash of everything the plan depends on. Order-independent."""
    h = hashlib.sha256()
    for o in sorted(objects, key=lambda x: x.name):
        h.update(repr((o.name, o.mesh_name, o.fingerprint, o.material_key,
                       o.eligible, o.hidden)).encode())
    return h.hexdigest()


def build_link_plan(objects: list[ObjectMetrics]) -> Plan:
    groups: dict[tuple, list[str]] = {}
    for o in objects:
        if o.eligible and o.fingerprint is not None:
            groups.setdefault((o.fingerprint, o.material_key), []).append(o.name)

    ops = []
    for key in sorted(groups, key=lambda k: min(groups[k])):
        names = sorted(groups[key])
        if len(names) < 2:
            continue
        canonical, rest = names[0], tuple(names[1:])
        ops.append(LinkOperation(
            OP_LINK_DUPLICATE_MESH, canonical, rest,
            f"{len(names)} objects share identical geometry and material slots",
            "Shared mesh: one edit affects all linked copies in the output.",
        ))

    skipped = tuple(
        f"{o.name}: {o.ineligible_reason}" for o in sorted(objects, key=lambda x: x.name)
        if not o.eligible
    )
    return Plan(plan_signature(objects), tuple(ops), skipped)
