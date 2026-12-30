# Security information

## Supported scope

This is a developer-operated CLI, not a hosted web service. Run the online mode
only against sites you are allowed to inspect. Network mode accepts user-selected
HTTP(S) URLs and follows redirects; it is not an SSRF-safe network boundary.
Do not expose it as an unrestricted web endpoint or execute it on untrusted
input with access to secrets or sensitive internal networks.

For CI checks on untrusted pages, use offline mode with local UTF-8 fixtures.
It makes no network requests. Both network and local input reads are capped
at 2 MB per document. Sitemap parsing rejects DTD/entity declarations and does
not follow links to other documents. Manifest mode constrains resolved input paths to the manifest directory, caps the page count at 100 and checks a 20 MB aggregate file-size budget. These checks are not a sandbox for malicious concurrent file changes or arbitrary CI code.

Reports may include URLs and metadata from inspected documents. Review and
redact reports before sharing them publicly.

## Reporting a vulnerability

If GitHub private vulnerability reporting is available, use the repository's
Security tab. Otherwise, request a private contact channel through the maintainer's
GitHub profile without disclosing exploit details, private URLs or credentials
in a public issue. Provide a minimal reproducible example and impact description
when a private channel is established.
