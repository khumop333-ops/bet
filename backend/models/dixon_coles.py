"""
EdgeFootball AI
Module — Dixon-Coles model (time-decayed Poisson with low-score correction).

Reference: Dixon & Coles (1997), "Modelling Association Football Scores and
Inefficiencies in the Football Betting Market", JRSS-C 46(2).

Key ideas implemented here:
  * exponential time decay so recent matches matter more (xi per day)
  * multiplicative updates for attack/defence/home-advantage parameters
    (weighted Poisson regression, no scipy required)
  * rho grid-searched on the exact Dixon-Coles log-likelihood
  * tau(x, y) correction for the 0-0, 1-0, 0-1, 1-1 score cells
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .. import config
from .poisson import score_matrix
from .types import Prediction, build_market_probs


# --------------------------------------------------------------------------- #
# Dixon-Coles tau correction
# --------------------------------------------------------------------------- #

def tau(x: int, y: int, lambda_x: float, lambda_y: float, rho: float) -> float:
    """Dixon-Coles adjustment factor for low-scoring scorelines."""
    if x == 0 and y == 0:
        return 1.0 - rho * lambda_x * lambda_y
    if x == 0 and y == 1:
        return 1.0 + rho * lambda_x
    if x == 1 and y == 0:
        return 1.0 + rho * lambda_y
    if x == 1 and y == 1:
        return 1.0 - rho
    return 1.0


def _poisson_logpmf(k: int, lam: float) -> float:
    if lam <= 0:
        return 0.0 if k == 0 else float("-inf")
    return k * math.log(lam) - lam - math.lgamma(k + 1)


# --------------------------------------------------------------------------- #
# Model
# --------------------------------------------------------------------------- #

@dataclass
class DixonColesModel:
    attack: Dict[str, float]
    defense: Dict[str, float]
    home_factor: float          # multiplicative home advantage (exp(gamma))
    base: float                 # base scoring scale (geometric mean of league avgs)
    rho: float
    xi: float
    teams: List[str] = field(default_factory=list)

    name = "dixon_coles"

    @property
    def home_advantage_log(self) -> float:
        return math.log(self.home_factor)

    def expected_goals(self, home: str, away: str) -> Tuple[float, float]:
        att_h = self.attack.get(home, 1.0)
        def_h = self.defense.get(home, 1.0)
        att_a = self.attack.get(away, 1.0)
        def_a = self.defense.get(away, 1.0)

        lambda_home = self.base * self.home_factor * att_h * def_a
        lambda_away = self.base * att_a * def_h

        lambda_home = min(max(lambda_home, 0.05), 6.0)
        lambda_away = min(max(lambda_away, 0.05), 6.0)
        return lambda_home, lambda_away

    def predict(self, home: str, away: str) -> Prediction:
        lambda_home, lambda_away = self.expected_goals(home, away)
        matrix = _dc_score_matrix(lambda_home, lambda_away, self.rho)

        p_home = p_draw = p_away = 0.0
        for i, row in enumerate(matrix):
            for j, p in enumerate(row):
                if i > j:
                    p_home += p
                elif i == j:
                    p_draw += p
                else:
                    p_away += p

        market_probs = build_market_probs(lambda_home, lambda_away, matrix)
        return Prediction(
            home=home,
            away=away,
            home_lambda=lambda_home,
            away_lambda=lambda_away,
            prob_home=p_home,
            prob_draw=p_draw,
            prob_away=p_away,
            market_probs=market_probs,
            model=self.name,
            meta={"rho": round(self.rho, 3), "xi": self.xi},
        )


def _dc_score_matrix(home_lambda: float, away_lambda: float, rho: float, max_goals: int = config.POISSON_MAX_GOALS) -> List[List[float]]:
    """Score matrix with the Dixon-Coles tau correction, renormalised."""
    matrix: List[List[float]] = []
    for i in range(max_goals + 1):
        row = []
        for j in range(max_goals + 1):
            p = math.exp(_poisson_logpmf(i, home_lambda) + _poisson_logpmf(j, away_lambda))
            p *= tau(i, j, home_lambda, away_lambda, rho)
            row.append(max(p, 0.0))
        matrix.append(row)

    total = sum(sum(r) for r in matrix)
    if total > 0:
        matrix = [[c / total for c in r] for r in matrix]
    return matrix


# --------------------------------------------------------------------------- #
# Fitting
# --------------------------------------------------------------------------- #

def _match_weight(match_date: Optional[datetime], reference: Optional[datetime], xi: float) -> float:
    if match_date is None or reference is None:
        return 1.0
    days = max((reference - match_date).days, 0)
    return math.exp(-xi * days)


def fit_dixon_coles(
    matches: Iterable[dict],
    xi: float = config.DIXON_COLES_XI,
    max_iter: int = config.DIXON_COLES_MAX_ITER,
    rho_min: float = config.DIXON_COLES_RHO_MIN,
    rho_max: float = config.DIXON_COLES_RHO_MAX,
    rho_step: float = config.DIXON_COLES_RHO_STEP,
) -> DixonColesModel:
    """
    Fit attack/defence/home-advantage/rho from historical matches.

    Each match dict needs: home, away, home_goals, away_goals.
    Optional: date (datetime) for time-decay weighting.
    """
    rows = []
    for m in matches:
        rows.append(
            {
                "home": m["home"],
                "away": m["away"],
                "hg": int(m["home_goals"]),
                "ag": int(m["away_goals"]),
                "date": m.get("date"),
            }
        )
    if not rows:
        raise ValueError("No matches provided to fit_dixon_coles.")

    dates = [r["date"] for r in rows if isinstance(r["date"], datetime)]
    reference = max(dates) if dates else None

    weights = [_match_weight(r["date"], reference, xi) for r in rows]

    teams = sorted({r["home"] for r in rows} | {r["away"] for r in rows})

    total_home = sum(w * r["hg"] for w, r in zip(weights, rows))
    total_away = sum(w * r["ag"] for w, r in zip(weights, rows))
    base = math.sqrt((total_home / sum(weights)) * (total_away / sum(weights)))
    if base <= 0:
        raise ValueError("Cannot fit model: zero total goals.")
    home_factor = (total_home / total_away) if total_away > 0 else 1.5

    attack = {t: 1.0 for t in teams}
    defense = {t: 1.0 for t in teams}

    # --- damped gradient ascent in log-parameter space ---------------------- #
    # Derivative of the weighted Poisson log-likelihood with respect to
    # log(att_i) is simply sum(w * (goals - lambda)) over the matches where i
    # is the scoring side; analogous for defence and the home factor. A small
    # step size + weak pull toward 1.0 keeps sparse leagues from oscillating
    # between equivalent (att, def) factorisations.
    eta = 0.20
    reg = 0.05
    step_cap = 0.40

    for _ in range(max_iter):
        grad_att = {t: 0.0 for t in teams}
        grad_def = {t: 0.0 for t in teams}
        grad_hf = 0.0

        for w, r in zip(weights, rows):
            h, a = r["home"], r["away"]
            lam_h = base * home_factor * attack[h] * defense[a]
            lam_a = base * attack[a] * defense[h]

            resid_h = w * (r["hg"] - lam_h)   # home side residual
            resid_a = w * (r["ag"] - lam_a)   # away side residual

            grad_att[h] += resid_h
            grad_att[a] += resid_a
            grad_def[a] += resid_h            # def_a scales lam_h
            grad_def[h] += resid_a            # def_h scales lam_a
            grad_hf += resid_h                # home factor scales lam_h only

        for t in teams:
            step_a = eta * (grad_att[t] - reg * math.log(attack[t]))
            step_d = eta * (grad_def[t] - reg * math.log(defense[t]))
            attack[t] *= math.exp(min(max(step_a, -step_cap), step_cap))
            defense[t] *= math.exp(min(max(step_d, -step_cap), step_cap))
            attack[t] = min(max(attack[t], 0.05), 20.0)
            defense[t] = min(max(defense[t], 0.05), 20.0)

        step_h = eta * grad_hf
        home_factor *= math.exp(min(max(step_h, -step_cap), step_cap))
        home_factor = min(max(home_factor, 0.5), 3.0)

        # keep scales identifiable: strengths average to 1.0
        mean_att = sum(attack.values()) / len(attack)
        mean_def = sum(defense.values()) / len(defense)
        if mean_att > 0 and mean_def > 0:
            for t in teams:
                attack[t] /= mean_att
                defense[t] /= mean_def
            home_factor *= mean_att * mean_def
            home_factor = min(max(home_factor, 0.5), 3.0)

    # --- rho grid search on the exact DC log-likelihood -------------------- #
    best_rho = 0.0
    best_ll = float("-inf")
    rho = rho_min
    while rho <= rho_max + 1e-12:
        ll = 0.0
        for w, r in zip(weights, rows):
            h, a = r["home"], r["away"]
            lam_h = base * home_factor * attack[h] * defense[a]
            lam_a = base * attack[a] * defense[h]
            t = tau(r["hg"], r["ag"], lam_h, lam_a, rho)
            if t <= 0:
                ll = float("-inf")
                break
            ll += w * (math.log(t) + _poisson_logpmf(r["hg"], lam_h) + _poisson_logpmf(r["ag"], lam_a))
        if ll > best_ll:
            best_ll = ll
            best_rho = rho
        rho += rho_step

    return DixonColesModel(
        attack=attack,
        defense=defense,
        home_factor=home_factor,
        base=base,
        rho=best_rho,
        xi=xi,
        teams=teams,
    )
