# ScrapingG4cor

Free scraper for anything. One command, cheapest working layer wins.

Products, articles, listings, profiles, docs, jobs, real estate, threads:
if it renders as a page, ScrapingG4cor fetches it with zero budget. No paid
API, no residential proxies. Anonymous Jina Reader first, a free Jina key
second, key + free proxy third, local fetch last. Every layer is verified
by content, never by HTTP status alone.

## Why

Most scrapers fail in one of two ways: they pay for infrastructure they do
not need yet, or they trust a `200` that contains a challenge page, an
empty shell, or a half-rendered widget. ScrapingG4cor inverts both:

- **Cheapest working layer wins.** Start at $0. Escalate only on evidence
  that the current layer cannot produce the content.
- **Content verdicts, per target kind.** A fetch counts only when the
  markers for that kind of target are present: price/SKU for products,
  title/body for articles, item links for listings, headings/code for
  docs, and so on. A gate page is not success.
- **Measured, not assumed.** Every rule below comes from a live run,
  including a 1,001-item catalog scrape with full specifications,
  cross-checked against the source.

## How it works

```mermaid
flowchart TD
    URL --> L0[L0: anonymous Jina - $0]
    L0 -- content verifies --> DONE[Done]
    L0 -- empty --> L1[L1: keyed Jina - free key]
    L1 -- content verifies --> DONE
    L1 -- empty --> L2[L2: key + free proxy combo]
    L2 -- content verifies --> DONE
    L2 -- empty --> L3[L3: local fetch - direct, then proxy]
    L3 --> DONE
```

Recon comes before execution: read the raw markdown a page returns, follow
the links it exposes, and find the superset view before scraping subsets.
On catalog sites, for example, `/brand/all/` usually aggregates everything
while `/brand/<category>/` are filtered views of the same items. Scrape the
superset once, capture the category per item, and skip the duplicates.

## Quick start

```bash
git clone https://github.com/zaaaxx11/ScrapingG4cor.git && cd ScrapingG4cor
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# Fetch any page (anonymous Jina first, free, no key needed)
python3 scrape.py fetch "https://example.com/search?q=shoes"

# Narrow selector + direct engine: same content, far fewer tokens, faster
python3 scrape.py fetch "https://example.com/item/123" \
  --selector ".specifications" --engine direct --kind product
```

If L0 comes back empty, grab a free Jina key (unlocks L1 + L2) and retry:

```bash
python3 scrape.py key guide
python3 scrape.py key set
python3 scrape.py key status
```

Keys live in env (`JINA_API_KEY`) or `~/.jina_key` (chmod 600).
Never hardcoded, never committed.

## Your own targets

You decide the sites. `{q}` in a target URL is the keyword slot (optional,
fixed catalog URLs work too).

```bash
python3 scrape.py sites      # builtin + yours (yours tagged [yours])
python3 scrape.py my-sites   # yours only
python3 scrape.py add-site my-shop "https://example.com/search?q={q}" \
  --price "£,$" --ok "Add to Cart"
python3 scrape.py fetch "https://example.com/search?q=shoes" --site my-shop
python3 scrape.py remove-site my-shop
```

Your targets live in `targets.json` next to the scripts (chmod 600,
git-ignored, never pushed). `targets.example.json` shows the file shape.
`--ok` defaults to the URL hostname; `--price` defaults to `£`.

If an item has no match on a site, it means that site does not carry it,
not a scraper failure.

## Collections: paginated sets of anything

For catalogs, article archives, job boards, listing sites, and thread
indexes, collection mode scrapes the paginated set with per-item
checkpoints, so a killed or rate-limited run resumes instead of restarting:

```bash
python3 scrape.py collection "https://example.com/brand/all/" \
  --kind product --page-size 48 --out data/brand
python3 scrape.py qa data/brand --sample 12
```

What collection mode guarantees:

- **Checkpoint per item.** One JSON file per item detail; existing files
  are skipped on resume.
- **Dedupe by stable id.** The same item in several categories becomes one
  row with a membership list, not duplicate rows.
- **Render-gap detection.** Widgets render nondeterministically. In one
  measured run, review widgets were missing from entire listing pages
  (187 of 1,001 items) and present on refetch. QA counts missing fields
  per source page; a whole page missing a field gets refetched and merged.
  An explicit empty value ("No Reviews", count 0) is data. Missing (null)
  is a render failure. They are never conflated.
- **Cross-check before done.** Coverage is compared against the site's
  reported total, and a random sample is refetched live and diffed against
  the export.

## Batch hunts

```bash
python3 scrape.py prep                  # refresh free-proxy pools
python3 scrape.py hunt "shoes" "boots" --max 100 --want 3
```

Free proxies burn in minutes. Refresh the pool on every hunt and validate
by content, never by gate alone. Gate 202 is NOT success.

## Performance notes (measured)

- **Selectors are the token budget.** On a measured product page: full
  page ~19,600 Jina tokens, main-content selector ~15,100, a
  specifications-only selector ~185 with identical spec content. For bulk
  detail scrapes, use the narrowest selector that still passes the
  verdict. A selector that matches nothing returns 422: widen it, then
  drop it.
- **Direct engine for server-rendered pages.** `X-Engine: direct` returned
  identical detail content in ~1.5s against ~38s for the default engine.
  Keep the default engine when JS-rendered widgets are the target.
- **Pagination size changes the payload shape.** On Salesforce Commerce
  Cloud, `?sz=48&start=N` returns link-rich tiles; larger sizes return a
  plain-text grid without item URLs. Verify item completeness at the
  chosen page size before the full run.
- **Items contain decoy lines.** Every tile on one measured catalog
  carried a hidden "Out of Stock" line; the second status was the real
  availability. Restrict field parsing to the item's own block and
  validate derived values against the site's own figures.

## Files

| File | Does |
|---|---|
| `scrape.py` | The one door, every command above routes through here |
| `fetch_chain.py` | The chain L0→L1→L2→L3 + your-target commands |
| `verdicts.py` | Content verdicts per target kind |
| `collection.py` | Checkpoints, dedupe, render-gap detection, QA reports |
| `sites.py` | Builtin defaults + YOUR `targets.json` (you win on clash) |
| `get_key.py` | Jina key helper (`guide` / `set` / `status`) |
| `jina_combo.py` | Keyed Jina fetch + proxy combo primitives |
| `hunt_workflow.py` | Batch workflow: `prep` pools → `check` → `fix` → `hunt` |
| `rotator.py` | Ranked-proxy rotator (fail → next proxy) |
| `uscraper.py` | Ladder L0/L1/L3/L5 + signal detector + proxy validator |

## Design principles

1. Cheap first, expensive last. Anonymous before key, key before proxy.
2. Content verdicts only. Status codes prove nothing.
3. Recon before execution. Structure first, scraping second.
4. Checkpoint everything. Resume is a feature, not a recovery plan.
5. Cross-check is part of done. Internal QA alone misses render gaps.

## License

MIT, see `LICENSE`.

## v1.2.0: completeness reconciliation

Silent incompleteness is the failure mode this release targets: a renderer
dropping listing items with no error, short pages read as end-of-catalog,
and done-marker counts inflated by seeded folders. New `reconcile.py`
helpers (multiset diff, sitemap URL index, set-intersection completion,
pagination stop rule) with `test_reconcile.py` fixtures from real failure
modes. Skill rules 12-19 cover reconciliation, cheap audit selectors,
multi-representation recovery, pagination, completion checks, rate-limit
aware parallelism, key rotation with recovery probing, and supervision
that survives machine replacement. General-purpose: any collection kind,
not only products.
