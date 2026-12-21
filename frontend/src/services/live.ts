/**
 * Live-data loader — runs once before first render.
 *
 * Pulls the dashboard's tables/views from Supabase and swaps them into the
 * demo store (`data/mock.ts` → `applyLive`). Anything missing or failing
 * keeps its demo placeholder, so the UI never breaks. Returns true when at
 * least one live section replaced demo data.
 */

import type {
  ClvRow,
  DataSourceStatus,
  Fixture,
  Transaction,
  ValueBet,
  WorkflowRun,
} from "../types";
import { applyLive } from "../data/mock";
import { sbSelect, supabaseConfigured } from "./supabase";

const DAY = 86_400_000;
const iso = (d: Date) => d.toISOString().slice(0, 10);
const sast = (isoDateTime: string): string => {
  const t = new Date(isoDateTime);
  if (Number.isNaN(t.getTime())) return isoDateTime.slice(0, 16).replace("T", " ");
  t.setHours(t.getHours() + 2); // UTC → Africa/Johannesburg (no DST)
  return t.toISOString().slice(0, 16).replace("T", " ");
};

interface MatchRow {
  match_id: string;
  match_date: string;
  kickoff: string | null;
  home_goals: number | null;
  away_goals: number | null;
  played: boolean;
  home: string;
  away: string;
  competition: string;
  competition_key: string;
  country: string | null;
  prob_home: number | null;
  prob_draw: number | null;
  prob_away: number | null;
  expected_home_goals: number | null;
  expected_away_goals: number | null;
}

interface OddsRow {
  match_id: string;
  bookmaker: string;
  selection: string;
  odds: number;
  observed_at: string;
  source?: string;
}

interface ValueBetRow {
  match_id: string;
  match_date: string;
  home: string;
  away: string;
  competition: string;
  market: string;
  bookmaker: string;
  odds: number;
  model_probability: number | null;
  ev_pct: number | null;
}

interface MoverRow {
  fixture: string;
  market: string;
  sharp: string;
  open: number;
  close: number;
  move_pct: number | null;
}

interface BetRow {
  ledger_id: string;
  match_key: string | null;
  placed_at: string;
  settled_at: string | null;
  competition: string | null;
  market: string;
  selection: string;
  bookmaker: string | null;
  odds: number;
  stake: number;
  model_probability: number | null;
  ev_pct: number | null;
  status: string;
  pnl: number | null;
}

interface EquityRow {
  captured_at: string;
  balance: number;
}

interface QualityRow {
  created_at: string;
  rows_out: number;
  health: string;
}

function pricesByBook(rows: OddsRow[]): Fixture["prices"] {
  // Latest observation per (book, selection), pivoted to the UI shape.
  const byBook = new Map<string, { home?: number; draw?: number; away?: number; at: Map<string, string> }>();
  for (const r of rows) {
    if (r.selection !== "home" && r.selection !== "draw" && r.selection !== "away") continue;
    let entry = byBook.get(r.bookmaker);
    if (!entry) {
      entry = { at: new Map() };
      byBook.set(r.bookmaker, entry);
    }
    const prevAt = entry.at.get(r.selection);
    if (!prevAt || r.observed_at >= prevAt) {
      (entry as Record<string, unknown>)[r.selection] = r.odds;
      entry.at.set(r.selection, r.observed_at);
    }
  }
  const out: Fixture["prices"] = [];
  for (const [bookmaker, e] of byBook) {
    if (e.home && e.draw && e.away) {
      out.push({ bookmaker, home: e.home, draw: e.draw, away: e.away });
    }
  }
  return out;
}

