"""Unit tests for the Hollywoodbets local-odds scraper helpers (no network)."""

from backend.data.local_odds import (
    candidate_fixture_lines,
    extract_pdf_links,
    pick_fixtures_pdf,
    resolve_hits,
)


def test_extract_pdf_links_from_href_and_bare_url():
    html = b"""
    <a href="/downloads/soccer-fixtures.pdf">soccer</a>
    <a href='https://cdn.example.org/guides/all-sports.pdf?x=1'>sports</a>
    <p>mirror: https://cdn.example.org/extra.pdf</p>
    """
    links = extract_pdf_links(html)
    assert "https://www.hollywoodbets.net/downloads/soccer-fixtures.pdf" in links
    assert "https://cdn.example.org/guides/all-sports.pdf?x=1" in links
    assert "https://cdn.example.org/extra.pdf" in links
    # deduped
    assert len(links) == len(set(links))


def test_pick_fixtures_pdf_prefers_soccer():
    links = [
        "https://cdn.example.org/all-sports.pdf",
        "https://cdn.example.org/soccer-fixtures.pdf",
        "https://cdn.example.org/dream-guide.pdf",
    ]
    assert pick_fixtures_pdf(links) == "https://cdn.example.org/soccer-fixtures.pdf"
    assert pick_fixtures_pdf([]) is None


def test_candidate_fixture_lines_finds_prices_and_skips_dates():
    text = "\n".join(
        [
            "21.12.2026",  # date only — skipped
            "Arsenal FC 1.85 3.60 4.20 Chelsea FC",  # 3 prices — kept
            "Brighton 2.05 3.30 Fulham",  # 2 prices — kept
            "no prices here at all",  # skipped
            "Coupon code 99912",  # single number, no decimal price — skipped
        ]
    )
    lines = candidate_fixture_lines(text)
    assert len(lines) == 2
    assert lines[0]["odds"] == [1.85, 3.60, 4.20]
    assert "Chelsea" in lines[0]["line"]


def test_candidate_fixture_lines_ignores_silly_odds():
    text = "Match odds 0.50 1.00 too small 999.99 too big 2.10 3.40 5.50"
    lines = candidate_fixture_lines(text)
    # 0.50/1.00/999.99 filtered by range; 2.10/3.40/5.50 survive
    assert lines and lines[0]["odds"] == [2.10, 3.40, 5.50]


def test_resolve_hits_maps_coupon_order_to_selections():
    candidates = [
        {"line": "Manchester United 2.10 3.40 3.60 Nottingham Forest", "odds": [2.10, 3.40, 3.60]},
        {"line": "Nobody FC 1.50 4.00 6.00 Nowhere Town", "odds": [1.50, 4.00, 6.00]},
    ]
    keys = ["2026-12-27|Manchester United|Nottingham Forest"]
    hits = resolve_hits(candidates, keys)
    assert len(hits) == 1
    assert hits[0]["match_key"] == keys[0]
    assert hits[0]["odds"] == {"home": 2.10, "draw": 3.40, "away": 3.60}


def test_resolve_hits_requires_three_prices():
    candidates = [{"line": "Manchester United 2.10 Nottingham Forest", "odds": [2.10]}]
    keys = ["2026-12-27|Manchester United|Nottingham Forest"]
    assert resolve_hits(candidates, keys) == []
