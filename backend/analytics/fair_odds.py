"""
EdgeFootball AI
Module 04 — Fair odds.

Fair odds are the no-margin prices implied by model probabilities (or by
a de-vigged market consensus).
"""

from __future__ import annotations

from typing import Dict

from .bookmaker_margin import normalise


def fair_odds(probability: float) -> float:
    """Convert a model probability into a fair decimal price."""
    if not 0.0 < probability <= 1.0:
        raise ValueError("Probability must be in (0, 1].")
    return 1.0 / probability


def fair_odds_map(probabilities: Dict[str, float]) -> Dict[str, float]:
    return {k: fair_odds(v) for k, v in probabilities.items()}


def devigged_fair_odds(implied: Dict[str, float]) -> Dict[str, float]:
    """
    Remove the bookmaker margin from raw implied probabilities and
    return fair odds for each outcome.

    implied: raw probabilities such as {'home': 0.5714, 'draw': 0.2941, 'away': 0.2105}
    """
    normalised = normalise(implied)
    return {k: (1.0 / v if v > 0 else float("inf")) for k, v in normalised.items()}


def probability_to_odds(probabilities: Dict[str, float]) -> Dict[str, float]:
    return fair_odds_map(probabilities)
