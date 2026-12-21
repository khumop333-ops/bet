"""EdgeFootball AI — prediction models (Modules 03, 06)."""

from .types import Prediction
from .poisson import PoissonModel, compute_strengths, score_matrix, outcome_probabilities
from .dixon_coles import DixonColesModel, fit_dixon_coles, tau
from .elo import EloModel, win_expectancy
from .ensemble import EnsembleModel, weighted_average_predictions

__all__ = [
    "Prediction",
    "PoissonModel",
    "compute_strengths",
    "score_matrix",
    "outcome_probabilities",
    "DixonColesModel",
    "fit_dixon_coles",
    "tau",
    "EloModel",
    "win_expectancy",
    "EnsembleModel",
    "weighted_average_predictions",
]
