---
name: scrapingg4cor
description: "Free scraper for anything — one command, cheapest working layer wins (anonymous Jina → keyed Jina → key+free proxy → local). Any target kind, content verdicts, no paid API."
version: 1.1.0
metadata:
  hermes:
    tags: [scraping, jina, free-proxy, all-sites, content-verdict]
---

# ScrapingG4cor — free scraper for anything

**Repo:** https://github.com/zaaaxx11/ScrapingG4cor (MIT, English).
**Use when:** scraping anything with zero budget — products, articles,
listings, profiles, docs, jobs, real estate, threads — no paid API, no
residential proxies, only anonymous Jina Reader, a free Jina key, and free
proxy lists.

**One door:** everything runs through `scrape.py`.

## Setup

```bash
git clone https://github.com/zaaaxx11/ScrapingG4cor.git && cd ScrapingG4cor
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium   # L3 fallback needs it
```

Keys: `JINA_API_KEY` env first, then `~/.jina_key` (chmod 600). Never hardcoded,
never committed. `scrape.py key set` strips pasted spaces automatically.

## Commands (all via `scrape.py`)

| Command | Effect |
|---|---|
| `fetch URL [--site KEY] [--pool pool.txt] [--out page.md] [--selector CSS] [--engine direct\|default] [--kind KIND]` | one page through L0→L1→L2→L3, first content-verified layer wins |
| `collection URL --kind KIND [--page-size N] [--out dir]` | paginated set of items (products, articles, jobs, listings, posts) with per-item checkpoints |
| `qa DIR [--sample N]` | coverage, missing-field counts per page, duplicates, optional live sample diff |
| `sites` | list builtin + user targets (user rows tagged `[yours]`) |
| `my-sites` | user targets only |
| `add-site KEY URL [--kind K] [--price P] [--ok O]` | register a user target (`{q}` = keyword slot, optional) |
| `remove-site KEY` | delete a user target |
| `key guide\|set\|status` | where to get a free key / validate + store / show state |
| `prep [--big]` | refresh free-proxy pools (GB ~300; `--big` adds general sources) |
| `hunt "kw1" "kw2" [--max 100] [--want 3]` | batch hunt with auto check+fix |

## The chain (cheapest working layer wins)

1. **L0 anonymous Jina ($0)** — no key. If content verifies, STOP.
2. **L1 keyed Jina** — free key. Unlocks higher limits.
3. **L2 key + free proxy** — `X-Proxy-Url` combo for locale/WAF-guarded pages.
4. **L3 local** — direct fetch first, then StealthyFetcher through proxies.

## Rules (measured live)

1. **Content verdicts only, per target kind.** The markers that prove a
   fetch worked depend on what you are scraping, declared by the target:
   product (price, SKU), article (title, body length), listing (item
   count, links), profile (name, handle), docs (headings, code blocks),
   jobs (title, company), real estate (price, address), thread (posts),
   generic fallback (title + minimum body + expected keyword). HTTP status
   alone never counts.
2. **Free proxies burn in minutes.** Refresh the pool on EVERY hunt; validate
   content, never gate alone. Gate 202 is NOT success.
3. **User targets live in `targets.json`** (chmod 600, git-ignored — never
   pushed). `targets.example.json` shows the shape. User wins on key clash.
4. **Recon the structure before scraping.** Read the raw listing markdown,
   not just the target URL. Items carry their own category links, menus and
   facets expose sibling paths. Find the superset view (e.g. on Salesforce
   Commerce Cloud `/brand/all/` aggregates everything and
   `/brand/<category>/` are filtered subsets). Scrape the superset, capture
   the category per item, never scrape every subset (duplicates only).
5. **Pagination size changes the payload shape.** On SFCC, `?sz=48&start=N`
   returns link-rich tiles; larger sizes return a plain-text grid without
   item URLs. Verify item completeness at the chosen page size first.
6. **Target selectors are the token budget.** Measured on a product page:
   full page ~19,600 Jina tokens, main-content selector ~15,100, a
   specifications-only selector ~185 with identical spec content. For bulk
   detail scrapes use the narrowest selector that still passes the
   verdict. No match returns 422: widen the selector, then drop it.
   Narrow output may omit headings, so verdicts must accept shaped content
   (e.g. bold key/value pairs), not only literal heading text.
7. **Direct engine for server-rendered pages.** `X-Engine: direct` returned
   identical detail content in ~1.5s against ~38s for the default engine.
   Use the default engine when JS-rendered widgets are the target.
8. **Widgets render nondeterministically.** Review widgets were missing
   from entire listing pages in one pass (187 of 1,001 items) and present
   on refetch. Count missing fields per source page after any collection
   scrape. A whole page missing a field means it did not render: refetch
   and merge. An explicit empty value ("No Reviews", count 0) is data;
   missing (null) is a render failure. Keep them apart.
9. **Items contain decoy lines.** Every SFCC tile carried a hidden
   "Out of Stock" line; the second status was the real availability.
   Variant items may carry no status at all. Secondary price triples
   (member pricing) and footer leakage into the last item are real.
   Restrict field parsing to the item's own block and validate derived
   values (e.g. discount percent) against the site's own figures.
10. **Checkpoint per item, resume by existence.** One JSON file per item
    detail, skip if present. Killed or rate-limited runs resume without
    refetching. Dedupe by stable id across categories, keep a membership
    list instead of duplicate rows.
11. **Cross-check is part of done.** Compare coverage against the site's
    reported total, count missing fields, refetch a random sample live and
    diff against the export. Internal QA alone misses render gaps.
