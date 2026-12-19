"""Dependency-free single-page discoverability audit."""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

MAX_BYTES = 2_000_000
USER_AGENT = "WebDiscoverabilityAudit/0.1"
BOTS = ("Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ClaudeBot", "Claude-SearchBot", "PerplexityBot")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = []
        self.headings = []
        self.meta = {}
        self.canonicals = []
        self.schemas = []
        self.images = []
        self.links = []
        self.lang = ""
        self.capture = None
        self.buffer = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang") or ""
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                self.meta.setdefault(key, []).append(a.get("content") or "")
        elif tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonicals.append(a.get("href") or "")
        elif tag == "img":
            self.images.append(a)
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag in ("title", "h1") or (tag == "script" and (a.get("type") or "").lower().split(";")[0].strip() == "application/ld+json"):
            self.capture = tag
            self.buffer = []

    def handle_data(self, data):
        if self.capture:
            self.buffer.append(data)

    def handle_endtag(self, tag):
        if tag != self.capture:
            return
        value = "".join(self.buffer).strip()
        if tag == "title":
            self.title.append(value)
        elif tag == "h1":
            self.headings.append(value)
        else:
            self.schemas.append(value)
        self.capture = None
        self.buffer = []


def inspect_html(html, url, headers=None):
    page = Page()
    page.feed(html)
    page.close()
    checks = []
    def record(name, passed, detail):
        checks.append({"check": name, "status": "pass" if passed else "review", "detail": detail})

    record("title", any(page.title), page.title)
    descriptions = page.meta.get("description", [])
    record("meta_description", len(descriptions) == 1 and bool(descriptions[0].strip()), descriptions)
    record("h1", len(page.headings) == 1 and bool(page.headings[0]), page.headings)
    record("document_language", bool(page.lang.strip()), page.lang)
    canonicals = [urljoin(url, c) for c in page.canonicals if c.strip()]
    record("canonical", len(page.canonicals) == 1 and len(canonicals) == 1 and urlsplit(canonicals[0]).scheme in ("http", "https"), canonicals)
    robots = page.meta.get("robots", []) + page.meta.get("googlebot", [])
    robots += [v for k, v in (headers or {}).items() if k.lower() == "x-robots-tag"]
    blocked = any(re.search(r"\b(noindex|none)\b", rule, re.I) for rule in robots)
    record("noindex_directives", not blocked, robots)
    record("viewport", any(page.meta.get("viewport", [])), page.meta.get("viewport", []))
    record("open_graph", bool(page.meta.get("og:title") and page.meta.get("og:description")), {k: v for k,v in page.meta.items() if k.startswith("og:")})
    valid, invalid = [], 0
    for raw in page.schemas:
        try:
            item = json.loads(raw)
            if not isinstance(item, (dict, list)):
                raise ValueError("expected object or array")
            valid.append(item)
        except (ValueError, RecursionError):
            invalid += 1
    record("json_ld_syntax", bool(valid) and invalid == 0, {"valid_blocks": len(valid), "invalid_blocks": invalid})
    missing_alt = sum("alt" not in img or img["alt"] is None for img in page.images)
    record("image_alt_attributes", missing_alt == 0, {"images": len(page.images), "missing_alt": missing_alt})
    origin = urlsplit(url).netloc
    internal = {urljoin(url, link) for link in page.links if urlsplit(urljoin(url, link)).netloc == origin and urlsplit(urljoin(url, link)).scheme in ("http", "https")}
    record("internal_links", bool(internal), {"count": len(internal)})
    return checks


def fetch(url, timeout=10):
    if urlsplit(url).scheme not in ("http", "https") or not urlsplit(url).hostname:
        raise ValueError("Use an absolute HTTP or HTTPS URL.")
    with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=timeout) as response:
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("Response exceeds the 2 MB audit limit.")
        return response.geturl(), response.status, dict(response.headers.items()), body.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def inspect_robots(url, text):
    parser = RobotFileParser()
    parser.parse(text.splitlines())
    return {
        "crawler_access": {bot: parser.can_fetch(bot, url) for bot in BOTS},
        "sitemaps": parser.site_maps() or [],
        "note": "robots.txt rules only; not proof of actual crawling, indexing or AI citations."
    }


def audit(url, timeout=10):
    final, status, headers, html = fetch(url, timeout)
    if not any(k.lower() == "content-type" and ("text/html" in v.lower() or "application/xhtml+xml" in v.lower()) for k,v in headers.items()):
        raise ValueError("The final URL did not return an HTML content type.")
    report = {"requested_url": url, "final_url": final, "http_status": status, "checks": inspect_html(html, final, headers)}
    robots_url = urljoin(final, "/robots.txt")
    try:
        _, _, _, robots = fetch(robots_url, timeout)
        report["robots"] = {"url": robots_url, "status": "fetched", **inspect_robots(final, robots)}
    except HTTPError as error:
        report["robots"] = {"url": robots_url, "status": "unavailable", "http_status": error.code, "crawler_access": None}
    except (URLError, OSError, ValueError) as error:
        report["robots"] = {"url": robots_url, "status": "unknown", "error": str(error), "crawler_access": None}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--timeout", type=int, default=10, choices=range(1, 61), metavar="SECONDS")
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.url, args.timeout), indent=2, ensure_ascii=False))
    except (URLError, OSError, ValueError) as error:
        print(f"Audit failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
