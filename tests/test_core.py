"""Unit tests for the pure-Python core. Run: python -m unittest discover -s tests -v"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from meshforge.core.budget import PROFILES, get_profile  # noqa: E402
from meshforge.core.fingerprint import mesh_fingerprint, structural_key  # noqa: E402
from meshforge.core.metrics import (ImageInfo, ObjectMetrics, summarize,  # noqa: E402
                                    texture_bytes, triangles_from_face_sizes)
from meshforge.core.plan import build_link_plan, plan_signature  # noqa: E402
from meshforge.core.rules import evaluate  # noqa: E402

CUBE_V = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
CUBE_F = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def obj(name, fp="A", mat=("M",), tris=12, eligible=True, reason="", slots=None, degen=0):
    return ObjectMetrics(
        name=name, mesh_name="Mesh_" + name, source_tris=tris, evaluated_tris=tris,
        material_slots=len(mat) if slots is None else slots, material_key=tuple(mat),
        fingerprint=fp, eligible=eligible, ineligible_reason=reason, degenerate_faces=degen,
    )


class TriangleMath(unittest.TestCase):
    def test_cube_is_twelve_triangles(self):
        self.assertEqual(triangles_from_face_sizes([4] * 6), 12)

    def test_ngon_fans_to_n_minus_two(self):
        self.assertEqual(triangles_from_face_sizes([5]), 3)

    def test_degenerate_sizes_ignored(self):
        self.assertEqual(triangles_from_face_sizes([1, 2, 3]), 1)

    def test_empty(self):
        self.assertEqual(triangles_from_face_sizes([]), 0)


class TextureMath(unittest.TestCase):
    def test_rgba8_2k_with_mips(self):
        base = 2048 * 2048 * 4
        self.assertEqual(texture_bytes(2048, 2048), base * 4 // 3)

    def test_no_mips(self):
        self.assertEqual(texture_bytes(1024, 1024, 4, 1, mipmaps=False), 4 * 1024 * 1024)

    def test_rejects_zero_size(self):
        with self.assertRaises(ValueError):
            texture_bytes(0, 512)


class Fingerprint(unittest.TestCase):
    def test_identical_meshes_match(self):
        self.assertEqual(mesh_fingerprint(CUBE_V, CUBE_F), mesh_fingerprint(list(CUBE_V), list(CUBE_F)))

    def test_moved_vertex_differs(self):
        moved = list(CUBE_V)
        moved[0] = (0.5, 0, 0)
        self.assertNotEqual(mesh_fingerprint(CUBE_V, CUBE_F), mesh_fingerprint(moved, CUBE_F))

    def test_sub_tolerance_noise_matches(self):
        noisy = [(x + 1e-9, y, z) for x, y, z in CUBE_V]
        self.assertEqual(mesh_fingerprint(CUBE_V, CUBE_F), mesh_fingerprint(noisy, CUBE_F))

    def test_different_vertex_order_is_not_merged(self):
        # Conservative by design: same geometry, different order -> no false match.
        reordered = list(reversed(CUBE_V))
        remapped = [tuple(7 - i for i in f) for f in CUBE_F]
        self.assertNotEqual(mesh_fingerprint(CUBE_V, CUBE_F), mesh_fingerprint(reordered, remapped))

    def test_non_finite_rejected(self):
        with self.assertRaises(ValueError):
            mesh_fingerprint([(float("nan"), 0, 0)], [])

    def test_structural_key_prefilter(self):
        self.assertNotEqual(structural_key(8, [4] * 6), structural_key(8, [3, 4, 4, 4, 4, 3]))
        self.assertEqual(structural_key(8, [4] * 6), structural_key(8, [4] * 6))


class Summary(unittest.TestCase):
    def test_instances_counted_per_object_but_unique_mesh_once(self):
        objs = [obj("a", tris=100), obj("b", tris=100)]
        objs[1].mesh_name = objs[0].mesh_name
        s = summarize(objs, [])
        self.assertEqual(s.mesh_objects, 2)
        self.assertEqual(s.unique_meshes, 1)
        self.assertEqual(s.evaluated_tris_total, 200)

    def test_missing_images_excluded_from_texture_estimate(self):
        imgs = [ImageInfo("ok", 1024, 1024), ImageInfo("gone", 4096, 4096, missing=True)]
        s = summarize([], imgs)
        self.assertEqual(s.missing_images, 1)
        self.assertEqual(s.texture_bytes_estimate, texture_bytes(1024, 1024))


class Rules(unittest.TestCase):
    def setUp(self):
        self.profile = get_profile("mobile")

    def ids(self, findings):
        return [f.rule_id for f in findings]

    def test_clean_scene_has_no_findings(self):
        self.assertEqual(evaluate([obj("a", fp="X")], [], self.profile), [])

    def test_duplicates_flagged_and_listed(self):
        f = evaluate([obj("a"), obj("b"), obj("c", fp="Z")], [], self.profile)
        dup = [x for x in f if x.rule_id == "MF004"]
        self.assertEqual(len(dup), 1)
        self.assertEqual(dup[0].objects, ("a", "b"))

    def test_different_material_not_flagged_as_duplicate(self):
        f = evaluate([obj("a", mat=("M1",)), obj("b", mat=("M2",))], [], self.profile)
        self.assertNotIn("MF004", self.ids(f))

    def test_ineligible_not_flagged_as_duplicate(self):
        f = evaluate([obj("a"), obj("b", eligible=False, reason="has modifiers")], [], self.profile)
        self.assertNotIn("MF004", self.ids(f))

    def test_object_over_budget(self):
        big = obj("big", tris=self.profile.max_tris_per_object + 1, fp="Q")
        f = evaluate([big], [], self.profile)
        self.assertEqual([x for x in f if x.rule_id == "MF002"][0].objects, ("big",))

    def test_scene_over_budget_is_critical(self):
        many = [obj(f"o{i}", fp=f"U{i}", tris=self.profile.max_scene_tris) for i in range(2)]
        f = evaluate(many, [], self.profile)
        crit = [x for x in f if x.rule_id == "MF003"]
        self.assertEqual(crit[0].severity, "critical")
        self.assertEqual(f[0].severity, "critical")  # sorted most severe first

    def test_too_many_objects(self):
        objs = [obj(f"o{i}", fp=f"U{i}") for i in range(self.profile.max_mesh_objects + 1)]
        self.assertIn("MF001", self.ids(evaluate(objs, [], self.profile)))

    def test_missing_and_oversized_images(self):
        imgs = [ImageInfo("gone", missing=True), ImageInfo("huge", 8192, 8192)]
        f = self.ids(evaluate([], imgs, self.profile))
        self.assertIn("MF006", f)
        self.assertIn("MF007", f)

    def test_degenerate_faces(self):
        self.assertIn("MF008", self.ids(evaluate([obj("d", fp="D", degen=2)], [], self.profile)))

    def test_estimates_are_not_invented(self):
        f = evaluate([obj("big", tris=10**9, fp="Q")], [], self.profile)
        self.assertTrue(all(x.est_tris_saved is None for x in f))

    def test_unknown_profile_rejected(self):
        with self.assertRaises(ValueError):
            get_profile("nope")

    def test_profiles_loaded(self):
        self.assertEqual(set(PROFILES), {"mobile", "desktop", "hero"})


class LinkPlan(unittest.TestCase):
    def test_groups_duplicates_deterministically(self):
        objs = [obj("c"), obj("a"), obj("b"), obj("solo", fp="S")]
        plan = build_link_plan(objs)
        self.assertEqual(len(plan.operations), 1)
        op = plan.operations[0]
        self.assertEqual(op.canonical, "a")
        self.assertEqual(op.relink, ("b", "c"))
        self.assertEqual(plan.relinked_count, 2)

    def test_same_geometry_different_materials_not_planned(self):
        plan = build_link_plan([obj("a", mat=("M1",)), obj("b", mat=("M2",))])
        self.assertEqual(plan.operations, ())

    def test_ineligible_listed_as_skipped_with_reason(self):
        plan = build_link_plan([obj("a"), obj("b", eligible=False, reason="animated")])
        self.assertEqual(plan.operations, ())
        self.assertEqual(plan.skipped, ("b: animated",))

    def test_signature_changes_when_scene_changes(self):
        base = [obj("a"), obj("b")]
        changed = [obj("a"), obj("b", fp="Z")]
        self.assertNotEqual(plan_signature(base), plan_signature(changed))

    def test_signature_order_independent(self):
        self.assertEqual(plan_signature([obj("a"), obj("b")]), plan_signature([obj("b"), obj("a")]))


from meshforge.core.lod import plan_lods  # noqa: E402
from meshforge.core.export_check import validate_export, blocking, sanitize_name  # noqa: E402


class LodPlanning(unittest.TestCase):
    def test_three_levels_with_targets(self):
        plan = plan_lods([obj("Rock", fp="R", tris=4000)], min_source_tris=200)
        self.assertEqual([i.lod_name for i in plan.items], ["Rock_LOD1", "Rock_LOD2", "Rock_LOD3"])
        self.assertEqual([i.target_tris for i in plan.items], [2000, 1000, 400])

    def test_small_and_ineligible_skipped_with_reason(self):
        plan = plan_lods([obj("Tiny", fp="T", tris=12), obj("Mod", fp="M", tris=4000,
                          eligible=False, reason="has modifiers")], min_source_tris=200)
        self.assertEqual(plan.items, ())
        self.assertEqual(sorted(plan.skipped), ["Mod: has modifiers", "Tiny: under 200 triangles"])


class ExportValidation(unittest.TestCase):
    def setUp(self):
        self.profile = get_profile("desktop")

    def with_scale(self, name, scale, tris=100):
        o = obj(name, fp=name, tris=tris)
        o.scale = scale
        return o

    def test_clean_object_has_no_issues(self):
        self.assertEqual(validate_export([self.with_scale("Good", (1, 1, 1))], self.profile), [])

    def test_negative_scale_is_blocking(self):
        issues = validate_export([self.with_scale("Mirror", (-1, 1, 1))], self.profile)
        self.assertEqual([i.rule_id for i in blocking(issues)], ["EX001"])

    def test_non_uniform_scale_is_warning_only(self):
        issues = validate_export([self.with_scale("Stretch", (2, 1, 1))], self.profile)
        self.assertEqual([i.rule_id for i in issues], ["EX002"])
        self.assertEqual(blocking(issues), [])

    def test_unsafe_name_warns(self):
        issues = validate_export([self.with_scale("Rock #1", (1, 1, 1))], self.profile)
        self.assertIn("EX003", [i.rule_id for i in issues])

    def test_name_collision_after_sanitizing_blocks(self):
        issues = validate_export([self.with_scale("A B", (1, 1, 1)), self.with_scale("A_B", (1, 1, 1))],
                                 self.profile)
        self.assertIn("EX005", [i.rule_id for i in blocking(issues)])
        self.assertEqual(sanitize_name("A B"), "A_B")

    def test_over_triangle_budget_warns(self):
        issues = validate_export([self.with_scale("Big", (1, 1, 1), tris=self.profile.max_tris_per_object + 1)],
                                 self.profile)
        self.assertEqual([i.rule_id for i in issues], ["EX004"])


if __name__ == "__main__":
    unittest.main()
