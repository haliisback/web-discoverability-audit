# Changelog

## 0.5.0 — Extended diagnostics and crawler policy matrix (2026-12-31)

- Add 50 opt-in advisory HTML checks across seven categories.
- Add offline crawler matrix across seven agents and up to 100 paths, with previous-file comparison.
- Export a safe, script-free HTML matrix and JSON results.
- Document limitations and all checks; test a review fixture for each of the 50 diagnostics.
- Expand the offline suite to 54 unittest methods.

## 0.4.0 — Multi-page CI integration (2026-12-31)

- Add offline manifest auditing with per-page and global gates, 100-page and 20 MB aggregate limits.
- Add a reusable composite GitHub Action with bounded workspace paths and retained failure reports.
- Add synthetic passing/failing manifest fixtures and integration documentation for Next.js and WordPress.
- Provide manual distribution build and optional trusted PyPI publishing workflow.
- Expand offline tests to 46 cases.

## 0.3.0 — Offline CI and regression diagnostics (2026-12-31)

- Audit local UTF-8 HTML and sitemap files without network requests, with optional local robots.txt.
- Compare same-page reports and gate CI on regressions or explicit check requirements.
- Improve URL validation, duplicate title detection, nonempty Open Graph checks and strict JSON constants.
- Add reproducible demo pages, CI integration guide and security documentation.
- Expand offline tests to 32 cases.

## 0.2.0 — Sitemap diagnostics and packaging (2026-12-31)

- Explicit sitemap mode: inspect one XML URL set or sitemap index without crawling referenced URLs.
- Report duplicate and invalid locations, sample entries and truncated examination.
- Add basic alternate-language metadata checks.
- Support installation from a checkout and an installed command-line entry point.
- Expand offline unit tests and CI with packaging smoke checks.

## 0.1.0 — Initial public version (2026-12-19)

- Dependency-free Python command-line audit for one HTML page.
- Search metadata, canonical, noindex directives, Open Graph, JSON-LD syntax, internal links and image alt attribute checks.
- robots.txt crawler access checks and declared sitemap URLs.
- JSON report for integration with local workflows.
- MIT license, contribution guide, issue templates and eight offline unit tests.

This is an early release. Results are diagnostic signals, not proof of search indexing or visibility in AI-generated answers. See the README for scope, installation and limitations.
