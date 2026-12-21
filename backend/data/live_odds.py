"""
EdgeFootball AI — live odds (The Odds API, the-odds-api.com).

Fetches h2h (1X2) prices for the active competitions and stores them in
`odds_snapshots` with `source = 'the-odds-api'`. Rows carry a real
observation timestamp (the fetch minute), so the natural key stays unique
and each pull adds to the price history instead of duplicating it.

Fixtures that football-data has not published yet are created here from
the live feed (unplayed rows), which also gives the predictions and
paper-betting steps upcoming games to work with.

Free tier: 500 credits/month → config.LIVE_ODDS_SPORTS keeps us at ~330.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

import pandas as pd

from .. import config

API_BASE = "https://api.the-odds-api.com/v4"
SAST = timezone(timedelta(hours=2))


class LiveOddsError(RuntimeError):
    pass


def api_key() -> str:
    key = os.getenv(config.ODDS_API_KEY_ENV, "").strip()
    if not key:
        raise LiveOddsError(f"{config.ODDS_API_KEY_ENV} is not set.")
    return key


def _get(path: str, params: Dict[str, str]) -> Tuple[dict, Dict[str, str]]:
    query = urllib.parse.urlencode({**params, "apiKey": api_key()})
    request = urllib.request.Request(
        f"{API_BASE}{path}?{query}",
        headers={"User-Agent": "EdgeFootball-AI/0.1"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
            headers = {k.lower(): v for k, v in response.headers.items()}
            return payload, headers
    except urllib.error.HTTPError as exc:  #4xx/5xx from the provider
        raise LiveOddsError(f"{path} -> HTTP {exc.code}: {exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise LiveOddsError(f"{path} -> {exc.reason}") from exc


def fetch_sport_odds(sport: str) -> Tuple[List[dict], Dict[str, str]]:
    """One credit per call. Returns (events, response_headers)."""
    payload, headers = _get(
        f"/sports/{sport}/odds",
        {
            "regions": "eu",
            "markets": "h2h",
            "oddsFormat": "decimal",
            "dateFormat": "iso",
        },
    )
    if not isinstance(payload, list):
        raise LiveOddsError(f"{sport} -> unexpected payload")
    return payload, headers


def events_to_rows(
    events: List[dict],
    sport: str,
    code: str,
    code_to_id: Dict[str, str],
    team_ids: Dict[str, str],
    observed_at: str,
) -> Tuple[List[Dict], int, int]:
    """
    Map provider events to odds_snapshots rows.

    Returns (rows, fixtures_created_candidates, unmatched_events).
    Only teams we already know are used — no junk team names enter the
    registry from the live feed.
    """
    competition_id = code_to_id.get(code)
    if not competition_id:
        return [], 0, 0

    rows: List[Dict] = []
    candidates = 0
    unmatched = 0
    for event in events:
        home = event.get("home_team") or ""
        away = event.get("away_team") or ""
        commence = event.get("commence_time") or ""
        home_id = team_ids.get(home)
        away_id = team_ids.get(away)
        if not home_id or not away_id or not commence:
            unmatched += 1
            continue
        # Match date in SAST (locale rule) — a 23:45 UTC kickoff lands next day.
        match_date = (
            datetime.fromisoformat(commence.replace("Z", "+00:00"))
            .astimezone(SAST)
            .date()
            .isoformat()
        )

        for bookmaker in event.get("bookmakers") or []:
            book_name = bookmaker.get("title") or bookmaker.get("key") or ""
            for market in bookmaker.get("markets") or []:
                if market.get("key") != "h2h":
                    continue
                for outcome in market.get("outcomes") or []:
                    name = outcome.get("name") or ""
                    price = outcome.get("price")
                    if name == home:
                        selection = "home"
                    elif name == away:
                        selection = "away"
                    elif name.lower() == "draw":
                        selection = "draw"
                    else:
                        continue
                    if price is None or float(price) <= 1.0:
                        continue
                    rows.append(
                        {
                            "_match_date": match_date,
                            "_home_id": home_id,
                            "_away_id": away_id,
                            "_competition_id": competition_id,
                            "bookmaker": book_name,
                            "market": "1X2",
                            "selection": selection,
                            "odds": round(float(price), 3),
                            "observed_at": observed_at,
                            "is_closing": False,
                            "source": "the-odds-api",
                        }
                    )
        candidates += 1

    # De-dupe on the natural key within one pull.
    seen = set()
    deduped = []
    for row in rows:
        key = (
            row["_match_date"], row["_home_id"], row["_away_id"],
            row["bookmaker"], row["selection"], row["observed_at"],
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)
    return deduped, candidates, unmatched


def sync_live_odds(
    client,
    events_by_code: Dict[str, List[dict]],
    observed_at: Optional[str] = None,
) -> Dict[str, int]:
    """
    Persist live odds: ensure fixtures exist (natural-key upsert), then
    batch-insert snapshot rows. Idempotent within the observation minute.
    """
    from ..database.sync import (
        ODDS_BATCH,
        ODDS_CONFLICT_TARGET,
        _competition_code_map,
        _match_key_lookup,
    )

    observed_at = observed_at or datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:00Z"
    )

    code_to_id = _competition_code_map(client)
    team_ids = {r["key"]: r["id"] for r in client.select("teams", columns="id,key")}
    match_ids = _match_key_lookup(client)

    all_rows: List[Dict] = []
    fixtures_created = 0
    unmatched = 0
    for code, events in events_by_code.items():
        rows, _, bad = events_to_rows(
            events, config.LIVE_ODDS_SPORTS.get(code, ""), code,
            code_to_id, team_ids, observed_at,
        )
        unmatched += bad
        all_rows.extend(rows)

    # Create fixtures the dataset does not hold yet (upcoming live games).
    missing = {}
    for row in all_rows:
        key = (row["_match_date"], row["_home_id"], row["_away_id"])
        if key not in match_ids:
            missing[key] = {
                "competition_id": row["_competition_id"],
                "home_team_id": row["_home_id"],
                "away_team_id": row["_away_id"],
                "match_date": row["_match_date"],
                "played": False,
            }
    if missing:
        inserted = (
            client.insert(
                "matches",
                list(missing.values()),
                upsert=True,
                on_conflict="competition_id,match_date,home_team_id,away_team_id",
                returning="representation",
            )
            or []
        )
        for row in inserted:
            match_ids[
                (row["match_date"], row["home_team_id"], row["away_team_id"])
            ] = row["id"]
        fixtures_created = len(inserted)

    snapshot_rows = []
    for row in all_rows:
        match_id = match_ids.get(
            (row["_match_date"], row["_home_id"], row["_away_id"])
        )
        if not match_id:
            unmatched += 1
            continue
        snapshot = {k: v for k, v in row.items() if not k.startswith("_")}
        snapshot["match_id"] = match_id
        snapshot_rows.append(snapshot)

    for start in range(0, len(snapshot_rows), ODDS_BATCH):
        client.insert(
            "odds_snapshots",
            snapshot_rows[start : start + ODDS_BATCH],
            upsert=True,
            on_conflict=ODDS_CONFLICT_TARGET,
            returning="minimal",
        )

    return {
        "events": sum(len(v) for v in events_by_code.values()),
        "odds_rows": len(snapshot_rows),
        "fixtures_created": fixtures_created,
        "unmatched": unmatched,
        "sports": len(events_by_code),
    }
