# Extended HTML diagnostics

Use the optional 50-check advisory suite:

```sh
web-discoverability-audit https://example.org/docs --local-file examples/before.html --deep
```

The JSON report has the usual checks plus a separate `deep_checks` array. Each entry includes a category, status, basis and optional detail. These signals are heuristic and not a ranking score, accessibility certification or schema validator. A review may reflect an intentional choice. Optional checks can be not_applicable.

Deep checks are single-page only; they are not included in baseline or CI requirement gates. Static parsing does not reproduce the browser DOM or JavaScript. Relative URL checks use the requested or final URL and report the presence of base href separately.

| Category | Check | Interpretation |
|---|---|---|
| document | `title_in_head` | Title placement |
| document | `title_editorial_length` | Editorial heuristic; not a search ranking rule |
| document | `description_in_head` | Description placement |
| document | `description_editorial_length` | Editorial heuristic; snippets may differ |
| document | `html_doctype` | HTML5 doctype declaration |
| document | `document_sections` | Explicit section counts; omitted tags can be valid HTML |
| document | `charset_declared` | HTML declaration; HTTP encoding not evaluated |
| document | `charset_consistent` | Compare declared encoding labels; aliases may be equivalent |
| document | `language_tag_shape` | Approximate BCP 47 shape; not registry validation |
| canonical | `canonical_in_head` | Canonical placement |
| canonical | `canonical_absolute` | Absolute URL preference; relative canonicals can work |
| canonical | `canonical_self_reference` | Cross-page canonical may be intentional |
| canonical | `canonical_https` | HTTPS page canonical target scheme |
| canonical | `canonical_query` | Query canonical is not necessarily incorrect |
| international | `hreflang_tag_shape` | Approximate language-code shape |
| international | `hreflang_absolute` | Fully qualified alternate URLs |
| international | `hreflang_self_reference` | Checks only this page, not reciprocal links |
| international | `hreflang_x_default` | Optional fallback annotation |
| crawl | `robots_meta_in_head` | HTML meta placement |
| crawl | `robots_index_conflict` | Conflicting tokens within same declared scope |
| crawl | `robots_follow_conflict` | Conflicting tokens within same declared scope |
| crawl | `meta_refresh` | Refresh can be intentional; inspect redirect behavior |
| crawl | `base_href_present` | Base URL changes relative resolution; other checks approximate |
| social | `og_url_absolute` | Social URL format |
| social | `og_url_canonical_alignment` | Compare OG URL to declared canonical |
| social | `og_image_present` | Social sharing preview suggestion |
| social | `og_image_absolute` | Fully qualified image URL |
| social | `og_type_present` | Optional social metadata |
| social | `og_site_name_present` | Optional social site-name annotation |
| social | `twitter_card_type` | Recognized card types |
| social | `twitter_large_image` | Image or OG fallback for large image card |
| social | `twitter_text_fallback` | Card text or OG fallback |
| structured_data | `jsonld_context_present` | Top-level context presence only; inherited context may be valid |
| structured_data | `jsonld_type_present` | Type declaration presence; graph references may omit type |
| structured_data | `jsonld_graph_shape` | Graph container shape only |
| structured_data | `jsonld_repeated_ids` | Repeated IDs may intentionally describe the same entity |
| html_quality | `heading_nonempty` | Heading text heuristic |
| html_quality | `heading_level_jumps` | Review skipped heading levels |
| html_quality | `main_landmark` | Main landmark count; hidden state not evaluated |
| html_quality | `duplicate_element_ids` | Duplicate IDs can affect anchors |
| html_quality | `image_source` | Picture or script-generated sources may need manual inspection |
| html_quality | `image_intrinsic_dimensions` | Explicit dimensions may reduce layout shifts; CSS not evaluated |
| html_quality | `image_whitespace_alt` | Empty decorative alt is valid; whitespace-only alt is worth reviewing |
| html_quality | `link_label` | Basic label heuristic; not full accessible-name computation |
| html_quality | `javascript_href` | Nonstandard navigation may not be crawlable |
| html_quality | `local_fragment_targets` | Static same-page anchor target heuristic |
| html_quality | `mixed_content_resources` | Literal HTTP resource on HTTPS; not a browser simulation |
| html_quality | `iframe_title` | Iframe title heuristic |
| html_quality | `favicon_declaration` | No declaration does not rule out default favicon |
| html_quality | `viewport_zoom_restrictions` | Detect common zoom restrictions; not full accessibility validation |
