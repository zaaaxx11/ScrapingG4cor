"""Collection-mode helpers for ScrapingG4cor.

Target-agnostic: any paginated set of items (products, articles, jobs,
listings, posts). Per-item checkpoints, dedupe by stable id, missing-field
counts per source page (widget render gaps), and QA reporting.
"""
import collections
import json
from pathlib import Path


class CheckpointStore:
    """One JSON file per item detail. Resume = skip what exists."""

    def __init__(self, directory):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)

    def path(self, item_id):
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in str(item_id))
        return self.dir / f"{safe}.json"

    def has(self, item_id):
        return self.path(item_id).exists()

    def save(self, item_id, data):
        self.path(item_id).write_text(json.dumps(data, indent=1), encoding="utf-8")

    def load(self, item_id):
        return json.loads(self.path(item_id).read_text(encoding="utf-8"))

    def count(self):
        return len(list(self.dir.glob("*.json")))


def dedupe(items, id_key="id", membership_key="sources"):
    """Dedupe by stable id, merging membership instead of duplicate rows."""
    by_id = {}
    for it in items:
        key = it[id_key]
        if key in by_id:
            src = it.get(membership_key) or []
            merged = by_id[key].setdefault(membership_key, [])
            for s in src:
                if s not in merged:
                    merged.append(s)
        else:
            by_id[key] = dict(it)
    return list(by_id.values())


def missing_field_report(items, fields, page_key="source_page"):
    """Count missing (None) fields per source page.

    A whole page missing a field usually means a widget did not render:
    refetch those pages and merge. Explicit empty values (0, "") are data
    and are not counted here.
    """
    report = {}
    for field in fields:
        per_page = collections.Counter()
        total_missing = 0
        for it in items:
            if it.get(field) is None:
                per_page[it.get(page_key, "?")] += 1
                total_missing += 1
        report[field] = {"missing": total_missing, "per_page": dict(per_page)}
    return report


def pages_to_refetch(items, fields, page_key="source_page", threshold=0.8):
    """Pages where >= threshold of items miss a field: likely render gaps."""
    by_page = collections.defaultdict(list)
    for it in items:
        by_page[it.get(page_key, "?")].append(it)
    out = []
    for page, rows in by_page.items():
        for field in fields:
            missing = sum(1 for r in rows if r.get(field) is None)
            if rows and missing / len(rows) >= threshold:
                out.append({"page": page, "field": field,
                            "missing": missing, "total": len(rows)})
                break
    return out


def qa_report(items, fields, reported_total=None, id_key="id"):
    ids = [it.get(id_key) for it in items]
    dupes = [i for i, c in collections.Counter(ids).items() if c > 1]
    return {
        "count": len(items),
        "reported_total": reported_total,
        "duplicate_ids": dupes,
        "missing_fields": missing_field_report(items, fields),
        "pages_to_refetch": pages_to_refetch(items, fields),
    }
