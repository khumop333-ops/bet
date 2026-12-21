"""
EdgeFootball AI
Module — Elo rating engine.

Ratings update after every result with a K-factor scaled by goal
differential. Match win expectancy follows the classic Elo logistic curve;
for full market probabilities the expectancy is bridged into a Poisson
score matrix (so 1X2, totals and BTTS all come from one rating pair).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Iterable, List, Optional, Tuple

from .. import config
from .poisson import score_matrix, outcome_probabilities
from .types import Prediction, build_market_probs


def win_expectancy(rating_a: float, rating_b: float, home_advantage: float = 0.0) -> float:
    """P(team A beats team B) on the Elo scale (no draw component)."""
    diff = rating_a + home_advantage - rating_b
    return 1.0 / (1.0 + 10 ** (-diff / 400.0))


def goal_difference_multiplier(goal_diff: int) -> float:
    """Damped update size for blowout results (Elo World Football model)."""
    gd = abs(goal_diff)
    if gd <= 1:
        return 1.0
    return math.log(gd + 1) * (2.2 / (0.05 * gd + 2.2))


@dataclass
class EloModel:
    ratings: Dict[str, float] = field(default_factory=dict)
    k_factor: float = config.ELO_K_FACTOR
    home_advantage: float = config.ELO_HOME_ADVANTAGE
    base_rating: float = config.ELO_BASE_RATING
    expected_total_goals: float = config.ELO_EXPECTED_TOTAL_GOALS
    goal_diff_scaling: bool = config.ELO_GOAL_DIFF_SCALING

    name = "elo"

    # ------------------------------------------------------------------ #

    def rating(self, team: str) -> float:
        return self.ratings.get(team, self.base_rating)

    def expected_score(self, home: str, away: str) -> float:
        """Expected score for the home team (1 = certain win, 0 = certain loss)."""
        return win_expectancy(self.rating(home), self.rating(away), self.home_advantage)

    def win_probability(self, home: str, away: str) -> float:
        return self.expected_score(home, away)

    # ------------------------------------------------------------------ #

    def update(self, home: str, away: str, home_goals: int, away_goals: int) -> Dict[str, float]:
        """Apply one result to the ratings. Returns the deltas."""
        exp_home = self.expected_score(home, away)
        if home_goals > away_goals:
            actual = 1.0
        elif home_goals == away_goals:
            actual = 0.5
        else:
            actual = 0.0

        gd_mult = goal_difference_multiplier(home_goals - away_goals) if self.goal_diff_scaling else 1.0
        delta = self.k_factor * gd_mult * (actual - exp_home)

        self.ratings[home] = self.rating(home) + delta
        self.ratings[away] = self.rating(away) - delta
        return {home: delta, away: -delta}

    def fit(self, matches: Iterable[dict]) -> "EloModel":
        """Sequentially update ratings through a chronological match list."""
        ordered = sorted(matches, key=lambda r: r.get("date") or datetime.min)
        for m in ordered:
            self.update(m["home"], m["away"], int(m["home_goals"]), int(m["away_goals"]))
        return self

    # ------------------------------------------------------------------ #

    def lambdas(self, home: str, away: str) -> Tuple[float, float]:
        """Bridge Elo expectancy into expected goals for a Poisson matrix."""
        expectancy = self.expected_score(home, away)
        expectancy = min(max(expectancy, 0.02), 0.98)
        ratio = expectancy / (1.0 - expectancy)
        home_lambda = self.expected_total_goals * ratio / (1.0 + ratio)
        away_lambda = self.expected_total_goals - home_lambda
        return max(home_lambda, 0.05), max(away_lambda, 0.05)

    def predict(self, home: str, away: str) -> Prediction:
        home_lambda, away_lambda = self.lambdas(home, away)
        matrix = score_matrix(home_lambda, away_lambda)
        p_home, p_draw, p_away = outcome_probabilities(matrix)
        market_probs = build_market_probs(home_lambda, away_lambda, matrix)
        return Prediction(
            home=home,
            away=away,
            home_lambda=home_lambda,
            away_lambda=away_lambda,
            prob_home=p_home,
            prob_draw=p_draw,
            prob_away=p_away,
            market_probs=market_probs,
            model=self.name,
            meta={
                "elo_home": round(self.rating(home), 1),
                "elo_away": round(self.rating(away), 1),
                "expected_score_home": round(self.expected_score(home, away), 4),
            },
        )
