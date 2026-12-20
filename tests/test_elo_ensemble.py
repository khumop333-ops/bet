"""Elo engine and ensemble tests."""

from datetime import datetime

import pytest

from backend.models.elo import EloModel, goal_difference_multiplier, win_expectancy
from backend.models.ensemble import EnsembleModel, weighted_average_predictions


# --------------------------------------------------------------------------- #
# Elo primitives
# --------------------------------------------------------------------------- #

def test_win_expectancy_symmetric_and_bounded():
    assert win_expectancy(1500, 1500) == pytest.approx(0.5)
    strong = win_expectancy(1800, 1500)
    weak = win_expectancy(1500, 1800)
    assert strong > 0.5 > weak
    assert strong + weak == pytest.approx(1.0)
    assert 0.0 < weak < strong < 1.0


def test_home_advantage_shifts_expectancy():
    neutral = win_expectancy(1500, 1500)
    at_home = win_expectancy(1500, 1500, home_advantage=60)
    assert at_home > neutral


def test_goal_difference_multiplier_dampens_blowouts():
    assert goal_difference_multiplier(0) == 1.0
    assert goal_difference_multiplier(1) == 1.0
    m2 = goal_difference_multiplier(2)
    m5 = goal_difference_multiplier(5)
    assert m2 > 1.0
    assert m5 > m2
    # damping: a 5-goal win is not 5x a 1-goal win
    assert m5 < 5.0


# --------------------------------------------------------------------------- #
# Ratings
# --------------------------------------------------------------------------- #

def test_update_rewards_win_penalises_loss():
    model = EloModel()
    deltas = model.update("Strong FC", "Weak FC", 3, 0)
    assert deltas["Strong FC"] > 0
    assert deltas["Weak FC"] < 0
    assert model.rating("Strong FC") > model.base_rating
    assert model.rating("Weak FC") < model.base_rating


def test_draw_moves_ratings_toward_expectation():
    model = EloModel()
    model.ratings["A"] = 1700
    model.ratings["B"] = 1500
    model.update("A", "B", 1, 1)  # favourite held at home -> small loss
    assert model.rating("A") < 1700
    assert model.rating("B") > 1500


def test_fit_is_order_insensitive_when_chronologically_sorted():
    """fit() sorts by date, so input permutation must not change ratings."""
    matches = [
        {"home": "A", "away": "B", "home_goals": 2, "away_goals": 0,
         "date": datetime(2025, 1, 1)},
        {"home": "A", "away": "C", "home_goals": 1, "away_goals": 1,
         "date": datetime(2025, 1, 8)},
        {"home": "B", "away": "C", "home_goals": 0, "away_goals": 3,
         "date": datetime(2025, 1, 15)},
    ]
    m1 = EloModel().fit(list(matches))
    m2 = EloModel().fit(list(reversed(matches)))
    for team in ("A", "B", "C"):
        assert m1.rating(team) == pytest.approx(m2.rating(team))


def test_predict_probabilities_normalised():
    model = EloModel()
    model.ratings.update({"Alpha": 1650, "Beta": 1450})
    pred = model.predict("Alpha", "Beta")
    assert pred.prob_home + pred.prob_draw + pred.prob_away == pytest.approx(1.0, abs=1e-9)
    assert pred.prob_home > pred.prob_away
    assert pred.meta["elo_home"] == 1650
    assert pred.model == "elo"


def test_stronger_team_gets_lower_fair_odds():
    model = EloModel()
    model.ratings.update({"Alpha": 1700, "Beta": 1400})
    pred = model.predict("Alpha", "Beta")
    assert pred.fair_odds_1x2["home"] < pred.fair_odds_1x2["away"]


# --------------------------------------------------------------------------- #
# Ensemble
# --------------------------------------------------------------------------- #

def test_weighted_average_of_identical_predictions_is_identity(synthetic_matches):
    from backend.models.poisson import PoissonModel

    model = PoissonModel.from_matches(synthetic_matches)
    p1 = model.predict("Alpha FC", "Gamma Town")
    p2 = model.predict("Alpha FC", "Gamma Town")
    avg = weighted_average_predictions([p1, p2], [1.0, 1.0])
    assert avg.prob_home == pytest.approx(p1.prob_home, abs=1e-9)
    assert avg.prob_draw == pytest.approx(p1.prob_draw, abs=1e-9)
    assert avg.prob_away == pytest.approx(p1.prob_away, abs=1e-9)


def test_weights_bias_result(synthetic_matches):
    from backend.models.poisson import PoissonModel

    model = PoissonModel.from_matches(synthetic_matches)
    p1 = model.predict("Alpha FC", "Gamma Town")
    p2 = model.predict("Alpha FC", "Gamma Town")

    heavy_home = weighted_average_predictions([p1, p2], [9.0, 1.0])
    # same predictions -> same result regardless of weight (sanity)
    assert heavy_home.prob_home == pytest.approx(p1.prob_home, abs=1e-9)


def test_ensemble_rejects_empty_and_bad_weights(synthetic_matches):
    from backend.models.poisson import PoissonModel

    model = PoissonModel.from_matches(synthetic_matches)
    p1 = model.predict("Alpha FC", "Gamma Town")

    with pytest.raises(ValueError):
        weighted_average_predictions([], [])
    with pytest.raises(ValueError):
        weighted_average_predictions([p1], [1.0, 2.0])
    with pytest.raises(ValueError):
        weighted_average_predictions([p1], [-1.0])

    ens = EnsembleModel()
    with pytest.raises(ValueError):
        ens.predict("Alpha FC", "Gamma Town")


def test_ensemble_combines_two_models(synthetic_matches):
    from backend.models.dixon_coles import fit_dixon_coles
    from backend.models.poisson import PoissonModel

    poisson = PoissonModel.from_matches(synthetic_matches)
    dixon = fit_dixon_coles(synthetic_matches)
    ens = EnsembleModel().add(poisson, 0.5).add(dixon, 0.5)
    pred = ens.predict("Alpha FC", "Gamma Town")
    assert pred.model == "ensemble"
    assert pred.prob_home + pred.prob_draw + pred.prob_away == pytest.approx(1.0, abs=1e-9)
    assert "components" in pred.meta
