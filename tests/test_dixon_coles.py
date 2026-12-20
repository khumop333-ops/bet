"""Dixon-Coles model tests: tau correction, decay weights, fitting, prediction."""

from datetime import datetime, timedelta

import pytest

from backend.models import dixon_coles


# --------------------------------------------------------------------------- #
# tau correction (Dixon & Coles 1997, Table 1 structure)
# --------------------------------------------------------------------------- #

def test_tau_reference_values():
    lam_h, lam_a, rho = 1.5, 1.0, -0.13
    assert dixon_coles.tau(0, 0, lam_h, lam_a, rho) == pytest.approx(1 - rho * lam_h * lam_a)
    assert dixon_coles.tau(0, 1, lam_h, lam_a, rho) == pytest.approx(1 + rho * lam_h)
    assert dixon_coles.tau(1, 0, lam_h, lam_a, rho) == pytest.approx(1 + rho * lam_a)
    assert dixon_coles.tau(1, 1, lam_h, lam_a, rho) == pytest.approx(1 - rho)
    # all other scorelines untouched
    assert dixon_coles.tau(2, 0, lam_h, lam_a, rho) == 1.0
    assert dixon_coles.tau(3, 3, lam_h, lam_a, rho) == 1.0


def test_tau_zero_rho_is_neutral():
    for x in range(4):
        for y in range(4):
            assert dixon_coles.tau(x, y, 1.4, 1.1, 0.0) == 1.0


# --------------------------------------------------------------------------- #
# Fitting
# --------------------------------------------------------------------------- #

def test_fit_orders_attack_strengths(synthetic_matches):
    model = dixon_coles.fit_dixon_coles(synthetic_matches)
    assert model.attack["Alpha FC"] > model.attack["Gamma Town"]
    assert model.defense["Gamma Town"] > model.defense["Alpha FC"]
    # strengths are identified up to a mean of 1
    assert sum(model.attack.values()) / len(model.attack) == pytest.approx(1.0, abs=1e-6)
    assert sum(model.defense.values()) / len(model.defense) == pytest.approx(1.0, abs=1e-6)


def test_fit_produces_positive_home_factor(synthetic_matches):
    model = dixon_coles.fit_dixon_coles(synthetic_matches)
    assert model.home_factor > 1.0  # home advantage in the synthetic league


def test_time_decay_changes_parameters():
    """Recent form should matter more than ancient results."""
    base = datetime(2024, 1, 1)
    old = [
        {"home": "Old Form", "away": "Steady FC", "home_goals": 3, "away_goals": 0,
         "date": base - timedelta(days=400)},
        {"home": "Old Form", "away": "Steady FC", "home_goals": 3, "away_goals": 0,
         "date": base - timedelta(days=390)},
        {"home": "Old Form", "away": "Steady FC", "home_goals": 3, "away_goals": 0,
         "date": base - timedelta(days=380)},
    ]
    recent = [
        {"home": "Old Form", "away": "Steady FC", "home_goals": 0, "away_goals": 3,
         "date": base - timedelta(days=3)},
        {"home": "Old Form", "away": "Steady FC", "home_goals": 0, "away_goals": 3,
         "date": base - timedelta(days=2)},
        {"home": "Old Form", "away": "Steady FC", "home_goals": 0, "away_goals": 3,
         "date": base - timedelta(days=1)},
    ]
    matches = old + recent

    decayed = dixon_coles.fit_dixon_coles(matches, xi=0.01)
    undecayed = dixon_coles.fit_dixon_coles(matches, xi=0.0)

    # With decay, recent 0-3 losses pull Old Form's attack down vs no decay
    assert decayed.attack["Old Form"] < undecayed.attack["Old Form"]


def test_fit_requires_matches():
    with pytest.raises(ValueError):
        dixon_coles.fit_dixon_coles([])


# --------------------------------------------------------------------------- #
# Prediction
# --------------------------------------------------------------------------- #

def test_predict_normalised_with_tau(synthetic_matches):
    model = dixon_coles.fit_dixon_coles(synthetic_matches)
    pred = model.predict("Alpha FC", "Gamma Town")
    total = pred.prob_home + pred.prob_draw + pred.prob_away
    assert total == pytest.approx(1.0, abs=1e-9)
    assert pred.prob_home > pred.prob_away
    assert pred.model == "dixon_coles"
    assert "rho" in pred.meta


def test_predict_score_matrix_renormalised():
    matrix = dixon_coles._dc_score_matrix(1.4, 1.1, rho=-0.1)
    assert sum(sum(row) for row in matrix) == pytest.approx(1.0, abs=1e-9)
    assert all(cell >= 0 for row in matrix for cell in row)


def test_tau_correction_reweights_draw_cells():
    """Negative rho (typical) boosts 0-0 relative to a pure Poisson cell."""
    lam_h, lam_a = 0.6, 0.5
    poisson_00 = dixon_coles._poisson_logpmf(0, lam_h) + dixon_coles._poisson_logpmf(0, lam_a)
    tau_neg = dixon_coles.tau(0, 0, lam_h, lam_a, -0.1)
    tau_pos = dixon_coles.tau(0, 0, lam_h, lam_a, 0.1)
    assert tau_neg > tau_pos  # negative rho inflates the 0-0 cell
    assert poisson_00 < 0


def test_rho_search_returns_configured_range(synthetic_matches):
    model = dixon_coles.fit_dixon_coles(synthetic_matches)
    assert -0.20 - 1e-9 <= model.rho <= 0.20 + 1e-9
