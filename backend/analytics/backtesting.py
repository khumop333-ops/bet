"""
EdgeFootball AI
Module 08 — Evaluation engine.

Backtests model selections against settled results:
  * flat-stake ROI and profit
  * log loss and Brier score (forecast quality)
  * probability calibration bins
  * equity curve and maximum drawdown
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence


@dataclass
class Selection:
    """One model selection on one market."""

    match_id: str
    market: str            # e.g. 'home', 'over_2.5', 'btts'
    odds: float            # decimal odds taken (or available at settlement)
    probability: float     # model probability
    outcome: Optional[str] = None  # 'win' | 'loss' | 'void' | None (pending)
    stake: float = 1.0
    meta: Dict[str, object] = field(default_factory=dict)

    def settled(self) -> bool:
        return self.outcome in {"win", "loss", "void"}

    def pnl(self) -> float:
        if self.outcome == "win":
            return self.stake * (self.odds - 1.0)
        if self.outcome == "loss":
            return -self.stake
        return 0.0


@dataclass
class BacktestReport:
    selections: int = 0
    settled: int = 0
    pending: int = 0
    wins: int = 0
    losses: int = 0
    voids: int = 0
    staked: float = 0.0
    profit: float = 0.0
    roi_pct: float = 0.0
    log_loss: float = 0.0
    brier_score: float = 0.0
    max_drawdown_pct: float = 0.0
    equity_curve: List[float] = field(default_factory=list)
    calibration: List[Dict[str, float]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "selections": self.selections,
            "settled": self.settled,
            "pending": self.pending,
            "wins": self.wins,
            "losses": self.losses,
            "voids": self.voids,
            "staked": round(self.staked, 2),
            "profit": round(self.profit, 2),
            "roi_pct": round(self.roi_pct, 2),
            "log_loss": round(self.log_loss, 4),
            "brier_score": round(self.brier_score, 4),
            "max_drawdown_pct": round(self.max_drawdown_pct, 2),
            "equity_curve": [round(x, 2) for x in self.equity_curve],
            "calibration": self.calibration,
        }


def settle_selection(selection: Selection, result_home: int, result_away: int, side: str = "home") -> Selection:
    """
    Settle a 1X2 selection from a final score.

    `side` is the outcome the selection backed: 'home' | 'draw' | 'away'.
    For totals/BTTS use `settle_total` / `settle_btts`.
    """
    if result_home > result_away:
        actual = "home"
    elif result_home < result_away:
        actual = "away"
    else:
        actual = "draw"
    selection.outcome = "win" if side == actual else "loss"
    return selection


def settle_total(selection: Selection, result_home: int, result_away: int, line: float, direction: str = "over") -> Selection:
    total = result_home + result_away
    hit = total > line if direction == "over" else total < line
    selection.outcome = "win" if hit else "loss"
    return selection


def settle_btts(selection: Selection, result_home: int, result_away: int) -> Selection:
    both = result_home > 0 and result_away > 0
    want = selection.meta.get("btts", True)
    selection.outcome = "win" if bool(both) == bool(want) else "loss"
    return selection


def _binary_outcome(selection: Selection) -> Optional[float]:
    if selection.outcome == "win":
        return 1.0
    if selection.outcome == "loss":
        return 0.0
    return None


def evaluate(
    selections: Sequence[Selection],
    starting_bankroll: float = 10_000.0,
    n_calibration_bins: int = 10,
) -> BacktestReport:
    """Produce the full backtest report for a set of (already settled) selections."""
    report = BacktestReport(selections=len(selections))

    equity = starting_bankroll
    peak = starting_bankroll
    max_dd = 0.0
    curve: List[float] = [equity]

    log_loss_sum = 0.0
    brier_sum = 0.0
    scored = 0

    bin_probs: List[List[float]] = [[] for _ in range(n_calibration_bins)]
    bin_outcomes: List[List[float]] = [[] for _ in range(n_calibration_bins)]

    for sel in selections:
        if not sel.settled():
            report.pending += 1
            continue

        report.settled += 1
        if sel.outcome == "win":
            report.wins += 1
        elif sel.outcome == "loss":
            report.losses += 1
        else:
            report.voids += 1

        if sel.outcome == "void":
            curve.append(equity)
            continue

        report.staked += sel.stake
        pnl = sel.pnl()
        report.profit += pnl
        equity += pnl
        peak = max(peak, equity)
        if peak > 0:
            dd = (peak - equity) / peak
            max_dd = max(max_dd, dd)
        curve.append(equity)

        actual = _binary_outcome(sel)
        p = min(max(sel.probability, 1e-6), 1 - 1e-6)
        if actual is not None:
            log_loss_sum += -(actual * math.log(p) + (1 - actual) * math.log(1 - p))
            brier_sum += (p - actual) ** 2
            scored += 1
            idx = min(int(p * n_calibration_bins), n_calibration_bins - 1)
            bin_probs[idx].append(p)
            bin_outcomes[idx].append(actual)

    if report.staked > 0:
        report.roi_pct = report.profit / report.staked * 100.0
    if scored > 0:
        report.log_loss = log_loss_sum / scored
        report.brier_score = brier_sum / scored
    report.max_drawdown_pct = max_dd * 100.0
    report.equity_curve = curve

    for i in range(n_calibration_bins):
        if bin_probs[i]:
            report.calibration.append(
                {
                    "bin_low": round(i / n_calibration_bins, 2),
                    "bin_high": round((i + 1) / n_calibration_bins, 2),
                    "mean_probability": round(sum(bin_probs[i]) / len(bin_probs[i]), 4),
                    "observed_frequency": round(sum(bin_outcomes[i]) / len(bin_outcomes[i]), 4),
                    "count": float(len(bin_probs[i])),
                }
            )
    return report


def calibration_error(report: BacktestReport) -> float:
    """Expected Calibration Error (ECE) across populated bins."""
    total = sum(b["count"] for b in report.calibration)
    if total == 0:
        return 0.0
    ece = 0.0
    for b in report.calibration:
        weight = b["count"] / total
        ece += weight * abs(b["mean_probability"] - b["observed_frequency"])
    return ece
