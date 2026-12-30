import contextlib
import io
import json
import unittest
from unittest.mock import patch
from audit import main, inspect_html

class CLITests(unittest.TestCase):
    @patch("audit.fetch")
    def test_sitemap_mode_fetches_only_given_url(self, fetch):
        url = "https://example.org/sitemap.xml"
        fetch.return_value = (url, 200, {}, '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://example.org/a</loc></url></urlset>')
        out = io.StringIO()
        with patch("sys.argv", ["audit.py", url, "--sitemap"]), contextlib.redirect_stdout(out):
            self.assertEqual(main(), 0)
        fetch.assert_called_once_with(url, 10)
        self.assertEqual(json.loads(out.getvalue())["sitemap"]["status"], "pass")

    def test_hreflang_duplicate(self):
        html = '<link rel="alternate" hreflang="en" href="/en"><link rel="alternate" hreflang="EN" href="/en2">'
        checks = inspect_html(html, "https://example.org")
        self.assertEqual(next(c for c in checks if c["check"] == "hreflang_basic")["status"], "review")

    def test_hreflang_valid(self):
        html = '<link rel="alternate" hreflang="en" href="/en"><link rel="alternate" hreflang="x-default" href="/">'
        checks = inspect_html(html, "https://example.org")
        self.assertEqual(next(c for c in checks if c["check"] == "hreflang_basic")["status"], "pass")
