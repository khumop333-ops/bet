"""
Stage 10 — international odds integration tests (fully mocked).
"""

import pandas as pd
import pytest

from backend.database.sync import (
    ODDS_CONFLICT_TARGET,
    _odds_snapshot_rows,
    is_configured,
    sync_odds,
)
from backend.data.odds import extract_opening_odds


class FakeClient:
    def __init__(self, teams=None, matches=None):
        self._teams = list(teams or [])
        self._matches = list(matches or [])
        self.calls = []

    def select(self, table, columns="*", filters=None, order=None, limit=None, offset=None, **kwargs):
        if table == "teams":
            return [dict(r) for r in self._teams]
        if table == "matches":
            rows = list(self._matches)
            if offset:
                rows = rows[offset:]
            if limit:
                rows = rows[:limit]
            return [dict(r) for r in rows]
        return []

    def insert(self, table, rows, upsert=False, on_conflict=None, returning="representation"):
        self.calls.append(
            {"table": table, "n": len(rows), "upsert": upsert,
             "on_conflict": on_conflict, "rows": [dict(r) for r in rows]}
        )
        return rows


def _odds_df(dates=("2026-12-14", "2020-08-01")):
    """Matches with full 1X2 book columns: one in-window, one far outside."""
    dates = list(dates)
    n = len(dates)
    return pd.DataFrame(
        {
            "date": pd.to_datetime(dates),
            "home": ["Arsenal"] * n,
            "away": ["Fulham"] * n,
            "home_goals": [2] * n,
            "away_goals": [0] * n,
            "competition": ["E0"] * n,
            "B365H": [1.50, 1.40][:n],
            "B365D": [4.20, 4.40][:n],
            "B365A": [6.50, 7.00][:n],
            "PSH": [1.55, 1.45][:n],
            "PSD": [4.00, 4.20][:n],
            "PSA": [6.80, 7.20][:n],
            "AvgH": [1.52, 1.42][:n],
            "AvgD": [4.10, 4.30][:n],
            "AvgA": [6.60, 7.10][:n],
        }
    )


# --------------------------------------------------------------------------- #
# extract_opening_odds — per-market close columns (Stage 10 fix)
# --------------------------------------------------------------------------- #

def test_extract_opening_odds_reads_close_per_market():
    df = _odds_df(dates=("2026-12-14",))
    df["B365CH"] = [1.45]
    df["B365CD"] = [4.40]
    df["B365CA"] = [7.00]

    long = extract_opening_odds(df)
    b365 = long[long["bookmaker"] == "Bet365"].set_index("market")
    assert b365.loc["home", "odds_close"] == 1.45
    assert b365.loc["draw", "odds_close"] == 4.40   # draw close now extracted
    assert b365.loc["away", "odds_close"] == 7.00   # away close now extracted
    ps = long[long["bookmaker"] == "Pinnacle"]
    assert ps["odds_close"].isna().all()            # no close columns -> None


# --------------------------------------------------------------------------- #
# Snapshot row builder
# --------------------------------------------------------------------------- #

def test_odds_snapshot_rows_window_and_slots():
    df = _odds_df()
    team_ids = {"Arsenal": "tm-ars", "Fulham": "tm-ful"}
    match_ids = {("2026-12-14", "tm-ars", "tm-ful"): "mx-1"}
    cutoff = pd.Timestamp.today().normalize() - pd.DateOffset(years=2)

    rows = _odds_snapshot_rows(df, team_ids, match_ids, cutoff)

    # only the in-window match, 3 books x 3 selections (no close cols)
    assert len(rows) == 9
    assert {r["bookmaker"] for r in rows} == {"Bet365", "Pinnacle", "Market Average"}
    home_row = next(r for r in rows if r["bookmaker"] == "Bet365" and r["selection"] == "home")
    assert home_row["match_id"] == "mx-1"
    assert home_row["market"] == "1X2"
    assert home_row["is_closing"] is False
    assert home_row["observed_at"] == "2026-12-14T00:00:00Z"
    assert home_row["source"] == "football-data.co.uk"
    assert home_row["odds"] == 1.5


def test_odds_snapshot_rows_close_slot_when_columns_exist():
    df = _odds_df(dates=("2026-12-14",))
    df["B365CH"] = [1.45]
    df["B365CD"] = [4.40]
    df["B365CA"] = [7.00]
    rows = _odds_snapshot_rows(
        df,
        {"Arsenal": "tm-ars", "Fulham": "tm-ful"},
        {("2026-12-14", "tm-ars", "tm-ful"): "mx-1"},
        pd.Timestamp.today().normalize() - pd.DateOffset(years=2),
    )
    closes = [r for r in rows if r["is_closing"]]
    assert len(closes) == 3
    assert all(r["observed_at"] == "2026-12-14T23:59:59Z" for r in closes)
    # open + close rows differ in observed_at -> both survive the unique key
    assert len({(r["bookmaker"], r["selection"], r["observed_at"]) for r in rows}) == len(rows)


# --------------------------------------------------------------------------- #
# sync_odds end-to-end (mocked)
# --------------------------------------------------------------------------- #

def test_sync_odds_end_to_end_mocked():
    client = FakeClient(
        teams=[{"key": "Arsenal", "id": "tm-ars"}, {"key": "Fulham", "id": "tm-ful"}],
        matches=[{"id": "mx-1", "match_date": "2026-12-14",
                  "home_team_id": "tm-ars", "away_team_id": "tm-ful"}],
    )
    stats = sync_odds(client, _odds_df(), seasons=2)
    assert stats == {"odds_rows": 9, "matches_covered": 1, "books": 3}

    calls = [c for c in client.calls if c["table"] == "odds_snapshots"]
    assert len(calls) == 1
    assert calls[0]["upsert"] is True
    assert calls[0]["on_conflict"] == ODDS_CONFLICT_TARGET


def test_sync_odds_batching(mock_matches=None):
    # 600 rows -> two batches (500 + 100)
    n_books, n_selections = 1, 3
    rows_target = 600
    n_matches = rows_target // (n_books * n_selections)  # 200
    dates = pd.date_range("2026-10-01", periods=n_matches, freq="D")
    df = pd.DataFrame(
        {
            "date": dates,
            "home": ["Arsenal"] * n_matches,
            "away": ["Fulham"] * n_matches,
            "home_goals": [1] * n_matches,
            "away_goals": [0] * n_matches,
            "competition": ["E0"] * n_matches,
            "B365H": [1.5] * n_matches,
            "B365D": [4.0] * n_matches,
            "B365A": [6.0] * n_matches,
        }
    )
    match_ids = {
        (d.date().isoformat(), "tm-ars", "tm-ful"): f"mx-{i}"
        for i, d in enumerate(dates)
    }
    client = FakeClient(
        teams=[{"key": "Arsenal", "id": "tm-ars"}, {"key": "Fulham", "id": "tm-ful"}],
        matches=[{"id": v, "match_date": k[0],
                  "home_team_id": "tm-ars", "away_team_id": "tm-ful"}
                 for k, v in match_ids.items()],
    )
    stats = sync_odds(client, df, seasons=2)
    assert stats["odds_rows"] == 600
    calls = [c for c in client.calls if c["table"] == "odds_snapshots"]
    assert [c["n"] for c in calls] == [500, 100]


def test_cmd_sync_odds_skips_when_unconfigured(monkeypatch, capsys):
    from backend.main import cmd_sync_odds

    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)

    rc = cmd_sync_odds(args=type("A", (), {"seasons": 2})())
    assert rc == 0
    assert "odds sync skipped" in capsys.readouterr().out
