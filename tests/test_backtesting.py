"""Backtesting and paper-portfolio tests."""

import os

import pytest

from backend.analytics.backtesting import (
    Selection,
    calibration_error,
    evaluate,
    settle_btts,
    settle_selection,
    settle_total,
)
from backend.analytics.portfolio import Portfolio


def _selection(match_id, market, odds, probability, outcome=None, stake=1.0):
    sel = Selection(match_id=match_id, market=market, odds=odds, probability=probability, stake=stake)
    if outcome:
        sel.outcome = outcome
    return sel


# --------------------------------------------------------------------------- #
# Settlement helpers
# --------------------------------------------------------------------------- #

def test_settle_1x2():
    sel = Selection(match_id="m1", market="home", odds=2.0, probability=0.55)
    settle_selection(sel, 2, 1, side="home")
    assert sel.outcome == "win"
    settle_selection(sel, 1, 2, side="home")
    assert sel.outcome == "loss"


def test_settle_total():
    sel = Selection(match_id="m1", market="over_2.5", odds=1.9, probability=0.55)
    settle_total(sel, 2, 1, line=2.5, direction="over")  # 3 goals
    assert sel.outcome == "win"
    settle_total(sel, 1, 1, line=2.5, direction="over")  # 2 goals
    assert sel.outcome == "loss"


def test_settle_btts():
    sel = Selection(match_id="m1", market="btts", odds=1.8, probability=0.5, meta={"btts": True})
    settle_btts(sel, 1, 1)
    assert sel.outcome == "win"
    settle_btts(sel, 2, 0)
    assert sel.outcome == "loss"


# --------------------------------------------------------------------------- #
# Report maths — hand-computed example
# --------------------------------------------------------------------------- #

def test_report_hand_computed_roi_and_drawdown():
    """
    4 flat-stake selections of 100 at odds 2.0 (bankroll 1000):
      win, loss, win, loss  -> equity 1000 -> 1100 -> 1000 -> 1100 -> 1000.
    ROI = 0/400 = 0%. Max drawdown = 100/1100 ≈ 9.09%.
    """
    selections = [
        _selection("1", "home", 2.0, 0.55, outcome="win", stake=100),
        _selection("2", "home", 2.0, 0.55, outcome="loss", stake=100),
        _selection("3", "home", 2.0, 0.55, outcome="win", stake=100),
        _selection("4", "home", 2.0, 0.55, outcome="loss", stake=100),
    ]
    report = evaluate(selections, starting_bankroll=1000)
    assert report.settled == 4
    assert report.wins == 2 and report.losses == 2
    assert report.profit == pytest.approx(0.0)
    assert report.roi_pct == pytest.approx(0.0)
    assert report.max_drawdown_pct == pytest.approx(100 / 1100 * 100, abs=0.1)
    assert report.equity_curve[0] == 1000
    assert report.equity_curve[-1] == 1000


def test_report_positive_roi():
    selections = [
        _selection("1", "home", 3.0, 0.4, outcome="win"),
        _selection("2", "home", 3.0, 0.4, outcome="loss"),
    ]
    report = evaluate(selections, starting_bankroll=1000)
    # +2 -1 = +1 profit on 2 staked -> 50% ROI
    assert report.profit == pytest.approx(1.0)
    assert report.roi_pct == pytest.approx(50.0)


def test_pending_selections_excluded():
    selections = [
        _selection("1", "home", 2.0, 0.5, outcome="win"),
        _selection("2", "home", 2.0, 0.5),  # pending
    ]
    report = evaluate(selections)
    assert report.settled == 1
    assert report.pending == 1


def test_log_loss_and_brier_perfect_prediction_near_zero():
    selections = [
        _selection(f"{i}", "home", 2.0, 0.99 if i else 0.01, outcome="win")
        for i in range(1, 6)
    ]
    report = evaluate(selections)
    assert report.log_loss < 0.1
    assert report.brier_score < 0.01


def test_calibration_bins_populated():
    selections = [
        _selection("1", "home", 2.0, 0.25, outcome="loss"),
        _selection("2", "home", 2.0, 0.25, outcome="loss"),
        _selection("3", "home", 2.0, 0.75, outcome="win"),
        _selection("4", "home", 2.0, 0.75, outcome="win"),
    ]
    report = evaluate(selections, n_calibration_bins=4)
    assert report.calibration
    assert all(0 <= b["observed_frequency"] <= 1 for b in report.calibration)
    assert calibration_error(report) < 0.3


# --------------------------------------------------------------------------- #
# Paper portfolio
# --------------------------------------------------------------------------- #

def test_portfolio_full_lifecycle(tmp_path):
    path = os.path.join(tmp_path, "portfolio.json")
    portfolio = Portfolio()

    tx = portfolio.place(
        match_id="m1", competition="E0", market="home", selection="home",
        bookmaker="Pinnacle", odds=2.0, stake=100,
        model_probability=0.55, ev_pct=10.0,
    )
    assert portfolio.balance == 9900.0
    assert len(portfolio.pending) == 1

    portfolio.settle(tx.id, won=True)
    # stake returned (100) + winnings (100) on top of the 9900 held during the bet
    assert portfolio.balance == 10100.0
    assert tx.pnl == 100.0

    portfolio.save(path)
    reloaded = Portfolio.load(path)
    assert reloaded.balance == pytest.approx(10100.0)
    assert len(reloaded.transactions) == 1


def test_portfolio_loss_and_summary():
    portfolio = Portfolio()
    tx = portfolio.place(
        match_id="m1", competition="E0", market="away", selection="away",
        bookmaker="Bet365", odds=2.5, stake=200,
        model_probability=0.45, ev_pct=12.5,
    )
    portfolio.settle(tx.id, won=False)
    summary = portfolio.summary()
    assert portfolio.balance == 9800.0
    assert summary["profit"] == -200.0
    assert summary["roi_pct"] == -100.0
    assert summary["losses"] == 1


def test_portfolio_rejects_overbalance_and_bad_odds():
    portfolio = Portfolio()
    with pytest.raises(ValueError):
        portfolio.place("m", "E0", "home", "home", "B", 0.9, 10, 0.5, 0.0)
    with pytest.raises(ValueError):
        portfolio.place("m", "E0", "home", "home", "B", 2.0, 999999, 0.5, 0.0)


def test_portfolio_drawdown():
    portfolio = Portfolio()
    w = portfolio.place("m1", "E0", "home", "home", "B", 2.0, 500, 0.55, 10.0)
    portfolio.settle(w.id, won=True)
    l = portfolio.place("m2", "E0", "home", "home", "B", 2.0, 500, 0.55, 10.0)
    portfolio.settle(l.id, won=False)
    # peak 10500, trough 10000 -> dd = 500/10500
    assert portfolio.max_drawdown_pct() == pytest.approx(500 / 10500 * 100, abs=0.05)
