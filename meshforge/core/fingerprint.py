"""Mesh fingerprints. Pure Python.

An exact fingerprint covers vertex order, quantized coordinates and face
index lists. Two meshes with the same geometry but a different vertex order
get DIFFERENT fingerprints (a deliberate conservative choice: no false merges).

Known limit: coordinates are rounded to a grid of size `tolerance`. Two values
straddling a rounding boundary can land in different cells, so a near-identical
mesh may be missed. This only causes missed duplicates, never false ones.
"""
from __future__ import annotations

import hashlib
import math
from collections import Counter
from collections.abc import Sequence

DEFAULT_TOLERANCE = 1e-5


def structural_key(vertex_count: int, face_sizes: Sequence[int]) -> tuple:
    """Cheap prefilter: meshes with different keys can never be exact duplicates."""
    return (vertex_count, len(face_sizes), tuple(sorted(Counter(face_sizes).items())))


def mesh_fingerprint(vertices: Sequence[Sequence[float]],
                     faces: Sequence[Sequence[int]],
                     tolerance: float = DEFAULT_TOLERANCE) -> str:
    """Deterministic SHA-256 over quantized coordinates and face indices."""
    if tolerance <= 0:
        raise ValueError("tolerance must be positive")
    scale = 1.0 / tolerance
    h = hashlib.sha256()
    h.update(f"v{len(vertices)}f{len(faces)}|".encode())
    for co in vertices:
        x, y, z = co[0], co[1], co[2]
        if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
            raise ValueError("non-finite vertex coordinate")
        h.update(f"{round(x * scale)},{round(y * scale)},{round(z * scale)};".encode())
    h.update(b"|")
    for face in faces:
        h.update((",".join(str(i) for i in face) + ";").encode())
    return h.hexdigest()
