import { DEMO_NOTICE, portfolioSummary, transactions } from "../data/mock";
import { clvRows, drawdownCurve, equityCurve } from "../data/mock";
import { Badge, FooterNote, LineChart, SectionTitle, StatCard } from "../components/ui";

function PageHead({ title, blurb }: { title: string; blurb: string }) {
  return (
    <div className="hero-strip">
      <div>
        <h2>◈ {title}</h2>
        <p>{blurb}</p>
      </div>
      <Badge tone="warn">PAPER PORTFOLIO · R10,000 · ZAR</Badge>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const tone = status === "won" ? "ok" : status === "lost" ? "err" : status === "void" ? "" : "info";
  return <Badge tone={tone as "ok" | "err" | "info" | ""}>{status.toUpperCase()}</Badge>;
}

function TransactionsTable({ rows }: { rows: typeof transactions }) {
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            <th>ID</th>
            <th>Placed</th>
            <th>Fixture</th>
            <th>Market</th>
            <th>Selection</th>
            <th>Book</th>
            <th className="num">Odds</th>
            <th className="num">Stake</th>
            <th className="num">Model p</th>
            <th className="num">EV</th>
            <th>Status</th>
            <th className="num">P/L</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((t) => (
            <tr key={t.id}>
              <td className="muted">{t.id}</td>
              <td className="num muted">{t.placedAt}</td>
              <td>{t.fixture}</td>
              <td className="muted">{t.market}</td>
              <td>{t.selection}</td>
              <td className="muted">{t.bookmaker}</td>
              <td className="num acc">{t.odds.toFixed(2)}</td>
              <td className="num">R{t.stake}</td>
              <td className="num">{(t.modelProbability * 100).toFixed(1)}%</td>
              <td className={`num ${t.evPct >= 0 ? "pos" : "neg"}`}>
                {t.evPct >= 0 ? "+" : ""}
                {t.evPct.toFixed(2)}%
              </td>
              <td>
                <StatusBadge status={t.status} />
              </td>
              <td className={`num ${t.pnl > 0 ? "pos" : t.pnl < 0 ? "neg" : "muted"}`}>
                {t.pnl > 0 ? "+" : ""}
                {t.pnl.toFixed(2)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function PaperPortfolio() {
  const pending = transactions.filter((t) => t.status === "pending");
  return (
    <>
      <PageHead
        title="PAPER PORTFOLIO"
        blurb="Simulated bankroll tracking model selections at available prices — zero real funds."
      />
      <div className="grid grid-4">
        <StatCard label="Balance" value={`R${portfolioSummary.balance.toLocaleString("en-ZA")}`} tone="acc" sub={`start R${portfolioSummary.startBalance.toLocaleString("en-ZA")}`} />
        <StatCard label="Realised P/L" value={`${portfolioSummary.settledPnl >= 0 ? "+" : ""}R${portfolioSummary.settledPnl}`} tone={portfolioSummary.settledPnl >= 0 ? "pos" : "neg"} sub={`${portfolioSummary.settledCount} settled`} />
        <StatCard label="Open exposure" value={`R${portfolioSummary.openStake}`} sub={`${pending.length} positions pending`} />
        <StatCard label="Hit rate" value={`${portfolioSummary.hitRatePct}%`} sub={`ROI ${portfolioSummary.roiPct >= 0 ? "+" : ""}${portfolioSummary.roiPct}%`} />
      </div>
      <SectionTitle>Open Positions</SectionTitle>
      <div className="card">
        {pending.length === 0 ? (
          <div className="empty">No open positions.</div>
        ) : (
          <TransactionsTable rows={pending} />
        )}
      </div>
      <SectionTitle>Recently Settled</SectionTitle>
      <div className="card">
        <TransactionsTable rows={transactions.filter((t) => t.status !== "pending").slice(0, 6)} />
        <div className="note">
          Stakes are deducted on placement and returned with winnings on settlement — exactly the
          ledger semantics of <code>backend/analytics/portfolio.py</code>.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

function ClvSection() {
  if (clvRows.length === 0) {
    return (
      <div className="card">
        <div className="empty">
          Awaiting first kickoff — closing lines appear once placed bets are played.
        </div>
      </div>
    );
  }
  const closed = clvRows.filter((r) => r.clv_pct != null);
  const avg = closed.length
    ? closed.reduce((s, r) => s + (r.clv_pct as number), 0) / closed.length
    : null;
  const beat = closed.filter((r) => (r.clv_pct as number) > 0).length;
  const awaiting = clvRows.filter((r) => r.clv_state === "awaiting_close").length;
  return (
    <>
      <div className="grid grid-3">
        <StatCard
          label="Average CLV"
          value={avg === null ? "—" : `${avg >= 0 ? "+" : ""}${avg.toFixed(2)}%`}
          tone={avg === null ? undefined : avg >= 0 ? "pos" : "neg"}
          sub={`${closed.length} closing line${closed.length === 1 ? "" : "s"}`}
        />
        <StatCard
          label="Beat the close"
          value={closed.length ? `${beat}/${closed.length}` : "—"}
          tone="acc"
          sub="took better than the final market price"
        />
        <StatCard label="Awaiting close" value={awaiting} sub="kickoff still pending" />
      </div>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Fixture</th>
                <th>Sel</th>
                <th className="num">Taken</th>
                <th>Book</th>
                <th className="num">Close</th>
                <th className="num">CLV</th>
                <th>State</th>
              </tr>
            </thead>
            <tbody>
              {clvRows.map((r) => {
                const parts = (r.match_key ?? "").split("|");
                const fixture = parts.length === 3 ? `${parts[1]} vs ${parts[2]}` : "—";
                return (
                  <tr key={r.ledger_id}>
                    <td>
                      {r.match_date} · {fixture}
                    </td>
                    <td>{r.selection}</td>
                    <td className="num">{r.taken_odds.toFixed(2)}</td>
                    <td>{r.taken_book}</td>
                    <td className="num">{r.closing_odds ? r.closing_odds.toFixed(2) : "—"}</td>
                    <td
                      className={`num ${r.clv_pct == null ? "" : r.clv_pct >= 0 ? "pos" : "neg"}`}
                    >
                      {r.clv_pct == null
                        ? "—"
                        : `${r.clv_pct >= 0 ? "+" : ""}${r.clv_pct.toFixed(2)}%`}
                    </td>
                    <td>
                      <Badge tone={r.clv_state === "awaiting_close" ? "info" : "ok"}>
                        {r.clv_state.replace("_", " ")}
                      </Badge>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}

export function Performance() {
  return (
    <>
      <PageHead
        title="PERFORMANCE"
        blurb="Aggregate results of the paper strategy across the tracked period."
      />
      <div className="grid grid-4">
        <StatCard label="ROI" value={`+${portfolioSummary.roiPct}%`} tone="pos" sub="on settled stakes" />
        <StatCard label="Hit rate" value={`${portfolioSummary.hitRatePct}%`} sub={`${portfolioSummary.settledCount} settled`} />
        <StatCard label="Max drawdown" value={`${portfolioSummary.maxDrawdownPct}%`} tone="neg" sub="equity peak-to-trough" />
        <StatCard label="Avg EV at entry" value="6.8%" tone="acc" sub="model estimate" />
      </div>
      <SectionTitle>Breakdown by Market</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Market</th>
                <th className="num">Selections</th>
                <th className="num">Won</th>
                <th className="num">Lost</th>
                <th className="num">Staked</th>
                <th className="num">P/L</th>
                <th className="num">ROI</th>
              </tr>
            </thead>
            <tbody>
              {[
                { m: "1X2", n: 42, w: 22, staked: 10650, pnl: 318 },
                { m: "Totals", n: 24, w: 14, staked: 5750, pnl: 442 },
                { m: "BTTS", n: 18, w: 11, staked: 4400, pnl: 315 },
                { m: "Double chance", n: 12, w: 9, staked: 4200, pnl: 236 },
                { m: "Draw no bet", n: 6, w: 3, staked: 1500, pnl: -142 },
              ].map((r) => (
                <tr key={r.m}>
                  <td>{r.m}</td>
                  <td className="num">{r.n}</td>
                  <td className="num pos">{r.w}</td>
                  <td className="num neg">{r.n - r.w}</td>
                  <td className="num">R{r.staked.toLocaleString("en-ZA")}</td>
                  <td className={`num ${r.pnl >= 0 ? "pos" : "neg"}`}>
                    {r.pnl >= 0 ? "+" : ""}R{r.pnl}
                  </td>
                  <td className={`num ${r.pnl >= 0 ? "pos" : "neg"}`}>
                    {((r.pnl / r.staked) * 100).toFixed(2)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <SectionTitle>Closing-Line Value</SectionTitle>
      <ClvSection />
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function EquityCurve() {
  const first = equityCurve[0];
  const last = equityCurve[equityCurve.length - 1];
  return (
    <>
      <PageHead
        title="EQUITY CURVE"
        blurb="Bankroll after every settlement — the single chart that tells the whole story."
      />
      <div className="grid grid-4">
        <StatCard label="Current" value={`R${last.toLocaleString("en-ZA")}`} tone="acc" sub="incl. open exposure" />
        <StatCard label="Peak" value={`R${Math.max(...equityCurve).toLocaleString("en-ZA")}`} tone="pos" sub="all-time high" />
        <StatCard label="Growth" value={`+${(((last - first) / first) * 100).toFixed(2)}%`} tone="pos" sub={`${equityCurve.length} points`} />
        <StatCard label="Stake size" value="1–2%" sub="of rolling balance" />
      </div>
      <SectionTitle>Equity</SectionTitle>
      <div className="card">
        <LineChart values={equityCurve} color="#ffb020" format={(v) => `R${v.toLocaleString("en-ZA")}`} />
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function Drawdown() {
  const maxDd = Math.max(...drawdownCurve);
  return (
    <>
      <PageHead
        title="DRAWDOWN"
        blurb="Distance below the running equity peak — the cost of variance, in percent."
      />
      <div className="grid grid-4">
        <StatCard label="Max drawdown" value={`${maxDd.toFixed(2)}%`} tone="neg" sub="worst peak-to-trough" />
        <StatCard label="Current drawdown" value={`${drawdownCurve[drawdownCurve.length - 1].toFixed(2)}%`} sub="from latest peak" />
        <StatCard label="Recoveries" value="4" sub="returned to new highs" tone="pos" />
        <StatCard label="Longest underwater" value="9 days" sub="14–23 Dec" />
      </div>
      <SectionTitle>Underwater Plot</SectionTitle>
      <div className="card">
        <LineChart values={drawdownCurve} color="#ea3943" format={(v) => `${v.toFixed(2)}%`} fill />
        <div className="note">
          Drawdown is measured on settled equity; open stakes reduce the displayed balance but are
          excluded from the peak calculation until settlement.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function TransactionHistory() {
  const settled = transactions.filter((t) => t.status !== "pending");
  return (
    <>
      <PageHead
        title="TRANSACTION HISTORY"
        blurb="Complete ledger of every paper placement and settlement."
      />
      <div className="grid grid-4">
        <StatCard label="Transactions" value={transactions.length} sub="tracked period" />
        <StatCard label="Settled" value={settled.length} sub={`${transactions.length - settled.length} pending`} />
        <StatCard label="Won" value={settled.filter((t) => t.status === "won").length} tone="pos" sub="settled wins" />
        <StatCard label="Lost" value={settled.filter((t) => t.status === "lost").length} tone="neg" sub="settled losses" />
      </div>
      <SectionTitle>Full Ledger</SectionTitle>
      <div className="card">
        <TransactionsTable rows={transactions} />
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}
