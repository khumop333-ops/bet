"""Hollywoodbets local-odds scraper — CI experiment (dispatch-only).

Fetches the book's *public* fixtures page and PDF (no login, no captcha, no
anti-bot circumvention), extracts 1X2 prices, and compares them with the
signal fixtures already in Supabase. Every stage emits GitHub Actions
annotations plus a step summary, and raw captures land in ``scan_out/`` so
the parse pipeline can be iterated from workflow output alone — the sandbox
egress blocks this domain, GitHub runners do not.
"""

from __future__ import annotations

import io
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)
FIXTURES_PAGE = "https://www.hollywoodbets.net/fixtures-and-guides"
CAPTURE_DIR = Path("scan_out")

_PDF_HREF_RE = re.compile(r"""href\s*=\s*["']([^"']+\.pdf[^"']*)["']""", re.I)
_PDF_BARE_RE = re.compile(r"""(?:https?:)?//[^\s"'<>]+\.pdf(?:\?[^\s"'<>]*)?""", re.I)
# Decimal prices as printed on coupons: 1.50, 10.00, 2.75 …
_ODDS_RE = re.compile(r"(?<![\d.])(\d{1,3}\.\d{1,2})(?![\d.])")
_LETTER_RE = re.compile(r"[A-Za-z]")
_DATE_ONLY_RE = re.compile(r"^\s*\d{1,2}[./-]\d{1,2}([./-]\d{2,4})?\s*$")


def _notice(message: str) -> None:
    """Plain log line always; GitHub annotation when running in Actions."""
    print(message, flush=True)
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::notice::{message}", flush=True)


def _summary(markdown: str) -> None:
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(markdown + "\n")


def fetch_url(url: str, timeout: int = 25) -> bytes:
    """GET a public page/PDF with ordinary browser headers. No login, no cookies.

    The book's edge 403s bare clients; sending the header set any browser
    sends is normal politeness. If it still refuses, we walk away — no
    anti-bot circumvention.
    """
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-ZA,en;q=0.9",
            "Accept-Encoding": "identity",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def extract_pdf_links(html: bytes) -> List[str]:
    """All PDF URLs referenced by a page (href attributes + bare URLs)."""
    text = html.decode("utf-8", errors="replace")
    found: List[str] = []
    for match in _PDF_HREF_RE.findall(text):
        found.append(urllib.parse.urljoin(FIXTURES_PAGE, match))
    for match in _PDF_BARE_RE.findall(text):
        url = match if match.startswith("http") else "https:" + match
        found.append(url)
    deduped: List[str] = []
    for url in found:
        if url not in deduped:
            deduped.append(url)
    return deduped


def pick_fixtures_pdf(links: List[str]) -> Optional[str]:
    """Prefer a link that looks like the soccer fixture list."""
    for link in links:
        lowered = link.lower()
        if "soccer" in lowered or "fixture" in lowered:
            return link
    return links[0] if links else None


