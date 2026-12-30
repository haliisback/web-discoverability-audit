# Crawler policy matrix

Compare decisions indicated by two saved robots.txt files across important paths.
This operation makes no network requests and never impersonates a crawler.

```sh
web-discoverability-audit https://example.org --crawler-matrix \
  --local-file examples/robots.txt --path / --path /private --path /docs
```

Compare revisions and create a standalone HTML table:

```sh
web-discoverability-audit https://example.org --crawler-matrix \
  --local-file examples/robots.txt --previous-robots examples/robots-before.txt \
  --path / --path /private --path /docs --format html > matrix.html
```

Example files in this repository are synthetic fixtures, not observations of
a live site. View [example HTML](../examples/crawler-matrix.html) locally in a browser.
The group labels summarize selected published crawler purposes; they are not a
comprehensive bot catalog:

- Web search: Googlebot, Bingbot.
- AI search: OAI-SearchBot, Claude-SearchBot, PerplexityBot.
- Model development: GPTBot, ClaudeBot.

References:
- [OpenAI crawler documentation](https://developers.openai.com/api/docs/bots)
- [Anthropic crawler documentation](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler)
- [Perplexity crawler documentation](https://docs.perplexity.ai/docs/resources/perplexity-crawlers)

This uses Python's RobotFileParser, not vendor-specific emulators. Wildcard,
longest-match and user-agent selection behavior can differ from real crawlers.
The table describes only the supplied file's interpretation. It cannot determine
actual access, crawler visits, search appearance, AI citations, or legal consent.
Do not use robots.txt as a security boundary. Up to 100 explicit origin-relative
paths are evaluated; no automatic path discovery or fetching occurs.
