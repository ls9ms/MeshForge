"""Export validation. Pure logic: no bpy imports.

Errors block export. Warnings are shown but do not block.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from .budget import BudgetProfile
from .metrics import ObjectMetrics

SAFE_NAME = re.compile(r"^[A-Za-z0-9_\-.]+$")
_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9_\-.]")


@dataclass(frozen=True)
class Issue:
    rule_id: str
    severity: str  # "error" | "warning"
    object_name: str
    message: str


def sanitize_name(name: str) -> str:
    return _UNSAFE_CHARS.sub("_", name)


def validate_export(objects: list[ObjectMetrics], profile: BudgetProfile) -> list[Issue]:
    issues: list[Issue] = []
    for o in objects:
        sx, sy, sz = o.scale
        if min(sx, sy, sz) < 0:
            issues.append(Issue("EX001", "error", o.name,
                                "negative scale: mirrored transform; apply or fix before export"))
        ax, ay, az = abs(sx), abs(sy), abs(sz)
        if max(ax, ay, az) - min(ax, ay, az) > 1e-6:
            issues.append(Issue("EX002", "warning", o.name,
                                "non-uniform scale; engines may not preserve it as expected"))
        if not SAFE_NAME.match(o.name):
            issues.append(Issue("EX003", "warning", o.name,
                                "name has characters that engines may rewrite"))
        if o.evaluated_tris > profile.max_tris_per_object:
            issues.append(Issue("EX004", "warning", o.name,
                                f"{o.evaluated_tris:,} triangles exceeds profile {profile.max_tris_per_object:,}"))
    counts = Counter(sanitize_name(o.name) for o in objects)
    for clean, n in sorted(counts.items()):
        if n > 1:
            issues.append(Issue("EX005", "error", clean,
                                f"{n} objects collide after name sanitizing"))
    order = {"error": 0, "warning": 1}
    issues.sort(key=lambda i: (order[i.severity], i.rule_id, i.object_name))
    return issues


def blocking(issues: list[Issue]) -> list[Issue]:
    return [i for i in issues if i.severity == "error"]
