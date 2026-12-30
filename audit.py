"""Dependency-free web discoverability and sitemap diagnostics."""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser
from sitemap import inspect_sitemap
from regression import compare_reports, evaluate_requirements
from batch import audit_manifest
from deep_checks import inspect_deep
from crawler_matrix import policy_matrix, render_matrix

MAX_BYTES = 2_000_000
VERSION = "0.5.0"
USER_AGENT = f"WebDiscoverabilityAudit/{VERSION}"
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
        self.hreflangs = []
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
        elif tag == "link" and "alternate" in (a.get("rel") or "").lower().split() and "hreflang" in a:
            self.hreflangs.append((a.get("hreflang") or "", a.get("href") or ""))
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


def resolve_web_url(base, value):
    """Resolve absolute/relative references without accepting malformed URLs."""
    try:
        value = value.strip()
        if not value or any(c.isspace() for c in value):
            return None
        target = urljoin(base, value)
        parts = urlsplit(target)
        if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password:
            return None
        _ = parts.port
        return target
    except (ValueError, AttributeError):
        return None


def reject_nonfinite(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def inspect_html(html, url, headers=None):
    page = Page()
    page.feed(html)
    page.close()
    checks = []
    def record(name, passed, detail):
        checks.append({"check": name, "status": "pass" if passed else "review", "detail": detail})

    record("title", len(page.title) == 1 and bool(page.title[0]), page.title)
    descriptions = page.meta.get("description", [])
    record("meta_description", len(descriptions) == 1 and bool(descriptions[0].strip()), descriptions)
    record("h1", len(page.headings) == 1 and bool(page.headings[0]), page.headings)
    record("document_language", bool(page.lang.strip()), page.lang)
    canonicals = [target for c in page.canonicals if (target := resolve_web_url(url, c))]
    record("canonical", len(page.canonicals) == 1 and len(canonicals) == 1 and not urlsplit(canonicals[0]).fragment, canonicals)
    robots = page.meta.get("robots", []) + page.meta.get("googlebot", [])
    robots += [v for k, v in (headers or {}).items() if k.lower() == "x-robots-tag"]
    blocked = any(re.search(r"\b(noindex|none)\b", rule, re.I) for rule in robots)
    record("noindex_directives", not blocked, robots)
    record("viewport", any(page.meta.get("viewport", [])), page.meta.get("viewport", []))
    record("open_graph", any(v.strip() for v in page.meta.get("og:title", [])) and any(v.strip() for v in page.meta.get("og:description", [])), {k: v for k,v in page.meta.items() if k.startswith("og:")})
    valid, invalid = [], 0
    for raw in page.schemas:
        try:
            item = json.loads(raw, parse_constant=reject_nonfinite)
            if not isinstance(item, (dict, list)):
                raise ValueError("expected object or array")
            valid.append(item)
        except (ValueError, RecursionError):
            invalid += 1
    record("json_ld_syntax", bool(valid) and invalid == 0, {"valid_blocks": len(valid), "invalid_blocks": invalid})
    missing_alt = sum("alt" not in img or img["alt"] is None for img in page.images)
    record("image_alt_attributes", missing_alt == 0, {"images": len(page.images), "missing_alt": missing_alt})
    origin = urlsplit(url).netloc
    internal = {target for link in page.links if (target := resolve_web_url(url, link)) and urlsplit(target).netloc == origin}
    record("internal_links", bool(internal), {"count": len(internal)})
    if page.hreflangs:
        langs = [lang.lower().strip() for lang, _ in page.hreflangs]
        invalid = sum(not lang.strip() or not resolve_web_url(url, href)
                      for lang, href in page.hreflangs)
        record("hreflang_basic", not invalid and len(set(langs)) == len(langs),
               {"entries": len(langs), "invalid": invalid,
                "duplicate_languages": len(langs) - len(set(langs))})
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


def audit(url, timeout=10, deep=False):
    final, status, headers, html = fetch(url, timeout)
    if not any(k.lower() == "content-type" and ("text/html" in v.lower() or "application/xhtml+xml" in v.lower()) for k,v in headers.items()):
        raise ValueError("The final URL did not return an HTML content type.")
    report = {"requested_url": url, "final_url": final, "http_status": status, "checks": inspect_html(html, final, headers)}
    if deep:
        report["deep_checks"] = inspect_deep(html, final)
    robots_url = urljoin(final, "/robots.txt")
    try:
        _, _, _, robots = fetch(robots_url, timeout)
        report["robots"] = {"url": robots_url, "status": "fetched", **inspect_robots(final, robots)}
    except HTTPError as error:
        report["robots"] = {"url": robots_url, "status": "unavailable", "http_status": error.code, "crawler_access": None}
    except (URLError, OSError, ValueError) as error:
        report["robots"] = {"url": robots_url, "status": "unknown", "error": str(error), "crawler_access": None}
    return report


def read_local(path):
    with open(path, "rb") as handle:
        data = handle.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Local input exceeds the 2 MB audit limit.")
    return data.decode("utf-8-sig")


def offline_audit(url, path, robots_path=None, deep=False):
    if not resolve_web_url(url, url):
        raise ValueError("Offline audit requires an absolute HTTP(S) page URL.")
    html = read_local(path)
    report = {"requested_url": url, "final_url": url, "source": "local_html",
              "http_status": None, "checks": inspect_html(html, url)}
    if deep:
        report["deep_checks"] = inspect_deep(html, url)
    report["robots"] = ({"status": "local", **inspect_robots(url, read_local(robots_path))}
                        if robots_path else {"status": "not_checked", "crawler_access": None})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--deep", action="store_true", help="Add 50 advisory HTML diagnostics to a single-page report.")
    parser.add_argument("--crawler-matrix", action="store_true", help="Compare crawler access across local robots.txt paths.")
    parser.add_argument("--path", action="append", default=[], help="Origin-relative path for crawler matrix; repeat.")
    parser.add_argument("--previous-robots", help="Optional previous local robots.txt for comparison.")
    parser.add_argument("--format", choices=("json", "html"), default="json", help="HTML export is available for crawler matrix.")
    parser.add_argument("--manifest", help="Audit a JSON manifest of local HTML files (no network).")
    parser.add_argument("--local-file", help="Audit an existing UTF-8 HTML or sitemap file without network requests.")
    parser.add_argument("--robots-file", help="Optional local robots.txt for offline HTML audit.")
    parser.add_argument("--baseline", help="Compare outcomes to a previous same-page HTML JSON report.")
    parser.add_argument("--fail-on-regression", action="store_true", help="Exit 2 if a previously passing HTML check regresses.")
    parser.add_argument("--require", action="append", default=[], metavar="CHECK", help="Require a named HTML check to pass; repeat for multiple checks.")
    parser.add_argument("--sitemap", action="store_true", help="Inspect the URL as one XML sitemap; do not crawl listed URLs.")
    parser.add_argument("--limit", type=int, default=1000, help="Maximum sitemap entries examined (1–50000).")
    parser.add_argument("--timeout", type=int, default=10, choices=range(1, 61), metavar="SECONDS")
    args = parser.parse_args()
    if args.crawler_matrix:
        if not args.url or not args.local_file or not args.path or args.manifest or args.sitemap or args.deep or args.robots_file or args.baseline or args.require or args.fail_on_regression:
            parser.error("crawler matrix requires origin, --local-file robots.txt, and --path; do not combine other modes")
        try:
            prev = read_local(args.previous_robots) if args.previous_robots else None
            report = policy_matrix(args.url, args.path, read_local(args.local_file), prev)
            print(render_matrix(report) if args.format == "html" else json.dumps(report, indent=2, ensure_ascii=False))
            return 0
        except (OSError, ValueError, RecursionError) as error:
            print(f"Matrix failed: {error}", file=sys.stderr)
            return 1
    if args.path or args.previous_robots or args.format != "json":
        parser.error("--path, --previous-robots and HTML format require --crawler-matrix")
    if args.deep and (args.manifest or args.sitemap):
        parser.error("--deep is available only for a single HTML page")
    if args.manifest:
        if args.url or args.local_file or args.robots_file or args.baseline or args.require or args.sitemap or args.fail_on_regression:
            parser.error("--manifest cannot be combined with single-page audit options")
        try:
            report = audit_manifest(args.manifest, read_local, offline_audit)
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 1 if report["summary"]["error"] else (2 if report["summary"]["review"] else 0)
        except (OSError, ValueError, RecursionError) as error:
            print(f"Manifest audit failed: {error}", file=sys.stderr)
            return 1
    if not args.url:
        parser.error("a URL or --manifest is required")
    if not 1 <= args.limit <= 50_000:
        parser.error("--limit must be between 1 and 50000")
    if args.fail_on_regression and not args.baseline:
        parser.error("--fail-on-regression requires --baseline")
    if args.sitemap and (args.baseline or args.require or args.robots_file):
        parser.error("HTML baseline, check requirements and robots file are not supported in sitemap mode")
    if args.robots_file and not args.local_file:
        parser.error("--robots-file requires --local-file")
    try:
        if args.sitemap:
            if args.local_file:
                if not resolve_web_url(args.url, args.url):
                    raise ValueError("Offline sitemap audit requires an absolute HTTP(S) URL.")
                final, status, xml = args.url, None, read_local(args.local_file)
            else:
                final, status, _, xml = fetch(args.url, args.timeout)
            report = {"requested_url": args.url, "final_url": final,
                      "http_status": status, "sitemap": inspect_sitemap(xml, args.limit)}
        elif args.local_file:
            report = offline_audit(args.url, args.local_file, args.robots_file, deep=True) if args.deep else offline_audit(args.url, args.local_file, args.robots_file)
        else:
            report = audit(args.url, args.timeout, deep=True) if args.deep else audit(args.url, args.timeout)
        failed = False
        if args.baseline:
            report["comparison"] = compare_reports(json.loads(read_local(args.baseline)), report)
            failed = args.fail_on_regression and bool(report["comparison"]["regressions"])
        if args.require:
            report["failed_requirements"] = evaluate_requirements(report, args.require)
            failed = failed or bool(report["failed_requirements"])
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 2 if failed else 0
    except (URLError, OSError, ValueError, RecursionError) as error:
        print(f"Audit failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

