"""Fixtures from real failure modes: dropped tiles, short pages,
seeded extra folders inflating completion counts."""
from reconcile import SitemapIndex, is_complete, missing_records, pagination_done


def test_dropped_tiles_are_found_by_multiset_diff():
    true = ["A", "B", "B", "C", "D"]
    captured = ["A", "B", "C"]
    assert sorted(missing_records(true, captured)) == ["B", "D"]


def test_complete_collection_has_no_missing():
    assert missing_records(["A", "B"], ["B", "A"]) == []


def test_seeded_extra_folder_does_not_fake_completion():
    targets = ["brand-a", "brand-b", "brand-c"]
    done = ["brand-a", "brand-b", "seeded-extra"]
    assert not is_complete(targets, done)
    assert is_complete(targets, done + ["brand-c"])


def test_short_page_is_not_end_of_catalog():
    assert not pagination_done(["id1", "id2"], offset=48)
    assert pagination_done([], offset=96)
    assert pagination_done(["id1"], offset=30001)


def test_sitemap_resolves_by_name_and_sku():
    idx = SitemapIndex([
        "https://example.com/viking-arm-lifting-jack/7090050560008.html",
        "https://example.com/other-thing/123.html",
    ])
    url = idx.resolve("Viking Arm Lifting Jack", sku="7090050560008")
    assert url.endswith("7090050560008.html")
    assert idx.resolve("Nonexistent Product XYZ") is None
