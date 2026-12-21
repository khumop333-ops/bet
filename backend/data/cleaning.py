"""
EdgeFootball AI
Module 01 — Data cleaning.

Standardises team names, parses dates, removes duplicates, validates
scores and produces the data-quality report used by the notification
engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple

import pandas as pd

# Common aliases seen in historical football CSVs
DEFAULT_ALIASES: Dict[str, str] = {
    "man united": "Manchester United",
    "man utd": "Manchester United",
    "man city": "Manchester City",
    "spurs": "Tottenham Hotspur",
    "tottenham": "Tottenham Hotspur",
    "nott'm forest": "Nottingham Forest",
    "nottm forest": "Nottingham Forest",
    "nottingham forest": "Nottingham Forest",
    "wolves": "Wolverhampton Wanderers",
    "wolverhampton": "Wolverhampton Wanderers",
    "newcastle": "Newcastle United",
    "qpr": "Queens Park Rangers",
    "sheffield utd": "Sheffield United",
    "sheffield wed": "Sheffield Wednesday",
    "west brom": "West Bromwich Albion",
    "west ham": "West Ham United",
    "brighton": "Brighton & Hove Albion",
    "levante": "Levante",
    "bayern": "Bayern Munich",
    "m'gladbach": "Borussia Mönchengladbach",
    "gladbach": "Borussia Mönchengladbach",
    "koln": "Köln",
    "cologne": "Köln",
    "nurnberg": "Nürnberg",
    "dortmund": "Borussia Dortmund",
    "juve": "Juventus",
    "inter": "Internazionale",
    "milan": "AC Milan",
    "roma": "AS Roma",
    "man": "Manchester",
}


@dataclass
class QualityReport:
    """Database health summary produced after every cleaning pass."""

    rows_in: int = 0
    rows_out: int = 0
    duplicates_removed: int = 0
    invalid_scores: int = 0
    missing_odds: int = 0
    date_min: Optional[str] = None
    date_max: Optional[str] = None
    teams: int = 0
    competitions: int = 0
    competitions_list: List[str] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)

    @property
    def health(self) -> str:
        """
        Health reflects data CORRUPTION (invalid scores, structural issues).
        Duplicates are an expected raw-data artefact and are reported
        separately without downgrading health.
        """
        if self.rows_out == 0:
            return "Critical"
        bad = self.invalid_scores + (1 if self.issues else 0)
        ratio = bad / max(self.rows_in, 1)
        if bad == 0:
            return "Good"
        if ratio < 0.05:
            return "Good"
        if ratio < 0.20:
            return "Fair"
        return "Poor"

    def to_dict(self) -> Dict[str, object]:
        data = asdict(self)
        data["health"] = self.health
        return data

    def summary_text(self) -> str:
        return (
            f"Rows in: {self.rows_in}\n"
            f"Valid matches: {self.rows_out}\n"
            f"Rejected records: {self.duplicates_removed + self.invalid_scores}\n"
            f"Teams identified: {self.teams}\n"
            f"Competitions: {self.competitions}\n"
            f"Date range: {self.date_min or '?'} to {self.date_max or '?'}\n"
            f"Database health: {self.health}"
        )


def standardise_team_name(name: str, aliases: Optional[Dict[str, str]] = None) -> str:
    """Trim, case-normalise and alias-map a team name."""
    if name is None:
        return ""
    cleaned = str(name).strip()
    if not cleaned:
        return ""
    lookup = aliases if aliases is not None else DEFAULT_ALIASES
    mapped = lookup.get(cleaned.lower(), cleaned)
    # Collapse internal whitespace
    return " ".join(mapped.split())


def parse_dates(series: pd.Series) -> pd.Series:
    """
    Parse the date formats used by football-data CSVs:
    DD/MM/YY, DD/MM/YYYY, YYYY-MM-DD.
    """
    def _parse(value):
        if pd.isna(value):
            return pd.NaT
        text = str(value).strip()
        for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%d.%m.%Y", "%d-%m-%Y"):
            try:
                return pd.to_datetime(text, format=fmt)
            except (ValueError, TypeError):
                continue
        return pd.to_datetime(text, dayfirst=True, errors="coerce")

    return series.apply(_parse)


def validate_scores(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    """Drop rows with missing or impossible scorelines."""
    before = len(df)
    mask = (
        df["home_goals"].notna()
        & df["away_goals"].notna()
        & (df["home_goals"] >= 0)
        & (df["away_goals"] >= 0)
        & (df["home_goals"] <= 20)
        & (df["away_goals"] <= 20)
        & (df["home_goals"] % 1 == 0)
        & (df["away_goals"] % 1 == 0)
    )
    cleaned = df[mask].copy()
    cleaned["home_goals"] = cleaned["home_goals"].astype(int)
    cleaned["away_goals"] = cleaned["away_goals"].astype(int)
    return cleaned, before - len(cleaned)


def dedupe(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    """Remove duplicate fixtures keyed on date + teams."""
    before = len(df)
    key = ["date", "home", "away"]
    subset = [c for c in key if c in df.columns]
    cleaned = df.drop_duplicates(subset=subset, keep="first")
    return cleaned.copy(), before - len(cleaned)


def clean_matches(
    df: pd.DataFrame,
    aliases: Optional[Dict[str, str]] = None,
    competition: Optional[str] = None,
) -> Tuple[pd.DataFrame, QualityReport]:
    """
    Full cleaning pass. Expects raw columns:
        Date, HomeTeam, AwayTeam, FTHG, FTAG  (+ optional odds columns)
    Returns a standardised frame with columns:
        date, home, away, home_goals, away_goals, competition
    """
    report = QualityReport(rows_in=len(df))
    required = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"}
    missing = required - set(df.columns)
    if missing:
        report.issues.append(f"Missing columns: {sorted(missing)}")
        return pd.DataFrame(columns=["date", "home", "away", "home_goals", "away_goals", "competition"]), report

    work = df.copy()
    work["date"] = parse_dates(work["Date"])
    work["home"] = work["HomeTeam"].apply(lambda v: standardise_team_name(v, aliases))
    work["away"] = work["AwayTeam"].apply(lambda v: standardise_team_name(v, aliases))
    work["home_goals"] = pd.to_numeric(work["FTHG"], errors="coerce")
    work["away_goals"] = pd.to_numeric(work["FTAG"], errors="coerce")
    if competition is not None:
        work["competition"] = competition
    elif "competition" not in work.columns:
        work["competition"] = "Unknown"

    # Track odds availability before filtering
    odds_cols = [c for c in ("B365H", "PSH", "AvgH") if c in work.columns]
    if odds_cols:
        report.missing_odds = int(work[odds_cols[0]].isna().sum())

    work = work[work["home"] != ""]
    work = work[work["away"] != ""]

    # Drop friendlies / non-competitive rows if a Division column exists
    if "Div" in work.columns:
        pass  # competition already captured via the caller

    work, invalid = validate_scores(work)
    report.invalid_scores = invalid

    work, dupes = dedupe(work)
    report.duplicates_removed = dupes

    work = work.dropna(subset=["date"])
    work = work.sort_values("date").reset_index(drop=True)

    keep = ["date", "home", "away", "home_goals", "away_goals", "competition"]
    extra_odds = [c for c in work.columns if c not in keep and c not in ("Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "Div")]
    work = work[keep + extra_odds].reset_index(drop=True)

    report.rows_out = len(work)
    report.teams = int(pd.unique(pd.concat([work["home"], work["away"]])).size) if len(work) else 0
    report.competitions_list = sorted(work["competition"].dropna().unique().tolist()) if len(work) else []
    report.competitions = len(report.competitions_list)
    if len(work):
        report.date_min = work["date"].min().strftime("%Y-%m-%d")
        report.date_max = work["date"].max().strftime("%Y-%m-%d")

    return work, report
