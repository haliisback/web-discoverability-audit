"""Compare diagnostic check outcomes and evaluate explicit CI requirements."""

STATUSES = {"pass", "review"}


def check_map(report):
    """Validate a page report's check names and statuses."""
    if not isinstance(report, dict) or not isinstance(report.get("checks"), list):
        raise ValueError("Expected an HTML audit report with a checks list.")
    result = {}
    for item in report["checks"]:
        if not isinstance(item, dict):
            raise ValueError("Invalid check entry.")
        name, status = item.get("check"), item.get("status")
        if not isinstance(name, str) or not name or not isinstance(status, str) or status not in STATUSES:
            raise ValueError("Invalid check name or status.")
        if name in result:
            raise ValueError(f"Duplicate check in report: {name}")
        result[name] = status
    return result


def compare_reports(baseline, current):
    """Compare same-page HTML outcomes; new/missing checks are separate."""
    previous, latest = check_map(baseline), check_map(current)
    if not baseline.get("final_url") or baseline["final_url"] != current.get("final_url"):
        raise ValueError("Baseline and current report must have the same final_url.")
    shared = sorted(previous.keys() & latest.keys())
    return {
        "regressions": [name for name in shared if previous[name] == "pass" and latest[name] == "review"],
        "improvements": [name for name in shared if previous[name] == "review" and latest[name] == "pass"],
        "new_checks": sorted(latest.keys() - previous.keys()),
        "missing_checks": sorted(previous.keys() - latest.keys()),
        "unchanged": [name for name in shared if previous[name] == latest[name]],
    }


def evaluate_requirements(report, required):
    outcomes = check_map(report)
    return [{"check": name, "status": outcomes.get(name, "missing")}
            for name in dict.fromkeys(required) if outcomes.get(name) != "pass"]