def extract_pdf_text(data: bytes) -> Tuple[str, int]:
    """Plain text of every page (page count as second element)."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages), len(reader.pages)


def candidate_fixture_lines(text: str) -> List[Dict[str, object]]:
    """First-cut scan for coupon lines carrying two or three decimal prices.

    Returns one dict per candidate: ``line`` (raw text) and ``odds`` (prices
    found, in order). Kept deliberately loose — refinement happens against the
    real captured PDF text, which only CI runners can fetch.
    """
    candidates: List[Dict[str, object]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or not _LETTER_RE.search(line):
            continue
        if _DATE_ONLY_RE.match(line):
            continue
        odds = [float(value) for value in _ODDS_RE.findall(line)]
        odds = [value for value in odds if 1.01 <= value <= 500.0]
        if len(odds) < 2:
            continue
        candidates.append({"line": line, "odds": odds})
    return candidates


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", value.lower()).strip()


def resolve_hits(
    candidates: List[Dict[str, object]], signal_keys: List[str]
) -> List[Dict[str, object]]:
    """Attach signal fixtures to candidates whose text names both teams.

    ``signal_keys`` are ``date|Home|Away`` strings (the repo-wide match key).
    A candidate hits when the normalised line contains both team names.
    Selection mapping assumes coupon order 1 / X / 2 → home / draw / away for
    three-price lines.
    """
    hits: List[Dict[str, object]] = []
    for candidate in candidates:
        line = _normalize(str(candidate["line"]))
        odds = candidate["odds"]
        if len(odds) < 3:
            continue
        for key in signal_keys:
            parts = key.split("|")
            if len(parts) != 3:
                continue
            home, away = _normalize(parts[1]), _normalize(parts[2])
            if home and away and home in line and away in line:
                hits.append(
                    {
                        "match_key": key,
                        "odds": {"home": odds[0], "draw": odds[1], "away": odds[2]},
                        "line": candidate["line"],
                    }
                )
                break
    return hits


def _signal_keys() -> List[str]:
    """Upcoming signal fixtures from the value-bets view (service role)."""
    from ..database.sync import get_client

    client = get_client()
    rows = (
        client.table("value_bets")
        .select("match_key")
        .limit(500)
        .execute()
        .data
        or []
    )
    keys: List[str] = []
    for row in rows:
        key = row.get("match_key")
        if key and key not in keys:
            keys.append(key)
    return keys


def _model_probability_map() -> Dict[Tuple[str, str], float]:
    from ..database.sync import get_client

    client = get_client()
    rows = (
        client.table("value_bets")
        .select("match_key,selection,model_probability")
        .limit(500)
        .execute()
        .data
        or []
    )
    return {
        (row.get("match_key", ""), row.get("selection", "")): float(
            row.get("model_probability") or 0.0
        )
        for row in rows
    }


def _store(hits: List[Dict[str, object]], probs: Dict[Tuple[str, str], float]) -> List[Dict[str, object]]:
    """Persist resolved local prices + EV vs the model (service role insert)."""
    from ..database.sync import get_client

    client = get_client()
    stored: List[Dict[str, object]] = []
    for hit in hits:
        match_key = str(hit["match_key"])
        for selection, odds in hit["odds"].items():  # type: ignore[union-attr]
            probability = probs.get((match_key, selection), 0.0)
            ev_pct = round((probability * float(odds) - 1.0) * 100.0, 2) if probability else None
            row = {
                "book": "hollywoodbets",
                "match_key": match_key,
                "selection": selection,
                "odds": float(odds),
                "source": "fixtures-pdf",
                "ev_pct": ev_pct,
            }
            client.table("local_odds").insert(row).execute()
            stored.append(row)
    return stored


def _alert(ev_rows: List[Dict[str, object]]) -> None:
    """ntfy nudge for local prices ≥ +2% EV over the model (topic from env)."""
    if not os.environ.get("NTFY_TOPIC") or not ev_rows:
        return
    from ..notifications.ntfy import send_notification

    lines = [
        f'{row["match_key"]} {row["selection"]} @{row["odds"]} → +{row["ev_pct"]}%'
        for row in ev_rows[:5]
    ]
    try:
        send_notification(
            "Hollywoodbets +2% crossing",
            "\n".join(lines),
            priority=3,
            tags="soccer",
        )
    except Exception as exc:  # noqa: BLE001 — alerting must never fail the scan
        _notice(f"ntfy failed (non-fatal): {exc}")


def scan(live: bool = False, pdf_path: Optional[str] = None) -> Dict[str, object]:
    """Full pipeline: page → PDF links → PDF text → candidates → hits.

    With ``pdf_path`` the network stages are skipped entirely: the operator
    downloads the public fixtures PDF in a normal browser (the book's edge
    blocks datacenter fetchers — 403 from GitHub runners even with ordinary
    browser headers) and hands the file to the parser locally.
    """
    stats: Dict[str, object] = {"live": live}
    CAPTURE_DIR.mkdir(exist_ok=True)
    try:
        return _scan(stats, live=live, pdf_path=pdf_path)
    finally:
        (CAPTURE_DIR / "report.json").write_text(
            json.dumps(stats, indent=2, default=str), encoding="utf-8"
        )


def _scan(stats: Dict[str, object], *, live: bool, pdf_path: Optional[str]) -> Dict[str, object]:
    if pdf_path:
        _notice(f"[1/5] reading local PDF {pdf_path}")
        try:
            pdf = Path(pdf_path).read_bytes()
        except OSError as exc:
            stats["error"] = f"local pdf read failed: {exc}"
            _notice(f"❌ local pdf read failed: {exc}")
            _summary("### Hollywoodbets scan\n- ❌ local PDF read failed")
            return stats
        (CAPTURE_DIR / "fixtures.pdf").write_bytes(pdf)
        stats["pdf_source"] = pdf_path
        stats["pdf_url"] = pdf_path
        stats["pdf_bytes"] = len(pdf)
        stats["page_bytes"] = None
        stats["pdf_links"] = []
        links: List[str] = []
        pdf_url = pdf_path
    else:
        _notice("[1/5] fetching fixtures page")
        try:
            html = fetch_url(FIXTURES_PAGE)
        except Exception as exc:  # noqa: BLE001 — report, never traceback in CI
            stats["error"] = f"page fetch failed: {exc}"
            _notice(f"❌ page fetch failed: {exc}")
            _summary(
                "### Hollywoodbets scan\n- ❌ fixtures page fetch failed "
                "(edge blocks datacenter fetchers — use `--pdf <file>` with a "
                "browser-downloaded fixtures PDF)"
            )
            return stats
        (CAPTURE_DIR / "fixtures.html").write_bytes(html)
        stats["page_bytes"] = len(html)

        links = extract_pdf_links(html)
        stats["pdf_links"] = links
        _notice(f"[2/5] pdf links found: {len(links)}")
        for link in links:
            _notice(f"    - {link}")

        pdf_url = pick_fixtures_pdf(links)
        stats["pdf_url"] = pdf_url
        if not pdf_url:
            _notice("[3/5] NO PDF LINK on page — parser needs the raw HTML capture")
            _summary("### Hollywoodbets scan\n- ❌ no PDF link found in page HTML")
            return stats

        _notice(f"[3/5] downloading {pdf_url}")
        try:
            pdf = fetch_url(pdf_url)
        except Exception as exc:  # noqa: BLE001
            stats["error"] = f"pdf fetch failed: {exc}"
            _notice(f"❌ pdf fetch failed: {exc}")
            _summary("### Hollywoodbets scan\n- ❌ fixtures PDF fetch failed")
            return stats
        (CAPTURE_DIR / "fixtures.pdf").write_bytes(pdf)
        stats["pdf_bytes"] = len(pdf)

    text, pages = extract_pdf_text(pdf)
    (CAPTURE_DIR / "fixtures.txt").write_text(text, encoding="utf-8")
    stats["pdf_pages"] = pages
    stats["text_chars"] = len(text)
    _notice(f"[4/5] extracted {len(text)} chars from {pages} page(s)")

    candidates = candidate_fixture_lines(text)
    stats["candidate_count"] = len(candidates)
    stats["candidates"] = candidates[:10]
    _notice(f"[5/5] candidate fixture lines: {len(candidates)}")
    for candidate in candidates[:5]:
        _notice(f"    > {candidate['line'][:140]}")

    keys = _signal_keys() if live or os.environ.get("SUPABASE_URL") else []
    hits = resolve_hits(candidates, keys)
    stats["signal_fixtures"] = len(keys)
    stats["hits"] = hits
    _notice(f"resolved hits vs signal fixtures: {len(hits)} / {len(keys)}")

    if live and hits:
        probs = _model_probability_map()
        stored = _store(hits, probs)
        stats["stored_rows"] = len(stored)
        ev_rows = [
            row
            for row in stored
            if row.get("ev_pct") is not None and float(row["ev_pct"]) >= 2.0
        ]
        stats["ev_alerts"] = ev_rows
        _notice(f"stored {len(stored)} local_odds rows; {len(ev_rows)} at ≥ +2% EV")
        _alert(ev_rows)

    _summary(
        "### Hollywoodbets local-odds scan\n"
        f"- page: {stats.get('page_bytes')} bytes, pdf links: {len(links)}\n"
        f"- pdf: {pdf_url or 'none'} ({stats.get('pdf_bytes', 0)} bytes, "
        f"{stats.get('pdf_pages', 0)} pages, {stats.get('text_chars', 0)} chars)\n"
        f"- candidate lines: {stats.get('candidate_count')}, "
        f"hits vs signals: {len(hits)}/{len(keys)}\n"
        f"- live store: {'yes' if live else 'no'}"
    )
    return stats
