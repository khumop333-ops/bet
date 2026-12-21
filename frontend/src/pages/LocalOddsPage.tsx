import { useMemo, useState } from "react";
import { DEMO_NOTICE, bestPrices, fixtures } from "../data/mock";
import { Badge, FooterNote, SectionTitle, StatCard } from "../components/ui";

/**
 * Local Odds Desk — paste the price you actually see at your bookmaker
 * (Hollywoodbets, Betway, …) and instantly get the verdict the paper
 * bot would apply: EV, pass/fail vs the +2% floor, the minimum odds
 * that keep the edge, and the quarter-Kelly stake for your bankroll.
 * Log entries live in this browser only (localStorage) — nothing is sent
 * anywhere.
 */

type Outcome = "home" | "draw" | "away";
type Verdict = "BET" | "MARGINAL" | "PASS";

interface LogEntry {
  at: string;
  fixture: string;
  outcome: Outcome;
  book: string;
  odds: number;
  evPct: number;
  verdict: Verdict;
  stake: number;
}

const STORAGE_KEY = "edgefootball.local-odds-log";
const MIN_EV_PCT = 2;
const MIN_ODDS = 1.2;
const MAX_ODDS = 6;
const KELLY_FRACTION = 0.25;
const STAKE_CAP = 0.05;

function loadLog(): LogEntry[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    const parsed = raw ? (JSON.parse(raw) as LogEntry[]) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function saveLog(entries: LogEntry[]): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(entries));
  } catch {
    /* private mode / quota — log is a convenience, not critical data */
  }
}

function PageHead({ title, blurb }: { title: string; blurb: string }) {
  return (
    <div className="hero-strip">
      <div>
        <h2>◈ {title}</h2>
        <p>{blurb}</p>
      </div>
      <Badge tone="info">MODULE 05 · EXECUTION DESK</Badge>
    </div>
  );
}

const OUTCOMES: { key: Outcome; label: string }[] = [
  { key: "home", label: "Home win" },
  { key: "draw", label: "Draw" },
  { key: "away", label: "Away win" },
];

