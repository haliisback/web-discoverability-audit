"""Opt-in technical HTML diagnostics. Signals are not ranking or compliance scores."""
import json
import re
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

LANG = re.compile(r"^(?:[A-Za-z]{2,8})(?:-[A-Za-z0-9]{1,8})*$")


class Snapshot(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.elements = []
        self.captures = []
        self.head = False
        self.doctypes = []

    def handle_decl(self, decl):
        self.doctypes.append(decl.lower().strip())

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.head = True
        item = {"tag": tag, "attrs": {k: v or "" for k, v in attrs},
                "head": self.head, "text": []}
        self.elements.append(item)
        if tag in ("title", "a", "script", "h1", "h2", "h3", "h4", "h5", "h6"):
            if len(self.captures) < 32:
                self.captures.append(item)
        if tag == "img":
            for capture in self.captures:
                if capture["tag"] == "a":
                    # An image's alt text can provide a link label.
                    capture["text"].append(item["attrs"].get("alt", ""))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "head":
            self.head = False
        for i in range(len(self.captures) - 1, -1, -1):
            if self.captures[i]["tag"] == tag:
                del self.captures[i:]
                break

    def handle_data(self, data):
        for capture in self.captures:
            capture["text"].append(data)


def _absolute(value):
    try:
        parts = urlsplit(value)
        return parts.scheme in ("http", "https") and bool(parts.hostname) and not parts.username and not parts.password and not any(c.isspace() for c in value)
    except ValueError:
        return False


def _resolve(base, value):
    try:
        if not value.strip() or re.search(r"\s", value):
            return None
        target = urljoin(base, value)
        return target if _absolute(target) else None
    except ValueError:
        return None


def inspect_deep(html, url):
    p = Snapshot()
    p.feed(html)
    p.close()
    checks = []

    def add(category, name, passed, basis, detail=None):
        status = "not_applicable" if passed is None else "pass" if passed else "review"
        checks.append({"check": name, "category": category, "status": status, "basis": basis,
                       "detail": detail})

    def tags(*names):
        return [e for e in p.elements if e["tag"] in names]

    def attrs(items, key):
        return [e["attrs"].get(key, "") for e in items]

    def meta(key):
        return [e for e in tags("meta") if (e["attrs"].get("name") or e["attrs"].get("property") or "").lower() == key]

    def values(key):
        return attrs(meta(key), "content")

    def nonempty(key):
        return any(v.strip() for v in values(key))

    def rel(name):
        return [e for e in tags("link") if name in e["attrs"].get("rel", "").lower().split()]

    def text(e):
        return " ".join("".join(e["text"]).split())

    titles, desc = tags("title"), meta("description")
    title_len = len(text(titles[0])) if titles else 0
    desc_len = len(values("description")[0].strip()) if desc else 0
    cat = "document"
    add(cat, "title_in_head", all(e["head"] for e in titles) if titles else None, "Title placement")
    add(cat, "title_editorial_length", 15 <= title_len <= 65 if titles else None, "Editorial heuristic; not a search ranking rule", title_len)
    add(cat, "description_in_head", all(e["head"] for e in desc) if desc else None, "Description placement")
    add(cat, "description_editorial_length", 50 <= desc_len <= 170 if desc else None, "Editorial heuristic; snippets may differ", desc_len)
    add(cat, "html_doctype", "doctype html" in p.doctypes, "HTML5 doctype declaration")
    counts = {key: len(tags(key)) for key in ("html", "head", "body")}
    add(cat, "document_sections", all(n == 1 for n in counts.values()), "Explicit section counts; omitted tags can be valid HTML", counts)
    charsets = [v.strip().lower() for v in attrs(tags("meta"), "charset") if v.strip()]
    for e in tags("meta"):
        a = e["attrs"]
        if a.get("http-equiv", "").lower() == "content-type":
            match = re.search(r"charset\s*=\s*([\w-]+)", a.get("content", ""), re.I)
            if match:
                charsets.append(match.group(1).lower())
    add(cat, "charset_declared", bool(charsets), "HTML declaration; HTTP encoding not evaluated", charsets)
    add(cat, "charset_consistent", len(set(charsets)) <= 1 if charsets else None, "Compare declared encoding labels; aliases may be equivalent", charsets)
    langs = attrs(tags("html"), "lang")
    add(cat, "language_tag_shape", all(bool(LANG.fullmatch(v)) for v in langs) if any(langs) else None, "Approximate BCP 47 shape; not registry validation", langs)

    cat = "canonical"
    canon = rel("canonical")
    urls = attrs(canon, "href")
    resolved = [_resolve(url, v) for v in urls]
    add(cat, "canonical_in_head", all(e["head"] for e in canon) if canon else None, "Canonical placement")
    add(cat, "canonical_absolute", all(_absolute(v) for v in urls) if urls else None, "Absolute URL preference; relative canonicals can work")
    add(cat, "canonical_self_reference", all(v == url for v in resolved) if resolved else None, "Cross-page canonical may be intentional")
    add(cat, "canonical_https", all(v and urlsplit(v).scheme == "https" for v in resolved) if resolved and urlsplit(url).scheme == "https" else None, "HTTPS page canonical target scheme")
    add(cat, "canonical_query", all(v and not urlsplit(v).query for v in resolved) if resolved else None, "Query canonical is not necessarily incorrect")

    cat = "international"
    alt = [e for e in rel("alternate") if "hreflang" in e["attrs"]]
    codes = [v.lower() for v in attrs(alt, "hreflang")]
    targets = attrs(alt, "href")
    add(cat, "hreflang_tag_shape", all(v == "x-default" or LANG.fullmatch(v) for v in codes) if alt else None, "Approximate language-code shape")
    add(cat, "hreflang_absolute", all(_absolute(v) for v in targets) if alt else None, "Fully qualified alternate URLs")
    add(cat, "hreflang_self_reference", any(_resolve(url, v) == url for v in targets) if alt else None, "Checks only this page, not reciprocal links")
    add(cat, "hreflang_x_default", "x-default" in codes if alt else None, "Optional fallback annotation")

    cat = "crawl"
    rob = [e for e in tags("meta") if e["attrs"].get("name", "").lower() in ("robots", "googlebot", "bingbot")]
    add(cat, "robots_meta_in_head", all(e["head"] for e in rob) if rob else None, "HTML meta placement")
    groups = {}
    for e in rob:
        a = e["attrs"]
        key = a.get("name", "").lower()
        words = set(re.findall(r"\b[a-z]+\b", a.get("content", "").lower()))
        if "none" in words:
            words.update(("noindex", "nofollow"))
        if "all" in words:
            words.update(("index", "follow"))
        groups.setdefault(key, set()).update(words)
    add(cat, "robots_index_conflict", not any({"index", "noindex"} <= v for v in groups.values()) if groups else None, "Conflicting tokens within same declared scope")
    add(cat, "robots_follow_conflict", not any({"follow", "nofollow"} <= v for v in groups.values()) if groups else None, "Conflicting tokens within same declared scope")
    refresh = [e for e in tags("meta") if e["attrs"].get("http-equiv", "").lower() == "refresh"]
    add(cat, "meta_refresh", not refresh, "Refresh can be intentional; inspect redirect behavior", len(refresh))
    bases = [e for e in tags("base") if "href" in e["attrs"]]
    add(cat, "base_href_present", not bases, "Base URL changes relative resolution; other checks approximate", len(bases))

    cat = "social"
    ogurl = values("og:url")
    add(cat, "og_url_absolute", all(_absolute(v) for v in ogurl) if ogurl else None, "Social URL format")
    add(cat, "og_url_canonical_alignment", all(v in resolved for v in ogurl) if ogurl and resolved else None, "Compare OG URL to declared canonical")
    add(cat, "og_image_present", nonempty("og:image") if any(meta(k) for k in ("og:title", "og:description", "og:image")) else None, "Social sharing preview suggestion")
    add(cat, "og_image_absolute", all(_absolute(v) for v in values("og:image")) if values("og:image") else None, "Fully qualified image URL")
    add(cat, "og_type_present", nonempty("og:type") if any(meta(k) for k in ("og:title", "og:image", "og:type")) else None, "Optional social metadata")
    add(cat, "og_site_name_present", nonempty("og:site_name") if any(meta(k) for k in ("og:title", "og:image", "og:site_name")) else None, "Optional social site-name annotation")
    tw = [e for e in tags("meta") if (e["attrs"].get("name") or e["attrs"].get("property") or "").lower().startswith("twitter:")]
    add(cat, "twitter_card_type", all(v in ("summary", "summary_large_image", "app", "player") for v in values("twitter:card")) and bool(values("twitter:card")) if tw else None, "Recognized card types")
    add(cat, "twitter_large_image", nonempty("twitter:image") or nonempty("og:image") if "summary_large_image" in values("twitter:card") else None, "Image or OG fallback for large image card")
    add(cat, "twitter_text_fallback", (nonempty("twitter:title") or nonempty("og:title")) and (nonempty("twitter:description") or nonempty("og:description")) if tw else None, "Card text or OG fallback")

    cat = "structured_data"
    scripts = [e for e in tags("script") if e["attrs"].get("type", "").lower().split(";")[0].strip() == "application/ld+json"]
    roots = []
    for e in scripts:
        try:
            node = json.loads("".join(e["text"]))
            roots.extend(node if isinstance(node, list) else [node])
        except (ValueError, RecursionError):
            continue
    objects = [n for n in roots if isinstance(n, dict)]
    graphs = [n["@graph"] for n in objects if "@graph" in n]
    nodes = [n for n in objects if "@graph" not in n]
    nodes.extend(n for graph in graphs if isinstance(graph, list) for n in graph if isinstance(n, dict))
    add(cat, "jsonld_context_present", all("@context" in n for n in objects) if objects else None, "Top-level context presence only; inherited context may be valid")
    add(cat, "jsonld_type_present", all(bool(n.get("@type")) for n in nodes) if nodes else None, "Type declaration presence; graph references may omit type")
    add(cat, "jsonld_graph_shape", all(isinstance(g, list) and all(isinstance(n, dict) for n in g) for g in graphs) if graphs else None, "Graph container shape only")
    ids = [n["@id"] for n in nodes if isinstance(n.get("@id"), str)]
    add(cat, "jsonld_repeated_ids", len(ids) == len(set(ids)) if ids else None, "Repeated IDs may intentionally describe the same entity")

    cat = "html_quality"
    headings = tags("h1", "h2", "h3", "h4", "h5", "h6")
    add(cat, "heading_nonempty", all(text(e) for e in headings) if headings else None, "Heading text heuristic")
    levels = [int(e["tag"][1]) for e in headings]
    add(cat, "heading_level_jumps", all(b <= a + 1 for a, b in zip(levels, levels[1:])) if levels else None, "Review skipped heading levels")
    main = [e for e in p.elements if e["tag"] == "main" or e["attrs"].get("role", "").lower() == "main"]
    add(cat, "main_landmark", len(main) == 1, "Main landmark count; hidden state not evaluated", len(main))
    element_ids = [v for v in attrs(p.elements, "id") if v]
    duplicates = sorted(k for k, count in Counter(element_ids).items() if count > 1)
    add(cat, "duplicate_element_ids", not duplicates if element_ids else None, "Duplicate IDs can affect anchors", len(duplicates))
    imgs = tags("img")
    add(cat, "image_source", all(e["attrs"].get("src", "").strip() or e["attrs"].get("srcset", "").strip() for e in imgs) if imgs else None, "Picture or script-generated sources may need manual inspection")
    add(cat, "image_intrinsic_dimensions", all(all(re.fullmatch(r"[1-9][0-9]*", e["attrs"].get(k, "")) for k in ("width", "height")) for e in imgs) if imgs else None, "Explicit dimensions may reduce layout shifts; CSS not evaluated")
    add(cat, "image_whitespace_alt", not any(v and not v.strip() for v in attrs(imgs, "alt")) if imgs else None, "Empty decorative alt is valid; whitespace-only alt is worth reviewing")
    links = [e for e in tags("a") if "href" in e["attrs"]]
    add(cat, "link_label", all(text(e) or e["attrs"].get("aria-label", "").strip() or e["attrs"].get("aria-labelledby", "").strip() for e in links) if links else None, "Basic label heuristic; not full accessible-name computation")
    add(cat, "javascript_href", not any(v.strip().lower().startswith("javascript:") for v in attrs(links, "href")) if links else None, "Nonstandard navigation may not be crawlable")
    fragments = [unquote(v[1:]) for v in attrs(links, "href") if v.startswith("#") and len(v) > 1 and not v.startswith("#:~:")]
    anchors = set(element_ids + attrs(tags("a"), "name"))
    add(cat, "local_fragment_targets", all(v in anchors for v in fragments) if fragments else None, "Static same-page anchor target heuristic")
    resources = attrs(tags("img", "script", "iframe", "audio", "video", "source", "embed", "input"), "src") + attrs(rel("stylesheet"), "href")
    add(cat, "mixed_content_resources", not any(v.strip().lower().startswith("http://") for v in resources) if urlsplit(url).scheme == "https" and any(resources) else None, "Literal HTTP resource on HTTPS; not a browser simulation")
    frames = tags("iframe")
    add(cat, "iframe_title", all(v.strip() for v in attrs(frames, "title")) if frames else None, "Iframe title heuristic")
    add(cat, "favicon_declaration", bool(rel("icon")), "No declaration does not rule out default favicon")
    viewport = values("viewport")
    add(cat, "viewport_zoom_restrictions", not any(re.search(r"user-scalable\s*=\s*(?:no|0)(?:\s*[,;]|$)|maximum-scale\s*=\s*1(?:\.0+)?(?:\s*[,;]|$)", v, re.I) for v in viewport) if viewport else None, "Detect common zoom restrictions; not full accessibility validation")
    return checks
