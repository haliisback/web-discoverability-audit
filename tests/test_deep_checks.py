import unittest
from deep_checks import inspect_deep

URL = "https://example.org/docs"

CASES = {
    "title_in_head": "<body><title>Wrong</title></body>",
    "title_editorial_length": "<title>Short</title>",
    "description_in_head": '<body><meta name="description" content="Description"></body>',
    "description_editorial_length": '<meta name="description" content="Short">',
    "html_doctype": "<html></html>",
    "document_sections": "<html><head></head></html>",
    "charset_declared": "<html></html>",
    "charset_consistent": '<meta charset="utf-8"><meta charset="iso-8859-1">',
    "language_tag_shape": '<html lang="bad tag">',
    "canonical_in_head": '<body><link rel="canonical" href="/docs"></body>',
    "canonical_absolute": '<link rel="canonical" href="/docs">',
    "canonical_self_reference": '<link rel="canonical" href="https://example.org/elsewhere">',
    "canonical_https": '<link rel="canonical" href="http://example.org/docs">',
    "canonical_query": '<link rel="canonical" href="https://example.org/docs?q=1">',
    "hreflang_tag_shape": '<link rel="alternate" hreflang="bad tag" href="/docs">',
    "hreflang_absolute": '<link rel="alternate" hreflang="en" href="/docs">',
    "hreflang_self_reference": '<link rel="alternate" hreflang="en" href="/elsewhere">',
    "hreflang_x_default": '<link rel="alternate" hreflang="en" href="/docs">',
    "robots_meta_in_head": '<body><meta name="robots" content="index"></body>',
    "robots_index_conflict": '<meta name="robots" content="index,noindex">',
    "robots_follow_conflict": '<meta name="robots" content="follow,nofollow">',
    "meta_refresh": '<meta http-equiv="refresh" content="5;url=/new">',
    "base_href_present": '<base href="/new/">',
    "og_url_absolute": '<meta property="og:url" content="/docs">',
    "og_url_canonical_alignment": '<link rel="canonical" href="/docs"><meta property="og:url" content="https://example.org/elsewhere">',
    "og_image_present": '<meta property="og:title" content="Page">',
    "og_image_absolute": '<meta property="og:image" content="/photo.png">',
    "og_type_present": '<meta property="og:title" content="Page">',
    "og_site_name_present": '<meta property="og:title" content="Page">',
    "twitter_card_type": '<meta name="twitter:card" content="invalid">',
    "twitter_large_image": '<meta name="twitter:card" content="summary_large_image">',
    "twitter_text_fallback": '<meta name="twitter:card" content="summary">',
    "jsonld_context_present": '<script type="application/ld+json">{"@type":"WebPage"}</script>',
    "jsonld_type_present": '<script type="application/ld+json">{"@context":"https://schema.org"}</script>',
    "jsonld_graph_shape": '<script type="application/ld+json">{"@graph":"bad"}</script>',
    "jsonld_repeated_ids": '<script type="application/ld+json">[{"@id":"x"},{"@id":"x"}]</script>',
    "heading_nonempty": "<h2> </h2>",
    "heading_level_jumps": "<h1>Page</h1><h3>Heading</h3>",
    "main_landmark": "<div>Page</div>",
    "duplicate_element_ids": '<div id="duplicate"></div><p id="duplicate"></p>',
    "image_source": '<img alt="Missing source">',
    "image_intrinsic_dimensions": '<img src="/photo.png" alt="Photo">',
    "image_whitespace_alt": '<img src="/photo.png" alt=" ">',
    "link_label": '<a href="/other"></a>',
    "javascript_href": '<a href="javascript:void(0)">Do it</a>',
    "local_fragment_targets": '<a href="#missing">Missing target</a>',
    "mixed_content_resources": '<img src="http://example.org/photo.png">',
    "iframe_title": '<iframe src="/embedded"></iframe>',
    "favicon_declaration": "<html></html>",
    "viewport_zoom_restrictions": '<meta name="viewport" content="width=device-width,user-scalable=no">',
}


class DeepChecksTests(unittest.TestCase):
    def test_all_fifty_have_review_fixtures(self):
        keys = {c["check"] for c in inspect_deep("", URL)}
        self.assertEqual(len(keys), 50)
        self.assertEqual(keys, set(CASES))
        for name, html in CASES.items():
            with self.subTest(check=name):
                report = {c["check"]: c for c in inspect_deep(html, URL)}
                self.assertEqual(report[name]["status"], "review")

    def test_optional_fields_not_applicable(self):
        report = {c["check"]: c["status"] for c in inspect_deep("<html></html>", URL)}
        for name in ("hreflang_x_default", "twitter_large_image", "jsonld_graph_shape", "iframe_title"):
            self.assertEqual(report[name], "not_applicable")

    def test_positive_cases(self):
        html = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
        <title>A useful documentation page</title><link rel="canonical" href="https://example.org/docs">
        <link rel="icon" href="/favicon.ico"><meta name="viewport" content="width=device-width">
        </head><body><main><h1>Documentation</h1><h2>Setup</h2>
        <a href="#target"><img src="/image.png" width="50" height="50" alt="Guide"></a>
        <span id="target">Guide</span></main></body></html>'''
        report = {c["check"]: c["status"] for c in inspect_deep(html, URL)}
        for name in ("html_doctype", "document_sections", "title_in_head", "charset_consistent",
                     "canonical_self_reference", "main_landmark", "link_label", "local_fragment_targets",
                     "image_intrinsic_dimensions", "heading_level_jumps", "favicon_declaration"):
            self.assertEqual(report[name], "pass")
