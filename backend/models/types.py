"""
EdgeFootball AI — shared model types.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Prediction:
    """A full market prediction for a single fixture."""

    home: str
    away: str
    home_lambda: float
    away_lambda: float

    # 1X2 probabilities
    prob_home: float
    prob_draw: float
    prob_away: float

    # Additional markets keyed by market name, e.g. "over_2.5", "btts"
    market_probs: Dict[str, float] = field(default_factory=dict)

    model: str = "unknown"
    meta: Dict[str, object] = field(default_factory=dict)

    @property
    def probs_1x2(self) -> Dict[str, float]:
        return {"home": self.prob_home, "draw": self.prob_draw, "away": self.prob_away}

    @property
    def fair_odds_1x2(self) -> Dict[str, float]:
        return {
            market: (1.0 / p if p > 0 else float("inf"))
            for market, p in self.probs_1x2.items()
        }

    def to_dict(self) -> Dict[str, object]:
        return {
            "home": self.home,
            "away": self.away,
            "model": self.model,
            "home_lambda": round(self.home_lambda, 4),
            "away_lambda": round(self.away_lambda, 4),
            "prob_home": round(self.prob_home, 4),
            "prob_draw": round(self.prob_draw, 4),
            "prob_away": round(self.prob_away, 4),
            "market_probs": {k: round(v, 4) for k, v in sorted(self.market_probs.items())},
            "meta": self.meta,
        }


def build_market_probs(home_lambda: float, away_lambda: float, matrix: List[List[float]]) -> Dict[str, float]:
    """Derive the full supported market set from a score matrix."""
    from ..analytics import probabilities as prob_engine

    return {
        "double_chance_1X": prob_engine.double_chance(matrix, "1X"),
        "double_chance_X2": prob_engine.double_chance(matrix, "X2"),
        "double_chance_12": prob_engine.double_chance(matrix, "12"),
        "draw_no_bet_home": prob_engine.draw_no_bet(matrix, "home"),
        "draw_no_bet_away": prob_engine.draw_no_bet(matrix, "away"),
        "over_0.5": prob_engine.over_under(matrix, 0.5),
        "over_1.5": prob_engine.over_under(matrix, 1.5),
        "over_2.5": prob_engine.over_under(matrix, 2.5),
        "over_3.5": prob_engine.over_under(matrix, 3.5),
        "over_4.5": prob_engine.over_under(matrix, 4.5),
        "over_5.5": prob_engine.over_under(matrix, 5.5),
        "btts": prob_engine.both_teams_to_score(matrix),
        "home_clean_sheet": prob_engine.clean_sheet(matrix, "home"),
        "away_clean_sheet": prob_engine.clean_sheet(matrix, "away"),
    }
