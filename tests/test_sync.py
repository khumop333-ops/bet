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
    sync_portfolio,
    sync_predictions,
)


class FakeClient:
    """In-memory stand-in for SupabaseClient that records every call."""

    def __init__(self, competitions=None, teams=None, matches=None, model_runs=None):
        self._competitions = list(competitions or [])
        self._teams = list(teams or [])
        self._matches = list(matches or [])
        self._model_runs = list(model_runs or [])
        self.calls = []

    def select(self, table, columns="*", filters=None, **kwargs):
        filters = filters or {}
        if table == "competitions":
            return [dict(r) for r in self._competitions]
        if table == "teams":
            return [dict(r) for r in self._teams]
        if table == "matches":
            rows = self._matches
            if "match_date" in filters:
                rows = [r for r in rows if r["match_date"] == filters["match_date"]]
            return [dict(r) for r in rows]
        if table == "model_runs":
            rows = self._model_runs
            if "is_active" in filters:
                rows = [r for r in rows if r.get("is_active") is filters["is_active"]]
            return [dict(r) for r in rows]
        return []

    def insert(self, table, rows, upsert=False, on_conflict=None, returning="representation"):
        self.calls.append(
            {"table": table, "n": len(rows), "upsert": upsert,
             "on_conflict": on_conflict, "returning": returning, "rows": [dict(r) for r in rows]}
        )
        if table == "competitions":
            for r in rows:
                self._competitions.append({"key": r["key"], "id": f"cmp-{r['key']}"})
        elif table == "teams":
            for r in rows:
                self._teams.append({"key": r["key"], "id": f"tm-{r['key']}"})
        elif table == "model_runs":
            stored = []
            for r in rows:
                row = {"id": f"run-{len(self._model_runs) + 1}", **r}
                self._model_runs.append(row)
                stored.append(dict(row))
            return stored
        elif table == "matches":
            stored = []
            for r in rows:
                row = {"id": f"mx-{len(self._matches) + 1}", **r}
                self._matches.append(row)
                stored.append(dict(row))
            return stored if returning == "representation" else rows
        return rows

    def update(self, table, match, values):
        self.calls.append({"table": table, "update": dict(match), "values": dict(values)})
        if table == "model_runs":
            for row in self._model_runs:
                if all(row.get(k) == v for k, v in match.items()):
                    row.update(values)
        return None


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
        "bets": 0,
        "equity": 0,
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

# --------------------------------------------------------------------------- #
# Predictions sync (Stage 4)
# --------------------------------------------------------------------------- #

def _pred(home, away, date):
    return {
        "home": home, "away": away, "date": date, "model": "ensemble",
        "prob_home": 0.50, "prob_draw": 0.30, "prob_away": 0.20,
        "home_lambda": 1.5, "away_lambda": 1.0,
        "market_probs": {"over_2.5": 0.55, "btts": 0.60},
    }


def _pred_client():
    return FakeClient(
        teams=[
            {"key": "Arsenal", "id": "tm-ars"},
            {"key": "Fulham", "id": "tm-ful"},
        ],
        matches=[
            {"id": "mx-1", "match_date": "2025-08-15",
             "home_team_id": "tm-ars", "away_team_id": "tm-ful"},
        ],
        model_runs=[{"id": "run-old", "model_name": "ensemble", "is_active": True}],
    )


def test_sync_predictions_resolves_matches_and_skips_unknowns():
    client = _pred_client()
    stats = sync_predictions(
        client,
        [_pred("Arsenal", "Fulham", "2025-08-15"),
         _pred("Ghost FC", "Nobody FC", "2025-08-15")],
        reference_date="2025-08-15",
    )
    assert stats == {"model_run": 1, "predictions": 1, "unmatched": 1}

    pred_calls = [c for c in client.calls if c["table"] == "predictions"]
    assert len(pred_calls) == 1
    assert pred_calls[0]["on_conflict"] == "match_id,model_name"
    assert pred_calls[0]["upsert"] is True
    assert pred_calls[0]["rows"][0]["match_id"] == "mx-1"
    assert pred_calls[0]["rows"][0]["markets"]["over_2.5"] == 0.55

    run_calls = [c for c in client.calls if c["table"] == "model_runs"]
    assert run_calls[0]["returning"] == "representation"
    # previous active run deactivated
    flips = [c for c in client.calls if c.get("table") == "model_runs" and "update" in c]
    assert flips == [{"table": "model_runs", "update": {"id": "run-old"},
                      "values": {"is_active": False}}]
    # predictions linked to the NEW run id
    assert pred_calls[0]["rows"][0]["model_run_id"] == "run-2"


