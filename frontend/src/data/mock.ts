/**
 * Demo dataset for the EdgeFootball AI dashboard.
 *
 * These figures are illustrative — they exercise the UI before the cloud
 * data engine (Module 01) starts streaming real results. Every value here
 * is replaced by `src/services/api.ts` once the backend is connected.
 */

import type {
  CalibrationBin,
  ClvRow,
  DataSourceStatus,
  Fixture,
  ModelScore,
  NotificationLog,
  PredictionRow,
  TeamRating,
  Transaction,
  ValueBet,
  WorkflowRun,
} from "../types";

// `let` exports: `applyLive()` (bottom of file) swaps in Supabase rows at
// boot — every page keeps its import and picks up the new values via ESM
// live bindings.
export let DEMO_NOTICE =
  "Demo data — numbers are for show until the live engine connects. Rand · South Africa time · practice only (no real money).";

// --------------------------------------------------------------------------- #
// Fixtures — 2026-12-20 (SAST)
// --------------------------------------------------------------------------- #

export let fixtures: Fixture[] = [
  {
    matchId: "EPL-ARS-CHE",
    kickoffSast: "2026-12-20 17:00",
    competition: "Premier League",
    country: "England",
    home: "Arsenal",
    away: "Chelsea",
    prices: [
      { bookmaker: "Pinnacle", home: 1.82, draw: 3.55, away: 4.60 },
      { bookmaker: "Bet365", home: 1.80, draw: 3.50, away: 4.40 },
      { bookmaker: "William Hill", home: 1.85, draw: 3.60, away: 4.50 },
      { bookmaker: "Betfair", home: 1.84, draw: 3.62, away: 4.55 },
      { bookmaker: "Market Average", home: 1.83, draw: 3.56, away: 4.52 },
    ],
    model: { probHome: 0.548, probDraw: 0.251, probAway: 0.201, homeLambda: 1.72, awayLambda: 1.05 },
  },
  {
    matchId: "EPL-MCI-LIV",
    kickoffSast: "2026-12-20 19:30",
    competition: "Premier League",
    country: "England",
    home: "Manchester City",
    away: "Liverpool",
    prices: [
      { bookmaker: "Pinnacle", home: 2.05, draw: 3.70, away: 3.55 },
      { bookmaker: "Bet365", home: 2.00, draw: 3.60, away: 3.40 },
      { bookmaker: "William Hill", home: 2.10, draw: 3.75, away: 3.50 },
      { bookmaker: "Betfair", home: 2.07, draw: 3.74, away: 3.52 },
      { bookmaker: "Market Average", home: 2.06, draw: 3.71, away: 3.49 },
    ],
    model: { probHome: 0.472, probDraw: 0.262, probAway: 0.266, homeLambda: 1.61, awayLambda: 1.34 },
  },
  {
    matchId: "EPL-NEW-BHA",
    kickoffSast: "2026-12-20 16:00",
    competition: "Premier League",
    country: "England",
    home: "Newcastle United",
    away: "Brighton & Hove Albion",
    prices: [
      { bookmaker: "Pinnacle", home: 2.20, draw: 3.45, away: 3.35 },
      { bookmaker: "Bet365", home: 2.15, draw: 3.40, away: 3.25 },
      { bookmaker: "William Hill", home: 2.22, draw: 3.50, away: 3.30 },
      { bookmaker: "Betfair", home: 2.19, draw: 3.48, away: 3.33 },
      { bookmaker: "Market Average", home: 2.19, draw: 3.46, away: 3.32 },
    ],
    model: { probHome: 0.441, probDraw: 0.268, probAway: 0.291, homeLambda: 1.52, awayLambda: 1.36 },
  },
  {
    matchId: "LAL-RMA-SEV",
    kickoffSast: "2026-12-20 22:00",
    competition: "La Liga",
    country: "Spain",
    home: "Real Madrid",
    away: "Sevilla",
    prices: [
      { bookmaker: "Pinnacle", home: 1.45, draw: 4.85, away: 6.40 },
      { bookmaker: "Bet365", home: 1.44, draw: 4.75, away: 6.00 },
      { bookmaker: "Unibet", home: 1.47, draw: 4.90, away: 6.50 },
      { bookmaker: "Betfair", home: 1.46, draw: 4.92, away: 6.20 },
      { bookmaker: "Market Average", home: 1.46, draw: 4.86, away: 6.28 },
    ],
    model: { probHome: 0.689, probDraw: 0.196, probAway: 0.115, homeLambda: 2.15, awayLambda: 0.78 },
  },
  {
    matchId: "LAL-BAR-ATH",
    kickoffSast: "2026-12-21 00:00",
    competition: "La Liga",
    country: "Spain",
    home: "Barcelona",
    away: "Athletic Club",
    prices: [
      { bookmaker: "Pinnacle", home: 1.52, draw: 4.50, away: 5.80 },
      { bookmaker: "Bet365", home: 1.50, draw: 4.40, away: 5.50 },
      { bookmaker: "Unibet", home: 1.54, draw: 4.60, away: 5.90 },
      { bookmaker: "Betfair", home: 1.53, draw: 4.55, away: 5.75 },
      { bookmaker: "Market Average", home: 1.53, draw: 4.52, away: 5.74 },
    ],
    model: { probHome: 0.634, probDraw: 0.221, probAway: 0.145, homeLambda: 1.96, awayLambda: 0.92 },
  },
  {
    matchId: "BUN-BAY-LEV",
    kickoffSast: "2026-12-20 19:30",
    competition: "Bundesliga",
    country: "Germany",
    home: "Bayern Munich",
    away: "Bayer Leverkusen",
    prices: [
      { bookmaker: "Pinnacle", home: 1.70, draw: 3.90, away: 4.85 },
      { bookmaker: "Bet365", home: 1.67, draw: 3.80, away: 4.60 },
      { bookmaker: "William Hill", home: 1.72, draw: 3.95, away: 4.80 },
      { bookmaker: "Betfair", home: 1.71, draw: 3.93, away: 4.82 },
      { bookmaker: "Market Average", home: 1.70, draw: 3.90, away: 4.78 },
    ],
    model: { probHome: 0.574, probDraw: 0.238, probAway: 0.188, homeLambda: 1.88, awayLambda: 1.06 },
  },
  {
    matchId: "BUN-DOR-RBL",
    kickoffSast: "2026-12-20 17:00",
    competition: "Bundesliga",
    country: "Germany",
    home: "Borussia Dortmund",
    away: "RB Leipzig",
    prices: [
      { bookmaker: "Pinnacle", home: 2.10, draw: 3.55, away: 3.55 },
      { bookmaker: "Bet365", home: 2.05, draw: 3.50, away: 3.40 },
      { bookmaker: "Unibet", home: 2.12, draw: 3.60, away: 3.55 },
      { bookmaker: "Betfair", home: 2.09, draw: 3.58, away: 3.52 },
      { bookmaker: "Market Average", home: 2.09, draw: 3.56, away: 3.51 },
    ],
    model: { probHome: 0.458, probDraw: 0.261, probAway: 0.281, homeLambda: 1.57, awayLambda: 1.31 },
  },
  {
    matchId: "SEA-INT-NAP",
    kickoffSast: "2026-12-20 21:45",
    competition: "Serie A",
    country: "Italy",
    home: "Internazionale",
    away: "Napoli",
    prices: [
      { bookmaker: "Pinnacle", home: 1.95, draw: 3.40, away: 4.35 },
      { bookmaker: "Bet365", home: 1.91, draw: 3.30, away: 4.20 },
      { bookmaker: "William Hill", home: 1.97, draw: 3.45, away: 4.40 },
      { bookmaker: "Betfair", home: 1.96, draw: 3.44, away: 4.36 },
      { bookmaker: "Market Average", home: 1.95, draw: 3.41, away: 4.32 },
    ],
    model: { probHome: 0.507, probDraw: 0.261, probAway: 0.232, homeLambda: 1.64, awayLambda: 1.15 },
  },
  {
    matchId: "SEA-JUV-MIL",
    kickoffSast: "2026-12-20 19:45",
    competition: "Serie A",
    country: "Italy",
    home: "Juventus",
    away: "AC Milan",
    prices: [
      { bookmaker: "Pinnacle", home: 2.42, draw: 3.25, away: 3.15 },
      { bookmaker: "Bet365", home: 2.35, draw: 3.20, away: 3.05 },
      { bookmaker: "Unibet", home: 2.45, draw: 3.30, away: 3.15 },
      { bookmaker: "Betfair", home: 2.40, draw: 3.28, away: 3.12 },
      { bookmaker: "Market Average", home: 2.41, draw: 3.26, away: 3.12 },
    ],
    model: { probHome: 0.396, probDraw: 0.277, probAway: 0.327, homeLambda: 1.34, awayLambda: 1.38 },
  },
  {
    matchId: "FL1-PSG-OM",
    kickoffSast: "2026-12-20 22:00",
    competition: "Ligue 1",
    country: "France",
    home: "Paris Saint-Germain",
    away: "Marseille",
    prices: [
      { bookmaker: "Pinnacle", home: 1.58, draw: 4.20, away: 5.60 },
      { bookmaker: "Bet365", home: 1.55, draw: 4.10, away: 5.25 },
      { bookmaker: "William Hill", home: 1.60, draw: 4.30, away: 5.50 },
      { bookmaker: "Betfair", home: 1.59, draw: 4.26, away: 5.55 },
      { bookmaker: "Market Average", home: 1.59, draw: 4.24, away: 5.48 },
    ],
    model: { probHome: 0.612, probDraw: 0.226, probAway: 0.162, homeLambda: 1.94, awayLambda: 0.96 },
  },
  {
    matchId: "ERE-AJA-PSV",
    kickoffSast: "2026-12-20 16:45",
    competition: "Eredivisie",
    country: "Netherlands",
    home: "Ajax",
    away: "PSV Eindhoven",
    prices: [
      { bookmaker: "Pinnacle", home: 2.65, draw: 3.55, away: 2.62 },
      { bookmaker: "Bet365", home: 2.55, draw: 3.45, away: 2.55 },
      { bookmaker: "Unibet", home: 2.68, draw: 3.60, away: 2.62 },
      { bookmaker: "Betfair", home: 2.63, draw: 3.58, away: 2.60 },
      { bookmaker: "Market Average", home: 2.63, draw: 3.55, away: 2.60 },
    ],
    model: { probHome: 0.371, probDraw: 0.263, probAway: 0.366, homeLambda: 1.42, awayLambda: 1.46 },
  },
  {
    matchId: "TSL-GAL-FEN",
    kickoffSast: "2026-12-20 20:30",
    competition: "Süper Lig",
    country: "Turkey",
    home: "Galatasaray",
    away: "Fenerbahçe",
    prices: [
      { bookmaker: "Pinnacle", home: 2.18, draw: 3.35, away: 3.55 },
      { bookmaker: "Bet365", home: 2.10, draw: 3.30, away: 3.40 },
      { bookmaker: "1xBet", home: 2.20, draw: 3.40, away: 3.58 },
      { bookmaker: "Betfair", home: 2.16, draw: 3.37, away: 3.52 },
      { bookmaker: "Market Average", home: 2.17, draw: 3.36, away: 3.52 },
    ],
    model: { probHome: 0.449, probDraw: 0.271, probAway: 0.280, homeLambda: 1.55, awayLambda: 1.28 },
  },
];

