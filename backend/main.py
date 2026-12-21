"""
EdgeFootball AI — command line entry point.

Run from the repository root:

    python -m backend.main system-test
    python -m backend.main download --seasons 10
    python -m backend.main quality-report
    python -m backend.main train --model dixon_coles
    python -m backend.main predict --date 2026-12-20
    python -m backend.main backtest
    python -m backend.main morning-report
    python -m backend.main weekly-report
    python -m backend.main daily-update
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from zoneinfo import ZoneInfo

from . import config

SA_TZ = ZoneInfo(config.TIMEZONE)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def _now() -> datetime:
    return datetime.now(SA_TZ)


def _try_send(fn, *args, **kwargs) -> bool:
    """Send a notification, never letting the pipeline die on a send error."""
    try:
        fn(*args, **kwargs)
        return True
    except Exception as exc:  # noqa: BLE001 - pipeline must continue
        print(f"! Notification not sent: {exc}")
        return False


def _load_matches():
    from .data.historical import load_dataset

    return load_dataset()


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #

def cmd_system_test(args: argparse.Namespace) -> int:
    from .notifications.ntfy import system_test

    print("=" * 40)
    print("EDGEFOOTBALL AI")
    print("NOTIFICATION ENGINE")
    print("=" * 40)
    system_test()
    print("System test completed.")
    return 0


def cmd_download(args: argparse.Namespace) -> int:
    from .data.historical import build_dataset, download_all

    seasons = config.recent_seasons(args.seasons)
    print(f"Seasons: {', '.join(seasons)}")
    result = download_all(seasons=seasons, refresh=args.refresh)
    # build_dataset persists matches.csv and quality_report.json
    _, report = build_dataset(result["all"])

    if report.rows_out == 0:
        print("Download produced no valid matches.")
        return 1
    return 0


def cmd_quality_report(args: argparse.Namespace) -> int:
    from .data.historical import quality_report_from_dataset

    report = quality_report_from_dataset()
    print(report.summary_text())
    if args.notify:
        from .notifications.ntfy import send_notification

        _try_send(
            send_notification,
            title="EdgeFootball AI - Data Quality",
            message=report.summary_text(),
            priority=3,
            tags="soccer,chart_with_upwards_trend",
        )
    return 0


def cmd_train(args: argparse.Namespace) -> int:
    from .models.dixon_coles import fit_dixon_coles
    from .models.elo import EloModel
    from .models.poisson import PoissonModel

    df = _load_matches()
    df = df.sort_values("date")
    split = int(len(df) * (1 - args.test_ratio))
    train_df, test_df = df.iloc[:split], df.iloc[split:]

    matches = train_df.to_dict("records")
    print(f"Training {args.model} on {len(matches)} matches "
          f"({df['date'].min().date()} -> {train_df['date'].max().date()})")

    if args.model == "poisson":
        model = PoissonModel.from_matches(matches)
        teams = model.strengths.teams()
        metrics = {"teams": len(teams), "matches": len(matches)}
    elif args.model == "dixon_coles":
        model = fit_dixon_coles(matches)
        metrics = {"teams": len(model.teams), "matches": len(matches), "rho": round(model.rho, 3),
                   "home_factor": round(model.home_factor, 3)}
    elif args.model == "elo":
        model = EloModel().fit(matches)
        top = sorted(model.ratings.items(), key=lambda kv: -kv[1])[:10]
        metrics = {"teams": len(model.ratings), "matches": len(matches),
                   "top_ratings": {k: round(v, 1) for k, v in top}}
    else:
        print(f"Unknown model: {args.model}")
        return 2

    # Quick in-sample sanity metrics
    from .analytics.backtesting import Selection, evaluate, settle_selection

    selections: List[Selection] = []
    sample = test_df.head(500).to_dict("records") if len(test_df) else matches[:200]
    for row in sample:
        try:
            pred = model.predict(row["home"], row["away"])
        except KeyError:
            continue
        side = "home" if row["home_goals"] > row["away_goals"] else "away" if row["home_goals"] < row["away_goals"] else "draw"
        sel = Selection(
            match_id=f"{row['date']}|{row['home']}|{row['away']}",
            market=side,
            odds=1.0 / pred.probs_1x2[side] if pred.probs_1x2[side] > 0 else 2.0,
            probability=pred.probs_1x2[side],
        )
        settle_selection(sel, int(row["home_goals"]), int(row["away_goals"]), side=side)
        selections.append(sel)

    report = evaluate(selections)
    metrics.update(
        {
            "eval_sample": report.settled,
            "log_loss": round(report.log_loss, 4),
            "brier_score": round(report.brier_score, 4),
        }
    )
    print(json.dumps(metrics, indent=2))
    return 0


def cmd_predict(args: argparse.Namespace) -> int:
    from .models.dixon_coles import fit_dixon_coles
    from .models.ensemble import EnsembleModel
    from .models.elo import EloModel
    from .models.poisson import PoissonModel

    df = _load_matches().sort_values("date")
    matches = df.to_dict("records")

    poisson = PoissonModel.from_matches(matches)
    dixon = fit_dixon_coles(matches)
    elo = EloModel().fit(matches)
    ensemble = EnsembleModel().add(poisson, 0.35).add(dixon, 0.45).add(elo, 0.20)

    # football-data.co.uk contains only PLAYED matches and publication lags
    # the real calendar. Predict fixtures from `target` onward; when the data
    # has not caught up, fall back to the most recent match day we hold.
    # Never fail the pipeline here — the morning report must still run.
    target = datetime.strptime(args.date, "%Y-%m-%d").date() if args.date else _now().date()
    upcoming = df[(df["home_goals"].isna()) | (df["date"].dt.date >= target)]
    reference = target
    if upcoming.empty:
        reference = df["date"].max().date()
        upcoming = df[df["date"].dt.date == reference]
        print(f"No fixtures from {target}; predicting latest available match day {reference}.")
    upcoming = upcoming.head(args.limit)

    if upcoming.empty:
        print("Dataset contains no matches to predict — skipping (not an error).")
        return 0

    output = []
    for _, row in upcoming.iterrows():
        try:
            pred = ensemble.predict(row["home"], row["away"])
        except KeyError:
            continue
        output.append({**pred.to_dict(), "date": row["date"].date().isoformat()})

    # Upcoming fixtures that exist only in Supabase (live-odds feed) — the
    # football-data export lags the real calendar, so also predict future
    # database fixtures that have no prediction yet. Never fail the pipeline.
    try:
        from .database.connection import get_client
        from .database.sync import is_configured

        if is_configured():
            client = get_client()
            rows = client.select(
                "match_view",
                columns="match_date,home,away,played,prob_home",
                order="match_date.desc",
                limit=500,
            )
            seen = {(str(p.get("date")), p.get("home"), p.get("away")) for p in output}
            added = 0
            for row in rows:
                day = str(row.get("match_date") or "")
                if day < str(target) or row.get("played") or row.get("prob_home") is not None:
                    continue
                key = (day, row.get("home"), row.get("away"))
                if key in seen:
                    continue
                try:
                    pred = ensemble.predict(row["home"], row["away"])
                except KeyError:
                    continue
                output.append({**pred.to_dict(), "date": day})
                seen.add(key)
                added += 1
            if added:
                print(f"Also predicted {added} upcoming Supabase fixtures.")
    except Exception:  # noqa: BLE001 - predictions must not fail the pipeline
        traceback.print_exc()

    payload = {"date": str(reference), "count": len(output), "predictions": output}
    os.makedirs(config.PROCESSED_DATA_DIR, exist_ok=True)
    predictions_path = os.path.join(config.PROCESSED_DATA_DIR, "predictions.json")
    with open(predictions_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, default=str)
    print(f"Saved {len(output)} predictions to {predictions_path}")

    print(json.dumps(payload, indent=2, default=str))
    return 0


def cmd_backtest(args: argparse.Namespace) -> int:
    from .analytics.backtesting import Selection, evaluate, settle_selection
    from .models.dixon_coles import fit_dixon_coles

    df = _load_matches().sort_values("date")
    split = int(len(df) * (1 - args.test_ratio))
    train_df, test_df = df.iloc[:split], df.iloc[split:]

    model = fit_dixon_coles(train_df.to_dict("records"))
    print(f"Trained on {len(train_df)} matches; evaluating {len(test_df)}.")

    selections: List[Selection] = []
    for row in test_df.to_dict("records"):
        try:
            pred = model.predict(row["home"], row["away"])
        except KeyError:
            continue
        actual = "home" if row["home_goals"] > row["away_goals"] else "away" if row["home_goals"] < row["away_goals"] else "draw"
        # Flat-stake backing of the model's most likely outcome at fair odds
        # (a full backtest against bookmaker prices uses backend.data.odds)
        side = max(pred.probs_1x2, key=pred.probs_1x2.get)
        sel = Selection(
            match_id=f"{row['date']}|{row['home']}|{row['away']}",
            market=side,
            odds=1.0 / pred.probs_1x2[side],
            probability=pred.probs_1x2[side],
        )
        settle_selection(sel, int(row["home_goals"]), int(row["away_goals"]), side=side)
        selections.append(sel)

    report = evaluate(selections)
    print(json.dumps(report.to_dict(), indent=2))
    return 0


def cmd_morning_report(args: argparse.Namespace) -> int:
    from .notifications.reports import MorningReport, send_morning_report

    fixtures_analysed = competitions = markets = 0
    quality = "Unknown"
    try:
        from .data.historical import quality_report_from_dataset

        q = quality_report_from_dataset()
        competitions = q.competitions
        quality = q.health
        fixtures_analysed = q.rows_out
    except FileNotFoundError:
        pass

    report = MorningReport(
        fixtures_analysed=fixtures_analysed,
        competitions=competitions,
        markets_evaluated=fixtures_analysed * len(config.OUTCOME_MARKETS + config.TOTAL_GOALS_LINES + config.TEAM_MARKETS),
        pricing_differences=0,
        quality_passed=1 if quality == "Good" else 0,
        model_status="Healthy",
        database_status="Updated" if fixtures_analysed else "Awaiting data",
        odds_coverage="Partial",
    )
    ok = _try_send(send_morning_report, report)
    return 0 if ok else 1


def cmd_weekly_report(args: argparse.Namespace) -> int:
    from .notifications.reports import WeeklyReport, send_weekly_report
    from .analytics.portfolio import Portfolio

    portfolio = Portfolio.load(os.path.join(config.DATA_DIR, "portfolio.json"))
    summary = portfolio.summary()

    report = WeeklyReport(
        selections=int(summary["settled"]) + int(summary["open_positions"]),
        settled=int(summary["settled"]),
        pending=int(summary["open_positions"]),
        roi_pct=float(summary["roi_pct"]),
        max_drawdown_pct=portfolio.max_drawdown_pct(),
        avg_ev_pct=0.0,
        best_model="Dixon-Coles",
    )
    ok = _try_send(send_weekly_report, report)
    return 0 if ok else 1


def cmd_sync(args: argparse.Namespace) -> int:
    """Sync the processed dataset to Supabase (Stage 3)."""
    from .database.connection import DatabaseConfigError, get_client
    from .database.sync import is_configured, sync_all

    def notice(message: str) -> None:
        if os.getenv("GITHUB_ACTIONS"):
            print(f"::notice title=Supabase sync::{message}")

    if not is_configured():
        print("Supabase not configured (SUPABASE_URL / SUPABASE_SERVICE_KEY) — sync skipped.")
        notice("skipped — Supabase secrets not configured")
        return 0

    try:
        from .data.historical import load_dataset, quality_report_from_dataset

        df = load_dataset()
        try:
            report: Optional[dict] = quality_report_from_dataset().to_dict()
        except FileNotFoundError:
            report = None

        client = get_client()
        stats = sync_all(client, df, report)

    except FileNotFoundError as exc:
        print(f"Data missing: {exc}")
        return 1
    except DatabaseConfigError as exc:
        print(f"Supabase configuration error: {exc}")
        return 1
    except Exception as exc:  # noqa: BLE001 - notify then fail
        traceback.print_exc()
        from .notifications.reports import send_error

        _try_send(send_error, "supabase_sync", str(exc))
        return 1

    line = (
        f"competitions: {stats['competitions']}, teams: {stats['teams']}, "
        f"matches: {stats['matches']}, quality reports: {stats['quality_reports']}, "
        f"bets: {stats['bets']}, equity: {stats['equity']}"
    )
    print(f"Sync complete — {line}")
    notice(line)
    return 0


def cmd_sync_predictions(args: argparse.Namespace) -> int:
    """Push the saved prediction set to Supabase (Stage 4)."""
    from .database.connection import DatabaseConfigError, get_client
    from .database.sync import is_configured, sync_predictions

    def notice(message: str) -> None:
        if os.getenv("GITHUB_ACTIONS"):
            print(f"::notice title=Supabase prediction sync::{message}")

    if not is_configured():
        print("Supabase not configured (SUPABASE_URL / SUPABASE_SERVICE_KEY) — prediction sync skipped.")
        notice("skipped — Supabase secrets not configured")
        return 0

    predictions_path = os.path.join(config.PROCESSED_DATA_DIR, "predictions.json")
    if not os.path.exists(predictions_path):
        print(f"No {predictions_path} — run 'predict' first; prediction sync skipped.")
        notice("skipped — no predictions file")
        return 0

    try:
        from .data.historical import load_dataset

        with open(predictions_path, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
        df = load_dataset()
        client = get_client()
        stats = sync_predictions(
            client,
            payload.get("predictions") or [],
            payload.get("date"),
            df=df,
        )
    except DatabaseConfigError as exc:
        print(f"Supabase configuration error: {exc}")
        return 1
    except Exception as exc:  # noqa: BLE001 - notify then fail
        traceback.print_exc()
        from .notifications.reports import send_error

        _try_send(send_error, "supabase_prediction_sync", str(exc))
        return 1

    line = (
        f"predictions: {stats['predictions']}, model run: {stats['model_run']}, "
        f"unmatched fixtures: {stats['unmatched']}"
    )
    print(f"Prediction sync complete — {line}")
    notice(line)
    return 0


def cmd_sync_odds(args: argparse.Namespace) -> int:
    """Push recent bookmaker odds to Supabase (Stage 10)."""
    from .database.connection import DatabaseConfigError, get_client
    from .database.sync import is_configured, sync_odds

    def notice(message: str) -> None:
        if os.getenv("GITHUB_ACTIONS"):
            print(f"::notice title=Supabase odds sync::{message}")

    if not is_configured():
        print("Supabase not configured (SUPABASE_URL / SUPABASE_SERVICE_KEY) — odds sync skipped.")
        notice("skipped — Supabase secrets not configured")
        return 0

    try:
        from .data.historical import load_dataset

        df = load_dataset()
        client = get_client()
        stats = sync_odds(client, df, seasons=args.seasons)
    except DatabaseConfigError as exc:
        print(f"Supabase configuration error: {exc}")
        return 1
    except Exception as exc:  # noqa: BLE001 - notify then fail
        traceback.print_exc()
        from .notifications.reports import send_error

        _try_send(send_error, "supabase_odds_sync", str(exc))
        return 1

    line = (
        f"odds rows: {stats['odds_rows']}, matches covered: "
        f"{stats['matches_covered']}, books: {stats['books']}"
    )
    print(f"Odds sync complete — {line}")
    notice(line)
    return 0


def cmd_compare_odds(args: argparse.Namespace) -> int:
    """Bookmaker comparison and +EV scan (Stage 10)."""
    import pandas as pd

    from .data.odds import compare_match, find_value_bets

    df = _load_matches().sort_values("date")

    # Fit the production ensemble exactly like `predict`.
    from .models.dixon_coles import fit_dixon_coles
    from .models.ensemble import EnsembleModel
    from .models.elo import EloModel
    from .models.poisson import PoissonModel

    matches = df.to_dict("records")
    ensemble = (
        EnsembleModel()
        .add(PoissonModel.from_matches(matches), 0.35)
        .add(fit_dixon_coles(matches), 0.45)
        .add(EloModel().fit(matches), 0.20)
    )

    if args.match:
        home, _, away = args.match.partition("|")
        home, away = home.strip(), away.strip()
        if not away:
            print('Use --match "Home|Away" (pipe-separated team names).')
            return 2
        rows = df[(df["home"] == home) & (df["away"] == away)]
        if rows.empty:
            print(f'No fixture found for "{home}" vs "{away}".')
            return 1
        row = rows.iloc[-1]
        pred = ensemble.predict(row["home"], row["away"])
        result = compare_match(row, pred.probs_1x2)
        result["model"] = {"prob_home": pred.prob_home, "prob_draw": pred.prob_draw,
                           "prob_away": pred.prob_away}
        print(json.dumps(result, indent=2, default=str))
        return 0

    cutoff = pd.Timestamp.today().normalize() - pd.Timedelta(days=args.days)
    window = df[df["date"] >= cutoff]
    scanned_note = f"last {args.days} days"
    if window.empty:
        window = df.tail(50)  # research fallback when data lags the calendar
        scanned_note = "latest 50 matches (window empty)"

    values = find_value_bets(
        window,
        lambda h, a: ensemble.predict(h, a),
        min_ev_pct=args.min_ev,
        limit=args.limit,
    )
    payload = {
        "window": scanned_note,
        "matches_scanned": int(len(window)),
        "value_bets": len(values),
        "picks": values,
    }
    print(json.dumps(payload, indent=2, default=str))
    if os.getenv("GITHUB_ACTIONS"):
        print(
            f"::notice title=Odds value scan::"
            f"{len(values)} +EV picks across {len(window)} matches "
            f"(min EV {args.min_ev}%)"
        )
    return 0


def cmd_fetch_live_odds(args: argparse.Namespace) -> int:
    """Pull live h2h prices from The Odds API into odds_snapshots."""
    from .data.live_odds import (
        LiveOddsError,
        api_key,
        fetch_sport_odds,
        sync_live_odds,
    )
    from .database.connection import get_client
    from .database.sync import is_configured
    from .notifications.ntfy import send_notification

    if not is_configured():
        print("Supabase is not configured (set SUPABASE_URL + service key) — skipping.")
        return 0
    try:
        api_key()
    except LiveOddsError:
        msg = (
            f"{config.ODDS_API_KEY_ENV} is not set — live odds pull skipped "
            "(add it to the repo secrets)."
        )
        print(msg)
        _try_send(send_notification, title="EdgeFootball AI - Live Odds", message=msg)
        return 0

    client = get_client()
    events_by_code: dict = {}
    failed_sports = 0
    remaining = None
    for code, sport in config.LIVE_ODDS_SPORTS.items():
        try:
            events, headers = fetch_sport_odds(sport)
            events_by_code[code] = events
            remaining = headers.get("x-requests-remaining", remaining)
        except LiveOddsError as exc:
            failed_sports += 1
            print(f"[live odds] {code}/{sport}: {exc}")

    if not events_by_code:
        print("live odds: no sports fetched — nothing stored.")
        _try_send(
            send_notification,
            title="EdgeFootball AI - Live Odds",
            message="Live odds pull failed: no sport could be fetched.",
        )
        return 1

    stats = sync_live_odds(client, events_by_code)
    line = (
        f"live odds: sports {stats['sports']}, events {stats['events']}, "
        f"rows {stats['odds_rows']}, fixtures created {stats['fixtures_created']}, "
        f"unmatched {stats['unmatched']}, failed sports {failed_sports}"
    )
    if remaining is not None:
        line += f", API credits remaining {remaining}"
    print(line)
    _try_send(send_notification, title="EdgeFootball AI - Live Odds", message=line)
    return 0


def _production_ensemble(matches: List[dict]):
    """The production-weighted ensemble (Poisson .35 / Dixon-Coles .45 / Elo .20)."""
    from .models.dixon_coles import fit_dixon_coles
    from .models.ensemble import EnsembleModel
    from .models.elo import EloModel
    from .models.poisson import PoissonModel

    return (
        EnsembleModel()
        .add(PoissonModel.from_matches(matches), 0.35)
        .add(fit_dixon_coles(matches), 0.45)
        .add(EloModel().fit(matches), 0.20)
    )


def cmd_local_odds_scan(args: argparse.Namespace) -> int:
    """Hollywoodbets local-price scan (CI experiment — see data/local_odds.py)."""
    from .data.local_odds import scan

    import json

    stats = scan(live=args.live, pdf_path=args.pdf)
    print(json.dumps(stats, indent=2, default=str))
    return 0


def cmd_portfolio_place(args: argparse.Namespace) -> int:
    """
    Place paper value bets on upcoming fixtures (simulated bankroll only).

    Scans unplayed fixtures for +EV against best bookmaker prices, stakes
    quarter-Kelly (capped), respects daily/odds limits, then persists the
    ledger to Supabase when configured.
    """
    import pandas as pd

    from .analytics.portfolio import fractional_kelly_stake
    from .data.odds import find_value_bets
    from .database.sync import is_configured, portfolio_from_db, sync_portfolio

    df = _load_matches().sort_values("date")
    today = pd.Timestamp.today().normalize()
    horizon = today + pd.Timedelta(days=args.days)
    # Upcoming = any future-dated row (scores on future dates are
    # placeholders), or today's row not yet played. Past NaN rows are
    # stale/postponed with old odds — never bet those.
    day = df["date"].dt.normalize()
    fixtures = df[
        ((day > today) | ((day == today) & df["home_goals"].isna()))
        & (day <= horizon)
    ]

    def notice(message: str) -> None:
        if os.getenv("GITHUB_ACTIONS"):
            print(f"::notice title=Paper betting::{message}")

    # Local scan: only when the export actually holds upcoming rows (CI
    # downloads a fresh football-data set that contains played games only).
    picks = []
    if not fixtures.empty:
        ensemble = _production_ensemble(df.to_dict("records"))
        picks = find_value_bets(
            fixtures,
            lambda h, a: ensemble.predict(h, a),
            min_ev_pct=args.min_ev,
            limit=args.limit,
        )

    portfolio_path = os.path.join(config.DATA_DIR, "portfolio.json")
    configured = is_configured()
    client = None
    if configured:
        from .database.connection import get_client

        client = get_client()
        portfolio = portfolio_from_db(client)
    else:
        from .analytics.portfolio import Portfolio

        portfolio = Portfolio.load(portfolio_path)

    if configured and client is not None:
        # Live fixtures + best prices from the value_bets view — the local
        # football-data export carries no odds on future rows, so without
        # this the paper book never sees the live-odds feed.
        today_iso = today.date().isoformat()
        horizon_iso = horizon.date().isoformat()
        for row in client.select("value_bets", order="ev_pct.desc", limit=100):
            day = str(row.get("match_date") or "")
            ev = row.get("ev_pct")
            prob = row.get("model_probability")
            odds = row.get("odds")
            if (
                not (today_iso <= day <= horizon_iso)
                or ev is None
                or prob is None
                or odds is None
                or float(ev) < args.min_ev
            ):
                continue
            picks.append(
                {
                    "date": day,
                    "home": row.get("home"),
                    "away": row.get("away"),
                    "competition": row.get("competition"),
                    "market": row.get("market"),
                    "bookmaker": row.get("bookmaker"),
                    "odds": float(odds),
                    "model_probability": float(prob),
                    "ev_pct": float(ev),
                }
            )

    if not picks:
        print(f"No upcoming fixtures in the next {args.days} days — nothing to place.")
        notice(f"no upcoming fixtures in {args.days} days — skipped")
        return 0

    covered = {tx.match_id for tx in portfolio.transactions}
    today_key = _now().date().isoformat()
    placed_today = sum(
        1 for tx in portfolio.transactions if str(tx.placed_at)[:10] == today_key
    )

    placed = skipped_dup = skipped_odds = skipped_limit = 0
    for pick in picks:
        if placed_today + placed >= args.max_bets:
            skipped_limit += 1
            continue
        key = f"{str(pick['date'])[:10]}|{pick['home']}|{pick['away']}"
        if key in covered:
            skipped_dup += 1
            continue
        odds = float(pick["odds"])
        if not (config.PAPER_MIN_ODDS <= odds <= config.PAPER_MAX_ODDS):
            skipped_odds += 1
            continue
        stake = fractional_kelly_stake(
            portfolio.balance, float(pick["model_probability"]), odds
        )
        if stake <= 0.0:
            skipped_odds += 1
            continue
        portfolio.place(
            match_id=key,
            competition=str(pick.get("competition") or ""),
            market="1X2",
            selection=pick["market"],
            bookmaker=str(pick.get("bookmaker") or ""),
            odds=odds,
            stake=stake,
            model_probability=float(pick["model_probability"]),
            ev_pct=float(pick["ev_pct"]),
        )
        covered.add(key)
        placed += 1

    portfolio.save(portfolio_path)
    if configured and client is not None:
        sync_portfolio(client, portfolio_path)

    summary = portfolio.summary()
    line = (
        f"placed {placed} new bets (dup: {skipped_dup}, odds: {skipped_odds}, "
        f"limit: {skipped_limit}) — balance R{summary['balance']}, "
        f"open {summary['open_positions']}"
    )
    print(line)
    notice(line)
    return 0


def cmd_portfolio_settle(args: argparse.Namespace) -> int:
    """Settle pending paper bets against the latest results (simulated)."""
    import pandas as pd

    from .database.sync import is_configured, portfolio_from_db, sync_portfolio

    def notice(message: str) -> None:
        if os.getenv("GITHUB_ACTIONS"):
            print(f"::notice title=Paper betting::{message}")

    df = _load_matches()
    today = pd.Timestamp.today().normalize()
    # Results are only trusted on or before today — future-dated rows may
    # carry placeholder scores and must never settle a bet.
    played = df[
        df["home_goals"].notna()
        & df["away_goals"].notna()
        & (df["date"].dt.normalize() <= today)
    ]
    result_index = {}
    for rec in played.to_dict("records"):
        key = (
            f"{pd.Timestamp(rec['date']).date().isoformat()}"
            f"|{rec['home']}|{rec['away']}"
        )
        result_index[key] = rec

    portfolio_path = os.path.join(config.DATA_DIR, "portfolio.json")
    configured = is_configured()
    client = None
    if configured:
        from .database.connection import get_client

        client = get_client()
        portfolio = portfolio_from_db(client)
    else:
        from .analytics.portfolio import Portfolio

        portfolio = Portfolio.load(portfolio_path)

    if not portfolio.transactions:
        print("Ledger empty — nothing to settle.")
        notice("empty ledger — skipped")
        return 0

    won = lost = unresolved = 0
    for tx in portfolio.pending:
        rec = result_index.get(tx.match_id)
        if rec is None:
            unresolved += 1
            continue
        hg, ag = int(rec["home_goals"]), int(rec["away_goals"])
        result = "home" if hg > ag else "away" if hg < ag else "draw"
        portfolio.settle(tx.id, won=(result == tx.selection))
        if tx.status == "won":
            won += 1
        else:
            lost += 1

    portfolio.save(portfolio_path)
    if configured and client is not None:
        sync_portfolio(client, portfolio_path)

    summary = portfolio.summary()
    line = (
        f"settled {won + lost} bets (won {won}, lost {lost}), "
        f"{unresolved} unresolved — balance R{summary['balance']}, "
        f"ROI {summary['roi_pct']}%"
    )
    print(line)
    notice(line)
    return 0


def cmd_daily_update(args: argparse.Namespace) -> int:
    """
    Orchestrate the nightly pipeline:
      download -> clean -> quality report -> data collection notification.
    Failures are reported to ntfy before exiting non-zero.
    """
    from .data.historical import build_dataset, download_all

    stage = "download"
    try:
        seasons = config.recent_seasons(args.seasons)
        result = download_all(seasons=seasons, refresh=True, verbose=True)
        stage = "clean"
        _, report = build_dataset(result["all"])

        stage = "notify"
        from .notifications.reports import DataReport, send_data_report

        data_report = DataReport(
            seasons=len(seasons),
            competitions=report.competitions,
            matches_downloaded=report.rows_in,
            valid_matches=report.rows_out,
            rejected_records=report.duplicates_removed + report.invalid_scores,
            teams=report.teams,
            health=report.health,
        )
        ok = _try_send(send_data_report, data_report)
        return 0 if (report.rows_out > 0 and ok) else 1

    except Exception as exc:  # noqa: BLE001 - notify then fail
        traceback.print_exc()
        from .notifications.reports import send_error

        _try_send(send_error, stage, str(exc))
        return 1


# --------------------------------------------------------------------------- #
# Parser
# --------------------------------------------------------------------------- #

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="backend.main",
        description="EdgeFootball AI pipeline",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("system-test", help="Send the Stage 1 ntfy connection test")
    p.set_defaults(func=cmd_system_test)

    p = sub.add_parser("download", help="Download + clean historical matches")
    p.add_argument("--seasons", type=int, default=10, help="Number of recent seasons")
    p.add_argument("--refresh", action="store_true", help="Bypass the raw CSV cache")
    p.set_defaults(func=cmd_download)

    p = sub.add_parser("quality-report", help="Print the data-quality report")
    p.add_argument("--notify", action="store_true", help="Also send it to ntfy")
    p.set_defaults(func=cmd_quality_report)

    p = sub.add_parser("train", help="Train a prediction model")
    p.add_argument("--model", default="dixon_coles",
                   choices=["poisson", "dixon_coles", "elo", "xgboost", "ensemble"])
    p.add_argument("--test-ratio", type=float, default=0.2)
    p.set_defaults(func=cmd_train)

    p = sub.add_parser("predict", help="Generate predictions")
    p.add_argument("--date", default=None, help="YYYY-MM-DD (default: today, SAST)")
    p.add_argument("--limit", type=int, default=50)
    p.set_defaults(func=cmd_predict)

    p = sub.add_parser("backtest", help="Backtest Dixon-Coles out of sample")
    p.add_argument("--test-ratio", type=float, default=0.2)
    p.set_defaults(func=cmd_backtest)

    p = sub.add_parser("morning-report", help="Send the 08:00 intelligence report")
    p.set_defaults(func=cmd_morning_report)

    p = sub.add_parser("weekly-report", help="Send the Sunday performance report")
    p.set_defaults(func=cmd_weekly_report)

    p = sub.add_parser("daily-update", help="Nightly: download, clean, notify")
    p.add_argument("--seasons", type=int, default=10)
    p.set_defaults(func=cmd_daily_update)

    p = sub.add_parser("sync", help="Sync processed dataset to Supabase (Stage 3)")
    p.set_defaults(func=cmd_sync)

    p = sub.add_parser("sync-predictions", help="Push saved predictions to Supabase (Stage 4)")
    p.set_defaults(func=cmd_sync_predictions)

    p = sub.add_parser("sync-odds", help="Push recent bookmaker odds to Supabase (Stage 10)")
    p.add_argument("--seasons", type=int, default=2,
                   help="Rolling window in years (default 2)")
    p.set_defaults(func=cmd_sync_odds)

    p = sub.add_parser(
        "fetch-live-odds",
        help="Pull live h2h prices from The Odds API (needs ODDS_API_KEY + Supabase)",
    )
    p.set_defaults(func=cmd_fetch_live_odds)

    p = sub.add_parser("compare-odds", help="Bookmaker comparison / +EV value scan (Stage 10)")
    p.add_argument("--match", help='Single fixture comparison: "Home|Away"')
    p.add_argument("--days", type=int, default=30, help="Value-scan window in days")
    p.add_argument("--min-ev", type=float, default=1.0, help="Minimum EV %% for value picks")
    p.add_argument("--limit", type=int, default=25, help="Max value picks reported")
    p.set_defaults(func=cmd_compare_odds)

    p = sub.add_parser("portfolio-place",
                       help="Place paper value bets on upcoming fixtures (simulated)")
    p.add_argument("--days", type=int, default=config.PAPER_PLACEMENT_HORIZON_DAYS,
                   help="Fixture horizon in days")
    p.add_argument("--min-ev", type=float, default=config.PAPER_MIN_EV_PCT,
                   help="Minimum EV %% to place")
    p.add_argument("--max-bets", type=int, default=config.PAPER_MAX_BETS_PER_DAY,
                   help="Daily placement cap")
    p.add_argument("--limit", type=int, default=50, help="Max value picks considered")
    p.set_defaults(func=cmd_portfolio_place)

    p = sub.add_parser("portfolio-settle",
                       help="Settle pending paper bets against results (simulated)")
    p.set_defaults(func=cmd_portfolio_settle)

    p = sub.add_parser(
        "local-odds-scan",
        help="Fetch Hollywoodbets public fixture prices and compare vs signals (experiment)",
    )
    p.add_argument("--live", action="store_true",
                   help="Store resolved prices to Supabase and alert on +2%% crossings")
    p.add_argument("--pdf", metavar="PATH",
                   help="Parse a locally downloaded fixtures PDF instead of fetching")
    p.set_defaults(func=cmd_local_odds_scan)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as exc:
        print(f"Data missing: {exc}")
        return 1
    except ValueError as exc:
        print(f"Configuration error: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
