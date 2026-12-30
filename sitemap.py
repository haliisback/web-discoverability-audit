"""Bounded, non-recursive sitemap diagnostics."""
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

MAX_ENTRIES = 50_000
MAX_XML_CHARS = 2_000_000
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def _valid_url(value):
    try:
        parsed = urlsplit(value)
        return (parsed.scheme in ("http", "https") and bool(parsed.hostname)
                and parsed.username is None and parsed.password is None
                and not parsed.fragment and not any(c.isspace() for c in value))
    except ValueError:
        return False


def inspect_sitemap(xml, limit=1000):
    """Inspect one XML document; never fetch the URLs it references."""
    if not isinstance(limit, int) or not 1 <= limit <= MAX_ENTRIES:
        raise ValueError("Sitemap limit must be between 1 and 50000.")
    if len(xml) > MAX_XML_CHARS:
        raise ValueError("Sitemap exceeds the audit size limit.")
    if "<!DOCTYPE" in xml.upper() or "<!ENTITY" in xml.upper():
        raise ValueError("DTD/entity declarations are not supported.")
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as error:
        raise ValueError(f"Invalid sitemap XML: {error}") from error
    if root.tag not in (NS + "urlset", NS + "sitemapindex"):
        raise ValueError("Expected a sitemap urlset or sitemapindex in the standard namespace.")
    index = root.tag == NS + "sitemapindex"
    entry_tag = NS + ("sitemap" if index else "url")
    entries = root.findall(entry_tag)
    seen, duplicates, invalid, examples = set(), 0, 0, []
    for entry in entries[:limit]:
        locations = entry.findall(NS + "loc")
        value = (locations[0].text or "").strip() if len(locations) == 1 else ""
        if not _valid_url(value):
            invalid += 1
            continue
        if value in seen:
            duplicates += 1
        else:
            seen.add(value)
        if len(examples) < 10:
            examples.append(value)
    return {
        "kind": "sitemapindex" if index else "urlset",
        "entries": len(entries),
        "examined": min(len(entries), limit),
        "truncated": len(entries) > limit,
        "invalid_locations": invalid,
        "duplicate_locations": duplicates,
        "sample_locations": examples,
        "status": "review" if invalid or duplicates or len(entries) > limit or not entries else "pass",
        "note": "One XML document only; child sitemaps and listed pages are not fetched or checked for indexation."
    }
