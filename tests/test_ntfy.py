"""Notification engine tests — no network calls (urllib is monkeypatched)."""

import io
import json

import pytest

from backend.notifications import ntfy
from backend.notifications.reports import (
    MorningReport,
    WeeklyReport,
    build_error_message,
    build_morning_message,
    build_weekly_message,
)


class _FakeResponse(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


@pytest.fixture
def capture(monkeypatch):
    """Capture the outgoing ntfy request instead of sending it."""
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["method"] = request.get_method()
        captured["headers"] = {k: v for k, v in request.header_items()}
        captured["body"] = request.data
        return _FakeResponse(b"{}")

    monkeypatch.setattr(ntfy.urllib.request, "urlopen", fake_urlopen)
    return captured


# --------------------------------------------------------------------------- #
# send_notification
# --------------------------------------------------------------------------- #

def test_missing_topic_raises(monkeypatch):
    monkeypatch.delenv("NTFY_TOPIC", raising=False)
    with pytest.raises(ValueError, match="NTFY_TOPIC"):
        ntfy.send_notification("t", "m")


def test_invalid_topic_raises(monkeypatch):
    monkeypatch.setenv("NTFY_TOPIC", "bad topic with spaces!")
    with pytest.raises(ValueError, match="Invalid ntfy topic format"):
        ntfy.send_notification("t", "m")


def test_invalid_priority_raises(monkeypatch):
    monkeypatch.setenv("NTFY_TOPIC", "edgefootball-abc123")
    with pytest.raises(ValueError, match="Priority"):
        ntfy.send_notification("t", "m", priority=7)


def test_send_posts_to_correct_url_with_headers(capture, monkeypatch):
    monkeypatch.setenv("NTFY_TOPIC", "edgefootball-abc123XYZ")
    ntfy.send_notification(
        title="EdgeFootball AI - Hello",
        message="Stage 1 ready.",
        priority=4,
        tags="soccer,rocket",
    )
    assert capture["url"] == "https://ntfy.sh/edgefootball-abc123XYZ"
    assert capture["method"] == "POST"
    assert capture["body"] == b"Stage 1 ready."
    headers = {k.lower(): v for k, v in capture["headers"].items()}
    assert headers["title"] == "EdgeFootball AI - Hello"
    assert headers["priority"] == "4"
    assert headers["tags"] == "soccer,rocket"


def test_http_error_becomes_runtime_error(monkeypatch):
    import urllib.error

    monkeypatch.setenv("NTFY_TOPIC", "edgefootball-abc123")

    def boom(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 403, "Forbidden", {}, io.BytesIO(b""))

    monkeypatch.setattr(ntfy.urllib.request, "urlopen", boom)
    with pytest.raises(RuntimeError, match="403"):
        ntfy.send_notification("t", "m")


def test_network_error_becomes_runtime_error(monkeypatch):
    import urllib.error

    monkeypatch.setenv("NTFY_TOPIC", "edgefootball-abc123")

    def boom(request, timeout=None):
        raise urllib.error.URLError("dns failure")

    monkeypatch.setattr(ntfy.urllib.request, "urlopen", boom)
    with pytest.raises(RuntimeError, match="Unable to connect"):
        ntfy.send_notification("t", "m")


# --------------------------------------------------------------------------- #
# system_test content
# --------------------------------------------------------------------------- #

def test_system_test_message_contents(capture, monkeypatch):
    monkeypatch.setenv("NTFY_TOPIC", "edgefootball-stage1")
    ntfy.system_test()
    body = capture["body"].decode("utf-8")
    assert "SYSTEM CONNECTION TEST" in body
    assert "Platform: EdgeFootball AI" in body
    assert "Cloud execution: Successful" in body
    assert "Currency: ZAR" in body
    assert "Timezone: SAST" in body
    assert "Stage 1 connection test completed." in body
    headers = {k.lower(): v for k, v in capture["headers"].items()}
    assert headers["title"] == "EdgeFootball AI - System Test"


# --------------------------------------------------------------------------- #
# Report builders
# --------------------------------------------------------------------------- #

def test_morning_report_format_matches_specification():
    report = MorningReport(
        fixtures_analysed=184,
        competitions=23,
        markets_evaluated=2208,
        pricing_differences=12,
        quality_passed=6,
        model_status="Healthy",
        database_status="Updated",
        odds_coverage="Partial",
    )
    message = build_morning_message(report)
    assert "MORNING INTELLIGENCE REPORT" in message
    assert "Fixtures analysed: 184" in message
    assert "Competitions: 23" in message
    assert "Markets evaluated: 2208" in message
    assert "Potential pricing differences: 12" in message
    assert "Passed data quality checks: 6" in message
    assert "Open dashboard for analysis." in message
    assert "SAST" in message


def test_weekly_report_format_matches_specification():
    report = WeeklyReport(
        selections=48,
        settled=46,
        pending=2,
        roi_pct=2.81,
        max_drawdown_pct=4.2,
        avg_ev_pct=6.8,
        best_model="Dixon-Coles",
    )
    message = build_weekly_message(report)
    assert "WEEKLY PERFORMANCE" in message
    assert "Paper selections: 48" in message
    assert "Settled: 46" in message
    assert "Pending: 2" in message
    assert "Simulated ROI: +2.81%" in message
    assert "Maximum drawdown: 4.2%" in message
    assert "Average estimated EV: 6.8%" in message
    assert "Dixon-Coles" in message


def test_error_message_includes_stage():
    message = build_error_message("download", "network unreachable")
    assert "SYSTEM ERROR" in message
    assert "Stage: download" in message
    assert "network unreachable" in message


def test_data_report_format_matches_specification():
    from backend.notifications.reports import DataReport, build_data_report_message

    report = DataReport(
        seasons=10,
        competitions=11,
        matches_downloaded=38426,
        valid_matches=38312,
        rejected_records=114,
        teams=324,
        health="Good",
    )
    message = build_data_report_message(report)
    assert "DATA COLLECTION REPORT" in message
    assert "Historical seasons: 10" in message
    assert "Competitions: 11" in message
    assert "Matches downloaded: 38,426" in message
    assert "Valid matches: 38,312" in message
    assert "Rejected records: 114" in message
    assert "Teams identified: 324" in message
    assert "Database health: Good" in message
    assert "Ready for model development." in message


def test_data_report_degraded_verdict():
    from backend.notifications.reports import DataReport, build_data_report_message

    message = build_data_report_message(DataReport(health="Poor"))
    assert "Data issues detected" in message