def test_sync_predictions_empty_returns_zeros():
    assert sync_predictions(FakeClient(), [], "2025-08-15") == {
        "model_run": 0, "predictions": 0, "unmatched": 0,
    }


# --------------------------------------------------------------------------- #
# Portfolio ledger sync (Stage 4)
# --------------------------------------------------------------------------- #

def test_sync_portfolio_missing_or_empty_ledger(tmp_path):
    client = FakeClient()
    assert sync_portfolio(client, str(tmp_path / "absent.json")) == {"bets": 0, "equity": 0}

    from backend.analytics.portfolio import Portfolio
    empty = tmp_path / "empty.json"
    Portfolio().save(str(empty))
    assert sync_portfolio(client, str(empty)) == {"bets": 0, "equity": 0}


def test_sync_portfolio_upserts_bets_and_appends_equity(tmp_path):
    from backend.analytics.portfolio import Portfolio

    path = tmp_path / "portfolio.json"
    portfolio = Portfolio()
    tx = portfolio.place(
        match_id="2025-08-15|Arsenal|Fulham", competition="E0", market="home",
        selection="home", bookmaker="Bet365", odds=1.90, stake=100.0,
        model_probability=0.55, ev_pct=4.5,
    )
    portfolio.settle(tx.id, won=True)
    portfolio.save(str(path))

    client = FakeClient()
    stats = sync_portfolio(client, str(path))
    assert stats == {"bets": 1, "equity": 1}

    bet_calls = [c for c in client.calls if c["table"] == "paper_bets"]
    assert bet_calls[0]["upsert"] is True
    assert bet_calls[0]["on_conflict"] == "ledger_id"
    assert bet_calls[0]["rows"][0]["ledger_id"] == tx.id
    assert bet_calls[0]["rows"][0]["status"] == "won"

    eq_calls = [c for c in client.calls if c["table"] == "equity_snapshots"]
    assert len(eq_calls) == 1
    assert eq_calls[0]["rows"][0]["balance"] > 0


def test_cmd_sync_predictions_skips_when_unconfigured(monkeypatch, capsys):
    from backend.main import cmd_sync_predictions

    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)

    rc = cmd_sync_predictions(args=type("A", (), {})())
    assert rc == 0
    assert "prediction sync skipped" in capsys.readouterr().out


def test_sync_predictions_creates_missing_fixtures_from_dataset():
    """Unplayed fixtures are upserted so today's predictions persist."""
    client = _pred_client()  # DB has no match on 2026-12-21
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-12-21"]),
            "home": ["Arsenal"],
            "away": ["Fulham"],
            "home_goals": [float("nan")],
            "away_goals": [float("nan")],
            "competition": ["E0"],
        }
    )
    stats = sync_predictions(
        client,
        [_pred("Arsenal", "Fulham", "2026-12-21")],
        reference_date="2026-12-21",
        df=df,
    )
    assert stats == {"model_run": 1, "predictions": 1, "unmatched": 0}

    fixture_calls = [
        c for c in client.calls
        if c["table"] == "matches" and c.get("on_conflict") == MATCH_CONFLICT_TARGET
        and c["returning"] == "representation"
    ]
    assert len(fixture_calls) == 1
    assert fixture_calls[0]["rows"][0]["played"] is False
    assert "home_goals" not in fixture_calls[0]["rows"][0]

    pred_call = [c for c in client.calls if c["table"] == "predictions"][0]
    # fixture upserted into the fake DB (second stored match -> mx-2)
    assert pred_call["rows"][0]["match_id"] == "mx-2"


def test_match_rows_strip_future_placeholder_scores():
    """Future-dated rows sync as unplayed fixtures — never phantom results."""
    df = _tiny_df()
    future = pd.Timestamp.today().normalize() + pd.Timedelta(days=5)
    df.loc[0, "date"] = future
    df.loc[0, "home_goals"] = 9   # placeholder score on a future date
    df.loc[0, "away_goals"] = 9

    code_map = _competition_code_map(FakeClient())
    team_ids = _ensure_teams(FakeClient(), list(df["home"]) + list(df["away"]))
    rows = _match_rows(df, code_map, team_ids)

    future_row = next(r for r in rows if r["match_date"] == future.date().isoformat())
    assert future_row["played"] is False
    assert "home_goals" not in future_row
    assert "result" not in future_row

    # past rows keep their results
    past_row = next(r for r in rows if r["match_date"] == "2025-08-16")
    assert past_row["played"] is True
    assert past_row["result"] in ("H", "D", "A")
