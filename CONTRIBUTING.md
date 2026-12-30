# Contributing

Thanks for helping make website discoverability easier to audit.

## Setup

1. Fork this repository and clone your fork.
2. Create a branch for a single change.
3. Run `python3 -m unittest discover -s tests -v` (Python 3.10+).
4. Make a focused improvement, add tests, and submit a pull request describing behavior and limitations.

No runtime dependencies are necessary. Prefer standard-library code and local fixtures; tests must not rely on a live website.

## Good first contributions

- Add a test for canonical URLs that are relative, duplicated, or malformed.
- Document a realistic example of interpreting crawler access and noindex directives.
- Improve metadata extraction for repeated or empty tags.
- Add offline sitemap fixtures and test malformed or partially populated sitemap entries.

A successful contribution is reproducible and does not overstate what an audit check proves. Do not include credentials, private site URLs, personal data, or customer reports. Avoid claiming that technical checks guarantee indexation or AI citations.

## Reproducible integration examples

See [docs/ci.md](docs/ci.md). Contributions should preserve offline mode and include a test for any new quality gate or report format change. Review [security information](SECURITY.md) before proposing network features.

## Review checklist

- [ ] Tests pass locally.
- [ ] New or changed behavior has a fixture or a reproducible test.
- [ ] README or usage documentation explains relevant limitations.
- [ ] Changes are small enough to review and are compatible with the MIT license.

