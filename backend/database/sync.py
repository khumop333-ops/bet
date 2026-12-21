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
        row = {
            "competition_id": competition_id,
            "home_team_id": home_id,
            "away_team_id": away_id,
            "match_date": record["date"].date().isoformat(),
        }
        if pd.Timestamp(record["date"]).normalize() > pd.Timestamp.today().normalize():
            # Future-dated rows may carry placeholder scores in some source
            # files — never persist phantom results; sync as an unplayed
            # fixture so odds and predictions can attach.
            row["played"] = False
        else:
            row.update(
                home_goals=hg,
                away_goals=ag,
                result="H" if hg > ag else "A" if hg < ag else "D",
                played=True,
            )
        rows.append(row)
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


def sync_predictions(
    client: SupabaseClient,
    predictions: List[Dict],
    reference_date: Optional[str] = None,
    model_name: str = "ensemble",
    df: Optional[pd.DataFrame] = None,
) -> Dict[str, int]:
    """
    Push the daily prediction set into Supabase.

    Resolves each prediction to a match row by natural key (date + team
    uuids). When the source dataset is provided, fixtures that are not in
    the database yet (unplayed games the nightly sync skips) are upserted
    first so predictions for TODAY's games persist immediately. Rows whose
    fixture can neither be found nor created are skipped and counted.

    Returns {"model_run": 0|1, "predictions": n, "unmatched": k}.
    """
    if not predictions:
        return {"model_run": 0, "predictions": 0, "unmatched": 0}

    if df is not None:
        code_to_id = _competition_code_map(client)
        team_ids = _ensure_teams(client, list(df.get("home", [])) + list(df.get("away", [])))
    else:
        code_to_id = {}
        team_ids = {r["key"]: r["id"] for r in client.select("teams", columns="id,key")}

    # One match lookup per distinct fixture date.
    dates = sorted({str(p.get("date") or reference_date) for p in predictions})
    match_ids: Dict[tuple, str] = {}
    for day in dates:
        for row in client.select(
            "matches", columns="id,home_team_id,away_team_id", filters={"match_date": day}
        ):
            match_ids[(day, row["home_team_id"], row["away_team_id"])] = row["id"]

    def _resolve(pred: Dict) -> Optional[str]:
        day = str(pred.get("date") or reference_date)
        home_id = team_ids.get(pred.get("home", ""))
        away_id = team_ids.get(pred.get("away", ""))
        if not home_id or not away_id:
            return None
        return match_ids.get((day, home_id, away_id))

    unresolved = [p for p in predictions if _resolve(p) is None]
    if unresolved and df is not None:
        # Create missing fixture rows (natural-key upsert, idempotent).
        df_index = {
            (rec["date"].date().isoformat(), rec["home"], rec["away"]): rec
            for rec in df.to_dict("records")
        }
        fixture_rows: List[Dict] = []
        for pred in unresolved:
            day = str(pred.get("date") or reference_date)
            rec = df_index.get((day, pred.get("home"), pred.get("away")))
            if rec is None:
                continue
            competition_id = code_to_id.get(rec.get("competition"))
            home_id = team_ids.get(rec.get("home"))
            away_id = team_ids.get(rec.get("away"))
            if not competition_id or not home_id or not away_id:
                continue
            row = {
                "competition_id": competition_id,
                "home_team_id": home_id,
                "away_team_id": away_id,
                "match_date": day,
                "played": False,
            }
            if not pd.isna(rec.get("home_goals")) and not pd.isna(rec.get("away_goals")):
                hg, ag = int(rec["home_goals"]), int(rec["away_goals"])
                row.update(
                    home_goals=hg,
                    away_goals=ag,
                    result="H" if hg > ag else "A" if hg < ag else "D",
                    played=True,
                )
            fixture_rows.append(row)

        if fixture_rows:
            inserted = (
                client.insert(
                    "matches",
                    fixture_rows,
                    upsert=True,
                    on_conflict=MATCH_CONFLICT_TARGET,
                    returning="representation",
                )
                or []
            )
            for row in inserted:
                match_ids[(row["match_date"], row["home_team_id"], row["away_team_id"])] = row["id"]

    # One model_run per sync; the newest row is marked active.
    old_active = client.select("model_runs", columns="id", filters={"is_active": True})
    created = client.insert(
        "model_runs",
        [
            {
                "model_name": model_name,
                "metrics": {"predictions": len(predictions), "reference_date": reference_date},
                "is_active": True,
            }
        ],
        returning="representation",
    ) or []
    run_id = created[0]["id"] if created else None
    for row in old_active:
        client.update("model_runs", {"id": row["id"]}, {"is_active": False})

    rows: List[Dict] = []
    unmatched = 0
    for pred in predictions:
        match_id = _resolve(pred)
        if not match_id:
            unmatched += 1
            continue
        rows.append(
            {
                "match_id": match_id,
                "model_run_id": run_id,
                "model_name": model_name,
                "prob_home": pred.get("prob_home"),
                "prob_draw": pred.get("prob_draw"),
                "prob_away": pred.get("prob_away"),
                "expected_home_goals": pred.get("home_lambda"),
                "expected_away_goals": pred.get("away_lambda"),
                "markets": pred.get("market_probs") or {},
            }
        )

    for start in range(0, len(rows), MATCH_BATCH):
        client.insert(
            "predictions",
            rows[start : start + MATCH_BATCH],
            upsert=True,
            on_conflict="match_id,model_name",
            returning="minimal",
        )

    return {"model_run": 1, "predictions": len(rows), "unmatched": unmatched}


