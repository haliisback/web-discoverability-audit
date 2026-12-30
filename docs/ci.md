# Run discoverability checks in CI

This workflow is useful for static-site builds, generated HTML and saved snapshots.
It uses no network requests during the audit itself. Supply the intended deployed URL
so the CLI can resolve relative links and canonical references.

## Try the reproducible demo

From the repository root:

```sh
python -m pip install .
web-discoverability-audit https://example.org/docs --local-file examples/before.html --robots-file examples/robots.txt > baseline.json
web-discoverability-audit https://example.org/docs --local-file examples/after-regression.html --baseline baseline.json --fail-on-regression > current.json
```

The second command returns exit code 2 and its JSON comparison lists
`canonical` and `noindex_directives` as regressions. These example pages
are synthetic test fixtures, not observations of a deployed site.

## Gate a generated page

After your own site's build, run:

```sh
web-discoverability-audit https://example.org/ --local-file dist/index.html --require title --require canonical --require noindex_directives > discoverability.json
```

Choose checks that are appropriate for this page. For example, a private staging
page may intentionally contain noindex. A page with multiple headings or without
Open Graph metadata is not necessarily incorrect for your use case.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | Report generated; all selected requirements passed and no gated regression was detected |
| 1 | Audit or input error |
| 2 | Command-line argument error or explicit quality gate failed |

On a gate failure the report is still sent to stdout. A baseline compares the
status of shared HTML checks for the exact same final URL. New or missing checks
are reported separately, and only pass-to-review transitions count as regressions.
Use `--require` if a missing check should also fail CI.

Local mode does not fetch HTTP headers or robots.txt automatically; supply
`--robots-file` for a saved robots file. It cannot validate redirect behavior,
rendered DOM, server headers, actual indexing or crawler visits.
