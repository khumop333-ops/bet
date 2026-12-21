"""
Betting automation tests — paper only, fully mocked (no network, no DB).
"""

import json
import os

import pandas as pd
import pytest

from backend import config
from backend.analytics.portfolio import Portfolio, fractional_kelly_stake
from backend.database.sync import portfolio_from_db


# --------------------------------------------------------------------------- #
# Staking
# --------------------------------------------------------------------------- #

def test_kelly_stake_positive_edge_and_cap():
    # p=0.5, o=2.2 -> kelly 8.33% -> quarter = 2.08% of 10k = 208.33
    assert fractional_kelly_stake(10_000, 0.5, 2.2) == 208.33
    # huge edge hits the 5% cap
    assert fractional_kelly_stake(10_000, 0.9, 3.0) == 500.00


def test_kelly_stake_rejects_negative_edge():
    assert fractional_kelly_stake(10_000, 0.4, 2.2) == 0.0
    assert fractional_kelly_stake(10_000, 0.5, 1.0) == 0.0
    assert fractional_kelly_stake(0.0, 0.5, 2.2) == 0.0


def test_kelly_stake_min_floor_and_bust_guard():
    # tiny positive edge on small balance -> min stake floor
    assert fractional_kelly_stake(500, 0.51, 2.01) == 10.0
    # balance below floor -> 0 (cannot place)
    assert fractional_kelly_stake(5.0, 0.9, 5.0) == 0.0
    # stake never exceeds balance
    assert fractional_kelly_stake(15.0, 0.99, 9.0) <= 15.0


# --------------------------------------------------------------------------- #
# Ledger rebuild (Supabase is the source of truth in CI)
# --------------------------------------------------------------------------- #

def _tx(tid, placed, status, stake, pnl=0.0, selection="home"):
    from backend.analytics.portfolio import Transaction

    return Transaction(
        id=tid, placed_at=placed, match_id=f"2026-12-20|A|B",
        competition="E0", market="1X2", selection=selection,
        bookmaker="Bet365", odds=2.0, stake=stake,
        model_probability=0.55, ev_pct=5.0,
        status=status, pnl=pnl,
        settled_at=placed if status != "pending" else None,
    )


def test_from_transactions_replays_balance():
    txs = [
        _tx("t1", "2026-12-19T06:00:00+00:00", "pending", 100.0),
        _tx("t2", "2026-12-19T07:00:00+00:00", "won", 100.0, pnl=80.0),
        _tx("t3", "2026-12-20T06:00:00+00:00", "lost", 50.0, pnl=-50.0),
        _tx("t4", "2026-12-20T07:00:00+00:00", "void", 40.0),
    ]
    p = Portfolio.from_transactions(txs)
    # start 10000 -100 (pending) +80 (won net) -50 (lost) +0 (void) = 9930
    assert p.balance == 9_930.00
    assert len(p.transactions) == 4
    # empty rebuild == starting balance
    assert Portfolio.from_transactions([]).balance == config.INITIAL_PORTFOLIO_BALANCE


class _FakeDB:
    def __init__(self, rows):
        self._rows = rows

    def select(self, table, columns="*", order=None, limit=None, offset=None, **kwargs):
        assert table == "paper_bets"
        rows = list(self._rows)
        if offset:
            rows = rows[offset:]
        if limit:
            rows = rows[:limit]
        return rows


def test_portfolio_from_db_maps_rows():
    rows = [
        {"ledger_id": "t1", "match_key": "2026-12-20|A|B",
         "placed_at": "2026-12-19T06:00:00+00:00", "competition": "E0",
         "market": "1X2", "selection": "home", "bookmaker": "Bet365",
         "odds": 2.0, "stake": 100.0, "model_probability": 0.55,
         "ev_pct": 5.0, "status": "won", "pnl": 80.0,
         "settled_at": "2026-12-21T00:00:00+00:00"},
        {"ledger_id": "t2", "match_key": "2026-12-21|C|D",
         "placed_at": "2026-12-20T06:00:00+00:00", "competition": "E0",
         "market": "1X2", "selection": "draw", "bookmaker": "Pinnacle",
         "odds": 3.4, "stake": 50.0, "model_probability": 0.31,
         "ev_pct": 5.4, "status": "pending", "pnl": 0.0, "settled_at": None},
    ]
    p = portfolio_from_db(_FakeDB(rows))
    assert len(p.transactions) == 2
    assert p.transactions[0].match_id == "2026-12-20|A|B"  # match_key restored
    assert p.transactions[1].status == "pending"
    # 10000 -100+180 (won) -50 (pending)
    assert p.balance == 10_030.00


# --------------------------------------------------------------------------- #
# CLI: placement
# --------------------------------------------------------------------------- #

