# Web Discoverability Audit

A small open-source, dependency-free Python CLI for inspecting how a web page exposes metadata and crawler directives. Designed for website owners, developers and SEO practitioners.

## Quick start

Requires Python 3.10 or newer.

```sh
git clone https://github.com/haliisback/web-discoverability-audit.git
cd web-discoverability-audit
python3 audit.py https://example.com
python3 audit.py https://example.com --timeout 15 > report.json
```

## Checks in version 0.1

- HTTP status and final URL after redirects
- Page title, description, H1, language, canonical URL and viewport
- Robots meta tags and X-Robots-Tag headers
- Open Graph metadata
- JSON-LD parseability (not schema.org compliance)
- Image alt attributes and internal links
- robots.txt access rules for search and AI crawlers, plus declared sitemap URLs

Output is JSON. A **review** result suggests manual inspection; it is not necessarily an error. Empty image alt text can be appropriate for decorative images. Crawler access is reported as unknown if robots.txt cannot be retrieved.

## Scope and limitations

This is a single-page static HTML audit, not a full site crawler, JavaScript renderer, search ranking tracker, or AI citation predictor. It does not verify indexation, rich result eligibility, accessibility compliance, sitemap contents, or whether bots actually visit a URL. The robots.txt parser is Python's standard library implementation; crawler-specific behavior may differ. The tool uses an ordinary audit user agent and makes a page and robots.txt request with a 2 MB per-response limit. Run only against sites you are authorized to inspect. Never expose this CLI as an unrestricted public URL-fetching server.

## Development

```sh
python3 -m unittest discover -s tests -v
```

Contributions are welcome: open an issue describing a reproducible problem or proposed check. Include a minimal fixture, a test, and documentation for new behavior. Please do not include credentials, private URLs, or customer data.

## Roadmap

- Sitemap analysis with bounded crawl limits
- Additional metadata and multilingual checks
- Optional rendered HTML mode
- More detailed crawler-policy interpretation and structured-data validation

Released under the MIT license.
