# Package publication (maintainer only)

The package can be installed from a checkout using `python -m pip install .`.
A wheel can be built locally with `python -m pip wheel --no-deps . -w dist`.

## Publishing to PyPI

The manual `publish.yml` workflow builds and validates distribution files before
any upload. Its default mode only builds artifacts. To enable trusted publishing,
the project owner must confirm that the intended package name is available or
that they control the existing project, and configure a trusted publisher.

For a new project, use PyPI's pending trusted publisher settings:

- PyPI project name: `web-discoverability-audit`
- Owner: `haliisback`
- Repository: `web-discoverability-audit`
- Workflow filename: `publish.yml`
- Environment: `pypi`

See the [official instructions](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).
Configure the GitHub `pypi` environment to allow only the main branch and require
maintainer review where available. Do not add a long-lived API token to the repository.

After reviewing the source and the dry-run artifact, a maintainer can dispatch
the workflow on main with publish enabled. Verify the package on PyPI before
claiming it is publicly available. Never upload over somebody else's project
name or run synthetic download traffic.
