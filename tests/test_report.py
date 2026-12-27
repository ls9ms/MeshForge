"""Report unit tests: JSON shape, CSV quoting and formula neutralizing, HTML escaping, privacy."""
import csv
import io
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from meshforge.core.budget import get_profile  # noqa: E402
from meshforge.core.metrics import ImageInfo, ObjectMetrics, summarize  # noqa: E402
from meshforge.core.report import build_report, to_csv, to_html, to_json  # noqa: E402
from meshforge.core.rules import evaluate  # noqa: E402


def sample(objects=None, images=None):
    profile = get_profile("mobile")
    objects = objects if objects is not None else [
        ObjectMetrics("<script>alert(1)</script>", "M1", 12, 12, 1, ("Mat&<>",), "A", 0, False, True, ""),
        ObjectMetrics("=HYPERLINK(\"http://x\")", "M2", 4000, 4000, 1, (), "B", 0, True, False, "has modifiers"),
    ]
    images = images if images is not None else [ImageInfo("tex\"quote'.png", 4096, 4096, 4, 1, False)]
    findings = evaluate(objects, images, profile)
    return build_report(
        timestamp_utc="2026-01-01T00:00:00Z", blender_version="5.3.1", profile=profile,
        objects=objects, images=images, summary=summarize(objects, images),
        findings=findings, skipped=("M2: has modifiers",),
    )


class ReportJson(unittest.TestCase):
    def test_roundtrip_and_schema(self):
        data = json.loads(to_json(sample()))
        self.assertEqual(data["schema"], 1)
        self.assertEqual(data["summary"]["mesh_objects"], 2)
        self.assertEqual(data["profile"]["key"], "mobile")

    def test_deterministic(self):
        self.assertEqual(to_json(sample()), to_json(sample()))

    def test_no_file_paths_or_machine_ids(self):
        text = to_json(sample())
        self.assertNotIn("C:\\", text)
        self.assertNotIn("/home/", text)
        self.assertNotIn("USERNAME", text.upper().replace("USER_", ""))

    def test_assumptions_present(self):
        self.assertTrue(any("not frame-rate" in a for a in json.loads(to_json(sample()))["assumptions"]))


class ReportCsv(unittest.TestCase):
    def test_rows_and_header(self):
        rows = list(csv.reader(io.StringIO(to_csv(sample()))))
        self.assertEqual(rows[0][0], "name")
        self.assertEqual(len(rows), 3)  # header + 2 objects

    def test_formula_injection_neutralized(self):
        rows = list(csv.reader(io.StringIO(to_csv(sample()))))
        names = [r[0] for r in rows[1:]]
        self.assertIn("'=HYPERLINK(\"http://x\")", names)

    def test_commas_and_quotes_round_trip(self):
        objs = [ObjectMetrics("a,b \"c\"", "M", 12, 12, 1, ("m1;m2",), "h", 0, False, True, "")]
        rows = list(csv.reader(io.StringIO(to_csv(sample(objects=objs)))))
        self.assertEqual(rows[1][0], "a,b \"c\"")


class ReportHtml(unittest.TestCase):
    def test_script_in_names_is_escaped(self):
        page = to_html(sample())
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)

    def test_material_and_image_names_escaped(self):
        page = to_html(sample())
        self.assertIn("Mat&amp;&lt;&gt;", page)
        self.assertNotIn("Mat&<>", page)

    def test_has_findings_table_and_limits(self):
        page = to_html(sample())
        self.assertIn("<h2>Findings</h2>", page)
        self.assertIn("Triangle counts are not frame-rate measurements.", page)

    def test_empty_findings_message(self):
        clean = [ObjectMetrics("Ok", "M", 12, 12, 1, ("m",), "solo", 0, False, True, "")]
        page = to_html(sample(objects=clean, images=[]))
        self.assertIn("No findings.", page)


if __name__ == "__main__":
    unittest.main()
