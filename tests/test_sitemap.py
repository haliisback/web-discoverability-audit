import unittest
from sitemap import inspect_sitemap

NS = "http://www.sitemaps.org/schemas/sitemap/0.9"


def document(entries, kind="urlset"):
    child = "sitemap" if kind == "sitemapindex" else "url"
    return f'<{kind} xmlns="{NS}">' + "".join(
        f"<{child}><loc>{url}</loc></{child}>" for url in entries
    ) + f"</{kind}>"


class SitemapTests(unittest.TestCase):
    def test_valid(self):
        report = inspect_sitemap(document(["https://example.org/a", "https://example.org/b"]))
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["entries"], 2)

    def test_duplicate_and_invalid(self):
        report = inspect_sitemap(document(["https://example.org/a", "https://example.org/a", "/relative"]))
        self.assertEqual(report["duplicate_locations"], 1)
        self.assertEqual(report["invalid_locations"], 1)
        self.assertEqual(report["status"], "review")

    def test_index(self):
        report = inspect_sitemap(document(["https://example.org/a.xml"], "sitemapindex"))
        self.assertEqual(report["kind"], "sitemapindex")

    def test_truncation(self):
        report = inspect_sitemap(document(["https://example.org/a", "https://example.org/b"]), 1)
        self.assertTrue(report["truncated"])
        self.assertEqual(report["examined"], 1)
        self.assertEqual(report["status"], "review")

    def test_no_entries(self):
        self.assertEqual(inspect_sitemap(document([]))["status"], "review")

    def test_reject_dtd(self):
        with self.assertRaises(ValueError):
            inspect_sitemap('<!DOCTYPE x [<!ENTITY a "x">]><x>&a;</x>')

    def test_reject_malformed(self):
        for xml in ("<urlset", "<html/>", "<urlset/>"):
            with self.subTest(xml=xml), self.assertRaises(ValueError):
                inspect_sitemap(xml)

    def test_limit(self):
        for limit in (0, 50001):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                inspect_sitemap(document([]), limit)

    def test_reject_credentials_and_fragments(self):
        result = inspect_sitemap(document(["https://user:pass@example.org/a", "https://example.org/a#b"]))
        self.assertEqual(result["invalid_locations"], 2)

    def test_ambiguous_loc(self):
        xml = f'<urlset xmlns="{NS}"><url><loc>https://example.org/a</loc><loc>https://example.org/b</loc></url></urlset>'
        self.assertEqual(inspect_sitemap(xml)["invalid_locations"], 1)
