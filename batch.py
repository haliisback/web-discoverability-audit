"""Bounded offline, multi-page auditing for checked-out or generated HTML."""
import json
from pathlib import Path
from regression import evaluate_requirements

MAX_PAGES = 100
MAX_TOTAL_BYTES = 20_000_000


def _path(root, value):
    if not isinstance(value, str) or not value or Path(value).is_absolute():
        raise ValueError("Manifest file paths must be relative to the manifest directory.")
    candidate = (root / value).resolve()
    if not candidate.is_relative_to(root) or not candidate.is_file():
        raise ValueError(f"File is missing or outside the manifest directory: {value}")
    return candidate


def _requirements(value):
    if not isinstance(value, list) or any(not isinstance(name, str) or not name.strip() for name in value):
        raise ValueError("required_checks must be a list of nonempty check names.")
    return value


def audit_manifest(manifest_path, read_local, offline_audit):
    """Audit explicit local files only; never discover URLs or fetch remotely."""
    manifest = Path(manifest_path).resolve()
    root = manifest.parent
    config = json.loads(read_local(manifest))
    if not isinstance(config, dict) or config.get("version") != 1:
        raise ValueError("Expected a manifest object with version: 1.")
    pages = config.get("pages")
    if not isinstance(pages, list) or not 1 <= len(pages) <= MAX_PAGES:
        raise ValueError(f"Manifest pages must contain 1–{MAX_PAGES} entries.")
    global_checks = _requirements(config.get("required_checks", []))
    default_robots = config.get("robots_file")
    planned, seen = [], set()
    for page in pages:
        if not isinstance(page, dict) or not isinstance(page.get("url"), str) or not page["url"]:
            raise ValueError("Each page needs a URL and local HTML file.")
        url = page["url"]
        if url in seen:
            raise ValueError(f"Duplicate page URL: {url}")
        seen.add(url)
        html = _path(root, page.get("file"))
        robots_value = page.get("robots_file", default_robots)
        robots = _path(root, robots_value) if robots_value is not None else None
        required = global_checks + _requirements(page.get("required_checks", []))
        planned.append((url, html, robots, required))
    if sum(html.stat().st_size + (robots.stat().st_size if robots else 0)
           for _, html, robots, _ in planned) > MAX_TOTAL_BYTES:
        raise ValueError("Manifest exceeds the 20 MB aggregate input budget.")

    results = []
    for url, html, robots, required in planned:
        try:
            report = offline_audit(url, html, robots)
            failed = evaluate_requirements(report, required)
            results.append({"url": url, "file": str(html.relative_to(root)),
                            "status": "review" if failed else "pass",
                            "failed_requirements": failed, "report": report})
        except (OSError, ValueError, RecursionError) as error:
            results.append({"url": url, "file": str(html.relative_to(root)),
                            "status": "error", "error": str(error)})
    counts = {status: sum(item["status"] == status for item in results)
              for status in ("pass", "review", "error")}
    return {"source": "offline_manifest", "manifest_version": 1,
            "summary": {"pages": len(results), **counts}, "pages": results,
            "note": "Pass means selected requirements passed, not that the page is indexable or error-free."}
