"""
EdgeFootball AI
Module 01 — Historical data engine.

Downloads multi-season, multi-competition match history (including
historical bookmaker prices) from football-data.co.uk's free CSV archive,
cleans it, validates it and writes a quality report.

Run in the cloud (GitHub Actions has outbound internet):

    python -m backend.main download --seasons 10
"""

from __future__ import annotations

import io
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Tuple

import pandas as pd

from .. import config
from .cleaning import QualityReport, clean_matches

RAW_DIR = config.RAW_DATA_DIR
PROCESSED_DIR = config.PROCESSED_DATA_DIR

# Canonical columns kept from every raw file
BASE_COLUMNS = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"]
OPTIONAL_COLUMNS = [
    "Div", "Season",
    # opening prices
    "B365H", "B365D", "B365A",
    "PSH", "PSD", "PSA",
    "IWH", "IWD", "IWA",
    "WHH", "WHD", "WHA",
    "BFH", "BFD", "BFA",
    "VCH", "VCD", "VCA",
    "AvgH", "AvgD", "AvgA",
    "MaxH", "MaxD", "MaxA",
    # closing prices
    "B365CH", "B365CD", "B365CA",
    "PSCH", "PSCD", "PSCA",
    # totals market aggregates
    "BbM>2.5", "BbM<2.5", "BbMax>2.5", "BbMax<2.5",
    "BbAHh", "BbAH",
]


class DownloadError(RuntimeError):
    """Raised when a data source cannot be reached or is malformed."""


def season_code(start_year: int) -> str:
    return config.season_code(start_year)


def league_url(season: str, code: str) -> str:
    return f"{config.FOOTBALL_DATA_BASE_URL}/{config.FOOTBALL_DATA_SEASONS_PATH}/{season}/{code}.csv"


def _http_get(url: str, timeout: int = 60) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "EdgeFootballAI/0.1 (+https://github.com/khumop333-ops/bet)"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if response.status != 200:
                raise DownloadError(f"HTTP {response.status} for {url}")
            return response.read()
    except urllib.error.HTTPError as exc:
        raise DownloadError(f"HTTP {exc.code} for {url}") from None
    except urllib.error.URLError as exc:
        raise DownloadError(f"Network error for {url}: {exc.reason}") from None


def download_league(season: str, code: str, refresh: bool = False) -> pd.DataFrame:
    """Download one league/season CSV and cache it under data/raw/."""
    os.makedirs(RAW_DIR, exist_ok=True)
    cache_path = os.path.join(RAW_DIR, f"{season}_{code}.csv")

    if os.path.exists(cache_path) and not refresh:
        raw = open(cache_path, "rb").read()
    else:
        raw = _http_get(league_url(season, code))
        # Basic validation: a football-data CSV starts with a header row
        if b"," not in raw[:500]:
            raise DownloadError(f"Malformed CSV for {season}/{code}")
        with open(cache_path, "wb") as fh:
            fh.write(raw)

    try:
        df = pd.read_csv(io.BytesIO(raw), encoding="latin-1")
    except Exception as exc:
        raise DownloadError(f"Could not parse CSV for {season}/{code}: {exc}") from None

    df = _tidy_raw(df, season=season, code=code)
    return df


def _tidy_raw(df: pd.DataFrame, season: str, code: str) -> pd.DataFrame:
    """Keep known columns, coerce numerics, drop empty tail rows."""
    keep = [c for c in BASE_COLUMNS if c in df.columns]
    keep += [c for c in OPTIONAL_COLUMNS if c in df.columns and c not in keep]
    df = df[keep].copy()

    for col in ("FTHG", "FTAG"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    df["competition"] = code
    df["season"] = season
    return df.reset_index(drop=True)


def download_all(
    competitions: Optional[Iterable[config.Competition]] = None,
    seasons: Optional[Iterable[str]] = None,
    refresh: bool = False,
    verbose: bool = True,
) -> Dict[str, pd.DataFrame]:
    """
    Download every (season, competition) pair with a known CSV code.

    Returns {season_code: raw DataFrame} and writes CSV caches to data/raw/.
    """
    if competitions is None:
        competitions = config.active_competitions()
    if seasons is None:
        seasons = config.recent_seasons(10)

    with_codes = [c for c in competitions if c.code]
    skipped = [c.key for c in competitions if not c.code]
    if skipped and verbose:
        print(f"Skipping {len(skipped)} competition(s) without CSV source: {', '.join(skipped)}")

    frames: List[pd.DataFrame] = []
    failures: List[str] = []

    for season in seasons:
        for comp in with_codes:
            try:
                part = download_league(season, comp.code, refresh=refresh)
                if len(part):
                    frames.append(part)
                    if verbose:
                        print(f"  {season} {comp.code:4s} {comp.name:24s} {len(part):5d} rows")
            except DownloadError as exc:
                failures.append(str(exc))
                if verbose:
                    print(f"  ! {season} {comp.code}: {exc}")

    if not frames:
        raise DownloadError(
            "No data downloaded. " + ("; ".join(failures[:3]) if failures else "")
        )

    combined = pd.concat(frames, ignore_index=True)
    if verbose:
        print(f"Downloaded {len(combined)} rows across {len(frames)} files.")
        if failures:
            print(f"{len(failures)} file(s) failed and were skipped.")

    return {"all": combined, "failures": failures}


def build_dataset(raw: pd.DataFrame, verbose: bool = True) -> Tuple[pd.DataFrame, QualityReport]:
    """Clean + validate a raw combined frame and persist it (+ quality report)."""
    cleaned, report = clean_matches(raw)
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    out_path = os.path.join(PROCESSED_DIR, "matches.csv")
    cleaned.to_csv(out_path, index=False)

    report_path = os.path.join(PROCESSED_DIR, "quality_report.json")
    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump(report.to_dict(), fh, indent=2)

    if verbose:
        print(report.summary_text())
        print(f"Saved: {out_path}")
    return cleaned, report


def load_dataset(path: Optional[str] = None) -> pd.DataFrame:
    """Load the processed dataset."""
    path = path or os.path.join(PROCESSED_DIR, "matches.csv")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"No processed dataset at {path}. Run: python -m backend.main download"
        )
    df = pd.read_csv(path)
    # Hardened date parsing: whatever the CSV holds, downstream code gets a
    # clean datetime64 column (unparseable rows are dropped, never crashed on).
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)
    return df


def quality_report_from_dataset(path: Optional[str] = None) -> QualityReport:
    """Rebuild a quality report from the processed dataset."""
    df = load_dataset(path)
    report = QualityReport(rows_in=len(df), rows_out=len(df))
    report.teams = int(pd.unique(pd.concat([df["home"], df["away"]])).size)
    report.competitions_list = sorted(df.get("competition", pd.Series(["Unknown"])).dropna().unique().tolist())
    report.competitions = len(report.competitions_list)
    if len(df):
        report.date_min = str(df["date"].min().date())
        report.date_max = str(df["date"].max().date())
    return report
