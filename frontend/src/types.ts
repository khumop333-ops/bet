/** Shared types for the EdgeFootball AI dashboard. */

export type Outcome = "home" | "draw" | "away";

export interface BookmakerPrices {
  bookmaker: string;
  home: number;
  draw: number;
  away: number;
}

export interface Fixture {
  matchId: string;
  kickoffSast: string; // "2026-12-20 21:00"
  competition: string;
  country: string;
  home: string;
  away: string;
  prices: BookmakerPrices[];
  model: {
    probHome: number;
    probDraw: number;
    probAway: number;
    homeLambda: number;
    awayLambda: number;
  };
}

export interface ValueBet {
  matchId: string;
  fixture: string;
  competition: string;
  market: Outcome;
  bookmaker: string;
  odds: number;
  modelProbability: number;
  fairOdds: number;
  evPct: number;
}

export interface TeamRating {
  rank: number;
  team: string;
  competition: string;
  elo: number;
  attack: number;
  defence: number;
  trend: number[]; // last 6 results, 1 = win, 0.5 draw, 0 loss
}

export interface PredictionRow {
  fixture: string;
  competition: string;
  kickoffSast: string;
  probHome: number;
  probDraw: number;
  probAway: number;
  bestHomeOdds: number;
  bestHomeBook: string;
  evHome: number;
  fairHome: number;
}

export interface ModelScore {
  model: string;
  logLoss: number;
  brier: number;
  ece: number;
  roiPct: number;
  matches: number;
  status: "active" | "candidate" | "retired";
}

export interface Transaction {
  id: string;
  placedAt: string;
  settledAt?: string;
  fixture: string;
  competition: string;
  market: string;
  selection: string;
  bookmaker: string;
  odds: number;
  stake: number;
  modelProbability: number;
  evPct: number;
  status: "pending" | "won" | "lost" | "void";
  pnl: number;
}

export interface CalibrationBin {
  bin: string;
  meanProb: number;
  observed: number;
  count: number;
}

export interface NotificationLog {
  sentAt: string;
  category: string;
  title: string;
  status: "sent" | "failed";
}

export interface DataSourceStatus {
  name: string;
  purpose: string;
  status: "active" | "configured" | "not configured" | "error";
  lastSync: string;
  note: string;
}

export interface ClvRow {
  ledger_id: string;
  match_key: string | null;
  selection: string;
  taken_book: string;
  taken_odds: number;
  bet_status: string;
  match_date: string;
  played: boolean;
  closing_odds: number | null;
  clv_pct: number | null;
  clv_state: string;
}

export interface WorkflowRun {
  name: string;
  schedule: string;
  lastRun: string;
  status: "success" | "running" | "failed" | "scheduled";
}
