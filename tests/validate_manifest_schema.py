"""Optional development tests using an actual Draft 2020-12 validator."""
import json
from pathlib import Path
import tempfile
import unittest

from jsonschema import Draft202012Validator

from audit import offline_audit, read_local
from batch import audit_manifest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas/manifest-v1.schema.json").read_text())
EXAMPLES = ROOT / "examples"


class ManifestSchemaTests(unittest.TestCase):
    def setUp(self):
        Draft202012Validator.check_schema(SCHEMA)
        self.validator = Draft202012Validator(SCHEMA)

    def test_example_manifests(self):
        for filename, status in [("manifest.json", "pass"), ("manifest-failing.json", "review")]:
            path = EXAMPLES / filename
            self.validator.validate(json.loads(path.read_text()))
            self.assertEqual(audit_manifest(path, read_local, offline_audit)["summary"][status], 1)
        invalid = EXAMPLES / "manifest-invalid.json"
        self.assertFalse(self.validator.is_valid(json.loads(invalid.read_text())))
        with self.assertRaises(ValueError):
            audit_manifest(invalid, read_local, offline_audit)

    def test_structural_rejections(self):
        page = {"url": "https://example.org", "file": "before.html"}
        for manifest in (
            {},
            {"version": 2, "pages": [page]},
            {"version": True, "pages": [page]},
            {"version": 1, "pages": []},
            {"version": 1, "pages": [page] * 101},
            {"version": 1, "pages": [{"url": "https://example.org"}]},
            {"version": 1, "pages": [dict(page, url="")]},
            {"version": 1, "pages": [dict(page, robots_file=3)]},
            {"version": 1, "pages": [page], "required_checks": "title"},
            {"version": 1, "pages": [dict(page, required_checks=[" \t"])]},
        ):
            with self.subTest(manifest=manifest):
                self.assertFalse(self.validator.is_valid(manifest))

    def test_runtime_only_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "manifest.json"
            (root / "page.html").write_text("<title>Example</title>")
            page = {"url": "https://example.org", "file": "page.html"}
            for pages in ([dict(page, file="../missing.html")], [page, page]):
                manifest = {"version": 1, "pages": pages}
                self.validator.validate(manifest)
                path.write_text(json.dumps(manifest))
                with self.assertRaises(ValueError):
                    audit_manifest(path, read_local, offline_audit)
            manifest = {"version": 1, "pages": [dict(page, url="not-a-url")]}
            self.validator.validate(manifest)
            path.write_text(json.dumps(manifest))
            self.assertEqual(audit_manifest(path, read_local, offline_audit)["summary"]["error"], 1)

    def test_inheritance_and_unknown_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "manifest.json"
            (root / "page.html").write_text("<title>Example</title>")
            (root / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
            manifest = {
                "version": 1,
                "robots_file": "robots.txt",
                "required_checks": ["title"],
                "future_field": "ignored",
                "pages": [
                    {"url": "https://example.org", "file": "page.html"},
                    {"url": "https://example.org/other", "file": "page.html",
                     "robots_file": None, "required_checks": ["unknown"]},
                ],
            }
            self.validator.validate(manifest)
            path.write_text(json.dumps(manifest))
            results = audit_manifest(path, read_local, offline_audit)["pages"]
            self.assertEqual(results[0]["status"], "pass")
            self.assertEqual(results[0]["report"]["robots"]["status"], "local")
            self.assertEqual(results[1]["report"]["robots"]["status"], "not_checked")
            self.assertEqual(results[1]["failed_requirements"], [{"check": "unknown", "status": "missing"}])
