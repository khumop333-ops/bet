"""
EdgeFootball AI
Central configuration — Version 0.1.0

All platform-wide settings live here: locale, currency, competitions,
bookmakers, model defaults and portfolio parameters.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

# --------------------------------------------------------------------------- #
# Identity
# --------------------------------------------------------------------------- #

APP_NAME = "EdgeFootball AI"
VERSION = "0.1.0"
PROJECT_SLUG = "edgefootball-ai"
DEVELOPMENT_STATUS = "Initial development"

# --------------------------------------------------------------------------- #
# Locale (configured for South Africa, coverage is international)
# --------------------------------------------------------------------------- #

TIMEZONE = "Africa/Johannesburg"
CURRENCY = "ZAR"
CURRENCY_SYMBOL = "R"
ODDS_FORMAT = "decimal"
OPERATING_SYSTEM = "Android"
APPLICATION_TYPE = "Progressive Web App (PWA)"
NOTIFICATION_PROVIDER = "ntfy"

# --------------------------------------------------------------------------- #
# Portfolio (paper testing only — no real wagering)
# --------------------------------------------------------------------------- #

INITIAL_PORTFOLIO_BALANCE = 10_000.00
PORTFOLIO_CURRENCY = CURRENCY

# Paper betting automation (simulated only — no real funds).
PAPER_MIN_EV_PCT = 2.0              # minimum model edge over best price
PAPER_MAX_BETS_PER_DAY = 5          # daily placement cap
PAPER_KELLY_FRACTION = 0.25         # quarter-Kelly staking
PAPER_MAX_STAKE_PCT = 0.05          # per-bet cap: 5% of current balance
PAPER_MIN_STAKE = 10.0              # ZAR floor per bet
PAPER_MIN_ODDS = 1.20               # reject near-certain prices
PAPER_MAX_ODDS = 6.00               # reject longshots
PAPER_PLACEMENT_HORIZON_DAYS = 14   # fixtures considered for placement
MONTHLY_BUDGET = 0.0

# --------------------------------------------------------------------------- #
# Data engine
# --------------------------------------------------------------------------- #

DATA_DIR = "data"
RAW_DATA_DIR = f"{DATA_DIR}/raw"
PROCESSED_DATA_DIR = f"{DATA_DIR}/processed"

# football-data.co.uk historical CSV endpoint (free, no API key required)
FOOTBALL_DATA_BASE_URL = "https://www.football-data.co.uk"
FOOTBALL_DATA_SEASONS_PATH = "mmz4281"

# Optional API providers (set in GitHub Secrets when activated)
API_FOOTBALL_KEY_ENV = "API_FOOTBALL_KEY"
ODDS_API_KEY_ENV = "ODDS_API_KEY"

# football-data competition code → the-odds-api.com sport key.
# 11 majors daily = ~330 of the500 free monthly credits.
LIVE_ODDS_SPORTS: Dict[str, str] = {
    "E0": "soccer_epl",
    "E1": "soccer_efl_championship",
    "SP1": "soccer_spain_la_liga",
    "BL1": "soccer_germany_bundesliga",
    "SA": "soccer_italy_serie_a",
    "FL1": "soccer_france_ligue_one",
    "N1": "soccer_netherlands_eredivisie",
    "P1": "soccer_portugal_primeira_liga",
    "B1": "soccer_belgium_pro_league",
    "T1": "soccer_turkey_super_lig",
    "SC0": "soccer_scotland_premiership",
}
SUPABASE_URL_ENV = "SUPABASE_URL"
SUPABASE_KEY_ENV = "SUPABASE_SERVICE_KEY"

# --------------------------------------------------------------------------- #
# Competitions
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Competition:
    """A competition the platform knows about."""

    key: str
    name: str
    country: str
    tier: int
    code: Optional[str] = None  # football-data.co.uk code, None = API only
    kind: str = "domestic"  # domestic | continental | national_team


def _t1() -> List[Competition]:
    return [
        Competition("eng-premier-league", "Premier League", "England", 1, "E0"),
        Competition("eng-championship", "Championship", "England", 1, "E1"),
        Competition("esp-la-liga", "La Liga", "Spain", 1, "SP1"),
        Competition("ger-bundesliga", "Bundesliga", "Germany", 1, "BL1"),
        Competition("ita-serie-a", "Serie A", "Italy", 1, "SA"),
        Competition("fra-ligue-1", "Ligue 1", "France", 1, "FL1"),
        Competition("ned-eredivisie", "Eredivisie", "Netherlands", 1, "N1"),
        Competition("prt-primeira-liga", "Primeira Liga", "Portugal", 1, "P1"),
        Competition("bel-pro-league", "Pro League", "Belgium", 1, "B1"),
        Competition("tur-super-lig", "Süper Lig", "Turkey", 1, "T1"),
        Competition("sco-premiership", "Premiership", "Scotland", 1, "SC0"),
    ]


def _t2() -> List[Competition]:
    return [
        Competition("bra-serie-a", "Serie A", "Brazil", 2, "BRA"),
        Competition("arg-primera", "Primera División", "Argentina", 2, "ARG"),
        Competition("usa-mls", "MLS", "United States", 2, "USA"),
        Competition("jpn-j1", "J1 League", "Japan", 2, "JPN"),
        Competition("kor-k-league", "K League", "South Korea", 2, "KOR"),
        Competition("nor-eliteserien", "Eliteserien", "Norway", 2, "NOR"),
        Competition("swe-allsvenskan", "Allsvenskan", "Sweden", 2, "SWE"),
        Competition("dnk-superliga", "Superliga", "Denmark", 2, "DNK"),
        Competition("aut-bundesliga", "Bundesliga", "Austria", 2, "AUT"),
        Competition("zaf-premiership", "Premiership", "South Africa", 2, None),
        Competition("eng-league-one", "League One", "England", 2, "E2"),
        Competition("eng-league-two", "League Two", "England", 2, "E3"),
        Competition("ger-bundesliga-2", "Bundesliga 2", "Germany", 2, None),
        Competition("esp-segunda", "Segunda División", "Spain", 2, None),
        Competition("ita-serie-b", "Serie B", "Italy", 2, None),
        Competition("che-super-league", "Super League", "Switzerland", 2, None),
    ]


def _t3() -> List[Competition]:
    return [
        Competition("uefa-champions-league", "UEFA Champions League", "Europe", 3, None, "continental"),
        Competition("uefa-europa-league", "UEFA Europa League", "Europe", 3, None, "continental"),
        Competition("uefa-conference-league", "UEFA Conference League", "Europe", 3, None, "continental"),
        Competition("caf-champions-league", "CAF Champions League", "Africa", 3, None, "continental"),
        Competition("conmebol-libertadores", "Copa Libertadores", "South America", 3, None, "continental"),
        Competition("fifa-world-cup", "FIFA World Cup", "World", 3, None, "national_team"),
        Competition("fifa-wcq", "World Cup Qualifiers", "World", 3, None, "national_team"),
        Competition("caf-afcon", "Africa Cup of Nations", "Africa", 3, None, "national_team"),
        Competition("uefa-euro", "UEFA European Championship", "Europe", 3, None, "national_team"),
        Competition("uefa-nations-league", "UEFA Nations League", "Europe", 3, None, "national_team"),
        Competition("conmebol-copa-america", "Copa América", "South America", 3, None, "national_team"),
    ]


TIER_1_COMPETITIONS: List[Competition] = _t1()
TIER_2_COMPETITIONS: List[Competition] = _t2()
TIER_3_COMPETITIONS: List[Competition] = _t3()

ALL_COMPETITIONS: List[Competition] = TIER_1_COMPETITIONS + TIER_2_COMPETITIONS + TIER_3_COMPETITIONS

# Competitions activated for automated collection (tier 1 until data quality proven)
ACTIVE_COMPETITION_KEYS: List[str] = [c.key for c in TIER_1_COMPETITIONS]

COMPETITIONS_BY_KEY: Dict[str, Competition] = {c.key: c for c in ALL_COMPETITIONS}


def season_code(start_year: int) -> str:
    """Convert a season start year to the football-data code, e.g. 2024 -> '2425'."""
    return f"{start_year % 100:02d}{(start_year + 1) % 100:02d}"


def recent_seasons(count: int, reference_year: int = 2026) -> List[str]:
    """Return football-data season codes for the `count` seasons ending with reference_year."""
    starts = [reference_year - count + 1 + i for i in range(count)]
    return [season_code(y) for y in starts]


# --------------------------------------------------------------------------- #
# International bookmakers (research benchmarks — verify licensing/availability)
# --------------------------------------------------------------------------- #

BOOKMAKERS: List[str] = [
    "Pinnacle",
    "Bet365",
    "Betfair Exchange",
    "William Hill",
    "Unibet",
    "888sport",
    "Betway",
    "Hollywoodbets",
    "Sportingbet",
    "1xBet",
]

# Columns used by the historical data engine, keyed by display name.
# Only columns present in a given CSV are used.
BOOKMAKER_COLUMNS: Dict[str, Dict[str, str]] = {
    "Bet365": {"home": "B365H", "draw": "B365D", "away": "B365A",
               "home_close": "B365CH", "draw_close": "B365CD", "away_close": "B365CA"},
    "Pinnacle": {"home": "PSH", "draw": "PSD", "away": "PSA",
                 "home_close": "PSCH", "draw_close": "PSCD", "away_close": "PSCA"},
    "Interwetten": {"home": "IWH", "draw": "IWD", "away": "IWA"},
    "William Hill": {"home": "WHH", "draw": "WHD", "away": "WHA"},
    "Betfair": {"home": "BFH", "draw": "BFD", "away": "BFA"},
    "VCBet": {"home": "VCH", "draw": "VCD", "away": "VCA"},
    "Market Average": {"home": "AvgH", "draw": "AvgD", "away": "AvgA"},
    "Market Max": {"home": "MaxH", "draw": "MaxD", "away": "MaxA"},
}

# Over/Under 2.5 market columns published by football-data
OVER_UNDER_COLUMNS = {
    "avg_over": "BbM>2.5",
    "avg_under": "BbM<2.5",
    "max_over": "BbMax>2.5",
    "max_under": "BbMax<2.5",
}

# --------------------------------------------------------------------------- #
# Model defaults
# --------------------------------------------------------------------------- #

POISSON_MAX_GOALS = 10
POISSON_SHRINKAGE = 5.0          # matches of pseudo-data pulling strengths toward 1.0

DIXON_COLES_XI = 0.00191         # time decay per day (~half-life one year)
DIXON_COLES_MAX_ITER = 60
DIXON_COLES_RHO_MIN = -0.20
DIXON_COLES_RHO_MAX = 0.20
DIXON_COLES_RHO_STEP = 0.005

ELO_BASE_RATING = 1500.0
ELO_K_FACTOR = 20.0
ELO_HOME_ADVANTAGE = 60.0
ELO_GOAL_DIFF_SCALING = True
ELO_EXPECTED_TOTAL_GOALS = 2.65  # bridges Elo expectancy into a score matrix

# Markets evaluated by the pricing engine
OUTCOME_MARKETS = ["home", "draw", "away"]
DOUBLE_CHANCE_MARKETS = ["1X", "X2", "12"]
TOTAL_GOALS_LINES = [0.5, 1.5, 2.5, 3.5, 4.5, 5.5]
TEAM_MARKETS = ["btts", "btts_no", "home_clean_sheet", "away_clean_sheet"]

# --------------------------------------------------------------------------- #
# Notification defaults (ntfy)
# --------------------------------------------------------------------------- #

NTFY_TOPIC_ENV = "NTFY_TOPIC"
NTFY_TOPIC_PATTERN = r"[a-zA-Z0-9_-]{1,64}"
NTFY_DEFAULT_PRIORITY = 3
NTFY_TIMEOUT_SECONDS = 30

MORNING_REPORT_HOUR = 8  # 08:00 SAST


def active_competitions() -> List[Competition]:
    return [COMPETITIONS_BY_KEY[k] for k in ACTIVE_COMPETITION_KEYS if k in COMPETITIONS_BY_KEY]
