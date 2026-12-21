"""
EdgeFootball AI — Notification Engine helpers.

Builds the structured daily/weekly report messages described in the
project specification, then hands them to ntfy.send_notification().
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from zoneinfo import ZoneInfo

from .ntfy import APP_NAME, TIMEZONE, VERSION, send_notification

SYMBOL = "◈"


@dataclass
class MorningReport:
    """Inputs for the 08:00 SAST morning intelligence report."""

    fixtures_analysed: int = 0
    competitions: int = 0
    markets_evaluated: int = 0
    pricing_differences: int = 0
    quality_passed: int = 0
    model_status: str = "Healthy"
    database_status: str = "Updated"
    odds_coverage: str = "Partial"


@dataclass
class WeeklyReport:
    """Inputs for the Sunday weekly performance report."""

    period: str = "Monday - Sunday"
    selections: int = 0
    settled: int = 0
    pending: int = 0
    roi_pct: float = 0.0
    max_drawdown_pct: float = 0.0
    avg_ev_pct: float = 0.0
    best_model: str = "Dixon-Coles"


@dataclass
class DataReport:
    """Inputs for the post-download data collection report (Stage 2)."""

    seasons: int = 0
    competitions: int = 0
    matches_downloaded: int = 0
    valid_matches: int = 0
    rejected_records: int = 0
    teams: int = 0
    health: str = "Unknown"


def _now() -> datetime:
    return datetime.now(TIMEZONE)


def build_morning_message(report: MorningReport) -> str:
    now = _now()
    return (
        f"{SYMBOL} {APP_NAME.upper()}\n\n"
        "MORNING INTELLIGENCE REPORT\n\n"
        f"{now:%H:%M} SAST\n\n"
        f"Fixtures analysed: {report.fixtures_analysed}\n"
        f"Competitions: {report.competitions}\n"
        f"Markets evaluated: {report.markets_evaluated}\n\n"
        f"Potential pricing differences: {report.pricing_differences}\n"
        f"Passed data quality checks: {report.quality_passed}\n\n"
        f"Model status: {report.model_status}\n"
        f"Database status: {report.database_status}\n"
        f"Odds coverage: {report.odds_coverage}\n\n"
        "Open dashboard for analysis."
    )


def build_weekly_message(report: WeeklyReport) -> str:
    roi = f"{report.roi_pct:+.2f}%"
    dd = f"{report.max_drawdown_pct:.1f}%"
    ev = f"{report.avg_ev_pct:.1f}%"
    return (
        f"{SYMBOL} WEEKLY PERFORMANCE\n\n"
        f"Period: {report.period}\n\n"
        f"Paper selections: {report.selections}\n"
        f"Settled: {report.settled}\n"
        f"Pending: {report.pending}\n\n"
        f"Simulated ROI: {roi}\n"
        f"Maximum drawdown: {dd}\n"
        f"Average estimated EV: {ev}\n\n"
        f"Best calibrated model:\n{report.best_model}\n\n"
        "Full report available."
    )


def build_data_report_message(report: DataReport) -> str:
    verdict = (
        "Ready for model development."
        if report.health in {"Good", "Fair"}
        else "Data issues detected — investigating."
    )
    return (
        f"⚽ {APP_NAME.upper()}\n\n"
        "DATA COLLECTION REPORT\n\n"
        f"Historical seasons: {report.seasons}\n"
        f"Competitions: {report.competitions}\n\n"
        f"Matches downloaded: {report.matches_downloaded:,}\n"
        f"Valid matches: {report.valid_matches:,}\n"
        f"Rejected records: {report.rejected_records:,}\n\n"
        f"Teams identified: {report.teams:,}\n\n"
        f"Database health: {report.health}\n\n"
        f"{verdict}"
    )


def build_error_message(stage: str, error: str) -> str:
    now = _now()
    return (
        f"{SYMBOL} {APP_NAME.upper()}\n\n"
        "SYSTEM ERROR\n\n"
        f"Stage: {stage}\n"
        f"Time: {now:%H:%M:%S} SAST\n"
        f"Date: {now:%d %B %Y}\n\n"
        f"Detail: {error}\n\n"
        "Check GitHub Actions logs."
    )


def send_morning_report(report: MorningReport) -> None:
    send_notification(
        title="EdgeFootball AI - Morning Intelligence",
        message=build_morning_message(report),
        priority=3,
        tags="soccer,chart_with_upwards_trend",
    )


def send_weekly_report(report: WeeklyReport) -> None:
    send_notification(
        title="EdgeFootball AI - Weekly Performance",
        message=build_weekly_message(report),
        priority=3,
        tags="soccer,bar_chart",
    )


def send_data_report(report: DataReport) -> None:
    send_notification(
        title="EdgeFootball AI - Data Collection",
        message=build_data_report_message(report),
        priority=3,
        tags="soccer,bar_chart",
    )


def send_error(stage: str, error: str) -> None:
    send_notification(
        title="EdgeFootball AI - System Error",
        message=build_error_message(stage, error),
        priority=4,
        tags="soccer,rotating_light",
    )
