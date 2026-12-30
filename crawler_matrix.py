"""Offline crawler-policy comparison with portable HTML output."""
from html import escape
from urllib.parse import urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

GROUPS = {
    "Web search": ("Googlebot", "Bingbot"),
    "AI search": ("OAI-SearchBot", "Claude-SearchBot", "PerplexityBot"),
    "Model development": ("GPTBot", "ClaudeBot"),
}
BOTS = tuple(bot for group in GROUPS.values() for bot in group)
MAX_PATHS = 100


def _parser(text):
    parser = RobotFileParser()
    parser.parse(text.splitlines())
    return parser


def policy_matrix(origin, paths, current, previous=None):
    parts = urlsplit(origin)
    if (parts.scheme not in ("http", "https") or not parts.hostname or parts.username
            or parts.password or parts.path not in ("", "/") or parts.query or parts.fragment):
        raise ValueError("Provide an HTTP(S) origin without a path, credentials, query or fragment.")
    _ = parts.port
    if not 1 <= len(paths) <= MAX_PATHS:
        raise ValueError(f"Provide 1–{MAX_PATHS} paths.")
    parser = _parser(current)
    baseline = _parser(previous) if previous is not None else None
    rows, seen = [], set()
    for path in paths:
        if (not path.startswith("/") or path.startswith("//") or any(c.isspace() or c in "\\?#" for c in path)
                or path in seen):
            raise ValueError("Paths must be unique origin-relative paths without queries, fragments or whitespace.")
        seen.add(path)
        url = urlunsplit((parts.scheme, parts.netloc, path, "", ""))
        access = {bot: parser.can_fetch(bot, url) for bot in BOTS}
        row = {"path": path, "access": access}
        if baseline is not None:
            old = {bot: baseline.can_fetch(bot, url) for bot in BOTS}
            row["changed"] = {bot: {"before": old[bot], "after": access[bot]} for bot in BOTS if old[bot] != access[bot]}
        rows.append(row)
    return {"source": "local_robots_matrix", "origin": urlunsplit((parts.scheme, parts.netloc, "", "", "")),
            "groups": GROUPS, "rows": rows,
            "changes": sum(len(row.get("changed", {})) for row in rows),
            "note": "Local Python RobotFileParser interpretation only. Crawler-specific rules, wildcard patterns and actual access enforcement can differ. This is not an indexing, citation, consent or security guarantee."}


def render_matrix(report):
    """Render a self-contained, escaped, script-free HTML table."""
    title = escape(report["origin"], quote=True)
    headers = "".join(f'<th scope="col">{escape(bot)}</th>' for bot in BOTS)
    groups = "".join(f'<th scope="colgroup" colspan="{len(bots)}">{escape(name)}</th>' for name, bots in GROUPS.items())
    rows = []
    for row in report["rows"]:
        cells = []
        for bot in BOTS:
            value = row["access"][bot]
            label = "Allowed" if value else "Blocked"
            changed = " · changed" if bot in row.get("changed", {}) else ""
            cells.append(f'<td class="{"allowed" if value else "blocked"}">{label}{changed}</td>')
        rows.append(f'<tr><th scope="row">{escape(row["path"])}</th>{"".join(cells)}</tr>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Crawler policy matrix</title>
<style>body{{font:16px system-ui,sans-serif;margin:2rem;color:#182322;background:#f8faf9}}
main{{max-width:1200px;margin:auto}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;background:white}}
th,td{{padding:.75rem;border:1px solid #cddad6;text-align:left;white-space:nowrap}}thead{{background:#e6eeeb}}
.allowed{{background:#e1f5e9;color:#164d2d}}.blocked{{background:#fff2e7;color:#853710}}
p{{max-width:80ch;line-height:1.5}}h1{{margin-bottom:.3rem}}caption{{text-align:left;padding:.6rem}}
</style></head><body><main><h1>Crawler policy matrix</h1><p>{title}</p>
<p>{len(report["rows"])} paths · {len(BOTS)} crawlers · {report["changes"]} changed decisions (if a baseline was supplied).</p>
<div class="scroll"><table><caption>Access indicated by the supplied robots.txt file</caption><thead>
<tr><th rowspan="2" scope="col">Path</th>{groups}</tr><tr>{headers}</tr></thead><tbody>{"".join(rows)}</tbody>
</table></div><p>{escape(report["note"])}</p></main></body></html>"""
