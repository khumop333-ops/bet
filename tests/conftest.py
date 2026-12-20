"""Shared fixtures for the EdgeFootball AI test suite."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import List

import pytest


def _synthetic_matches(n_per_pair: int = 6) -> List[dict]:
    """
    Deterministic synthetic league:
      Alpha FC      — strong attack, solid defence
      Beta United   — mid table
      Gamma Town    — weak
      Delta City    — mid, slightly weak at home
    """
    teams = ["Alpha FC", "Beta United", "Gamma Town", "Delta City"]
    strength = {
        "Alpha FC": 2.2,
        "Beta United": 1.5,
        "Gamma Town": 0.8,
        "Delta City": 1.2,
    }
    base = datetime(2025, 8, 15)
    matches: List[dict] = []
    fixtures = [
        ("Alpha FC", "Gamma Town"),
        ("Alpha FC", "Delta City"),
        ("Beta United", "Gamma Town"),
        ("Beta United", "Delta City"),
        ("Gamma Town", "Alpha FC"),
        ("Delta City", "Beta United"),
        ("Alpha FC", "Beta United"),
        ("Gamma Town", "Delta City"),
    ]
    counter = 0
    for home, away in fixtures:
        for i in range(n_per_pair):
            hg = max(0, round(strength[home] + (0.4 if i % 2 == 0 else -0.3)))
            ag = max(0, round(strength[away] - (0.4 if i % 2 == 0 else -0.3)))
            matches.append(
                {
                    "home": home,
                    "away": away,
                    "home_goals": int(hg),
                    "away_goals": int(ag),
                    "date": base + timedelta(days=counter * 7),
                }
            )
            counter += 1
    return matches


@pytest.fixture(scope="session")
def synthetic_matches() -> List[dict]:
    return _synthetic_matches()


@pytest.fixture(scope="session")
def simple_matrix():
    """2x2-style matrix used for hand-checked probability math."""
    from backend.models.poisson import score_matrix

    return score_matrix(1.5, 1.0)
