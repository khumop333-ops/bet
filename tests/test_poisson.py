"""Poisson model and strength-engine tests."""

import math

import pytest

from backend.models import poisson


# --------------------------------------------------------------------------- #
# Score distribution
# --------------------------------------------------------------------------- #

def test_poisson_pmf_sums_to_one():
    total = sum(poisson.poisson_pmf(k, 1.7) for k in range(0, 60))
    assert total == pytest.approx(1.0, abs=1e-9)


def test_poisson_pmf_edge_cases():
    assert poisson.poisson_pmf(0, 0.0) == 1.0
    assert poisson.poisson_pmf(3, 0.0) == 0.0
    assert poisson.poisson_pmf(-1, 1.0) == 0.0


def test_score_matrix_normalised():
    matrix = poisson.score_matrix(1.6, 1.1)
    total = sum(sum(row) for row in matrix)
    assert total == pytest.approx(1.0, abs=1e-9)


def test_outcome_probabilities_sum_to_one():
    matrix = poisson.score_matrix(1.9, 1.2)
    home, draw, away = poisson.outcome_probabilities(matrix)
    assert home + draw + away == pytest.approx(1.0, abs=1e-9)
    # stronger home side wins more often
    assert home > away


def test_over_under_monotonic_in_line():
    matrix = poisson.score_matrix(1.5, 1.2)
    lines = [0.5, 1.5, 2.5, 3.5, 4.5, 5.5]
    overs = [poisson.over_under_probability(matrix, line) for line in lines]
    assert all(a >= b for a, b in zip(overs, overs[1:]))
    # over 0.5 = 1 - P(0-0), which is high but not exactly 1
    p_00 = poisson.poisson_pmf(0, 1.5) * poisson.poisson_pmf(0, 1.2)
    assert overs[0] == pytest.approx(1 - p_00, abs=1e-6)
    assert overs[0] > 0.9


def test_higher_lambda_means_more_goals():
    matrix_low = poisson.score_matrix(0.8, 0.8)
    matrix_high = poisson.score_matrix(2.5, 2.5)
    over_low = poisson.over_under_probability(matrix_low, 2.5)
    over_high = poisson.over_under_probability(matrix_high, 2.5)
    assert over_high > over_low


# --------------------------------------------------------------------------- #
# Strength engine
# --------------------------------------------------------------------------- #

def test_compute_strengths_orders_teams(synthetic_matches):
    strengths = poisson.compute_strengths(synthetic_matches)
    # Alpha is the strongest attack in both splits
    alpha_attack = (strengths.attack_home["Alpha FC"] + strengths.attack_away["Alpha FC"]) / 2
    gamma_attack = (strengths.attack_home["Gamma Town"] + strengths.attack_away["Gamma Town"]) / 2
    assert alpha_attack > gamma_attack
    # Gamma concedes more than Alpha
    assert strengths.defence_home["Gamma Town"] > strengths.defence_home["Alpha FC"]


def test_shrinkage_pulls_toward_one():
    # Hot FC scores 4 when the league averages 2.5 -> raw attack 1.6.
    # With shrinkage the estimate must land between 1.0 and 1.6.
    matches = [
        {"home": "Hot FC", "away": "Cold FC", "home_goals": 4, "away_goals": 1},
        {"home": "Mild FC", "away": "Cool FC", "home_goals": 1, "away_goals": 1},
    ]
    raw = poisson.compute_strengths(matches, shrinkage=0.0)
    shrunk = poisson.compute_strengths(matches, shrinkage=10.0)
    assert raw.attack_home["Hot FC"] == pytest.approx(4 / 2.5)
    assert 1.0 < shrunk.attack_home["Hot FC"] < raw.attack_home["Hot FC"]


def test_degenerate_zero_away_goals_does_not_crash():
    matches = [
        {"home": "Hot FC", "away": "Cold FC", "home_goals": 3, "away_goals": 0},
        {"home": "Warm FC", "away": "Cool FC", "home_goals": 2, "away_goals": 0},
    ]
    strengths = poisson.compute_strengths(matches)
    assert strengths.away_avg_goals > 0
    assert all(0 < v for v in strengths.attack_home.values())


def test_model_predicts_reasonable_probabilities(synthetic_matches):
    model = poisson.PoissonModel.from_matches(synthetic_matches)
    pred = model.predict("Alpha FC", "Gamma Town")
    assert pred.prob_home > pred.prob_away
    assert pred.prob_home + pred.prob_draw + pred.prob_away == pytest.approx(1.0, abs=1e-9)
    assert pred.home_lambda > pred.away_lambda
    assert "over_2.5" in pred.market_probs
    assert pred.fair_odds_1x2["home"] < pred.fair_odds_1x2["away"]


def test_unknown_team_raises(synthetic_matches):
    model = poisson.PoissonModel.from_matches(synthetic_matches)
    with pytest.raises(KeyError):
        model.predict("Nonexistent FC", "Alpha FC")


def test_expected_goals_sane_range(synthetic_matches):
    model = poisson.PoissonModel.from_matches(synthetic_matches)
    lh, la = model.expected_goals("Alpha FC", "Gamma Town")
    assert 0.05 <= lh <= 6.0
    assert 0.05 <= la <= 6.0


def test_prediction_serialises(synthetic_matches):
    model = poisson.PoissonModel.from_matches(synthetic_matches)
    data = model.predict("Alpha FC", "Beta United").to_dict()
    assert data["model"] == "poisson"
    assert set(data["market_probs"]) >= {"over_2.5", "btts", "double_chance_1X"}
    assert math.isclose(data["prob_home"] + data["prob_draw"] + data["prob_away"], 1.0, abs_tol=1e-3)