// --------------------------------------------------------------------------- #
// Derived market intelligence
// --------------------------------------------------------------------------- //

/** Best price per outcome across the bookmaker matrix. */
export function bestPrices(f: Fixture): { home: [string, number]; draw: [string, number]; away: [string, number] } {
  const pick = (m: "home" | "draw" | "away") => {
    let book = f.prices[0].bookmaker;
    let odds = f.prices[0][m];
    for (const p of f.prices) {
      if (p[m] > odds) {
        odds = p[m];
        book = p.bookmaker;
      }
    }
    return [book, odds] as [string, number];
  };
  return { home: pick("home"), draw: pick("draw"), away: pick("away") };
}

export function marketMargin(f: Fixture): number {
  const avg = f.prices[f.prices.length - 1];
  return (1 / avg.home + 1 / avg.draw + 1 / avg.away - 1) * 100;
}

/** Scan every fixture/market for positive expected value vs the model. */
export function scanValueBets(minEv = 0): ValueBet[] {
  const rows: ValueBet[] = [];
  for (const f of fixtures) {
    const best = bestPrices(f);
    const model: Record<string, [number, number]> = {
      home: [f.model.probHome, best.home[1]],
      draw: [f.model.probDraw, best.draw[1]],
      away: [f.model.probAway, best.away[1]],
    };
    const bookFor = { home: best.home[0], draw: best.draw[0], away: best.away[0] };
    (["home", "draw", "away"] as const).forEach((market) => {
      const [p, odds] = model[market];
      const ev = (p * odds - 1) * 100;
      if (ev >= minEv) {
        rows.push({
          matchId: f.matchId,
          fixture: `${f.home} vs ${f.away}`,
          competition: f.competition,
          market,
          bookmaker: bookFor[market],
          odds,
          modelProbability: p,
          fairOdds: 1 / p,
          evPct: ev,
        });
      }
    });
  }
  return rows.sort((a, b) => b.evPct - a.evPct);
}

