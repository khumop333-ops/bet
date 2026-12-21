"""
EdgeFootball AI
Module 05 — Expected value and stake sizing.

EV% = (model_probability x decimal_odds - 1) x 100

Example (from the project specification), model probability 55%:
    odds 1.75 -> -3.75%     odds 1.90 -> +4.50%
    odds 1.80 -> -1.00%     odds 1.95 -> +7.25%
    odds 1.85 -> +1.75%
"""

from __future__ import annotations

from typing import Dict, List, Optional


def ev_pct(probability: float, odds: float) -> float:
    """Expected value in percent for a one-unit stake."""
    if not 0.0 <= probability <= 1.0:
        raise ValueError("Probability must be between 0 and 1.")
    if odds <= 1.0:
        raise ValueError("Decimal odds must be greater than 1.0.")
    return (probability * odds - 1.0) * 100.0


def ev_units(probability: float, odds: float, stake: float = 1.0) -> float:
    """Expected profit in units for the given stake."""
    if stake <= 0:
        raise ValueError("Stake must be positive.")
    return ev_pct(probability, odds) / 100.0 * stake


def kelly_fraction(probability: float, odds: float, kelly_multiplier: float = 1.0) -> float:
    """
    Full or fractional Kelly stake as a fraction of bankroll.

    f* = (p * b - q) / b   where b = odds - 1, q = 1 - p
    Returns 0.0 when the edge is negative.
    """
    if not 0.0 <= probability <= 1.0:
        raise ValueError("Probability must be between 0 and 1.")
    if odds <= 1.0:
        raise ValueError("Decimal odds must be greater than 1.0.")
    if kelly_multiplier <= 0:
        raise ValueError("Kelly multiplier must be positive.")

    b = odds - 1.0
    q = 1.0 - probability
    full = (probability * b - q) / b
    return max(full, 0.0) * kelly_multiplier


def edge_pct(probability: float, odds: float) -> float:
    """Model probability minus the bookmaker's implied probability, in percent."""
    if odds <= 1.0:
        raise ValueError("Decimal odds must be greater than 1.0.")
    implied = 1.0 / odds
    return (probability - implied) * 100.0


def evaluate_price(
    market: str,
    probability: float,
    odds: float,
    bookmaker: str = "",
    min_ev_pct: float = 0.0,
) -> Optional[Dict[str, object]]:
    """Return a price evaluation dict when EV clears the threshold, else None."""
    value = ev_pct(probability, odds)
    if value < min_ev_pct:
        return None
    return {
        "market": market,
        "bookmaker": bookmaker,
        "odds": odds,
        "model_probability": round(probability, 4),
        "ev_pct": round(value, 2),
        "edge_pct": round(edge_pct(probability, odds), 2),
        "kelly_fraction": round(kelly_fraction(probability, odds), 4),
    }


def scan_value_bets(
    selections: List[Dict[str, object]],
    min_ev_pct: float = 0.0,
) -> List[Dict[str, object]]:
    """
    Filter a list of candidate prices.

    Each candidate needs: market, probability, odds; optional: bookmaker.
    """
    results: List[Dict[str, object]] = []
    for sel in selections:
        evaluated = evaluate_price(
            market=str(sel.get("market", "")),
            probability=float(sel["probability"]),
            odds=float(sel["odds"]),
            bookmaker=str(sel.get("bookmaker", "")),
            min_ev_pct=min_ev_pct,
        )
        if evaluated is not None:
            results.append(evaluated)
    results.sort(key=lambda r: float(r["ev_pct"]), reverse=True)
    return results
