"""
EdgeFootball AI
Module 05 — Odds extraction and comparison.

Turns historical odds columns (and live bookmaker feeds) into a tidy
long-format price table with best price, consensus and margin analysis.
"""

from __future__ import annotations

from typing import Dict, List, Optional

import pandas as pd

from .. import config
from ..analytics import bookmaker_margin, expected_value


def extract_opening_odds(df: pd.DataFrame) -> pd.DataFrame:
    """
    Melt the raw frame into long format:

        match_id, date, home, away, bookmaker, market, odds_open, odds_close
    """
    rows: List[Dict] = []
    has_close = any(
        cols.get("home_close") in df.columns
        for cols in config.BOOKMAKER_COLUMNS.values()
        if cols.get("home_close")
    )

    for idx, row in df.iterrows():
        base = {
            "match_id": f"{row.get('date', idx)}|{row.get('home', '')}|{row.get('away', '')}",
            "date": row.get("date"),
            "competition": row.get("competition", ""),
            "home": row.get("home", ""),
            "away": row.get("away", ""),
        }
        for bookmaker, cols in config.BOOKMAKER_COLUMNS.items():
            if cols["home"] not in df.columns:
                continue
            odds_home = row.get(cols["home"])
            odds_draw = row.get(cols["draw"])
            odds_away = row.get(cols["away"])
            if pd.isna(odds_home):
                continue
            close_home = row.get(cols.get("home_close", ""), None) if has_close else None

            for market, value in (("home", odds_home), ("draw", odds_draw), ("away", odds_away)):
                if pd.isna(value):
                    continue
                entry = dict(base)
                entry.update(
                    {
                        "bookmaker": bookmaker,
                        "market": market,
                        "odds_open": float(value),
                        "odds_close": float(close_home) if market == "home" and close_home is not None and not pd.isna(close_home) else None,
                    }
                )
                rows.append(entry)

    return pd.DataFrame(rows)


def bookmaker_price_matrix(df_row: pd.Series) -> Dict[str, Dict[str, float]]:
    """One match row -> {bookmaker: {'home': x, 'draw': y, 'away': z}}."""
    matrix: Dict[str, Dict[str, float]] = {}
    for bookmaker, cols in config.BOOKMAKER_COLUMNS.items():
        home = df_row.get(cols["home"])
        draw = df_row.get(cols["draw"])
        away = df_row.get(cols["away"])
        if pd.isna(home) or pd.isna(draw) or pd.isna(away):
            continue
        matrix[bookmaker] = {"home": float(home), "draw": float(draw), "away": float(away)}
    return matrix


def compare_match(df_row: pd.Series, model_probs: Dict[str, float]) -> Dict[str, object]:
    """
    Full market comparison for one fixture:

      * per-bookmaker odds + margin
      * best price per outcome
      * de-vigged consensus
      * model fair odds
      * EV of the best price vs the model
    """
    prices = bookmaker_price_matrix(df_row)
    if not prices:
        raise ValueError("No bookmaker prices found for this match.")

    best = bookmaker_margin.best_price(prices)
    consensus = bookmaker_margin.consensus_probabilities(prices.values())

    value_rows: List[Dict[str, object]] = []
    for outcome, (book, odds) in best.items():
        prob = model_probs.get(outcome)
        if prob is None:
            continue
        ev = expected_value.ev_pct(prob, odds)
        value_rows.append(
            {
                "market": outcome,
                "bookmaker": book,
                "odds": odds,
                "model_probability": round(prob, 4),
                "fair_odds": round(1.0 / prob, 3),
                "consensus_probability": round(consensus.get(outcome, 0.0), 4),
                "ev_pct": round(ev, 2),
            }
        )

    return {
        "match": {
            "date": str(df_row.get("date", "")),
            "home": df_row.get("home", ""),
            "away": df_row.get("away", ""),
            "competition": df_row.get("competition", ""),
        },
        "bookmakers": bookmaker_margin.compare_books(prices),
        "best_prices": {k: {"bookmaker": b, "odds": o} for k, (b, o) in best.items()},
        "consensus": {k: round(v, 4) for k, v in consensus.items()},
        "value": value_rows,
    }


def find_value_bets(
    df: pd.DataFrame,
    model_predictor,
    min_ev_pct: float = 1.0,
    limit: int = 50,
) -> List[Dict[str, object]]:
    """
    Scan a dataset of matches with odds for +EV opportunities.

    `model_predictor` is a callable (home, away) -> Prediction.
    """
    results: List[Dict[str, object]] = []
    for _, row in df.iterrows():
        home, away = row.get("home"), row.get("away")
        if not home or not away:
            continue
        try:
            prediction = model_predictor(home, away)
        except KeyError:
            continue

        prices = bookmaker_price_matrix(row)
        if not prices:
            continue
        best = bookmaker_margin.best_price(prices)
        for outcome, (book, odds) in best.items():
            prob = prediction.probs_1x2.get(outcome)
            if prob is None:
                continue
            ev = expected_value.ev_pct(prob, odds)
            if ev >= min_ev_pct:
                results.append(
                    {
                        "date": str(row.get("date", "")),
                        "competition": row.get("competition", ""),
                        "home": home,
                        "away": away,
                        "market": outcome,
                        "bookmaker": book,
                        "odds": odds,
                        "model_probability": round(prob, 4),
                        "fair_odds": round(1.0 / prob, 3),
                        "ev_pct": round(ev, 2),
                    }
                )
    results.sort(key=lambda r: float(r["ev_pct"]), reverse=True)
    return results[:limit]