def sync_portfolio(client: SupabaseClient, path: str) -> Dict[str, int]:
    """
    Mirror the local paper ledger into Supabase.

    Transactions upsert on their stable ledger id (idempotent); a single
    equity snapshot is appended per run. Missing or empty ledger -> zeros.
    """
    if not os.path.exists(path):
        return {"bets": 0, "equity": 0}

    from ..analytics.portfolio import Portfolio

    portfolio = Portfolio.load(path)
    if not portfolio.transactions:
        return {"bets": 0, "equity": 0}

    rows = [
        {
            "ledger_id": tx.id,
            "match_key": tx.match_id or None,
            "competition": tx.competition or None,
            "market": tx.market,
            "selection": tx.selection,
            "bookmaker": tx.bookmaker or None,
            "odds": tx.odds,
            "stake": tx.stake,
            "model_probability": tx.model_probability,
            "ev_pct": tx.ev_pct,
            "status": tx.status,
            "pnl": tx.pnl,
            "placed_at": tx.placed_at,
            "settled_at": tx.settled_at,
        }
        for tx in portfolio.transactions
    ]
    for start in range(0, len(rows), MATCH_BATCH):
        client.insert(
            "paper_bets",
            rows[start : start + MATCH_BATCH],
            upsert=True,
            on_conflict="ledger_id",
            returning="minimal",
        )

    summary = portfolio.summary()
    client.insert(
        "equity_snapshots",
        [
            {
                "balance": summary["balance"],
                "open_positions": summary["open_positions"],
                "roi_pct": summary["roi_pct"],
            }
        ],
    )
    return {"bets": len(rows), "equity": 1}


def sync_all(
    client: SupabaseClient,
    df: pd.DataFrame,
    report: Optional[Dict] = None,
) -> Dict[str, int]:
    """
    Full sync: competitions -> teams -> matches -> quality report -> ledger.

    Returns counts for logging/annotations:
        {"competitions": n, "teams": n, "matches": n,
         "quality_reports": 0|1, "bets": n, "equity": 0|1}
    """
    code_to_id = _competition_code_map(client)
    team_ids = _ensure_teams(client, list(df.get("home", [])) + list(df.get("away", [])))
    matches_synced = _sync_matches(client, df, code_to_id, team_ids)

    quality_reports = 0
    if report:
        _sync_quality_report(client, report)
        quality_reports = 1

    ledger = sync_portfolio(client, os.path.join(config.DATA_DIR, "portfolio.json"))

    competitions_in_data = int(df["competition"].nunique()) if "competition" in df.columns else 0
    return {
        "competitions": competitions_in_data,
        "teams": len(team_ids),
        "matches": matches_synced,
        "quality_reports": quality_reports,
        "bets": ledger["bets"],
        "equity": ledger["equity"],
    }


# --------------------------------------------------------------------------- #
# Odds snapshots (Stage 10 — international bookmaker comparison)
# --------------------------------------------------------------------------- #

ODDS_BATCH = 500
ODDS_CONFLICT_TARGET = "match_id,bookmaker,market,selection,observed_at"


def _match_key_lookup(client: SupabaseClient) -> Dict[tuple, str]:
    """Page through matches once, returning {(date, home_id, away_id): uuid}."""
    lookup: Dict[tuple, str] = {}
    page = 0
    while True:
        rows = client.select(
            "matches",
            columns="id,match_date,home_team_id,away_team_id",
            order="match_date",
            limit=1000,
            offset=page * 1000,
        )
        if not rows:
            break
        for row in rows:
            lookup[(row["match_date"], row["home_team_id"], row["away_team_id"])] = row["id"]
        if len(rows) < 1000:
            break
        page += 1
    return lookup


