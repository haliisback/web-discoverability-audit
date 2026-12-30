import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from audit import main, inspect_html, offline_audit, read_local, MAX_BYTES
from regression import check_map, compare_reports, evaluate_requirements

URL = "https://example.org/docs"
EXAMPLES = Path(__file__).resolve().parents[1] / "examples"

def report(entries, url=URL):
    return {"final_url": url, "checks": [{"check": n, "status": s} for n, s in entries]}


class RegressionTests(unittest.TestCase):
    def test_classifies_all_outcomes(self):
        baseline = report([("a", "pass"), ("b", "review"), ("c", "pass"), ("removed", "pass")])
        current = report([("a", "review"), ("b", "pass"), ("c", "pass"), ("added", "review")])
        self.assertEqual(compare_reports(baseline, current), {
            "regressions": ["a"], "improvements": ["b"], "new_checks": ["added"],
            "missing_checks": ["removed"], "unchanged": ["c"]})

    def test_rejects_different_page(self):
        with self.assertRaises(ValueError):
            compare_reports(report([]), report([], "https://example.org/other"))

    def test_rejects_bad_report(self):
        for value in (None, {}, {"checks": [{}]}, report([("x", "unknown")]),
                      report([("x", "pass"), ("x", "review")])):
            with self.subTest(value=value), self.assertRaises(ValueError):
                check_map(value)

    def test_requirements(self):
        self.assertEqual(evaluate_requirements(report([("a", "pass"), ("b", "review")]),
                         ["a", "b", "missing", "b"]),
                         [{"check": "b", "status": "review"}, {"check": "missing", "status": "missing"}])

    @patch("audit.fetch")
    def test_offline_does_not_fetch(self, fetch):
        result = offline_audit(URL, EXAMPLES / "before.html", EXAMPLES / "robots.txt")
        self.assertEqual(result["source"], "local_html")
        self.assertIsNone(result["http_status"])
        self.assertTrue(result["robots"]["crawler_access"]["Googlebot"])
        fetch.assert_not_called()

    def test_local_file_limit(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "large"
            path.write_bytes(b"x" * (MAX_BYTES + 1))
            with self.assertRaises(ValueError):
                read_local(path)

    def test_bad_links_and_nonfinite_json(self):
        html = ('<title>One</title><title>Two</title><link rel="canonical" href="https://[bad">'
                '<a href="https://[bad">Malformed</a>'
                '<link rel="alternate" hreflang=" " href="/en">'
                '<meta property="og:title" content=""><meta property="og:description" content="A">'
                '<script type="application/ld+json">{"value": NaN}</script>')
        result = check_map({"checks": inspect_html(html, URL)})
        for name in ("title", "canonical", "internal_links", "hreflang_basic", "open_graph", "json_ld_syntax"):
            self.assertEqual(result[name], "review")

    def run_cli(self, *args):
        out = io.StringIO()
        with patch("sys.argv", ["audit.py", *map(str, args)]), contextlib.redirect_stdout(out):
            code = main()
        return code, json.loads(out.getvalue())

    def test_required_check_cli(self):
        code, result = self.run_cli(URL, "--local-file", EXAMPLES / "after-regression.html", "--require", "canonical")
        self.assertEqual(code, 2)
        self.assertEqual(result["failed_requirements"], [{"check": "canonical", "status": "review"}])

    def test_regression_cli(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "baseline.json"
            code, before = self.run_cli(URL, "--local-file", EXAMPLES / "before.html")
            self.assertEqual(code, 0)
            path.write_text(json.dumps(before))
            code, after = self.run_cli(URL, "--local-file", EXAMPLES / "after-regression.html",
                                       "--baseline", path, "--fail-on-regression")
            self.assertEqual(code, 2)
            self.assertEqual(after["comparison"]["regressions"], ["canonical", "noindex_directives"])

    @patch("audit.fetch")
    def test_local_sitemap(self, fetch):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "sitemap.xml"
            path.write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://example.org/</loc></url></urlset>')
            code, result = self.run_cli("https://example.org/sitemap.xml", "--sitemap", "--local-file", path)
            self.assertEqual(code, 0)
            self.assertIsNone(result["http_status"])
            self.assertEqual(result["sitemap"]["status"], "pass")
            fetch.assert_not_called()

    def test_unknown_requirement_is_failure(self):
        code, result = self.run_cli(URL, "--local-file", EXAMPLES / "before.html", "--require", "unknown")
        self.assertEqual(code, 2)
        self.assertEqual(result["failed_requirements"][0]["status"], "missing")
