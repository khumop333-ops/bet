"""
EdgeFootball AI
Module 02/03/04 — Strength Engine + Poisson probability model.

Classic independent-Poisson approach:

    expected_home_goals = league_home_avg * attack_home * defence_away
    expected_away_goals = league_away_avg * attack_away * defence_home

Team strengths are goals-scored/conceded ratios relative to league
averages, shrunk toward 1.0 for small samples.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .. import config
from .types import Prediction, build_market_probs


# --------------------------------------------------------------------------- #
# Score distribution helpers
# --------------------------------------------------------------------------- #

def poisson_pmf(k: int, lam: float) -> float:
    """P(X = k) for a Poisson variable with mean `lam`."""
    if k < 0:
        return 0.0
    if lam <= 0:
        return 1.0 if k == 0 else 0.0
    return math.exp(-lam) * (lam ** k) / math.factorial(k)


def score_matrix(home_lambda: float, away_lambda: float, max_goals: int = config.POISSON_MAX_GOALS) -> List[List[float]]:
    """
    Joint score matrix matrix[i][j] = P(home=i, away=j),
    truncated at `max_goals` goals per side (renormalised).
    """
    home_probs = [poisson_pmf(i, home_lambda) for i in range(max_goals + 1)]
    away_probs = [poisson_pmf(j, away_lambda) for j in range(max_goals + 1)]
    matrix = [[hp * ap for ap in away_probs] for hp in home_probs]

    total = sum(sum(row) for row in matrix)
    if total > 0:
        matrix = [[cell / total for cell in row] for row in matrix]
    return matrix


def outcome_probabilities(matrix: Sequence[Sequence[float]]) -> Tuple[float, float, float]:
    """(home win, draw, away win) probabilities from a score matrix."""
    home = draw = away = 0.0
    n = min(len(matrix), len(matrix[0]) if matrix else 0)
    for i in range(len(matrix)):
        for j in range(len(matrix[i])):
            p = matrix[i][j]
            if i > j:
                home += p
            elif i == j:
                draw += p
            else:
                away += p
    return home, draw, away


def over_under_probability(matrix: Sequence[Sequence[float]], line: float) -> float:
    """P(total goals > line), e.g. line=2.5 for the classic over/under market."""
    over = 0.0
    for i in range(len(matrix)):
        for j in range(len(matrix[i])):
            if i + j > line:
                over += matrix[i][j]
    return over


def btts_probability(matrix: Sequence[Sequence[float]]) -> float:
    """P(both teams score)."""
    both = 0.0
    for i in range(1, len(matrix)):
        for j in range(1, len(matrix[i])):
            both += matrix[i][j]
    return both


def clean_sheet_probability(matrix: Sequence[Sequence[float]], side: str) -> float:
    """P(keep a clean sheet) for 'home' or 'away'."""
    prob = 0.0
    for i in range(len(matrix)):
        for j in range(len(matrix[i])):
            conceded = j if side == "home" else i
            if conceded == 0:
                prob += matrix[i][j]
    return prob


# --------------------------------------------------------------------------- #
# Strength engine
# --------------------------------------------------------------------------- #

@dataclass
class LeagueStrengths:
    """Attack/defence strengths for every team in one competition."""

    home_avg_goals: float
    away_avg_goals: float
    attack_home: Dict[str, float] = field(default_factory=dict)
    defence_home: Dict[str, float] = field(default_factory=dict)
    attack_away: Dict[str, float] = field(default_factory=dict)
    defence_away: Dict[str, float] = field(default_factory=dict)
    samples: Dict[str, int] = field(default_factory=dict)

    def teams(self) -> List[str]:
        return sorted(set(self.attack_home) | set(self.attack_away))


def _shrink(raw: float, n: int, shrinkage: float) -> float:
    """Pull a ratio toward 1.0 based on sample size."""
    if n <= 0:
        return 1.0
    return (n * raw + shrinkage * 1.0) / (n + shrinkage)


def compute_strengths(
    matches: Iterable[dict],
    shrinkage: float = config.POISSON_SHRINKAGE,
) -> LeagueStrengths:
    """
    Compute per-team attack/defence strengths from historical matches.

    Each match is a dict with keys:
        home, away, home_goals, away_goals
    """
    scored_home: Dict[str, List[int]] = {}
    conceded_home: Dict[str, List[int]] = {}
    scored_away: Dict[str, List[int]] = {}
    conceded_away: Dict[str, List[int]] = {}

    total_home_goals = 0
    total_away_goals = 0
    home_matches = 0
    away_matches = 0

    for m in matches:
        h, a = m["home"], m["away"]
        hg, ag = int(m["home_goals"]), int(m["away_goals"])

        scored_home.setdefault(h, []).append(hg)
        conceded_home.setdefault(h, []).append(ag)
        scored_away.setdefault(a, []).append(ag)
        conceded_away.setdefault(a, []).append(hg)

        total_home_goals += hg
        total_away_goals += ag
        home_matches += 1
        away_matches += 1

    if home_matches == 0:
        raise ValueError("No matches provided to compute_strengths.")

    # Floor the league averages so degenerate inputs (e.g. a short sample in
    # which no away side scored) cannot divide by zero.
    league_home_avg = max(total_home_goals / home_matches, 0.1)
    league_away_avg = max(total_away_goals / away_matches, 0.1)

    strengths = LeagueStrengths(home_avg_goals=league_home_avg, away_avg_goals=league_away_avg)

    teams = set(scored_home) | set(scored_away) | set(conceded_home) | set(conceded_away)
    for team in teams:
        sh = scored_home.get(team, [])
        ch = conceded_home.get(team, [])
        sa = scored_away.get(team, [])
        ca = conceded_away.get(team, [])

        raw_ah = (sum(sh) / len(sh) / league_home_avg) if sh else 1.0
        raw_dh = (sum(ch) / len(ch) / league_home_avg) if ch else 1.0
        raw_aa = (sum(sa) / len(sa) / league_away_avg) if sa else 1.0
        raw_da = (sum(ca) / len(ca) / league_away_avg) if ca else 1.0

        strengths.attack_home[team] = _shrink(raw_ah, len(sh), shrinkage)
        strengths.defence_home[team] = _shrink(raw_dh, len(ch), shrinkage)
        strengths.attack_away[team] = _shrink(raw_aa, len(sa), shrinkage)
        strengths.defence_away[team] = _shrink(raw_da, len(ca), shrinkage)
        strengths.samples[team] = len(sh) + len(sa)

    return strengths


# --------------------------------------------------------------------------- #
# Poisson model
# --------------------------------------------------------------------------- #

class PoissonModel:
    """Independent-Poisson match model built on league strengths."""

    name = "poisson"

    def __init__(self, strengths: LeagueStrengths):
        self.strengths = strengths

    @classmethod
    def from_matches(cls, matches: Iterable[dict], shrinkage: float = config.POISSON_SHRINKAGE) -> "PoissonModel":
        return cls(compute_strengths(matches, shrinkage=shrinkage))

    def expected_goals(self, home: str, away: str) -> Tuple[float, float]:
        s = self.strengths
        unknown = [t for t in (home, away) if t not in s.attack_home and t not in s.attack_away]
        if unknown:
            raise KeyError(f"Unknown team(s): {', '.join(unknown)}")

        attack_home = s.attack_home.get(home, 1.0)
        defence_home = s.defence_home.get(home, 1.0)
        attack_away = s.attack_away.get(away, 1.0)
        defence_away = s.defence_away.get(away, 1.0)

        home_lambda = s.home_avg_goals * attack_home * defence_away
        away_lambda = s.away_avg_goals * attack_away * defence_home

        # Keep lambdas in a sane range even with extreme inputs
        home_lambda = min(max(home_lambda, 0.05), 6.0)
        away_lambda = min(max(away_lambda, 0.05), 6.0)
        return home_lambda, away_lambda

    def predict(self, home: str, away: str) -> Prediction:
        home_lambda, away_lambda = self.expected_goals(home, away)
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
        )
