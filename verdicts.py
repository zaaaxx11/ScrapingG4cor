"""Content verdicts per target kind for ScrapingG4cor.

A fetch only counts as success when the content proves it. Markers depend
on what is being scraped, never on HTTP status alone.
"""
import re

PRICE_RE = re.compile(r"\$\s?[\d,]+(?:\.\d{2})?")
LINK_RE = re.compile(r"\[[^\]]+\]\(https?://[^)]+\)")
HEADING_RE = re.compile(r"^#{1,3}\s+\S", re.M)
BOLD_KV_RE = re.compile(r"\*\*[^*]+\*\*\s*\n\s*\S")


def _body(md):
    return md.split("Markdown Content:", 1)[-1]


def verdict(md, kind="generic", keyword=None):
    """Return (ok, reason). kind: product|article|listing|profile|docs|
    jobs|realestate|thread|generic."""
    if not md or len(md) < 200:
        return False, "too short"
    body = _body(md)
    if keyword and keyword.lower() not in md.lower():
        return False, f"keyword missing: {keyword}"
    if kind == "product":
        if PRICE_RE.search(body) and ("SKU" in body or BOLD_KV_RE.search(body)):
            return True, "price + sku/spec markers"
        # narrow-selector output: spec-shaped bold key/value pairs
        if len(BOLD_KV_RE.findall(body)) >= 2:
            return True, "spec-shaped key/value pairs"
        return False, "no price/sku/spec markers"
    if kind == "article":
        if HEADING_RE.search(body) and len(body) > 800:
            return True, "heading + body"
        return False, "no heading/body"
    if kind == "listing":
        links = LINK_RE.findall(body)
        if len(links) >= 5:
            return True, f"{len(links)} item links"
        return False, "too few item links"
    if kind == "profile":
        if HEADING_RE.search(body) and ("@" in body or "followers" in body.lower()):
            return True, "name + handle/followers"
        return False, "no profile markers"
    if kind == "docs":
        if HEADING_RE.search(body) and ("```" in body or len(body) > 600):
            return True, "headings + content"
        return False, "no docs markers"
    if kind == "jobs":
        low = body.lower()
        if HEADING_RE.search(body) and any(w in low for w in ("apply", "salary", "location", "full-time", "remote")):
            return True, "title + job markers"
        return False, "no job markers"
    if kind == "realestate":
        if PRICE_RE.search(body) and re.search(r"\b(bed|bath|sqft|sq\.?\s?ft)\b", body, re.I):
            return True, "price + beds/baths/sqft"
        return False, "no real-estate markers"
    if kind == "thread":
        if len(body) > 500 and (body.count("\n\n") >= 5):
            return True, "post-shaped body"
        return False, "no thread markers"
    # generic fallback
    if HEADING_RE.search(body) and len(body) > 400:
        return True, "heading + body"
    return False, "generic verdict failed"