def _odds_snapshot_rows(
    df: pd.DataFrame,
    team_ids: Dict[str, str],
    match_ids: Dict[tuple, str],
    cutoff: pd.Timestamp,
) -> List[Dict]:
    """
    Long-format closing/opening 1X2 prices for every bookmaker column the
    dataset carries. `observed_at` encodes the observation slot on match day
    (00:00Z opening / 23:59:59Z closing) so the natural key stays stable and
    re-syncs are idempotent.
    """
    available = {
        book: cols for book, cols in config.BOOKMAKER_COLUMNS.items()
        if cols["home"] in df.columns
    }
    rows: List[Dict] = []
    for rec in df.to_dict("records"):
        day = rec.get("date")
        if day is None or pd.isna(day) or pd.Timestamp(day) < cutoff:
            continue
        day_s = pd.Timestamp(day).date().isoformat()
        home_id = team_ids.get(rec.get("home"))
        away_id = team_ids.get(rec.get("away"))
        if not home_id or not away_id:
            continue
        match_id = match_ids.get((day_s, home_id, away_id))
        if not match_id:
            continue

        for book, cols in available.items():
            for selection in ("home", "draw", "away"):
                open_value = rec.get(cols[selection])
                if open_value is not None and not pd.isna(open_value) and float(open_value) > 1.0:
                    rows.append(
                        {
                            "match_id": match_id,
                            "bookmaker": book,
                            "market": "1X2",
                            "selection": selection,
                            "odds": round(float(open_value), 3),
                            "observed_at": f"{day_s}T00:00:00Z",
                            "is_closing": False,
                            "source": "football-data.co.uk",
                        }
                    )
                close_key = cols.get(f"{selection}_close")
                close_value = rec.get(close_key) if close_key else None
                if close_value is not None and not pd.isna(close_value) and float(close_value) > 1.0:
                    rows.append(
                        {
                            "match_id": match_id,
                            "bookmaker": book,
                            "market": "1X2",
                            "selection": selection,
                            "odds": round(float(close_value), 3),
                            "observed_at": f"{day_s}T23:59:59Z",
                            "is_closing": True,
                            "source": "football-data.co.uk",
                        }
                    )
    return rows


def sync_odds(client: SupabaseClient, df: pd.DataFrame, seasons: int = 2) -> Dict[str, int]:
    """
    Push recent-bookmaker 1X2 prices into odds_snapshots.

    Rolling window of `seasons` years (older odds stay available in the
    dataset for research; the DB feeds the dashboard's recent comparisons).
    Idempotent via the observation-slot natural key.
    """
    cutoff = pd.Timestamp.today().normalize() - pd.DateOffset(years=max(1, seasons))
    team_ids = {r["key"]: r["id"] for r in client.select("teams", columns="id,key")}
    match_ids = _match_key_lookup(client)
    rows = _odds_snapshot_rows(df, team_ids, match_ids, cutoff)

    for start in range(0, len(rows), ODDS_BATCH):
        client.insert(
            "odds_snapshots",
            rows[start : start + ODDS_BATCH],
            upsert=True,
            on_conflict=ODDS_CONFLICT_TARGET,
            returning="minimal",
        )

    return {
        "odds_rows": len(rows),
        "matches_covered": len({r["match_id"] for r in rows}),
        "books": len({r["bookmaker"] for r in rows}),
    }


def portfolio_from_db(client: SupabaseClient):
    """
    Rebuild the paper ledger from Supabase — the source of truth when no
    local portfolio.json exists (every CI run).
    """
    from ..analytics.portfolio import Portfolio, Transaction

    columns = (
        "ledger_id,match_key,placed_at,competition,market,selection,"
        "bookmaker,odds,stake,model_probability,ev_pct,status,pnl,settled_at"
    )
    rows: List[Dict] = []
    page = 0
    while True:
        batch = client.select(
            "paper_bets", columns=columns, order="placed_at",
            limit=1000, offset=page * 1000,
        )
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < 1000:
            break
        page += 1

    transactions = []
    for r in rows:
        if not r.get("ledger_id"):
            continue
        transactions.append(
            Transaction(
                id=r["ledger_id"],
                placed_at=r["placed_at"],
                match_id=r.get("match_key") or "",
                competition=r.get("competition") or "",
                market=r["market"],
                selection=r["selection"],
                bookmaker=r.get("bookmaker") or "",
                odds=float(r["odds"]),
                stake=float(r["stake"]),
                model_probability=float(r.get("model_probability") or 0.0),
                ev_pct=float(r.get("ev_pct") or 0.0),
                status=r.get("status") or "pending",
                pnl=float(r.get("pnl") or 0.0),
                settled_at=r.get("settled_at"),
            )
        )
    return Portfolio.from_transactions(transactions)
