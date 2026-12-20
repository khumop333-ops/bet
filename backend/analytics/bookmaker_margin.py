"""
EdgeFootball AI
Module 05 — Bookmaker margin and market consensus.

The overround (margin) is how much the implied probabilities of all
outcomes exceed 100%. Lower-margin books (e.g. Pinnacle) act as the
market benchmark.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Tuple


def implied_probabilities(odds: Dict[str, float]) -> Dict[str, float]:
    return {k: (1.0 / v if v and v > 0 else 0.0) for k, v in odds.items()}


def overround(odds: Dict[str, float]) -> float:
    """
    Sum of implied probabilities minus 1.

    Example: 1.75 / 3.40 / 4.75 -> 0.5714 + 0.2941 + 0.2105 = 1.0760 -> 7.60%
    """
    return sum(implied_probabilities(odds).values()) - 1.0


def margin_pct(odds: Dict[str, float]) -> float:
    return overround(odds) * 100.0


def normalise(implied: Dict[str, float]) -> Dict[str, float]:
    """Proportional (power) removal of margin so probabilities sum to 1."""
    total = sum(implied.values())
    if total <= 0:
        raise ValueError("Implied probabilities must sum to a positive value.")
    return {k: v / total for k, v in implied.items()}


def devig(odds: Dict[str, float]) -> Dict[str, float]:
    """Remove margin from a set of decimal odds, returning fair probabilities."""
    return normalise(implied_probabilities(odds))


def consensus_probabilities(price_sets: Iterable[Dict[str, float]]) -> Dict[str, float]:
    """
    Market consensus: average the de-vigged probabilities of several books.

    price_sets: e.g. [{'home': 1.75, 'draw': 3.6, 'away': 4.8}, ...]
    """
    price_sets = list(price_sets)
    if not price_sets:
        raise ValueError("No price sets provided.")

    keys = set()
    for prices in price_sets:
        keys.update(prices)

    summed: Dict[str, float] = {k: 0.0 for k in keys}
    counted: Dict[str, int] = {k: 0 for k in keys}
    for prices in price_sets:
        devigged = devig(prices)
        for k, v in devigged.items():
            summed[k] += v
            counted[k] += 1

    return {k: (summed[k] / counted[k] if counted[k] else 0.0) for k in keys}


def best_price(price_sets: Dict[str, Dict[str, float]]) -> Dict[str, Tuple[str, float]]:
    """
    Best available decimal price per outcome.

    price_sets: {bookmaker: {'home': 1.75, 'draw': 3.6, 'away': 4.8}, ...}
    Returns {outcome: (bookmaker, odds)}.
    """
    if not price_sets:
        raise ValueError("No bookmaker prices provided.")
    outcomes = set()
    for prices in price_sets.values():
        outcomes.update(prices)

    best: Dict[str, Tuple[str, float]] = {}
    for outcome in outcomes:
        best_book = None
        best_odds = 0.0
        for book, prices in price_sets.items():
            value = prices.get(outcome)
            if value is not None and value > best_odds:
                best_odds = value
                best_book = book
        if best_book is not None:
            best[outcome] = (best_book, best_odds)
    return best


def compare_books(price_sets: Dict[str, Dict[str, float]]) -> List[Dict[str, object]]:
    """Per-bookmaker margin table, sorted from tightest to loosest."""
    rows: List[Dict[str, object]] = []
    for book, prices in price_sets.items():
        rows.append(
            {
                "bookmaker": book,
                "odds": dict(prices),
                "margin_pct": round(margin_pct(prices), 3),
                "implied": {k: round(v, 4) for k, v in implied_probabilities(prices).items()},
            }
        )
    rows.sort(key=lambda r: float(r["margin_pct"]))
    return rows