export let valueBets = scanValueBets(0);

export let priceMovers: {
  fixture: string;
  market: string;
  open: number;
  close: number;
  move: number;
  sharp: string;
}[] = [
  { fixture: "Bayern vs Leverkusen", market: "Home", open: 1.80, close: 1.70, move: -5.6, sharp: "Pinnacle" },
  { fixture: "Real Madrid vs Sevilla", market: "Home", open: 1.52, close: 1.45, move: -4.6, sharp: "Pinnacle" },
  { fixture: "Juventus vs Milan", market: "Away", open: 3.35, close: 3.12, move: -6.9, sharp: "Betfair" },
  { fixture: "Man City vs Liverpool", market: "Away", open: 3.75, close: 3.49, move: -6.9, sharp: "Pinnacle" },
  { fixture: "Ajax vs PSV", market: "Draw", open: 3.40, close: 3.55, move: +4.4, sharp: "Bet365" },
  { fixture: "Newcastle vs Brighton", market: "Home", open: 2.10, close: 2.19, move: +4.3, sharp: "William Hill" },
];

// --------------------------------------------------------------------------- #
// Team ratings
// --------------------------------------------------------------------------- #

export const teamRatings: TeamRating[] = [
  { rank: 1, team: "Manchester City", competition: "Premier League", elo: 1985, attack: 1.48, defence: 0.72, trend: [1, 1, 0.5, 1, 1, 0] },
  { rank: 2, team: "Real Madrid", competition: "La Liga", elo: 1968, attack: 1.51, defence: 0.75, trend: [1, 1, 1, 0.5, 1, 1] },
  { rank: 3, team: "Bayern Munich", competition: "Bundesliga", elo: 1954, attack: 1.55, defence: 0.81, trend: [1, 0, 1, 1, 1, 0.5] },
  { rank: 4, team: "Liverpool", competition: "Premier League", elo: 1947, attack: 1.42, defence: 0.79, trend: [1, 1, 1, 0, 1, 1] },
  { rank: 5, team: "Arsenal", competition: "Premier League", elo: 1931, attack: 1.35, defence: 0.70, trend: [1, 0.5, 1, 1, 0, 1] },
  { rank: 6, team: "Barcelona", competition: "La Liga", elo: 1920, attack: 1.44, defence: 0.88, trend: [1, 1, 0, 1, 0.5, 1] },
  { rank: 7, team: "Internazionale", competition: "Serie A", elo: 1908, attack: 1.33, defence: 0.74, trend: [1, 1, 1, 1, 0.5, 0] },
  { rank: 8, team: "Paris Saint-Germain", competition: "Ligue 1", elo: 1899, attack: 1.39, defence: 0.83, trend: [1, 0, 1, 1, 1, 0.5] },
  { rank: 9, team: "Bayer Leverkusen", competition: "Bundesliga", elo: 1877, attack: 1.28, defence: 0.85, trend: [0.5, 1, 1, 0, 1, 1] },
  { rank: 10, team: "Napoli", competition: "Serie A", elo: 1864, attack: 1.24, defence: 0.80, trend: [1, 0.5, 0, 1, 1, 1] },
];

