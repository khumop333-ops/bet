"""
EdgeFootball AI — upcoming fixtures.

Primary source: API-Football (api-football.com) once API_FOOTBALL_KEY is
configured in GitHub Secrets. Local CSV mode keeps development working
without any key.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from .. import config

API_BASE = "https://v3.football.api-sports.io"
SA_TZ = timezone(timedelta(hours=2))  # Africa/Johannesburg (SAST, no DST)


class FixtureSourceError(RuntimeError):
    pass


def api_key() -> str:
    key = os.getenv(config.API_FOOTBALL_KEY_ENV, "").strip()
    if not key:
        raise FixtureSourceError(
            f"{config.API_FOOTBALL_KEY_ENV} is not set. "
            "Add it to GitHub Secrets or use a local fixtures CSV."
        )
    return key


def fetch_upcoming(days: int = 7, competition_ids: Optional[List[int]] = None) -> List[Dict]:
    """
    Fetch fixtures in the window [now, now+days] from API-Football.
    Returns normalised dicts:
        match_id, kickoff_utc, kickoff_sast, competition, home, away
    """
    from_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    to_date = (datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y-%m-%d")

    params = {"date": from_date, "to": to_date, "status": "NS-TBD"}
    if competition_ids:
        params["league"] = ",".join(str(c) for c in competition_ids)
        params["season"] = str(_current_season())

    url = f"{API_BASE}/fixtures?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(
        url,
        headers={"x-apisports-key": api_key()},
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise FixtureSourceError(f"Fixture request failed: {exc.reason}") from None

    if payload.get("errors"):
        raise FixtureSourceError(f"API error: {payload['errors']}")

    fixtures: List[Dict] = []
    for row in payload.get("response", []):
        fixture = row.get("fixture", {})
        league = row.get("league", {})
        teams = row.get("teams", {})
        kickoff_utc = fixture.get("date")
        fixtures.append(
            {
                "match_id": str(fixture.get("id")),
                "kickoff_utc": kickoff_utc,
                "kickoff_sast": _to_sast(kickoff_utc),
                "competition": league.get("name", ""),
                "competition_id": league.get("id"),
                "home": teams.get("home", {}).get("name", ""),
                "away": teams.get("away", {}).get("name", ""),
            }
        )
    return fixtures


def load_local_fixtures(path: str) -> List[Dict]:
    """Load fixtures from a CSV/JSON file for key-less development."""
    if path.endswith(".json"):
        with open(path, "r", encoding="utf-8") as fh:
            rows = json.load(fh)
    else:
        import csv

        with open(path, "r", encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))

    fixtures = []
    for row in rows:
        kickoff = row.get("kickoff_utc") or row.get("date")
        fixtures.append(
            {
                "match_id": str(row.get("match_id") or row.get("id") or ""),
                "kickoff_utc": kickoff,
                "kickoff_sast": _to_sast(kickoff),
                "competition": row.get("competition", ""),
                "home": row.get("home", ""),
                "away": row.get("away", ""),
            }
        )
    return fixtures


def _to_sast(kickoff_utc: Optional[str]) -> str:
    if not kickoff_utc:
        return ""
    try:
        dt = datetime.fromisoformat(kickoff_utc.replace("Z", "+00:00"))
    except ValueError:
        return ""
    return dt.astimezone(SA_TZ).strftime("%Y-%m-%d %H:%M")


def _current_season() -> int:
    now = datetime.now(timezone.utc)
    return now.year if now.month >= 8 else now.year - 1
