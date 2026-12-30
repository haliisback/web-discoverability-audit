# Web Discoverability Audit

[![Tests](https://github.com/haliisback/web-discoverability-audit/actions/workflows/tests.yml/badge.svg)](https://github.com/haliisback/web-discoverability-audit/actions/workflows/tests.yml)

An open-source, dependency-free Python CLI for inspecting website metadata, crawler directives and XML sitemaps. Designed for website owners, developers and SEO practitioners.

## Quick start

Requires Python 3.10 or newer.

```sh
git clone https://github.com/haliisback/web-discoverability-audit.git
cd web-discoverability-audit
python3 audit.py https://example.com
python3 audit.py https://example.com --timeout 15 > report.json
```

You can also install the CLI from a local checkout:

```sh
python3 -m pip install .
web-discoverability-audit --version
web-discoverability-audit https://example.com
```

### Inspect a sitemap

```sh
web-discoverability-audit https://example.com/sitemap.xml --sitemap --limit 1000
```

This fetches only the supplied sitemap. The report covers URL sets and sitemap indexes, invalid and duplicate locations, sample locations, and whether the examination was truncated. It does not fetch child sitemaps or listed pages; DTD/entity declarations are rejected. The 2 MB response cap and default 1,000-entry examination limit keep the diagnostic bounded. Increase the entry limit up to 50,000 when appropriate.

### Audit a local build without network access

```sh
web-discoverability-audit https://example.org/docs --local-file examples/before.html --robots-file examples/robots.txt > baseline.json
web-discoverability-audit https://example.org/docs --local-file examples/after-regression.html --baseline baseline.json --fail-on-regression > current.json
```

The example deliberately removes the canonical link and adds noindex. The second
command reports both regressions and exits with status 2. Choose an explicit gate
with `--require canonical --require title` to fail when a chosen check is missing
or needs review. Offline reports cannot check live redirects or response headers.
See the [CI guide](docs/ci.md) for integration examples and exit codes.

### Audit multiple pages and integrate with CI

```sh
web-discoverability-audit --manifest examples/manifest.json
```

Use a manifest to audit up to 100 generated or saved pages in one run with
explicit per-page and global requirements. This mode stays offline and bounds
aggregate input. A reusable GitHub composite action can enforce the checks in a
build. See [integrations for GitHub Actions, Next.js and WordPress](docs/integrations.md).

### Extended technical diagnostics and crawler policy comparison

```sh
web-discoverability-audit https://example.org/docs --local-file examples/before.html --deep
web-discoverability-audit https://example.org --crawler-matrix --local-file examples/robots.txt --path / --path /private --format html > matrix.html
```

The opt-in deep suite provides 50 advisory checks across document structure,
canonicals, international SEO, crawler directives, social metadata, structured
data and HTML quality. [See every diagnostic](docs/deep-diagnostics.md).

The crawler matrix compares seven crawler agents across explicit paths, with
optional previous-policy comparison and a standalone HTML export. See the
[crawler policy guide](docs/crawler-matrix.md).

## Checks in version 0.5

- HTTP status and final URL after redirects
- Page title, description, H1, language, canonical URL and viewport
- Robots meta tags and X-Robots-Tag headers
- Open Graph metadata
- JSON-LD parseability (not schema.org compliance)
- Image alt attributes and internal links
- robots.txt access rules for search and AI crawlers, plus declared sitemap URLs
- Basic hreflang checks when alternate language links are present (not a full hreflang validation)
- Explicit XML sitemap inspection with bounded entry examination
- Offline HTML and XML diagnostics, optional local robots.txt, same-page regression comparison and configurable CI quality gates

Output is JSON. A **review** result suggests manual inspection; it is not necessarily an error. Empty image alt text can be appropriate for decorative images. Crawler access is reported as unknown if robots.txt cannot be retrieved.

## Scope and limitations

The default mode audits a single static HTML page; sitemap mode inspects a single XML document. Neither is a full site crawler, JavaScript renderer, search ranking tracker, or AI citation predictor. The tool does not verify indexation, rich result eligibility, accessibility compliance, sitemap schema compliance, or whether bots actually visit a URL. Hreflang diagnostics do not validate return links or language codes. The robots.txt parser is Python's standard library implementation; crawler-specific behavior may differ. The tool uses an ordinary audit user agent and makes a page and robots.txt request with a 2 MB per-response limit. Run only against sites you are authorized to inspect. Never expose this CLI as an unrestricted public URL-fetching server. See [security information](SECURITY.md).

## Example report

An illustrative excerpt for a page whose title is present but whose canonical link is missing:

```json
{
  "check": "title",
  "status": "pass",
  "detail": ["Example Domain"]
}
```

```json
{
  "check": "canonical",
  "status": "review",
  "detail": []
}
```

Use the JSON report in your own QA scripts, compare pages across releases, or investigate crawler restrictions. This is an educational audit signal, not an SEO ranking score.

## Package publication

Installation from a checkout is supported; see the [maintainer publishing guide](docs/publishing.md) for the manual build and trusted publishing process.

## Development

The tests use offline fixtures and mocked requests; they do not require access to a live website.

```sh
python3 -m unittest discover -s tests -v
```

Contributions are welcome! Read [CONTRIBUTING.md](CONTRIBUTING.md) for setup, test expectations and starter tasks. Use [GitHub Issues](https://github.com/haliisback/web-discoverability-audit/issues) to report a bug or propose a check. Please do not include credentials, private URLs, or customer data.

## Roadmap

- Opt-in sitemap index traversal with an explicit origin and request budget
- More complete multilingual metadata and reciprocal hreflang checks
- Optional rendered HTML mode
- More detailed crawler-policy interpretation and structured-data validation

Released under the MIT license.