// --------------------------------------------------------------------------- #
// AI laboratory
// --------------------------------------------------------------------------- #

export const modelScores: ModelScore[] = [
  { model: "Ensemble (W: .35/.45/.20)", logLoss: 1.0318, brier: 0.2589, ece: 0.029, roiPct: 3.42, matches: 4820, status: "active" },
  { model: "Dixon-Coles", logLoss: 1.0412, brier: 0.2621, ece: 0.031, roiPct: 2.81, matches: 4820, status: "active" },
  { model: "Poisson (strengths)", logLoss: 1.0534, brier: 0.2668, ece: 0.038, roiPct: 1.94, matches: 4820, status: "candidate" },
  { model: "Elo", logLoss: 1.0789, brier: 0.2751, ece: 0.046, roiPct: 0.72, matches: 4820, status: "candidate" },
  { model: "XGBoost (ML)", logLoss: 1.0401, brier: 0.2604, ece: 0.033, roiPct: 2.44, matches: 3210, status: "candidate" },
];

export const featureImportance = [
  { feature: "elo_difficulty_adjusted", importance: 0.241 },
  { feature: "home_elo_advantage", importance: 0.198 },
  { feature: "form_5_home", importance: 0.142 },
  { feature: "form_5_away", importance: 0.121 },
  { feature: "rest_days_home", importance: 0.073 },
  { feature: "rest_days_away", importance: 0.068 },
  { feature: "attack_strength_home", importance: 0.058 },
  { feature: "defence_strength_away", importance: 0.049 },
  { feature: "xg_diff_last_5", importance: 0.031 },
  { feature: "venue", importance: 0.019 },
];

