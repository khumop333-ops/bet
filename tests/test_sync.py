"""
Stage 3 — Supabase sync tests (fully mocked, no network).
"""

import pandas as pd
import pytest

from backend.database.sync import (
    MATCH_CONFLICT_TARGET,
    _competition_code_map,
    _ensure_teams,
    _match_rows,
    is_configured,
    sync_all,
)


class FakeClient:
    """In-memory stand-in for SupabaseClient that records every call."""

    def __init__(self, competitions=None, teams=None):
        self._competitions = list(competitions or [])
        self._teams = list(teams or [])
        self.calls = []

    def select(self, table, columns="*", **kwargs):
        if table == "competitions":
            return [dict(r) for r in self._competitions]
        if table == "teams":
            return [dict(r) for r in self._teams]
        return []

    def insert(self, table, rows, upsert=False, on_conflict=None, returning="representation"):
        self.calls.append(
            {"table": table, "n": len(rows), "upsert": upsert,
             "on_conflict": on_conflict, "returning": returning}
        )
        if table == "competitions":
            for r in rows:
                self._competitions.append({"key": r["key"], "id": f"cmp-{r['key']}"})
        elif table == "teams":
            for r in rows:
                self._teams.append({"key": r["key"], "id": f"tm-{r['key']}"})
        return rows


def _tiny_df():
    return pd.DataFrame(
        {
            "date": pd.to_datetime(["2025-08-15", "2025-08-16", "2025-08-17"]),
            "home": ["Arsenal", "Manchester United", "Chelsea"],
            "away": ["Fulham", "Brighton & Hove Albion", "Newcastle United"],
            "home_goals": [2, 1, 0],
            "away_goals": [0, 1, 3],
            "competition": ["E0", "E0", "E0"],
        }
    )


# --------------------------------------------------------------------------- #
# Configuration detection
# --------------------------------------------------------------------------- #

def test_is_configured_false_without_env(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)
    assert is_configured() is False


def test_is_configured_true_with_env(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "sb_secret_x")
    assert is_configured() is True


# --------------------------------------------------------------------------- #
# Reference layers
# --------------------------------------------------------------------------- #

def test_competition_code_map_covers_config():
    client = FakeClient()
    code_map = _competition_code_map(client)
    # every configured code maps, seeded via one idempotent upsert
    assert code_map["E0"].startswith("cmp-")
    assert code_map["SP1"].startswith("cmp-")
    assert "SC0" in code_map
    upserts = [c for c in client.calls if c["table"] == "competitions"]
    assert len(upserts) == 1
    assert upserts[0]["upsert"] is True
    assert upserts[0]["on_conflict"] == "key"


def test_ensure_teams_creates_missing_then_reuses():
    client = FakeClient(teams=[{"key": "Arsenal", "id": "tm-Arsenal"}])
    ids = _ensure_teams(client, ["Arsenal", "Fulham", "Fulham", ""])
    assert set(ids) == {"Arsenal", "Fulham"}
    team_inserts = [c for c in client.calls if c["table"] == "teams"]
    assert team_inserts[0]["n"] == 1  # only Fulham was missing
    assert team_inserts[0]["on_conflict"] == "key"

    # second call creates nothing new
    client2 = FakeClient(teams=client._teams)
    ids2 = _ensure_teams(client2, ["Arsenal", "Fulham"])
    assert not [c for c in client2.calls if c["table"] == "teams"]


# --------------------------------------------------------------------------- #
# Match rows
# --------------------------------------------------------------------------- #

def test_match_rows_build_natural_key_and_result():
    df = _tiny_df()
    code_map = _competition_code_map(FakeClient())
    team_ids = _ensure_teams(FakeClient(), list(df["home"]) + list(df["away"]))
    rows = _match_rows(df, code_map, team_ids)

    assert len(rows) == 3
    r = rows[0]
    assert r["match_date"] == "2025-08-15"
    assert r["result"] == "H"
    assert r["played"] is True
    assert r["competition_id"] == code_map["E0"]
    assert rows[1]["result"] == "D"
    assert rows[2]["result"] == "A"


def test_match_rows_skip_unknown_competition_and_teams():
    df = _tiny_df()
    df.loc[0, "competition"] = "XX"          # unknown code
    df.loc[1, "home"] = "Ghost FC"           # unknown team
    code_map = _competition_code_map(FakeClient())
    # team registry deliberately does NOT contain the ghost
    known = [n for n in list(df["home"]) + list(df["away"]) if n != "Ghost FC"]
    team_ids = _ensure_teams(FakeClient(), known)
    rows = _match_rows(df, code_map, team_ids)
    assert len(rows) == 1
    assert rows[0]["match_date"] == "2025-08-17"


# --------------------------------------------------------------------------- #
# Full sync
# --------------------------------------------------------------------------- #

def test_sync_all_end_to_end_mocked():
    client = FakeClient()
    df = _tiny_df()
    report = {"rows_in": 3, "rows_out": 3, "duplicates_removed": 0,
              "invalid_scores": 0, "missing_odds": 1, "teams": 6,
              "health": "Good", "date_min": "2025-08-15", "date_max": "2025-08-17"}

    stats = sync_all(client, df, report)

    assert stats == {
        "competitions": 1,
        "teams": 6,
        "matches": 3,
        "quality_reports": 1,
    }

    match_calls = [c for c in client.calls if c["table"] == "matches"]
    assert match_calls[0]["upsert"] is True
    assert match_calls[0]["on_conflict"] == MATCH_CONFLICT_TARGET
    assert match_calls[0]["returning"] == "minimal"

    quality_calls = [c for c in client.calls if c["table"] == "data_quality_reports"]
    assert len(quality_calls) == 1
    assert quality_calls[0]["upsert"] is False  # append-only history


def test_sync_all_without_report():
    stats = sync_all(FakeClient(), _tiny_df(), report=None)
    assert stats["quality_reports"] == 0
    assert stats["matches"] == 3


def test_sync_all_idempotent_on_second_run():
    df = _tiny_df()
    first = FakeClient()
    sync_all(first, df, None)

    second = FakeClient(teams=first._teams, competitions=first._competitions)
    stats = sync_all(second, df, None)

    assert stats["matches"] == 3
    # no new teams created on the re-run
    assert not [c for c in second.calls if c["table"] == "teams"]


def test_match_rows_rejects_nan_scores():
    df = _tiny_df()
    df.loc[0, "home_goals"] = None
    code_map = _competition_code_map(FakeClient())
    team_ids = _ensure_teams(FakeClient(), list(df["home"]) + list(df["away"]))
    rows = _match_rows(df, code_map, team_ids)
    assert len(rows) == 2  # postponed/blank row skipped


# --------------------------------------------------------------------------- #
# CLI skip path
# --------------------------------------------------------------------------- #

def test_cmd_sync_skips_cleanly_when_unconfigured(monkeypatch, capsys):
    from backend.main import cmd_sync

    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)

    rc = cmd_sync(args=type("A", (), {})())
    assert rc == 0
    assert "sync skipped" in capsys.readouterr().out