async function loadFixtures(): Promise<Fixture[] | undefined> {
  const since = iso(new Date(Date.now() - 3 * DAY));
  const until = iso(new Date(Date.now() + 21 * DAY));
  const matches = await sbSelect<MatchRow>("match_view", {
    filters: { match_date: `gte.${since}` },
    order: "match_date.asc",
    limit: 400,
  });
  const upcoming = matches.filter(
    (m) => m.match_date <= until && !m.played && m.prob_home != null,
  );
  if (!upcoming.length) return undefined;

  const ids = upcoming.map((m) => m.match_id);
  const odds = await sbSelect<OddsRow>("odds_snapshots", {
    filters: { match_id: `in.(${ids.join(",")})` },
    order: "observed_at.asc",
    limit: 3000,
  });
  const oddsByMatch = new Map<string, OddsRow[]>();
  for (const o of odds) {
    const list = oddsByMatch.get(o.match_id) ?? [];
    list.push(o);
    oddsByMatch.set(o.match_id, list);
  }

  return upcoming.map<Fixture>((m) => ({
    matchId: m.match_id,
    kickoffSast: m.kickoff ? sast(m.kickoff) : `${m.match_date} 00:00`,
    competition: m.competition,
    country: m.country ?? "",
    home: m.home,
    away: m.away,
    prices: pricesByBook(oddsByMatch.get(m.match_id) ?? []),
    model: {
      probHome: m.prob_home ?? 0,
      probDraw: m.prob_draw ?? 0,
      probAway: m.prob_away ?? 0,
      homeLambda: m.expected_home_goals ?? 0,
      awayLambda: m.expected_away_goals ?? 0,
    },
  }));
}

async function loadValueBets(): Promise<ValueBet[] | undefined> {
  const rows = await sbSelect<ValueBetRow>("value_bets", {
    order: "ev_pct.desc",
    limit: 50,
  });
  if (!rows.length) return undefined;
  return rows
    .filter((r) => r.model_probability != null && r.ev_pct != null)
    .map<ValueBet>((r) => ({
      matchId: r.match_id,
      fixture: `${r.home} vs ${r.away}`,
      competition: r.competition,
      market: r.market as ValueBet["market"],
      bookmaker: r.bookmaker,
      odds: r.odds,
      modelProbability: r.model_probability as number,
      fairOdds: +(1 / (r.model_probability as number)).toFixed(2),
      evPct: r.ev_pct as number,
    }));
}

async function loadMovers() {
  const rows = await sbSelect<MoverRow>("price_movers", {
    order: "move_pct.desc",
    limit: 30,
  });
  if (!rows.length) return undefined;
  return rows
    .filter((r) => r.move_pct != null)
    .map((r) => ({
      fixture: r.fixture,
      market: r.market,
      open: r.open,
      close: r.close,
      move: r.move_pct as number,
      sharp: r.sharp,
    }));
}

async function loadTransactions(): Promise<Transaction[] | undefined> {
  const rows = await sbSelect<BetRow>("paper_bets", {
    order: "placed_at.desc",
    limit: 200,
  });
  if (!rows.length) return undefined;
  return rows.map<Transaction>((r) => {
    const parts = (r.match_key ?? "").split("|");
    const fixture = parts.length === 3 ? `${parts[1]} vs ${parts[2]}` : (r.match_key ?? "—");
    const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
    return {
      id: r.ledger_id,
      placedAt: sast(r.placed_at),
      settledAt: r.settled_at ? sast(r.settled_at) : undefined,
      fixture,
      competition: r.competition ?? "",
      market: r.market,
      selection: cap(r.selection),
      bookmaker: r.bookmaker ?? "—",
      odds: r.odds,
      stake: r.stake,
      modelProbability: r.model_probability ?? 0,
      evPct: r.ev_pct ?? 0,
      status: r.status as Transaction["status"],
      pnl: r.pnl ?? 0,
    };
  });
}

async function loadEquity(): Promise<number[] | undefined> {
  const rows = await sbSelect<EquityRow>("equity_snapshots", {
    order: "captured_at.asc",
    limit: 500,
  });
  if (rows.length < 2) return undefined;
  return rows.map((r) => r.balance);
}