export const calibrationBins: CalibrationBin[] = [
  { bin: "0.0–0.1", meanProb: 0.072, observed: 0.068, count: 412 },
  { bin: "0.1–0.2", meanProb: 0.151, observed: 0.149, count: 388 },
  { bin: "0.2–0.3", meanProb: 0.248, observed: 0.252, count: 501 },
  { bin: "0.3–0.4", meanProb: 0.351, observed: 0.344, count: 466 },
  { bin: "0.4–0.5", meanProb: 0.449, observed: 0.458, count: 523 },
  { bin: "0.5–0.6", meanProb: 0.548, observed: 0.541, count: 577 },
  { bin: "0.6–0.7", meanProb: 0.647, observed: 0.652, count: 611 },
  { bin: "0.7–0.8", meanProb: 0.746, observed: 0.739, count: 559 },
  { bin: "0.8–0.9", meanProb: 0.848, observed: 0.856, count: 468 },
  { bin: "0.9–1.0", meanProb: 0.941, observed: 0.938, count: 315 },
];

// --------------------------------------------------------------------------- #
// Research / backtest
// --------------------------------------------------------------------------- #

export const backtestSummary = {
  period: "Aug 2024 – Dec 2026",
  model: "Dixon-Coles + closing-line filter",
  selections: 1240,
  settled: 1198,
  pending: 42,
  roiPct: 2.81,
  maxDrawdownPct: 4.2,
  avgEvPct: 6.8,
  hitRatePct: 54.3,
  logLoss: 1.0412,
  brier: 0.2589,
  clvPct: 1.14,
};

