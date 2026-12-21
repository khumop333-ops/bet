"""Data cleaning, odds extraction and quality-report tests."""

import pandas as pd
import pytest

from backend.data.cleaning import clean_matches, standardise_team_name, parse_dates, validate_scores, dedupe
from backend.data.odds import bookmaker_price_matrix, compare_match, extract_opening_odds


def _raw_frame():
    return pd.DataFrame(
        {
            "Date": ["15/08/25", "16/08/25", "16/08/25", "17/08/25"],
            "HomeTeam": ["Man United", "Nott'm Forest", "Nott'm Forest", "Spurs"],
            "AwayTeam": ["Fulham", "Crystal Palace", "Crystal Palace", "Newcastle"],
            "FTHG": [2, 1, 1, 0],
            "FTAG": [0, 1, 1, 3],
            "FTR": ["H", "D", "D", "A"],
            "B365H": [1.60, 2.10, 2.10, 2.40],
            "B365D": [3.80, 3.40, 3.40, 3.50],
            "B365A": [5.50, 3.60, 3.60, 2.90],
            "PSH": [1.55, 2.15, 2.15, 2.45],
            "PSD": [3.90, 3.45, 3.45, 3.55],
            "PSA": [5.80, 3.55, 3.55, 2.85],
        }
    )


# --------------------------------------------------------------------------- #
# Team-name standardisation
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "raw,expected",
    [
        ("Man United", "Manchester United"),
        ("man utd", "Manchester United"),
        ("Nott'm Forest", "Nottingham Forest"),
        ("Spurs", "Tottenham Hotspur"),
        ("  Brighton ", "Brighton & Hove Albion"),
        ("Real Madrid", "Real Madrid"),  # untouched
        ("", ""),
    ],
)
def test_standardise_team_name(raw, expected):
    assert standardise_team_name(raw) == expected


# --------------------------------------------------------------------------- #
# Dates
# --------------------------------------------------------------------------- #

def test_parse_dates_football_data_formats():
    parsed = parse_dates(pd.Series(["15/08/2025", "16/08/25", "2025-08-17"]))
    assert parsed.iloc[0] == pd.Timestamp("2025-08-15")
    assert parsed.iloc[1] == pd.Timestamp("2025-08-16")
    assert parsed.iloc[2] == pd.Timestamp("2025-08-17")


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #

def test_validate_scores_drops_impossible_rows():
    df = pd.DataFrame(
        {
            "home_goals": [2, -1, 12, None, 1],
            "away_goals": [1, 0, 0, 2, 1],
        }
    )
    cleaned, dropped = validate_scores(df)
    assert dropped == 2  # -1 and None
    assert len(cleaned) == 3
    assert cleaned["home_goals"].dtype.kind == "i"


def test_dedupe_removes_duplicate_fixture():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2025-08-15", "2025-08-15", "2025-08-16"]),
            "home": ["A", "A", "B"],
            "away": ["B", "B", "C"],
        }
    )
    cleaned, dropped = dedupe(df)
    assert dropped == 1
    assert len(cleaned) == 2


# --------------------------------------------------------------------------- #
# Full cleaning pass
# --------------------------------------------------------------------------- #

def test_clean_matches_full_pass():
    cleaned, report = clean_matches(_raw_frame(), competition="E0")
    assert len(cleaned) == 3          # duplicate removed
    assert report.duplicates_removed == 1
    assert report.invalid_scores == 0
    assert report.teams == 6
    assert report.competitions == 1
    assert report.health == "Good"
    assert report.date_min == "2025-08-15"
    assert set(["date", "home", "away", "home_goals", "away_goals", "competition"]).issubset(cleaned.columns)
    # alias applied
    assert "Manchester United" in set(cleaned["home"])
    assert "Nottingham Forest" in set(cleaned["home"])


def test_clean_matches_missing_columns():
    cleaned, report = clean_matches(pd.DataFrame({"foo": [1]}))
    assert len(cleaned) == 0
    assert report.issues


# --------------------------------------------------------------------------- #
# Odds extraction
# --------------------------------------------------------------------------- #

def test_load_dataset_coerces_and_drops_bad_dates(tmp_path):
    """load_dataset must always return a clean datetime64 date column."""
    from backend.data.historical import load_dataset

    path = tmp_path / "matches.csv"
    path.write_text(
        "date,home,away,home_goals,away_goals,competition\n"
        "2025-08-15,Alpha,Beta,2,1,E0\n"
        "not-a-date,Gamma,Delta,1,1,E0\n"
        "2025-08-16,Alpha,Gamma,0,0,E0\n",
        encoding="utf-8",
    )
    df = load_dataset(str(path))
    assert pd.api.types.is_datetime64_any_dtype(df["date"])
    assert len(df) == 2
    assert df["date"].is_monotonic_increasing


def test_bookmaker_price_matrix():
    row = _raw_frame().iloc[0]
    prices = bookmaker_price_matrix(row)
    assert prices["Bet365"] == {"home": 1.60, "draw": 3.80, "away": 5.50}
    assert prices["Pinnacle"]["home"] == 1.55


def test_extract_opening_odds_long_format():
    cleaned, _ = clean_matches(_raw_frame(), competition="E0")
    long = extract_opening_odds(cleaned)
    assert len(long) == 3 * 2 * 3  # matches x bookmakers x markets
    assert set(long["bookmaker"]) == {"Bet365", "Pinnacle"}
    assert set(long["market"]) == {"home", "draw", "away"}


def test_compare_match_value_detection():
    cleaned, _ = clean_matches(_raw_frame(), competition="E0")
    row = cleaned.iloc[0]  # Man United vs Fulham
    model_probs = {"home": 0.65, "draw": 0.22, "away": 0.13}  # bullish on United

    result = compare_match(row, model_probs)
    assert result["match"]["home"] == "Manchester United"
    assert len(result["bookmakers"]) == 2
    assert set(result["best_prices"]) == {"home", "draw", "away"}
    # consensus probabilities sum to ~1 (values are rounded to 4dp for display)
    assert sum(result["consensus"].values()) == pytest.approx(1.0, abs=5e-4)
    # model is much keener than the market on the home win -> positive EV
    home_value = [v for v in result["value"] if v["market"] == "home"][0]
    assert home_value["ev_pct"] > 0
