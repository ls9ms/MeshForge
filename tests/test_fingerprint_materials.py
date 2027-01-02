"""Fingerprint must separate meshes that differ only in face materials or UVs.

Pure Python. Run: python -m unittest discover -s tests -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from meshforge.core.fingerprint import mesh_fingerprint_flat  # noqa: E402

# Two quads sharing nothing: 4 verts, 2 faces, 8 loops (face0 loops 0-3, face1 loops 4-7).
COORDS = [0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0, 0, 0, 1, 1, 0, 1, 1, 1, 1, 0, 1, 1]
COUNTS = [4, 4]
INDICES = [0, 1, 2, 3, 4, 5, 6, 7]
UV = [0, 0, 1, 0, 1, 1, 0, 1] * 2


class MaterialAndUvFingerprint(unittest.TestCase):
    def fp(self, **kw):
        return mesh_fingerprint_flat(COORDS, COUNTS, INDICES, **kw)

    def test_geometry_only_hash_unchanged_when_new_args_omitted(self):
        self.assertEqual(self.fp(), mesh_fingerprint_flat(COORDS, COUNTS, INDICES, material_indices=None))

    def test_same_materials_and_uvs_match(self):
        a = self.fp(material_indices=[0, 1], uv_layers=[UV])
        b = self.fp(material_indices=[0, 1], uv_layers=[UV])
        self.assertEqual(a, b)

    def test_different_face_material_differs(self):
        self.assertNotEqual(self.fp(material_indices=[0, 0]), self.fp(material_indices=[0, 1]))

    def test_material_present_vs_absent_differs(self):
        self.assertNotEqual(self.fp(), self.fp(material_indices=[0, 0]))

    def test_different_uv_differs(self):
        moved = list(UV)
        moved[0] = 0.5
        self.assertNotEqual(self.fp(uv_layers=[UV]), self.fp(uv_layers=[moved]))

    def test_uv_within_tolerance_matches(self):
        noisy = [v + 1e-7 for v in UV]
        self.assertEqual(self.fp(uv_layers=[UV]), self.fp(uv_layers=[noisy]))

    def test_uv_layer_count_differs(self):
        self.assertNotEqual(self.fp(uv_layers=[UV]), self.fp(uv_layers=[UV, UV]))

    def test_rejects_wrong_material_count(self):
        with self.assertRaises(ValueError):
            self.fp(material_indices=[0])

    def test_rejects_wrong_uv_length(self):
        with self.assertRaises(ValueError):
            self.fp(uv_layers=[UV[:-2]])

    def test_rejects_non_finite_uv(self):
        bad = list(UV)
        bad[3] = float("nan")
        with self.assertRaises(ValueError):
            self.fp(uv_layers=[bad])


if __name__ == "__main__":
    unittest.main()
