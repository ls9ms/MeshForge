"""Release consistency checks: version and license are the same everywhere they appear."""
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


class ReleaseConsistency(unittest.TestCase):
    def test_manifest_version_matches_changelog_and_readme(self):
        manifest_version = re.search(r'^version = "([^"]+)"', read("meshforge", "blender_manifest.toml"), re.M).group(1)
        changelog = read("CHANGELOG.md")
        self.assertRegex(changelog, rf"(?m)^## {re.escape(manifest_version)}\s*$", msg="changelog heading")
        self.assertIn(manifest_version, read("README.md"))

    def test_manifest_license_matches_license_file(self):
        manifest = read("meshforge", "blender_manifest.toml")
        self.assertIn('"SPDX:GPL-3.0-or-later"', manifest)
        self.assertIn("GNU GENERAL PUBLIC LICENSE", read("LICENSE"))
        self.assertIn("Version 3, 29 June 2007", read("LICENSE"))

    def test_package_id_and_type(self):
        manifest = read("meshforge", "blender_manifest.toml")
        self.assertIn('id = "meshforge"', manifest)
        self.assertIn('type = "add-on"', manifest)


if __name__ == "__main__":
    unittest.main()