export const strategyRows = [
  { strategy: "Flat stake 1% on model favourite", roiPct: 2.81, dd: 4.2, sharpe: 1.12, n: 1198, verdict: "baseline" },
  { strategy: "EV ≥ 5% only", roiPct: 4.63, dd: 5.1, sharpe: 1.34, n: 612, verdict: "promising" },
  { strategy: "EV ≥ 10% only", roiPct: 5.91, dd: 7.8, sharpe: 1.21, n: 241, verdict: "promising" },
  { strategy: "Kelly ¼ fractional", roiPct: 6.44, dd: 9.6, sharpe: 1.28, n: 1198, verdict: "promising" },
  { strategy: "Home underdogs only", roiPct: -1.87, dd: 12.4, sharpe: -0.42, n: 305, verdict: "rejected" },
  { strategy: "Draw odds 3.2–3.8 band", roiPct: 1.12, dd: 6.9, sharpe: 0.41, n: 288, verdict: "monitor" },
];

export let equityCurve: number[] = [
  10000, 10042, 10031, 10088, 10115, 10097, 10144, 10176, 10152, 10203,
  10238, 10219, 10187, 10244, 10291, 10266, 10318, 10357, 10331, 10386,
  10412, 10394, 10448, 10471, 10443, 10497, 10528, 10509, 10561, 10594,
];

export function deriveDrawdown(curve: number[]): number[] {
  return curve.map((v, i, arr) => {
    const peak = Math.max(...arr.slice(0, i + 1));
    return +(((peak - v) / peak) * 100).toFixed(2);
  });
}

export let drawdownCurve = deriveDrawdown(equityCurve);

// --------------------------------------------------------------------------- #
// Paper portfolio
// --------------------------------------------------------------------------- #

