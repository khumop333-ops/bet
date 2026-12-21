"""
Analytics tests — expected value, fair odds, bookmaker margin.

The EV figures are asserted against the worked example in the project
specification (model probability 55%).
"""

import pytest

from backend.analytics import bookmaker_margin, expected_value, fair_odds, probabilities


# --------------------------------------------------------------------------- #
# Expected value — specification table
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "odds,expected",
    [
        (1.75, -3.75),
        (1.80, -1.00),
        (1.85, +1.75),
        (1.90, +4.50),
        (1.95, +7.25),
    ],
)
def test_ev_matches_specification_table(odds, expected):
    assert expected_value.ev_pct(0.55, odds) == pytest.approx(expected, abs=1e-9)


def test_ev_units_scales_with_stake():
    assert expected_value.ev_units(0.55, 1.90, stake=100) == pytest.approx(4.50)


def test_ev_rejects_impossible_inputs():
    with pytest.raises(ValueError):
        expected_value.ev_pct(1.5, 2.0)
    with pytest.raises(ValueError):
        expected_value.ev_pct(0.5, 0.9)


def test_kelly_positive_only_with_edge():
    # p=0.60, odds=2.0 -> b=1, f* = (0.6 - 0.4)/1 = 0.20
    assert expected_value.kelly_fraction(0.60, 2.0) == pytest.approx(0.20)
    # negative edge -> zero stake
    assert expected_value.kelly_fraction(0.40, 2.0) == 0.0


def test_edge_pct():
    # fair price for 50% is 2.0; offered 2.5 implies 40% -> +10pp edge
    assert expected_value.edge_pct(0.5, 2.5) == pytest.approx(10.0)


# --------------------------------------------------------------------------- #
# Bookmaker margin
# --------------------------------------------------------------------------- #

def test_margin_specification_example():
    odds = {"home": 1.75, "draw": 3.40, "away": 4.75}
    # 1/1.75 + 1/3.40 + 1/4.75 = 1.0760 -> 7.60%
    assert bookmaker_margin.margin_pct(odds) == pytest.approx(7.60, abs=0.01)


def test_devig_sums_to_one():
    odds = {"home": 1.75, "draw": 3.40, "away": 4.75}
    devigged = bookmaker_margin.devig(odds)
    assert sum(devigged.values()) == pytest.approx(1.0)
    # favourite keeps the largest share
    assert devigged["home"] > devigged["draw"] > devigged["away"]


def test_consensus_is_average_of_devigged_books():
    books = [
        {"home": 1.75, "draw": 3.6, "away": 4.8},
        {"home": 1.80, "draw": 3.5, "away": 4.6},
    ]
    consensus = bookmaker_margin.consensus_probabilities(books)
    assert sum(consensus.values()) == pytest.approx(1.0)
    individual = [bookmaker_margin.devig(b) for b in books]
    assert consensus["home"] == pytest.approx(
        (individual[0]["home"] + individual[1]["home"]) / 2
    )


def test_best_price_picks_highest_odds():
    prices = {
        "Book A": {"home": 1.75, "draw": 3.5, "away": 4.6},
        "Book B": {"home": 1.90, "draw": 3.4, "away": 4.8},
    }
    best = bookmaker_margin.best_price(prices)
    assert best["home"] == ("Book B", 1.90)
    assert best["away"] == ("Book B", 4.8)
    assert best["draw"] == ("Book A", 3.5)


def test_compare_books_sorted_by_tightest_margin():
    prices = {
        "Sharp": {"home": 1.95, "draw": 3.6, "away": 4.2},
        "Soft": {"home": 1.80, "draw": 3.3, "away": 3.9},
    }
    rows = bookmaker_margin.compare_books(prices)
    assert rows[0]["bookmaker"] == "Sharp"
    assert rows[0]["margin_pct"] < rows[1]["margin_pct"]


# --------------------------------------------------------------------------- #
# Fair odds
# --------------------------------------------------------------------------- #

def test_fair_odds_is_reciprocal():
    assert fair_odds.fair_odds(0.55) == pytest.approx(1.8181, abs=1e-3)


def test_fair_odds_rejects_zero():
    with pytest.raises(ValueError):
        fair_odds.fair_odds(0.0)


def test_devigged_fair_odds_removes_margin():
    odds = {"home": 1.75, "draw": 3.40, "away": 4.75}
    fair = fair_odds.devigged_fair_odds(odds)
    implied = [1.0 / fair[k] for k in odds]
    assert sum(implied) == pytest.approx(1.0)


# --------------------------------------------------------------------------- #
# Probability helpers
# --------------------------------------------------------------------------- #

def test_implied_probabilities():
    probs = probabilities.implied_probabilities({"home": 2.0, "draw": 4.0})
    assert probs == {"home": 0.5, "draw": 0.25}


def test_double_chance_and_dnb(simple_matrix):
    dc_1x = probabilities.double_chance(simple_matrix, "1X")
    home, draw, away = probabilities.outcome_matrix_summary(simple_matrix).values()
    assert dc_1x == pytest.approx(home + draw)
    assert dc_1x > home

    dnb_home = probabilities.draw_no_bet(simple_matrix, "home")
    assert dnb_home == pytest.approx(home / (home + away))
    assert 0.0 < dnb_home < 1.0


def test_over_under_complementary(simple_matrix):
    over = probabilities.over_under(simple_matrix, 2.5)
    under = probabilities.under(simple_matrix, 2.5)
    assert over + under == pytest.approx(1.0)
    # harder line -> fewer overs
    assert probabilities.over_under(simple_matrix, 3.5) <= over


def test_btts_bounds(simple_matrix):
    btts = probabilities.both_teams_to_score(simple_matrix)
    assert 0.0 < btts < 1.0


def test_clean_sheet(simple_matrix):
    home_cs = probabilities.clean_sheet(simple_matrix, "home")
    away_cs = probabilities.clean_sheet(simple_matrix, "away")
    assert 0.0 < home_cs < 1.0
    assert 0.0 < away_cs < 1.0
