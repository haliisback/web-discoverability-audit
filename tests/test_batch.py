import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from audit import main, read_local, offline_audit
from batch import audit_manifest
from action_runner import run

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ("before.html", "after-regression.html", "robots.txt", "manifest.json", "manifest-failing.json"):
            shutil.copyfile(EXAMPLES / name, self.root / name)

    def audit_config(self, config):
        file = self.root / "custom.json"
        file.write_text(json.dumps(config))
        return audit_manifest(file, read_local, offline_audit)

    @patch("audit.fetch")
    def test_passing_manifest_offline(self, fetch):
        report = audit_manifest(self.root / "manifest.json", read_local, offline_audit)
        self.assertEqual(report["summary"], {"pages": 1, "pass": 1, "review": 0, "error": 0})
        fetch.assert_not_called()

    def test_mixed_manifest(self):
        report = audit_manifest(self.root / "manifest-failing.json", read_local, offline_audit)
        self.assertEqual(report["summary"], {"pages": 2, "pass": 1, "review": 1, "error": 0})
        self.assertEqual({r["check"] for r in report["pages"][1]["failed_requirements"]},
                         {"canonical", "noindex_directives"})

    def test_invalid_config(self):
        for value in ({}, {"version": 1, "pages": []}, {"version": 1, "pages": [None]},
                      {"version": 1, "pages": [{}] * 101}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.audit_config(value)

    def test_outside_root(self):
        for path in ("../outside.html", "/etc/passwd"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.audit_config({"version": 1, "pages": [{"url": "https://example.org", "file": path}]})

    def test_duplicate_url(self):
        page = {"url": "https://example.org", "file": "before.html"}
        with self.assertRaises(ValueError):
            self.audit_config({"version": 1, "pages": [page, page]})

    def test_local_requirements_combined(self):
        report = self.audit_config({"version": 1, "required_checks": ["title"], "pages": [
            {"url": "https://example.org", "file": "before.html", "required_checks": ["unknown"]}]})
        self.assertEqual(report["pages"][0]["failed_requirements"], [{"check": "unknown", "status": "missing"}])

    def test_bad_url_structured_error(self):
        report = self.audit_config({"version": 1, "pages": [
            {"url": "file:///not-a-url", "file": "before.html"}]})
        self.assertEqual(report["summary"]["error"], 1)

    def test_aggregate_limit(self):
        with patch("batch.MAX_TOTAL_BYTES", 1), self.assertRaises(ValueError):
            audit_manifest(self.root / "manifest.json", read_local, offline_audit)

    def test_cli_gate_exit(self):
        output = io.StringIO()
        with patch("sys.argv", ["audit.py", "--manifest", str(self.root / "manifest-failing.json")]), contextlib.redirect_stdout(output):
            self.assertEqual(main(), 2)
        self.assertEqual(json.loads(output.getvalue())["summary"]["review"], 1)

    def test_action_pass_and_output_path(self):
        gh_output = self.root / "output.txt"
        self.assertEqual(run("manifest.json", "reports/result.json", self.root, gh_output), 0)
        self.assertEqual(json.loads((self.root / "reports/result.json").read_text())["summary"]["pass"], 1)
        self.assertEqual(gh_output.read_text(), "report=reports/result.json\n")

    def test_action_gate_still_writes_report(self):
        self.assertEqual(run("manifest-failing.json", "failure.json", self.root), 2)
        self.assertEqual(json.loads((self.root / "failure.json").read_text())["summary"]["review"], 1)

    def test_action_refuses_overwrite(self):
        with self.assertRaises(ValueError):
            run("manifest.json", "before.html", self.root)

    def test_action_refuses_outside_paths(self):
        for manifest, report in (("manifest.json", "../result.json"), ("../outside.json", "result.json")):
            with self.subTest(manifest=manifest, report=report), self.assertRaises(ValueError):
                run(manifest, report, self.root)

    def test_action_invalid_manifest_no_empty_report(self):
        path = self.root / "bad.json"
        path.write_text("{}")
        self.assertEqual(run("bad.json", "invalid.json", self.root), 1)
        self.assertFalse((self.root / "invalid.json").exists())
