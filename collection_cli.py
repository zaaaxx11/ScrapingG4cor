"""Collection + QA commands for ScrapingG4cor.

collection: scrape a paginated set of items (products, articles, jobs,
listings, posts). Listing pages go through the fetch chain, item links are
extracted, each item detail is checkpointed to its own JSON file, and a
rerun resumes by skipping what exists.

qa: report coverage, missing fields per source page (render gaps), and
duplicate ids over a collection output directory.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

LINK_RE = re.compile(r"\[([^\]]{2,})\]\((https?://[^)\s]+)\)")


def extract_items(md, base_url):
    """Item links from a listing page: (id, name, url), deduped by url."""
    host = urlparse(base_url).hostname
    seen, items = set(), []
    for name, url in LINK_RE.findall(md or ""):
        url = urljoin(base_url, url).split("#")[0]
        if urlparse(url).hostname != host or url in seen:
            continue
        seen.add(url)
        item_id = url.rstrip("/").rsplit("/", 1)[-1]
        items.append({"id": item_id, "name": name.strip(), "url": url,
                      "sources": [base_url]})
    return items


def cmd_collection(args) -> int:
    import fetch_chain as FC
    from collection import CheckpointStore, dedupe

    out = Path(args.out)
    store = CheckpointStore(out / "items")
    all_items = []
    for page in range(args.pages):
        sep = "&" if "?" in args.url else "?"
        page_url = (f"{args.url}{sep}sz={args.page_size}"
                    f"&start={page * args.page_size}")
        r = FC.fetch(page_url, kind="listing", timeout=args.timeout)
        if not r.get("ok"):
            print(f"page {page}: listing fetch failed "
                  f"({r.get('error', 'no verdict')}), stopping")
            break
        items = extract_items(r.get("body", ""), page_url)
        for it in items:
            it["source_page"] = page_url
        print(f"page {page}: {len(items)} items via {r.get('via')}")
        all_items.extend(items)
        if len(items) < args.page_size:
            break

    all_items = dedupe(all_items)
    done = skipped = failed = 0
    for it in all_items:
        if store.has(it["id"]):
            skipped += 1
            continue
        r = FC.fetch(it["url"], kind=args.kind, selector=args.selector,
                     engine=args.engine, timeout=args.timeout)
        if r.get("ok"):
            store.save(it["id"], {**it, "via": r.get("via"),
                                  "reason": r.get("reason"),
                                  "body": r.get("body", "")})
            done += 1
        else:
            failed += 1
            print(f"  failed {it['id']}: {r.get('error', 'no verdict')}")
    (out / "index.json").write_text(
        json.dumps(all_items, indent=1), encoding="utf-8")
    print(f"collection: {len(all_items)} unique items, {done} fetched, "
          f"{skipped} resumed from checkpoint, {failed} failed -> {out}")
    return 0 if failed == 0 else 3


def cmd_qa(args) -> int:
    from collection import qa_report

    out = Path(args.dir)
    index = out / "index.json"
    items = json.loads(index.read_text(encoding="utf-8")) if index.exists() else []
    fields = [f.strip() for f in args.fields.split(",") if f.strip()]
    report = qa_report(items, fields, reported_total=args.reported_total)
    checkpoints = len(list((out / "items").glob("*.json"))) \
        if (out / "items").exists() else 0
    report["checkpoints"] = checkpoints
    print(json.dumps(report, indent=1, ensure_ascii=False))
    if report["pages_to_refetch"]:
        print("render gaps suspected on: "
              + ", ".join(p["page"] for p in report["pages_to_refetch"]))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="collection_cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collection", help="scrape a paginated item set")
    c.add_argument("url")
    c.add_argument("--kind", default="generic",
                   help="detail verdict kind (product|article|...)")
    c.add_argument("--page-size", type=int, default=48)
    c.add_argument("--pages", type=int, default=50)
    c.add_argument("--out", default="data/collection")
    c.add_argument("--selector", default=None)
    c.add_argument("--engine", default=None)
    c.add_argument("--timeout", type=int, default=60)
    q = sub.add_parser("qa", help="QA report over a collection directory")
    q.add_argument("dir")
    q.add_argument("--fields", default="name,url")
    q.add_argument("--reported-total", type=int, default=None)
    q.add_argument("--sample", type=int, default=0,
                   help="reserved: live sample diff size")
    args = ap.parse_args(argv)
    if args.cmd == "collection":
        return cmd_collection(args)
    return cmd_qa(args)


if __name__ == "__main__":
    sys.exit(main())
