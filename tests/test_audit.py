import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from audit import inspect_html, inspect_robots, audit, fetch

URL = "https://example.com/docs"
HTML = """<html lang="en"><head><title>Docs</title>
<meta name="description" content="Useful docs">
<link rel="canonical" href="/docs"><meta name="viewport" content="width=device-width">
<meta property="og:title" content="Docs"><meta property="og:description" content="Useful docs">
<script type="application/ld+json">{"@type":"WebPage"}</script></head>
<body><h1>Docs</h1><img alt="" src="image.png"><a href="/help">Help</a></body></html>"""


class AuditTests(unittest.TestCase):
    def status(self, checks, key):
        return next(c["status"] for c in checks if c["check"] == key)

    def test_complete_html(self):
        self.assertTrue(all(c["status"] == "pass" for c in inspect_html(HTML, URL)))

    def test_header_noindex(self):
        self.assertEqual(self.status(inspect_html(HTML, URL, {"X-Robots-Tag": "noindex"}), "noindex_directives"), "review")

    def test_meta_none(self):
        self.assertEqual(self.status(inspect_html('<meta name="robots" content="none">', URL), "noindex_directives"), "review")

    def test_invalid_json_ld(self):
        self.assertEqual(self.status(inspect_html('<script type="application/ld+json">{</script>', URL), "json_ld_syntax"), "review")

    def test_missing_alt(self):
        self.assertEqual(self.status(inspect_html('<img src="x">', URL), "image_alt_attributes"), "review")

    def test_robots(self):
        data = inspect_robots(URL, "User-agent: GPTBot\nDisallow: /docs\n\nUser-agent: *\nAllow: /\nSitemap: https://example.com/sitemap.xml")
        self.assertFalse(data["crawler_access"]["GPTBot"])
        self.assertTrue(data["crawler_access"]["Googlebot"])
        self.assertEqual(data["sitemaps"], ["https://example.com/sitemap.xml"])

    @patch("audit.fetch")
    def test_missing_robots(self, mock_fetch):
        mock_fetch.side_effect = [(URL, 200, {"Content-Type": "text/html"}, HTML), HTTPError(URL, 404, "Not found", {}, None)]
        self.assertIsNone(audit(URL)["robots"]["crawler_access"])

    def test_reject_non_http(self):
        with self.assertRaises(ValueError):
            fetch("file:///etc/passwd")


if __name__ == "__main__":
    unittest.main()
