"""
EdgeFootball AI — Supabase sync (Stage 3).

Pushes the processed dataset into Supabase over PostgREST:

    competitions  -> upsert by key (reference layer, idempotent)
    teams         -> upsert by key (standardised names)
    matches       -> upsert on the natural key
                    (competition_id, match_date, home_team_id, away_team_id)
    data_quality_reports -> append-only history

Everything is idempotent so the nightly job can re-sync the full
historical set without duplicating rows. Requires SUPABASE_URL and
SUPABASE_SERVICE_KEY in the environment (GitHub Secrets).
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional

import pandas as pd

from .. import config
from .connection import SupabaseClient

# PostgREST bulk-insert batch size (rows per POST).
MATCH_BATCH = 500

MATCH_CONFLICT_TARGET = "competition_id,match_date,home_team_id,away_team_id"


def is_configured() -> bool:
    """True when both Supabase credentials are present in the environment."""
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_SERVICE_KEY", "").strip() or os.getenv("SUPABASE_KEY", "").strip()
    return bool(url and key)


def _competition_code_map(client: SupabaseClient) -> Dict[str, str]:
    """Upsert the full competition registry, return {csv code: uuid}."""
    rows = [
        {"key": c.key, "name": c.name, "country": c.country, "tier": c.tier, "kind": c.kind}
        for c in config.ALL_COMPETITIONS
    ]
    client.insert("competitions", rows, upsert=True, on_conflict="key", returning="minimal")

    key_to_id = {r["key"]: r["id"] for r in client.select("competitions", columns="id,key")}
    return {
        c.code: key_to_id[c.key]
        for c in config.ALL_COMPETITIONS
        if c.code and c.key in key_to_id
    }


def _ensure_teams(client: SupabaseClient, names: List[str]) -> Dict[str, str]:
    """Upsert every team name seen in the dataset, return {name: uuid}."""
    wanted = sorted({n for n in names if isinstance(n, str) and n})

    existing = client.select("teams", columns="id,key")
    key_to_id = {r["key"]: r["id"] for r in existing}

    missing = [n for n in wanted if n not in key_to_id]
    if missing:
        client.insert(
            "teams",
            [{"key": n, "name": n} for n in missing],
            upsert=True,
            on_conflict="key",
            returning="minimal",
        )
        existing = client.select("teams", columns="id,key")
        key_to_id = {r["key"]: r["id"] for r in existing}

    return {n: key_to_id[n] for n in wanted if n in key_to_id}


def _match_rows(
    df: pd.DataFrame,
    code_to_id: Dict[str, str],
    team_ids: Dict[str, str],
) -> List[Dict]:
    rows: List[Dict] = []
    for record in df.to_dict("records"):
        if pd.isna(record.get("home_goals")) or pd.isna(record.get("away_goals")):
            continue
        competition_id = code_to_id.get(record.get("competition"))
        home_id = team_ids.get(record.get("home"))
        away_id = team_ids.get(record.get("away"))
        if not competition_id or not home_id or not away_id:
            continue

        hg = int(record["home_goals"])
        ag = int(record["away_goals"])
        rows.append(
            {
                "competition_id": competition_id,
                "home_team_id": home_id,
                "away_team_id": away_id,
                "match_date": record["date"].date().isoformat(),
                "home_goals": hg,
                "away_goals": ag,
                "result": "H" if hg > ag else "A" if hg < ag else "D",
                "played": True,
            }
        )
    return rows


def _sync_matches(
    client: SupabaseClient,
    df: pd.DataFrame,
    code_to_id: Dict[str, str],
    team_ids: Dict[str, str],
) -> int:
    rows = _match_rows(df, code_to_id, team_ids)
    for start in range(0, len(rows), MATCH_BATCH):
        client.insert(
            "matches",
            rows[start : start + MATCH_BATCH],
            upsert=True,
            on_conflict=MATCH_CONFLICT_TARGET,
            returning="minimal",
        )
    return len(rows)


def _sync_quality_report(client: SupabaseClient, report: Dict) -> None:
    client.insert(
        "data_quality_reports",
        [
            {
                "rows_in": int(report.get("rows_in", 0)),
                "rows_out": int(report.get("rows_out", 0)),
                "duplicates_removed": int(report.get("duplicates_removed", 0)),
                "invalid_scores": int(report.get("invalid_scores", 0)),
                "missing_odds": int(report.get("missing_odds", 0)),
                "teams": int(report.get("teams", 0)),
                "health": report.get("health", "Unknown"),
                "details": report,
            }
        ],
    )


def sync_all(
    client: SupabaseClient,
    df: pd.DataFrame,
    report: Optional[Dict] = None,
) -> Dict[str, int]:
    """
    Full sync: competitions -> teams -> matches -> quality report.

    Returns counts for logging/annotations:
        {"competitions": n, "teams": n, "matches": n, "quality_reports": 0|1}
    """
    code_to_id = _competition_code_map(client)
    team_ids = _ensure_teams(client, list(df.get("home", [])) + list(df.get("away", [])))
    matches_synced = _sync_matches(client, df, code_to_id, team_ids)

    quality_reports = 0
    if report:
        _sync_quality_report(client, report)
        quality_reports = 1

    competitions_in_data = int(df["competition"].nunique()) if "competition" in df.columns else 0
    return {
        "competitions": competitions_in_data,
        "teams": len(team_ids),
        "matches": matches_synced,
        "quality_reports": quality_reports,
    }