export let transactions: Transaction[] = [
  { id: "tx-0191", placedAt: "2026-12-19 20:14", fixture: "Man City vs Liverpool", competition: "Premier League", market: "1X2", selection: "Away", bookmaker: "Pinnacle", odds: 3.55, stake: 250, modelProbability: 0.266, evPct: -5.77, status: "pending", pnl: 0 },
  { id: "tx-0190", placedAt: "2026-12-19 18:02", fixture: "Ajax vs PSV", competition: "Eredivisie", market: "BTTS", selection: "Yes", bookmaker: "Bet365", odds: 1.72, stake: 200, modelProbability: 0.641, evPct: 10.25, status: "pending", pnl: 0 },
  { id: "tx-0189", placedAt: "2026-12-18 21:30", fixture: "Inter vs Napoli", competition: "Serie A", market: "Over 2.5", selection: "Over", bookmaker: "William Hill", odds: 2.05, stake: 250, modelProbability: 0.548, evPct: 12.34, status: "won", pnl: 262.5, settledAt: "2026-12-18 23:21" },
  { id: "tx-0188", placedAt: "2026-12-18 19:45", fixture: "Dortmund vs Leipzig", competition: "Bundesliga", market: "1X2", selection: "Home", bookmaker: "Pinnacle", odds: 2.09, stake: 250, modelProbability: 0.458, evPct: -4.28, status: "lost", pnl: -250, settledAt: "2026-12-18 21:32" },
  { id: "tx-0187", placedAt: "2026-12-17 20:00", fixture: "Barcelona vs Athletic", competition: "La Liga", market: "Double chance 1X", selection: "1X", bookmaker: "Betfair", odds: 1.28, stake: 400, modelProbability: 0.831, evPct: 6.37, status: "won", pnl: 112, settledAt: "2026-12-17 22:04" },
  { id: "tx-0186", placedAt: "2026-12-17 17:30", fixture: "PSG vs Marseille", competition: "Ligue 1", market: "1X2", selection: "Home", bookmaker: "Unibet", odds: 1.60, stake: 300, modelProbability: 0.612, evPct: -2.08, status: "lost", pnl: -300, settledAt: "2026-12-17 19:26" },
  { id: "tx-0185", placedAt: "2026-12-16 20:45", fixture: "Juventus vs Milan", competition: "Serie A", market: "Under 2.5", selection: "Under", bookmaker: "Pinnacle", odds: 1.94, stake: 250, modelProbability: 0.561, evPct: 8.83, status: "won", pnl: 235, settledAt: "2026-12-16 22:31" },
  { id: "tx-0184", placedAt: "2026-12-16 18:15", fixture: "Galatasaray vs Fenerbahçe", competition: "Süper Lig", market: "1X2", selection: "Draw", bookmaker: "Bet365", odds: 3.45, stake: 150, modelProbability: 0.271, evPct: -6.50, status: "lost", pnl: -150, settledAt: "2026-12-16 20:22" },
  { id: "tx-0183", placedAt: "2026-12-15 19:00", fixture: "Newcastle vs Brighton", competition: "Premier League", market: "BTTS", selection: "Yes", bookmaker: "Betfair", odds: 1.83, stake: 250, modelProbability: 0.597, evPct: 9.25, status: "won", pnl: 207.5, settledAt: "2026-12-15 21:03" },
  { id: "tx-0182", placedAt: "2026-12-14 16:00", fixture: "Bayern vs Leverkusen", competition: "Bundesliga", market: "1X2", selection: "Home", bookmaker: "William Hill", odds: 1.72, stake: 300, modelProbability: 0.574, evPct: -1.27, status: "lost", pnl: -300, settledAt: "2026-12-14 18:02" },
];

export function deriveSummary(txs: Transaction[]) {
  const settled = txs.filter((t) => t.status === "won" || t.status === "lost");
  const pending = txs.filter((t) => t.status === "pending");
  const staked = settled.reduce((s, t) => s + t.stake, 0);
  const pnl = settled.reduce((s, t) => s + t.pnl, 0);
  const wins = settled.filter((t) => t.status === "won").length;
  const startBalance = 10000;
  const openStake = pending.reduce((s, t) => s + t.stake, 0);
  return {
    startBalance,
    settledPnl: pnl,
    balance: +(startBalance + pnl - openStake).toFixed(2),
    openStake,
    openPositions: pending.length,
    settledCount: settled.length,
    roiPct: staked > 0 ? +((pnl / staked) * 100).toFixed(2) : 0,
    hitRatePct: settled.length ? +((wins / settled.length) * 100).toFixed(1) : 0,
    maxDrawdownPct: 4.2,
  };
}

export let portfolioSummary = deriveSummary(transactions);

// --------------------------------------------------------------------------- #
// Administration
// --------------------------------------------------------------------------- #

export let dataSources: DataSourceStatus[] = [
  { name: "football-data.co.uk", purpose: "Historical matches + bookmaker prices (11 competitions)", status: "active", lastSync: "2026-12-20 06:12 SAST", note: "38,412 rows · health Good" },
  { name: "ntfy.sh", purpose: "Android push notifications", status: "active", lastSync: "2026-12-20 08:00 SAST", note: "Topic set in GitHub Secrets" },
  { name: "API-Football", purpose: "Live fixtures & results (Tier 2/3)", status: "not configured", lastSync: "—", note: "Add API_FOOTBALL_KEY to enable" },
  { name: "Supabase", purpose: "Cloud database (odds, predictions, portfolio)", status: "not configured", lastSync: "—", note: "Add SUPABASE_URL + service key" },
  { name: "Pinnacle feed", purpose: "Market benchmark pricing", status: "configured", lastSync: "research mode", note: "Historical columns only — no live API" },
  { name: "Bet365 / William Hill / Betfair", purpose: "International price comparison", status: "configured", lastSync: "research mode", note: "Historical columns only — no live API" },
];

