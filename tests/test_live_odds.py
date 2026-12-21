"""Tests for the The Odds API live-odds integration (mocked HTTP)."""

import pytest

from backend.data import live_odds


SAMPLE_EVENT = {
    "id": "e1",
    "sport_key": "soccer_epl",
    "commence_time": "2026-12-23T18:00:00Z",
    "home_team": "Arsenal",
    "away_team": "Chelsea",
    "bookmakers": [
        {
            "key": "pinnacle",
            "title": "Pinnacle",
            "markets": [
                {
                    "key": "h2h",
                    "outcomes": [
                        {"name": "Arsenal", "price": 1.85},
                        {"name": "Draw", "price": 3.60},
                        {"name": "Chelsea", "price": 4.40},
                    ],
                }
            ],
        },
        {
            "key": "bet365",
            "title": "Bet365",
            "markets": [
                {
                    "key": "h2h",
                    "outcomes": [
                        {"name": "Arsenal", "price": 1.80},
                        {"name": "Draw", "price": 3.50},
                        {"name": "Chelsea", "price": 4.55},
                    ],
                }
            ],
        },
    ],
}


class FakeClient:
    def __init__(self):
        self.inserts = []
        self.teams = [
            {"id": "t1", "key": "Arsenal"},
            {"id": "t2", "key": "Chelsea"},
        ]
        self.matches = []

    def select(self, table, columns=None, filters=None, order=None, limit=None,
               offset=None):
        if table == "teams":
            return self.teams
        if table == "competitions":
            from backend import config as _cfg

            return [
                {"id": f"c-{c.key}", "key": c.key}
                for c in _cfg.ALL_COMPETITIONS
                if c.code
            ]
        if table == "matches":
            return self.matches
        raise AssertionError(f"unexpected select {table}")

    def insert(self, table, rows, upsert=False, on_conflict=None, returning=None):
        self.inserts.append((table, rows, upsert, on_conflict))
        if returning == "representation":
            out = []
            for i, row in enumerate(rows):
                if table == "matches":
                    rid = f"m-new-{i}"
                elif table == "competitions" and "key" in row:
                    rid = f"c-{row['key']}"
                else:
                    rid = f"{table}-{i}"
                out.append({**row, "id": rid})
            if table == "matches":
                self.matches.extend(out)
            if table == "competitions":
                self.competitions = out
            return out
        return None


def test_events_to_rows_maps_h2h_and_skips_unknown(monkeypatch):
    rows, candidates, unmatched = live_odds.events_to_rows(
        [SAMPLE_EVENT],
        sport="soccer_epl",
        code="E0",
        code_to_id={"E0": "c1"},
        team_ids={"Arsenal": "t1", "Chelsea": "t2"},
        observed_at="2026-12-21T05:00:00Z",
    )
    # 2 bookmakers × 3 outcomes
    assert len(rows) == 6
    assert candidates == 1
    assert unmatched == 0
    selections = {r["selection"] for r in rows}
    assert selections == {"home", "draw", "away"}
    assert all(r["source"] == "the-odds-api" for r in rows)
    assert all(r["is_closing"] is False for r in rows)
    assert all(r["_match_date"] == "2026-12-23" for r in rows)
    assert all(r["_competition_id"] == "c1" for r in rows)

    # unknown away team -> event skipped entirely
    weird = dict(SAMPLE_EVENT, away_team="Nowhere FC")
    rows2, _, unmatched2 = live_odds.events_to_rows(
        [weird], "soccer_epl", "E0", {"E0": "c1"},
        {"Arsenal": "t1"}, "2026-12-21T05:00:00Z",
    )
    assert rows2 == [] and unmatched2 == 1


def test_events_to_rows_uses_sast_date_for_late_kickoff():
    late = dict(SAMPLE_EVENT, commence_time="2026-12-23T23:45:00Z")
    rows, _, _ = live_odds.events_to_rows(
        [late], "soccer_epl", "E0", {"E0": "c1"},
        {"Arsenal": "t1", "Chelsea": "t2"}, "2026-12-21T05:00:00Z",
    )
    # 23:45 UTC = 01:45 SAST next day
    assert rows[0]["_match_date"] == "2026-12-24"


def test_events_to_rows_dedupes_repeated_outcomes():
    dup = dict(SAMPLE_EVENT)
    dup["bookmakers"] = SAMPLE_EVENT["bookmakers"][:1]
    rows, _, _ = live_odds.events_to_rows(
        [dup, dup], "soccer_epl", "E0", {"E0": "c1"},
        {"Arsenal": "t1", "Chelsea": "t2"}, "2026-12-21T05:00:00Z",
    )
    assert len(rows) == 3


def test_sync_live_odds_creates_fixture_and_snapshots():
    client = FakeClient()
    stats = live_odds.sync_live_odds(
        client, {"E0": [SAMPLE_EVENT]}, observed_at="2026-12-21T05:00:00Z"
    )
    assert stats["odds_rows"] == 6
    assert stats["fixtures_created"] == 1
    assert stats["unmatched"] == 0

    match_tables = [t for t, *_ in client.inserts if t == "matches"]
    odds_tables = [t for t, *_ in client.inserts if t == "odds_snapshots"]
    assert match_tables == ["matches"] and odds_tables == ["odds_snapshots"]

    odds_rows = next(rows for t, rows, *_ in client.inserts if t == "odds_snapshots")
    assert all(r["match_id"] == "m-new-0" for r in odds_rows)
    assert all("_match_date" not in r for r in odds_rows)
    # natural-key upsert target includes observed_at (idempotent per pull)
    conflict = next(c for t, _, _, c in client.inserts if t == "odds_snapshots")
    assert "observed_at" in conflict


def test_sync_live_odds_reuses_existing_fixture():
    client = FakeClient()
    client.matches = [
        {
            "id": "m-existing",
            "match_date": "2026-12-23",
            "home_team_id": "t1",
            "away_team_id": "t2",
            "competition_id": "c1",
        }
    ]
    stats = live_odds.sync_live_odds(
        client, {"E0": [SAMPLE_EVENT]}, observed_at="2026-12-21T05:00:00Z"
    )
    assert stats["fixtures_created"] == 0
    assert stats["odds_rows"] == 6
    odds_rows = next(rows for t, rows, *_ in client.inserts if t == "odds_snapshots")
    assert all(r["match_id"] == "m-existing" for r in odds_rows)


def test_api_key_missing_raises(monkeypatch):
    monkeypatch.delenv("ODDS_API_KEY", raising=False)
    with pytest.raises(live_odds.LiveOddsError):
        live_odds.api_key()