export function LocalOddsDesk() {
  const sorted = useMemo(
    () => [...fixtures].sort((a, b) => a.kickoffSast.localeCompare(b.kickoffSast)),
    [],
  );
  const [matchId, setMatchId] = useState(sorted[0]?.matchId ?? "");
  const [outcome, setOutcome] = useState<Outcome>("home");
  const [book, setBook] = useState("");
  const [oddsText, setOddsText] = useState("");
  const [bankrollText, setBankrollText] = useState("10000");
  const [log, setLog] = useState<LogEntry[]>(loadLog);

  const fixture = sorted.find((f) => f.matchId === matchId) ?? sorted[0];
  const p = fixture
    ? outcome === "home"
      ? fixture.model.probHome
      : outcome === "draw"
        ? fixture.model.probDraw
        : fixture.model.probAway
    : 0;

  const odds = parseFloat(oddsText);
  const bankroll = parseFloat(bankrollText) || 10000;
  const hasOdds = Number.isFinite(odds) && odds > 1;
  const fair = p > 0 ? 1 / p : 0;
  const minOdds = p > 0 ? 1.02 / p : 0;
  const evPct = hasOdds && p > 0 ? (p * odds - 1) * 100 : null;
  const verdict: Verdict | null =
    evPct === null ? null : evPct >= MIN_EV_PCT ? "BET" : evPct >= 0 ? "MARGINAL" : "PASS";
  const kelly =
    hasOdds && odds > 1 && p > 0
      ? Math.max((p * (odds - 1) - (1 - p)) / (odds - 1), 0) * KELLY_FRACTION
      : 0;
  const stake = Math.min(kelly, STAKE_CAP) * bankroll;
  const inBand = hasOdds && odds >= MIN_ODDS && odds <= MAX_ODDS;
  const best = fixture ? bestPrices(fixture)[outcome] : null;

  function logThis() {
    if (!fixture || evPct === null || !verdict) return;
    const entry: LogEntry = {
      at: new Date().toISOString().slice(0, 16).replace("T", " "),
      fixture: `${fixture.home} vs ${fixture.away}`,
      outcome,
      book: book.trim() || "—",
      odds,
      evPct: +evPct.toFixed(2),
      verdict,
      stake: +stake.toFixed(2),
    };
    const next = [entry, ...log].slice(0, 50);
    setLog(next);
    saveLog(next);
  }

  function clearLog() {
    setLog([]);
    saveLog([]);
  }

  const verdictTone = verdict === "BET" ? "ok" : verdict === "MARGINAL" ? "warn" : "err";

  return (
    <>
      <PageHead
        title="LOCAL ODDS DESK"
        blurb="Type the price your book actually pays — get the EV verdict, the odds floor, and the stake, instantly."
      />

      <div className="grid grid-4">
        <StatCard
          label="Model probability"
          value={`${(p * 100).toFixed(1)}%`}
          sub={OUTCOMES.find((o) => o.key === outcome)?.label ?? ""}
        />
        <StatCard label="Fair odds" value={fair ? fair.toFixed(2) : "—"} sub="1 ÷ model probability" />
        <StatCard
          label={`Odds needed for +${MIN_EV_PCT}%`}
          value={minOdds ? minOdds.toFixed(2) : "—"}
          tone={hasOdds ? (odds >= minOdds ? "pos" : "neg") : undefined}
          sub={hasOdds ? `you typed ${odds.toFixed(2)}` : "enter your price below"}
        />
        <StatCard
          label="¼-Kelly stake"
          value={stake > 0 ? `R${stake.toFixed(0)}` : "R0"}
          tone="acc"
          sub={`cap 5% of R${bankroll.toLocaleString()}`}
        />
      </div>

      <SectionTitle>Check a price</SectionTitle>
      <div className="card">
        <div className="field-row">
          <div className="field grow">
            <label htmlFor="lod-fixture">Fixture</label>
            <select
              id="lod-fixture"
              value={fixture?.matchId ?? ""}
              onChange={(e) => setMatchId(e.target.value)}
            >
              {sorted.map((f) => (
                <option key={f.matchId} value={f.matchId}>
                  {f.kickoffSast.slice(0, 10)} · {f.home} vs {f.away} ({f.competition})
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="lod-outcome">Selection</label>
            <select
              id="lod-outcome"
              value={outcome}
              onChange={(e) => setOutcome(e.target.value as Outcome)}
            >
              {OUTCOMES.map((o) => (
                <option key={o.key} value={o.key}>
                  {o.label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="lod-book">Your book</label>
            <input
              id="lod-book"
              placeholder="Hollywoodbets"
              value={book}
              onChange={(e) => setBook(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="lod-odds">Their odds</label>
            <input
              id="lod-odds"
              inputMode="decimal"
              placeholder="2.10"
              value={oddsText}
              onChange={(e) => setOddsText(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="lod-bankroll">Bankroll (ZAR)</label>
            <input
              id="lod-bankroll"
              inputMode="decimal"
              value={bankrollText}
              onChange={(e) => setBankrollText(e.target.value)}
            />
          </div>
          <button className="btn primary" onClick={logThis} disabled={verdict === null}>
            Log this price
          </button>
        </div>

        {evPct !== null && verdict && (
          <div className="desk-result">
            <div className={`verdict-big ${verdictTone === "ok" ? "pos" : verdictTone === "warn" ? "acc" : "neg"}`}>
              {verdict}
            </div>
            <div className="desk-math">
              <span>
                {p.toFixed(3)} × {odds.toFixed(2)} − 1 ={" "}
                <strong className={evPct >= 0 ? "pos" : "neg"}>
                  {evPct >= 0 ? "+" : ""}
                  {evPct.toFixed(2)}%
                </strong>
              </span>
              <span className="muted">
                fair {fair.toFixed(2)} · floor {minOdds.toFixed(2)} for +{MIN_EV_PCT}% · band{" "}
                {MIN_ODDS.toFixed(2)}–{MAX_ODDS.toFixed(2)}{" "}
                {!inBand && <strong className="neg">← outside paper band</strong>}
              </span>
              <span className="muted">
                scanner best:{" "}
                {best ? `${best[1].toFixed(2)} (${best[0]})` : "no price yet"} · your price{" "}
                {best && odds > best[1] ? "beats it ✓" : best ? "is below it" : ""}
              </span>
            </div>
          </div>
        )}
      </div>

      <SectionTitle>Session log</SectionTitle>
      <div className="card">
        {log.length === 0 ? (
          <div className="empty">No prices logged yet — check one above.</div>
        ) : (
          <>
            <div className="table-wrap">
              <table className="data">
                <thead>
                  <tr>
                    <th>Logged</th>
                    <th>Fixture</th>
                    <th>Sel</th>
                    <th>Book</th>
                    <th className="num">Odds</th>
                    <th className="num">EV</th>
                    <th>Verdict</th>
                    <th className="num">Stake</th>
                  </tr>
                </thead>
                <tbody>
                  {log.map((e, i) => (
                    <tr key={`${e.at}-${i}`}>
                      <td>{e.at}</td>
                      <td>{e.fixture}</td>
                      <td>{e.outcome}</td>
                      <td>{e.book}</td>
                      <td className="num">{e.odds.toFixed(2)}</td>
                      <td className={`num ${e.evPct >= 0 ? "pos" : "neg"}`}>
                        {e.evPct >= 0 ? "+" : ""}
                        {e.evPct.toFixed(2)}%
                      </td>
                      <td>
                        <Badge tone={e.verdict === "BET" ? "ok" : e.verdict === "MARGINAL" ? "warn" : "err"}>
                          {e.verdict}
                        </Badge>
                      </td>
                      <td className="num">R{e.stake.toFixed(0)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="row-end">
              <button className="btn" onClick={clearLog}>
                Clear log
              </button>
            </div>
          </>
        )}
      </div>

      <FooterNote>
        {DEMO_NOTICE} Log stays in this browser (localStorage) — nothing is uploaded.
      </FooterNote>
    </>
  );
}
