"""
EdgeFootball AI — results feed and settlement helpers.

Fetches completed results (API-Football when configured) and settles
model selections across the core market families.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from ..analytics.backtesting import Selection, settle_btts, settle_selection, settle_total
from .fixtures import API_BASE, FixtureSourceError, api_key


def fetch_recent_results(days: int = 3) -> List[Dict]:
    """Fetch finished fixtures from API-Football for the trailing window."""
    from_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    to_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    url = f"{API_BASE}/fixtures?{urllib.parse.urlencode({'date': to_date, 'from': from_date, 'status': 'FT-AET-PEN'})}"
    request = urllib.request.Request(url, headers={"x-apisports-key": api_key()})
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise FixtureSourceError(f"Results request failed: {exc.reason}") from None

    if payload.get("errors"):
        raise FixtureSourceError(f"API error: {payload['errors']}")

    results: List[Dict] = []
    for row in payload.get("response", []):
        fixture = row.get("fixture", {})
        goals = row.get("goals", {})
        results.append(
            {
                "match_id": str(fixture.get("id")),
                "kickoff_utc": fixture.get("date"),
                "competition": row.get("league", {}).get("name", ""),
                "home": row.get("teams", {}).get("home", {}).get("name", ""),
                "away": row.get("teams", {}).get("away", {}).get("name", ""),
                "home_goals": goals.get("home"),
                "away_goals": goals.get("away"),
                "status": fixture.get("status", {}).get("short", ""),
            }
        )
    return results


def results_by_match(results: List[Dict]) -> Dict[str, Dict]:
    return {r["match_id"]: r for r in results if r.get("home_goals") is not None}


def settle_selections(selections: List[Selection], results: Dict[str, Dict]) -> List[Selection]:
    """
    Settle selections against {match_id: result}.

    Supported markets:
      * 1X2: selection.market in {'home','draw','away'} (meta may hold
        'backed' to override the default reading of market as the backed side)
      * totals: market like 'over_2.5' / 'under_2.5'
      * 'btts' (meta['btts'] True/False)
    """
    for sel in selections:
        result = results.get(sel.match_id)
        if result is None:
            continue
        hg = int(result["home_goals"])
        ag = int(result["away_goals"])

        market = sel.market
        if market in {"home", "draw", "away"}:
            backed = str(sel.meta.get("backed", market))
            settle_selection(sel, hg, ag, side=backed)
        elif market.startswith("over_") or market.startswith("under_"):
            direction = "over" if market.startswith("over_") else "under"
            line = float(market.split("_", 1)[1])
            settle_total(sel, hg, ag, line=line, direction=direction)
        elif market == "btts":
            settle_btts(sel, hg, ag)
        else:
            # Unsupported market stays pending rather than guessing
            continue
    return selections
