"""
EdgeFootball AI
Module — Ensemble engine.

Combines several base models (Poisson, Dixon-Coles, Elo, ML) into a
single probability set via weighted averaging. Weights can be uniform or
tuned from backtest performance.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Sequence, Tuple

from .types import Prediction


def weighted_average_predictions(
    predictions: Sequence[Prediction],
    weights: Sequence[float],
) -> Prediction:
    """Average a set of predictions on the probability space."""
    if not predictions:
        raise ValueError("No predictions to average.")
    if len(predictions) != len(weights):
        raise ValueError("predictions and weights must have the same length.")
    if any(w < 0 for w in weights) or sum(weights) <= 0:
        raise ValueError("Weights must be non-negative and sum to a positive value.")

    total = sum(weights)
    norm = [w / total for w in weights]

    p_home = sum(w * p.prob_home for w, p in zip(norm, predictions))
    p_draw = sum(w * p.prob_draw for w, p in zip(norm, predictions))
    p_away = sum(w * p.prob_away for w, p in zip(norm, predictions))

    prob_sum = p_home + p_draw + p_away
    if prob_sum <= 0:
        raise ValueError("Averaged probabilities sum to zero.")
    p_home, p_draw, p_away = p_home / prob_sum, p_draw / prob_sum, p_away / prob_sum

    market_keys = set()
    for p in predictions:
        market_keys.update(p.market_probs)
    market_probs: Dict[str, float] = {}
    for key in market_keys:
        value = 0.0
        weight_sum = 0.0
        for w, p in zip(norm, predictions):
            if key in p.market_probs:
                value += w * p.market_probs[key]
                weight_sum += w
        if weight_sum > 0:
            market_probs[key] = value / weight_sum

    home_lambda = sum(w * p.home_lambda for w, p in zip(norm, predictions))
    away_lambda = sum(w * p.away_lambda for w, p in zip(norm, predictions))

    first = predictions[0]
    return Prediction(
        home=first.home,
        away=first.away,
        home_lambda=home_lambda,
        away_lambda=away_lambda,
        prob_home=p_home,
        prob_draw=p_draw,
        prob_away=p_away,
        market_probs=market_probs,
        model="ensemble",
        meta={
            "components": {p.model: round(w, 3) for w, p in zip(norm, predictions)},
        },
    )


@dataclass
class EnsembleModel:
    """Weighted ensemble over (model, weight) pairs."""

    members: List[Tuple[object, float]] = field(default_factory=list)
    name = "ensemble"

    def add(self, model: object, weight: float = 1.0) -> "EnsembleModel":
        if weight < 0:
            raise ValueError("Weight must be non-negative.")
        self.members.append((model, weight))
        return self

    @property
    def weights(self) -> List[float]:
        return [w for _, w in self.members]

    def predict(self, home: str, away: str) -> Prediction:
        if not self.members:
            raise ValueError("Ensemble has no members.")
        predictions = [model.predict(home, away) for model, _ in self.members]
        return weighted_average_predictions(predictions, self.weights)
