"""
EdgeFootball AI
Module 03 — Probability utilities.

Converts score matrices into market probabilities and converts bookmaker
odds into implied probabilities.
"""

from __future__ import annotations

from typing import Dict, Sequence, Tuple


def double_chance(matrix: Sequence[Sequence[float]], market: str) -> float:
    """P for '1X', 'X2' or '12'."""
    home = draw = away = 0.0
    for i, row in enumerate(matrix):
        for j, p in enumerate(row):
            if i > j:
                home += p
            elif i == j:
                draw += p
            else:
                away += p
    if market == "1X":
        return home + draw
    if market == "X2":
        return draw + away
    if market == "12":
        return home + away
    raise ValueError(f"Unknown double chance market: {market}")


def draw_no_bet(matrix: Sequence[Sequence[float]], side: str) -> float:
    """Draw-no-bet probability for 'home' or 'away' (draw removed, renormalised)."""
    home = draw = away = 0.0
    for i, row in enumerate(matrix):
        for j, p in enumerate(row):
            if i > j:
                home += p
            elif i == j:
                draw += p
            else:
                away += p
    if side == "home":
        keep = home
    elif side == "away":
        keep = away
    else:
        raise ValueError(f"Unknown side: {side}")
    total = home + away
    return keep / total if total > 0 else 0.0


def over_under(matrix: Sequence[Sequence[float]], line: float) -> float:
    """P(total goals > line)."""
    over = 0.0
    for i, row in enumerate(matrix):
        for j, p in enumerate(row):
            if i + j > line:
                over += p
    return over


def under(matrix: Sequence[Sequence[float]], line: float) -> float:
    return 1.0 - over_under(matrix, line)


def both_teams_to_score(matrix: Sequence[Sequence[float]]) -> float:
    both = 0.0
    for i, row in enumerate(matrix):
        for j, p in enumerate(row):
            if i >= 1 and j >= 1:
                both += p
    return both


def clean_sheet(matrix: Sequence[Sequence[float]], side: str) -> float:
    prob = 0.0
    for i, row in enumerate(matrix):
        for j, p in enumerate(row):
            conceded = j if side == "home" else i
            if conceded == 0:
                prob += p
    return prob


def implied_probabilities(odds: Dict[str, float]) -> Dict[str, float]:
    """Convert decimal odds to raw implied probabilities."""
    return {k: (1.0 / v if v and v > 0 else 0.0) for k, v in odds.items()}


def outcome_matrix_summary(matrix: Sequence[Sequence[float]]) -> Dict[str, float]:
    home = draw = away = 0.0
    for i, row in enumerate(matrix):
        for j, p in enumerate(row):
            if i > j:
                home += p
            elif i == j:
                draw += p
            else:
                away += p
    return {"home": home, "draw": draw, "away": away}
