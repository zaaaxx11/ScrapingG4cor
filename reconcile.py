"""Completeness reconciliation helpers for any collection scrape.

Lessons encoded here (measured on a 94k-record catalog run):
- Renderers can silently drop listing items; captured count is not proof.
- Audit with the cheapest enumeration available, compare multisets.
- Completion is a set intersection with the target list, never a raw
  done-marker count (seeded/extra folders inflate the count).
- Sitemap inventories resolve missing record URLs offline, for free.
"""
import re
import unicodedata
from collections import Counter


def missing_records(true_names, captured_names):
    """Multiset diff: names present in the true listing but not captured.
    Duplicate names are handled by count, not set membership."""
    return list((Counter(true_names) - Counter(captured_names)).elements())


def is_complete(target_slugs, done_slugs):
    """True only when every target is done. Extra done folders outside the
    target list do not count toward completion."""
    return set(target_slugs) <= set(done_slugs)


def slugify(text):
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


class SitemapIndex:
    """URL inventory from sitemap files, indexed by slug segment."""

    def __init__(self, urls):
        self.urls = sorted(set(urls))
        self.by_slug = {}
        for url in self.urls:
            parts = url.rstrip("/").split("/")
            if len(parts) >= 2:
                self.by_slug.setdefault(parts[-2], []).append(url)

    @classmethod
    def from_text(cls, text):
        urls = re.findall(r"https?://[^\s\"'<>\]()]+", text)
        return cls([u.rstrip(".,") for u in urls])

    def resolve(self, name, sku=None):
        """Find a record URL by slugified name, then SKU inside the slug,
        then token overlap. Returns None when ambiguous or absent; the
        caller falls back to a link selector or site search."""
        key = slugify(name)
        exact = self.by_slug.get(key, [])
        if len(exact) == 1:
            return exact[0]
        prefix = [u for slug, us in self.by_slug.items()
                  if slug.startswith(key + "-") or key.startswith(slug + "-")
                  for u in us]
        if sku:
            sk = slugify(sku)
            with_sku = [u for u in prefix if sk and sk in u.lower()]
            if len(with_sku) == 1:
                return with_sku[0]
            if with_sku:
                prefix = with_sku
        if len(prefix) == 1:
            return prefix[0]
        tokens = set(key.split("-"))
        head = "-".join(key.split("-")[:3])
        best, best_score = None, 0
        for slug, us in self.by_slug.items():
            if not slug.startswith(head):
                continue
            score = len(tokens & set(slug.split("-")))
            if score > best_score:
                best, best_score = us[0], score
        if best and best_score >= max(3, len(tokens) - 2):
            return best
        return None


def pagination_done(page_new_ids, offset, ceiling=30000):
    """Stop only when a page adds no new record IDs or the offset ceiling
    is hit. A short page alone never proves end-of-catalog: some catalogs
    return fewer items than the page size mid-listing."""
    return not page_new_ids or offset > ceiling
