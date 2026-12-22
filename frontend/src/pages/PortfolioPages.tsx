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
      <Badge tone="warn">PRACTICE PICKS · R10,000 · RAND</Badge>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const tone = status === "won" ? "ok" : status === "lost" ? "err" : status === "void" ? "" : "info";
  const label =
    status === "won" ? "WON" : status === "lost" ? "LOST" : status === "void" ? "VOID" : "WAITING";
  return <Badge tone={tone as "ok" | "err" | "info" | ""}>{label}</Badge>;
}

function TransactionsTable({ rows }: { rows: typeof transactions }) {
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            <th>Ref</th>
            <th>Placed</th>
            <th>Match</th>
            <th>Bet type</th>
            <th>Pick</th>
            <th>Site</th>
            <th className="num">Price</th>
            <th className="num">Stake</th>
            <th className="num">Our chance</th>
            <th className="num">Value</th>
            <th>Status</th>
            <th className="num">Profit/Loss</th>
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
        title="PRACTICE PICKS JOURNAL"
        blurb="A make-believe record of the picks our model would take at the prices on offer — no real money."
      />
      <div className="grid grid-4">
        <StatCard label="Balance" value={`R${portfolioSummary.balance.toLocaleString("en-ZA")}`} tone="acc" sub={`start R${portfolioSummary.startBalance.toLocaleString("en-ZA")}`} />
        <StatCard label="Profit / loss (done)" value={`${portfolioSummary.settledPnl >= 0 ? "+" : ""}R${portfolioSummary.settledPnl}`} tone={portfolioSummary.settledPnl >= 0 ? "pos" : "neg"} sub={`${portfolioSummary.settledCount} settled`} />
        <StatCard label="Money still in play" value={`R${portfolioSummary.openStake}`} sub={`${pending.length} picks waiting`} />
        <StatCard label="Win rate" value={`${portfolioSummary.hitRatePct}%`} sub={`profit ${portfolioSummary.roiPct >= 0 ? "+" : ""}${portfolioSummary.roiPct}%`} />
      </div>
      <SectionTitle>Open Picks</SectionTitle>
      <div className="card">
        {pending.length === 0 ? (
          <div className="empty">No open picks.</div>
        ) : (
          <TransactionsTable rows={pending} />
        )}
      </div>
      <SectionTitle>Recently Finished</SectionTitle>
      <div className="card">
        <TransactionsTable rows={transactions.filter((t) => t.status !== "pending").slice(0, 6)} />
        <div className="note">
          We take the stake out when you place, and return it with winnings when it settles — exactly
          like a real ledger.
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
          Waiting for the first match to kick off — final prices show up once placed picks are played.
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
          label="Avg price vs final"
          value={avg === null ? "—" : `${avg >= 0 ? "+" : ""}${avg.toFixed(2)}%`}
          tone={avg === null ? undefined : avg >= 0 ? "pos" : "neg"}
          sub={`${closed.length} final price${closed.length === 1 ? "" : "s"}`}
        />
        <StatCard
          label="Beat the final price"
          value={closed.length ? `${beat}/${closed.length}` : "—"}
          tone="acc"
          sub="took better than the final market price"
        />
        <StatCard label="Awaiting final price" value={awaiting} sub="kickoff still pending" />
      </div>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Match</th>
                <th>Pick</th>
                <th className="num">Taken</th>
                <th>Site</th>
                <th className="num">Final</th>
                    <th className="num">Price vs final</th>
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
        title="RESULTS"
        blurb="How the practice strategy has done over the period we've tracked."
      />
      <div className="grid grid-4">
        <StatCard label="Profit" value={`+${portfolioSummary.roiPct}%`} tone="pos" sub="on settled stakes" />
        <StatCard label="Win rate" value={`${portfolioSummary.hitRatePct}%`} sub={`${portfolioSummary.settledCount} settled`} />
        <StatCard label="Biggest dip" value={`${portfolioSummary.maxDrawdownPct}%`} tone="neg" sub="from high to low" />
        <StatCard label="Avg value at entry" value="6.8%" tone="acc" sub="our estimate" />
      </div>
      <SectionTitle>Breakdown by Bet Type</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Bet type</th>
                <th className="num">Picks</th>
                <th className="num">Won</th>
                <th className="num">Lost</th>
                <th className="num">Staked</th>
                <th className="num">Profit/Loss</th>
                <th className="num">Profit</th>
              </tr>
            </thead>
            <tbody>
              {[
                { m: "Result", n: 42, w: 22, staked: 10650, pnl: 318 },
                { m: "Totals", n: 24, w: 14, staked: 5750, pnl: 442 },
                { m: "Both score", n: 18, w: 11, staked: 4400, pnl: 315 },
                { m: "Two outcomes", n: 12, w: 9, staked: 4200, pnl: 236 },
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

      <SectionTitle>Price vs Final Price</SectionTitle>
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
        title="BALANCE OVER TIME"
        blurb="Your practice balance after every settled pick — the one chart that sums it all up."
      />
      <div className="grid grid-4">
        <StatCard label="Now" value={`R${last.toLocaleString("en-ZA")}`} tone="acc" sub="incl. money still in play" />
        <StatCard label="Peak" value={`R${Math.max(...equityCurve).toLocaleString("en-ZA")}`} tone="pos" sub="best ever" />
        <StatCard label="Growth" value={`+${(((last - first) / first) * 100).toFixed(2)}%`} tone="pos" sub={`${equityCurve.length} checks`} />
        <StatCard label="Stake size" value="1–2%" sub="of running balance" />
      </div>
      <SectionTitle>Balance</SectionTitle>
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
        title="BIGGEST DIP"
        blurb="How far the balance fell from its highest point — the wobble, measured as a percentage."
      />
      <div className="grid grid-4">
        <StatCard label="Biggest dip ever" value={`${maxDd.toFixed(2)}%`} tone="neg" sub="worst high-to-low" />
        <StatCard label="Current dip" value={`${drawdownCurve[drawdownCurve.length - 1].toFixed(2)}%`} sub="from latest high" />
        <StatCard label="Recoveries" value="4" sub="climbed back to records" tone="pos" />
        <StatCard label="Longest stretch down" value="9 days" sub="14–23 Dec" />
      </div>
      <SectionTitle>Dip Chart</SectionTitle>
      <div className="card">
        <LineChart values={drawdownCurve} color="#ea3943" format={(v) => `${v.toFixed(2)}%`} fill />
        <div className="note">
          The dip is measured on settled balance; open stakes lower the shown balance but aren't
          counted in the high until they settle.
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
        title="PICK HISTORY"
        blurb="The full list of every practice pick placed and settled."
      />
      <div className="grid grid-4">
        <StatCard label="Picks" value={transactions.length} sub="tracked period" />
        <StatCard label="Finished" value={settled.length} sub={`${transactions.length - settled.length} waiting`} />
        <StatCard label="Won" value={settled.filter((t) => t.status === "won").length} tone="pos" sub="settled wins" />
        <StatCard label="Lost" value={settled.filter((t) => t.status === "lost").length} tone="neg" sub="settled losses" />
      </div>
      <SectionTitle>Full List</SectionTitle>
      <div className="card">
        <TransactionsTable rows={transactions} />
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}