def _fixtures_df(with_fixture=True):
    rows = {
        "date": pd.to_datetime(["2026-12-25"] + (["2026-12-26"] if with_fixture else [])),
        "home": ["Arsenal"] + (["Chelsea"] if with_fixture else []),
        "away": ["Fulham"] + (["Newcastle"] if with_fixture else []),
        "home_goals": [float("nan")] + ([float("nan")] if with_fixture else []),
        "away_goals": [float("nan")] + ([float("nan")] if with_fixture else []),
        "competition": ["E0"] + (["E0"] if with_fixture else []),
    }
    if not with_fixture:
        # only a PAST played match -> nothing upcoming
        return pd.DataFrame(
            {
                "date": pd.to_datetime(["2026-12-10"]),
                "home": ["Arsenal"],
                "away": ["Fulham"],
                "home_goals": [2.0],
                "away_goals": [0.0],
                "competition": ["E0"],
            }
        )
    return pd.DataFrame(rows)


def _pick(date="2026-12-25 00:00:00", home="Arsenal", away="Fulham", **over):
    pick = {
        "date": date, "competition": "E0", "home": home, "away": away,
        "market": "home", "bookmaker": "Bet365", "odds": 2.2,
        "model_probability": 0.5, "fair_odds": 2.0, "ev_pct": 10.0,
    }
    pick.update(over)
    return pick


class _FakeEnsemble:
    def predict(self, home, away):
        raise KeyError("not needed — find_value_bets is mocked")


@pytest.fixture(autouse=True)
def _offline_env(monkeypatch, tmp_path):
    for var in ("SUPABASE_URL", "SUPABASE_SERVICE_KEY", "SUPABASE_KEY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr("backend.main._load_matches", lambda: _fixtures_df())
    monkeypatch.setattr("backend.main._production_ensemble", lambda matches: _FakeEnsemble())
    monkeypatch.setattr(
        "backend.data.odds.find_value_bets",
        lambda *a, **k: [_pick()],
    )
    return tmp_path


def test_place_writes_ledger_file(_offline_env):
    from backend.main import cmd_portfolio_place

    rc = cmd_portfolio_place(args=type("A", (), {
        "days": 14, "min_ev": 1.0, "max_bets": 5, "limit": 50})())
    assert rc == 0

    with open(os.path.join(str(_offline_env), "portfolio.json")) as fh:
        data = json.load(fh)
    assert len(data["transactions"]) == 1
    tx = data["transactions"][0]
    assert tx["match_id"] == "2026-12-25|Arsenal|Fulham"
    assert tx["selection"] == "home"
    assert tx["stake"] == 208.33  # quarter-Kelly on 10k
    assert data["balance"] == pytest.approx(10_000 - 208.33, abs=0.01)


def test_place_skips_duplicate_match_same_day(_offline_env, monkeypatch):
    from backend.main import cmd_portfolio_place

    args = type("A", (), {"days": 14, "min_ev": 1.0, "max_bets": 5, "limit": 50})()
    assert cmd_portfolio_place(args=args) == 0
    # second run: same single pick -> duplicate suppressed
    assert cmd_portfolio_place(args=args) == 0
    with open(os.path.join(str(_offline_env), "portfolio.json")) as fh:
        data = json.load(fh)
    assert len(data["transactions"]) == 1


def test_place_respects_daily_cap(_offline_env, monkeypatch):
    from backend.main import cmd_portfolio_place

    picks = [
        _pick(date="2026-12-25 00:00:00", home="Arsenal", away="Fulham"),
        _pick(date="2026-12-26 00:00:00", home="Chelsea", away="Newcastle"),
    ]
    monkeypatch.setattr("backend.data.odds.find_value_bets", lambda *a, **k: picks)
    args = type("A", (), {"days": 14, "min_ev": 1.0, "max_bets": 1, "limit": 50})()
    assert cmd_portfolio_place(args=args) == 0
    with open(os.path.join(str(_offline_env), "portfolio.json")) as fh:
        data = json.load(fh)
    assert len(data["transactions"]) == 1  # cap enforced


def test_place_skips_when_no_fixtures(_offline_env, monkeypatch, capsys):
    from backend.main import cmd_portfolio_place

    monkeypatch.setattr("backend.main._load_matches", lambda: _fixtures_df(with_fixture=False))
    args = type("A", (), {"days": 14, "min_ev": 1.0, "max_bets": 5, "limit": 50})()
    assert cmd_portfolio_place(args=args) == 0
    assert "No upcoming fixtures" in capsys.readouterr().out
    assert not os.path.exists(os.path.join(str(_offline_env), "portfolio.json"))


def test_place_rejects_out_of_band_odds(_offline_env, monkeypatch):
    from backend.main import cmd_portfolio_place

    monkeypatch.setattr(
        "backend.data.odds.find_value_bets",
        lambda *a, **k: [_pick(odds=15.0), _pick(odds=1.05)],
    )
    args = type("A", (), {"days": 14, "min_ev": 1.0, "max_bets": 5, "limit": 50})()
    assert cmd_portfolio_place(args=args) == 0
    with open(os.path.join(str(_offline_env), "portfolio.json")) as fh:
        data = json.load(fh)
    assert data["transactions"] == []  # both rejected, nothing placed


# --------------------------------------------------------------------------- #
# CLI: settlement
# --------------------------------------------------------------------------- #

def _played_df():
    return pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-12-20", "2026-12-20", "2026-12-21"]),
            "home": ["Arsenal", "Chelsea", "Liverpool"],
            "away": ["Fulham", "Newcastle", "Everton"],
            "home_goals": [2, 0, 1],
            "away_goals": [0, 1, 1],
            "competition": ["E0", "E0", "E0"],
        }
    )


