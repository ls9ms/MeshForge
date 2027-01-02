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
from array import array
from collections import Counter
from collections.abc import Sequence

DEFAULT_TOLERANCE = 1e-5


def structural_key(vertex_count: int, face_sizes: Sequence[int]) -> tuple:
    """Cheap prefilter: meshes with different keys can never be exact duplicates."""
    return (vertex_count, len(face_sizes), tuple(sorted(Counter(face_sizes).items())))


def _quantize(values: Sequence[float], tolerance: float, what: str) -> array:
    if not all(map(math.isfinite, values)):
        raise ValueError(f"non-finite {what}")
    scale = 1.0 / tolerance
    try:
        return array("q", [round(c * scale) for c in values])
    except OverflowError:
        raise ValueError(f"{what} too large for tolerance") from None


def mesh_fingerprint_flat(coords: Sequence[float], loop_counts: Sequence[int],
                          loop_indices: Sequence[int],
                          tolerance: float = DEFAULT_TOLERANCE,
                          material_indices: Sequence[int] | None = None,
                          uv_layers: Sequence[Sequence[float]] = ()) -> str:
    """Fast path: flat coordinates (x,y,z per vertex), per-face corner counts, flat corner indices.

    Optional: per-face material indices (one per face) and UV layers (flat u,v per loop,
    one sequence per layer). Two meshes with the same geometry but different face material
    assignments or UVs get different fingerprints, so a link plan can never copy one object's
    materials or UVs onto another. Omitting them keeps the geometry-only hash.

    Bulk integer arrays are hashed in one pass, so large meshes avoid per-vertex Python formatting.
    """
    if tolerance <= 0:
        raise ValueError("tolerance must be positive")
    if len(coords) % 3:
        raise ValueError("coords must be a flat list of x,y,z triples")
    quantized = _quantize(coords, tolerance, "vertex coordinate")
    h = hashlib.sha256()
    h.update(f"v{len(coords) // 3}f{len(loop_counts)}|".encode())
    h.update(quantized.tobytes())
    h.update(b"|")
    h.update(array("q", loop_counts).tobytes())
    h.update(array("q", loop_indices).tobytes())
    if material_indices is not None:
        if len(material_indices) != len(loop_counts):
            raise ValueError("need one material index per face")
        h.update(b"|m|")
        h.update(array("q", material_indices).tobytes())
    for layer in uv_layers:
        if len(layer) != 2 * len(loop_indices):
            raise ValueError("UV layer needs u,v per loop")
        h.update(b"|uv|")
        h.update(_quantize(layer, tolerance, "UV coordinate").tobytes())
    return h.hexdigest()


def mesh_fingerprint(vertices: Sequence[Sequence[float]],
                     faces: Sequence[Sequence[int]],
                     tolerance: float = DEFAULT_TOLERANCE) -> str:
    """Deterministic SHA-256 over quantized coordinates and face indices."""
    coords = [c for v in vertices for c in v[:3]]
    return mesh_fingerprint_flat(
        coords,
        [len(f) for f in faces],
        [i for f in faces for i in f],
        tolerance,
    )