async function loadDataSources(): Promise<DataSourceStatus[] | undefined> {
  const quality = await sbSelect<QualityRow>("data_quality_reports", {
    order: "created_at.desc",
    limit: 1,
  });
  if (!quality.length) return undefined;
  const q = quality[0];
  const lastSync = `${sast(q.created_at)} SAST`;

  let oddsFeedStatus: DataSourceStatus["status"] = "configured";
  let oddsFeedNote = "Nightly fetch from 06:30 — awaiting first pull";
  try {
    const probe = await sbSelect("odds_snapshots", {
      filters: { source: "eq.the-odds-api" },
      limit: 1,
    });
    if (probe.length) {
      oddsFeedStatus = "active";
      oddsFeedNote = "Live h2h prices · source the-odds-api";
    }
  } catch {
    /* keep optimistic default */
  }

  return [
    {
      name: "football-data.co.uk",
      purpose: "Historical matches + bookmaker prices",
      status: q.health === "Good" ? "active" : "configured",
      lastSync,
      note: `${q.rows_out.toLocaleString()} rows · health ${q.health}`,
    },
    {
      name: "ntfy.sh",
      purpose: "Android push notifications",
      status: "active",
      lastSync,
      note: "Topic set in GitHub Secrets",
    },
    {
      name: "API-Football",
      purpose: "Live fixtures & results (Tier 2/3)",
      status: "not configured",
      lastSync: "—",
      note: "Add API_FOOTBALL_KEY to enable",
    },
    {
      name: "Supabase",
      purpose: "Cloud database (odds, predictions, portfolio)",
      status: "active",
      lastSync,
      note: "RLS public read · dashboard views live",
    },
    {
      name: "The Odds API",
      purpose: "Live international bookmaker prices",
      status: oddsFeedStatus,
      lastSync: oddsFeedStatus === "active" ? lastSync : "—",
      note: oddsFeedNote,
    },
    {
      name: "Bet365 / William Hill / Betfair",
      purpose: "International price comparison",
      status: "configured",
      lastSync: "historical columns",
      note: "Closing lines from football-data",
    },
  ];
}

async function loadWorkflowRuns(): Promise<WorkflowRun[] | undefined> {
  const res = await fetch(
    "https://api.github.com/repos/khumop333-ops/bet/actions/runs?per_page=30",
    { headers: { Accept: "application/vnd.github+json" } },
  );
  if (!res.ok) return undefined;
  const data = (await res.json()) as {
    workflow_runs: { name: string; status: string; conclusion: string | null; updated_at: string }[];
  };
  const wanted: { name: string; schedule: string }[] = [
    { name: "system_test", schedule: "manual" },
    { name: "EdgeFootball AI - Daily Data Update", schedule: "06:30 SAST daily" },
    { name: "EdgeFootball AI - Predictions & Morning Report", schedule: "08:00 SAST daily" },
    { name: "EdgeFootball AI - Results Settlement", schedule: "23:30 SAST daily" },
    { name: "EdgeFootball AI - Weekly Training & Report", schedule: "20:00 SAST Sunday" },
  ];
  const runs: WorkflowRun[] = [];
  for (const wf of wanted) {
    const hit = data.workflow_runs.find((r) => r.name === wf.name);
    if (!hit) continue;
    const status: WorkflowRun["status"] =
      hit.status === "completed"
        ? hit.conclusion === "success"
          ? "success"
          : "failed"
        : "running";
    runs.push({ name: wf.name.replace(/^EdgeFootball AI - /, "").toLowerCase().replace(/ & /g, "_").replace(/ /g, "_"), schedule: wf.schedule, lastRun: sast(hit.updated_at), status });
  }
  return runs.length ? runs : undefined;
}

async function loadClv(): Promise<ClvRow[] | undefined> {
  const rows = await sbSelect<ClvRow>("clv_view", {
    order: "match_date.asc",
    limit: 200,
  });
  return rows.length ? rows : undefined;
}

export async function loadLiveData(): Promise<boolean> {
  if (!supabaseConfigured) return false;
  let applied = false;
  try {
    const [fixtures, valueBets, movers, transactions, equity, dataSources, workflowRuns, clvRows] =
      await Promise.all([
        loadFixtures().catch(() => undefined),
        loadValueBets().catch(() => undefined),
        loadMovers().catch(() => undefined),
        loadTransactions().catch(() => undefined),
        loadEquity().catch(() => undefined),
        loadDataSources().catch(() => undefined),
        loadWorkflowRuns().catch(() => undefined),
        loadClv().catch(() => undefined),
      ]);
    applyLive({
      notice:
        "Live data from Supabase · demo placeholders remain where a section has no data yet.",
      fixtures,
      valueBets,
      priceMovers: movers,
      transactions,
      equity,
      dataSources,
      workflowRuns,
      clvRows,
    });
    applied = Boolean(
      fixtures || valueBets || movers || transactions || equity || dataSources || workflowRuns || clvRows,
    );
  } catch {
    return false;
  }
  return applied;
}