def _seed_ledger(path):
    p = Portfolio()
    p.place(match_id="2026-12-20|Arsenal|Fulham", competition="E0", market="1X2",
            selection="home", bookmaker="Bet365", odds=2.0, stake=100.0,
            model_probability=0.55, ev_pct=5.0)          # 2-0 -> WON
    p.place(match_id="2026-12-20|Chelsea|Newcastle", competition="E0", market="1X2",
            selection="home", bookmaker="Bet365", odds=1.8, stake=50.0,
            model_probability=0.60, ev_pct=8.0)          # 0-1 -> LOST
    p.place(match_id="2099-01-01|Ghost|Team", competition="E0", market="1X2",
            selection="draw", bookmaker="Bet365", odds=3.5, stake=20.0,
            model_probability=0.30, ev_pct=5.0)          # never played -> pending
    p.save(path)
    return p


def test_settle_resolves_won_lost_and_unresolved(_offline_env, capsys):
    from backend.main import cmd_portfolio_settle

    path = os.path.join(str(_offline_env), "portfolio.json")
    _seed_ledger(path)
    monkey_df = _played_df()

    from backend import main as cli
    original = cli._load_matches
    cli._load_matches = lambda: monkey_df
    try:
        rc = cmd_portfolio_settle(args=type("A", (), {})())
    finally:
        cli._load_matches = original

    assert rc == 0
    with open(path) as fh:
        data = json.load(fh)
    statuses = {t["match_id"]: t["status"] for t in data["transactions"]}
    assert statuses["2026-12-20|Arsenal|Fulham"] == "won"
    assert statuses["2026-12-20|Chelsea|Newcastle"] == "lost"
    assert statuses["2099-01-01|Ghost|Team"] == "pending"
    # 10000 -100 -50 -20 +100+100 (won) = 10030
    assert data["balance"] == pytest.approx(10_030.0, abs=0.01)


def test_settle_empty_ledger_returns_zero(_offline_env, capsys):
    from backend.main import cmd_portfolio_settle

    path = os.path.join(str(_offline_env), "portfolio.json")
    Portfolio().save(path)
    rc = cmd_portfolio_settle(args=type("A", (), {})())
    assert rc == 0
    assert "empty" in capsys.readouterr().out.lower()


def test_place_takes_future_rows_even_with_placeholder_scores(_offline_env, monkeypatch):
    """Source files may pre-fill scores on future dates — still bettable."""
    from backend.main import cmd_portfolio_place

    df = _fixtures_df()
    df["home_goals"] = [2.0, 1.0]  # future rows WITH placeholder scores
    df["away_goals"] = [1.0, 0.0]
    monkeypatch.setattr("backend.main._load_matches", lambda: df)
    args = type("A", (), {"days": 14, "min_ev": 1.0, "max_bets": 5, "limit": 50})()
    assert cmd_portfolio_place(args=args) == 0
    with open(os.path.join(str(_offline_env), "portfolio.json")) as fh:
        data = json.load(fh)
    assert len(data["transactions"]) == 1


def test_place_ignores_past_nan_rows(_offline_env, monkeypatch, capsys):
    """Stale/postponed rows dated in the past are never bet."""
    from backend.main import cmd_portfolio_place

    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-12-01"]),
            "home": ["Arsenal"],
            "away": ["Fulham"],
            "home_goals": [float("nan")],
            "away_goals": [float("nan")],
            "competition": ["E0"],
        }
    )
    monkeypatch.setattr("backend.main._load_matches", lambda: df)
    args = type("A", (), {"days": 14, "min_ev": 1.0, "max_bets": 5, "limit": 50})()
    assert cmd_portfolio_place(args=args) == 0
    assert "No upcoming fixtures" in capsys.readouterr().out


def test_settle_never_uses_future_placeholder_results(_offline_env, capsys):
    from backend.main import cmd_portfolio_settle

    path = os.path.join(str(_offline_env), "portfolio.json")
    p = Portfolio()
    p.place(match_id="2027-04-28|Arsenal|Villa", competition="E0", market="1X2",
            selection="home", bookmaker="Bet365", odds=2.0, stake=100.0,
            model_probability=0.55, ev_pct=5.0)
    p.save(path)

    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2027-04-28"]),
            "home": ["Arsenal"],
            "away": ["Villa"],
            "home_goals": [3],   # placeholder — must NOT settle
            "away_goals": [0],
            "competition": ["E0"],
        }
    )
    from backend import main as cli
    original = cli._load_matches
    cli._load_matches = lambda: df
    try:
        rc = cmd_portfolio_settle(args=type("A", (), {})())
    finally:
        cli._load_matches = original

    assert rc == 0
    with open(path) as fh:
        data = json.load(fh)
    assert data["transactions"][0]["status"] == "pending"  # still open