export let workflowRuns: WorkflowRun[] = [
  { name: "system_test", schedule: "manual", lastRun: "2026-12-20 07:41 SAST", status: "success" },
  { name: "daily_update", schedule: "06:30 SAST daily", lastRun: "2026-12-20 06:30 SAST", status: "success" },
  { name: "predictions", schedule: "08:00 SAST daily", lastRun: "2026-12-20 08:00 SAST", status: "success" },
  { name: "results", schedule: "23:30 SAST daily", lastRun: "2026-12-19 23:30 SAST", status: "success" },
  { name: "weekly_training", schedule: "20:00 SAST Sunday", lastRun: "2026-12-13 20:00 SAST", status: "success" },
];

export const notificationLog: NotificationLog[] = [
  { sentAt: "2026-12-20 08:00", category: "morning_report", title: "Morning Intelligence", status: "sent" },
  { sentAt: "2026-12-19 23:31", category: "results", title: "Results Settlement", status: "sent" },
  { sentAt: "2026-12-19 08:00", category: "morning_report", title: "Morning Intelligence", status: "sent" },
  { sentAt: "2026-12-18 20:00", category: "weekly_report", title: "Weekly Performance", status: "sent" },
  { sentAt: "2026-12-18 06:30", category: "data_update", title: "Data Update", status: "sent" },
  { sentAt: "2026-12-17 12:04", category: "system_error", title: "Data source timeout", status: "sent" },
];

export function deriveUpcoming(list: Fixture[]): PredictionRow[] {
  return list.slice(0, 8).map((f) => {
    const best = bestPrices(f);
    return {
      fixture: `${f.home} vs ${f.away}`,
      competition: f.competition,
      kickoffSast: f.kickoffSast,
      probHome: f.model.probHome,
      probDraw: f.model.probDraw,
      probAway: f.model.probAway,
      bestHomeOdds: best.home[1],
      bestHomeBook: best.home[0],
      evHome: +((f.model.probHome * best.home[1] - 1) * 100).toFixed(2),
      fairHome: +(1 / f.model.probHome).toFixed(2),
    };
  });
}

export let upcomingRows: PredictionRow[] = deriveUpcoming(fixtures);

// --------------------------------------------------------------------------- #
// Live-data swap — called once by src/services/live.ts before first render.
// --------------------------------------------------------------------------- #

export let clvRows: ClvRow[] = [];

export interface LivePatch {
  notice?: string;
  fixtures?: Fixture[];
  valueBets?: ValueBet[];
  priceMovers?: typeof priceMovers;
  transactions?: Transaction[];
  equity?: number[];
  dataSources?: DataSourceStatus[];
  workflowRuns?: WorkflowRun[];
  clvRows?: ClvRow[];
}

export function applyLive(patch: LivePatch): void {
  if (patch.notice) DEMO_NOTICE = patch.notice;
  if (patch.fixtures?.length) {
    fixtures = patch.fixtures;
    upcomingRows = deriveUpcoming(fixtures);
  }
  if (patch.valueBets?.length) valueBets = patch.valueBets;
  if (patch.priceMovers?.length) priceMovers = patch.priceMovers;
  if (patch.transactions?.length) {
    transactions = patch.transactions;
    portfolioSummary = deriveSummary(transactions);
  }
  if (patch.equity && patch.equity.length >= 2) {
    equityCurve = patch.equity;
    drawdownCurve = deriveDrawdown(equityCurve);
  }
  if (patch.dataSources?.length) dataSources = patch.dataSources;
  if (patch.workflowRuns?.length) workflowRuns = patch.workflowRuns;
  if (patch.clvRows?.length) clvRows = patch.clvRows;
}
