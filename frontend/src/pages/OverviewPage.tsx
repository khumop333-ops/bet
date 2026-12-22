import { Link } from "react-router-dom";
import {
  DEMO_NOTICE,
  portfolioSummary,
  transactions,
  upcomingRows,
  valueBets,
} from "../data/mock";
import { Badge, FooterNote, ProbBar, SectionTitle, Sparkline, StatCard, Trend } from "../components/ui";
import { equityCurve, modelScores, workflowRuns } from "../data/mock";

export default function OverviewPage() {
  const topBets = valueBets.slice(0, 5);
  const pending = transactions.filter((t) => t.status === "pending");
  const settled = transactions.filter((t) => t.status !== "pending");

  return (
    <>
      <div className="hero-strip">
        <div>
          <h2>◈ YOUR MORNING SUMMARY · 20 DECEMBER 2026</h2>
          <p>
            We looked at {upcomingRows.length} matches across 11 leagues and checked{" "}
            {upcomingRows.length * 9} different bet types. The prediction engine is healthy.
          </p>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <Badge tone="ok">
            <span className="dot" /> DATA OK
          </Badge>
          <Badge tone="ok">
            <span className="dot" /> PHONE ALERTS ON
          </Badge>
          <Badge tone="warn">PRICES · PARTIAL</Badge>
        </div>
      </div>

      <div className="grid grid-4">
        <StatCard
          label="Practice balance"
          value={`R${portfolioSummary.balance.toLocaleString("en-ZA")}`}
          sub={
            <>
              <Trend value={portfolioSummary.roiPct} /> profit · {portfolioSummary.openPositions} open
            </>
          }
          tone="acc"
          hint="Your make-believe money (no real funds)"
        />
        <StatCard
          label="Good-value picks"
          value={valueBets.length}
          sub={`best ${valueBets[0] ? `+${valueBets[0].evPct.toFixed(1)}% ${valueBets[0].market}` : "—"}`}
          tone="pos"
          hint="Where our guess beats the best price on offer"
        />
        <StatCard
          label="Win rate (finished)"
          value={`${portfolioSummary.hitRatePct}%`}
          sub={`${portfolioSummary.settledCount} finished · ${settled.filter((s) => s.status === "won").length} won`}
          hint="Practice picks only"
        />
        <StatCard
          label="Prediction engine"
          value="Dixon-Coles"
          sub={<>forecast error {modelScores[1].logLoss} · honesty {modelScores[1].ece}</>}
          tone="info"
          hint="The computer method we use most"
        />
      </div>

      <SectionTitle>Best Value Picks</SectionTitle>
      <div className="card">
        <div className="card-title">
          <span>WHERE OUR GUESS BEATS THE BEST PRICE</span>
          <Link to="/market/scanner" className="hint info">
            open finder →
          </Link>
        </div>
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Match</th>
                <th>Bet type</th>
                <th>Site</th>
                <th className="num">Best price</th>
                <th className="num">Fair price</th>
                <th className="num">Our chance</th>
                <th className="num">Value</th>
                <th>Verdict</th>
              </tr>
            </thead>
            <tbody>
              {topBets.map((b, i) => (
                <tr key={`${b.matchId}-${b.market}-${i}`}>
                  <td>
                    {b.fixture} <span className="muted">· {b.competition}</span>
                  </td>
                  <td style={{ textTransform: "uppercase" }}>{b.market}</td>
                  <td>{b.bookmaker}</td>
                  <td className="num acc">{b.odds.toFixed(2)}</td>
                  <td className="num">{b.fairOdds.toFixed(2)}</td>
                  <td className="num">{(b.modelProbability * 100).toFixed(1)}%</td>
                  <td className={`num ${b.evPct >= 0 ? "pos" : "neg"}`}>
                    {b.evPct >= 0 ? "+" : ""}
                    {b.evPct.toFixed(2)}%
                  </td>
                  <td>
                    <Badge tone={b.evPct >= 5 ? "ok" : b.evPct >= 0 ? "info" : ""}>
                      {b.evPct >= 5 ? "STRONG VALUE" : b.evPct >= 0 ? "WORTH A LOOK" : "NO EDGE"}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <SectionTitle>Today's Matches · Our Predictions</SectionTitle>
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">
            <span>COMING UP (SA time)</span>
            <Link to="/analytics/today" className="hint info">
              all matches →
            </Link>
          </div>
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Kick-off</th>
                  <th>Match</th>
                  <th style={{ width: 150 }}>Our prediction</th>
                  <th className="num">Home</th>
                  <th className="num">Draw</th>
                  <th className="num">Away</th>
                </tr>
              </thead>
              <tbody>
                {upcomingRows.slice(0, 6).map((r) => (
                  <tr key={r.fixture}>
                    <td className="num muted">{r.kickoffSast.slice(11)}</td>
                    <td>{r.fixture}</td>
                    <td>
                      <ProbBar home={r.probHome} draw={r.probDraw} away={r.probAway} />
                    </td>
                    <td className="num">{r.probHome.toFixed(2)}</td>
                    <td className="num">{r.probDraw.toFixed(2)}</td>
                    <td className="num">{r.probAway.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-title">
            <span>PRACTICE BALANCE · 30 SETTLED</span>
            <Link to="/portfolio/equity" className="hint info">
              full chart →
            </Link>
          </div>
          <div className="stat-value acc">R{portfolioSummary.balance.toLocaleString("en-ZA")}</div>
          <div className="stat-sub">
            start R{portfolioSummary.startBalance.toLocaleString("en-ZA")} · profit/loss{" "}
            <Trend value={portfolioSummary.settledPnl} suffix="" /> rand · biggest dip{" "}
            {portfolioSummary.maxDrawdownPct}%
          </div>
          <Sparkline values={equityCurve} color="#ffb020" height={64} />
          <div className="kv" style={{ marginTop: 10 }}>
            <div className="kv-row">
              <span className="k">Money still in play</span>
              <span className="v">R{portfolioSummary.openStake.toLocaleString("en-ZA")}</span>
            </div>
            <div className="kv-row">
              <span className="k">Open picks</span>
              <span className="v">{pending.length}</span>
            </div>
            <div className="kv-row">
              <span className="k">Mode</span>
              <span className="v acc">PRACTICE · NO REAL MONEY</span>
            </div>
          </div>
        </div>
      </div>

      <SectionTitle>Daily Jobs · Last Runs</SectionTitle>
      <div className="grid grid-3">
        {workflowRuns.slice(0, 3).map((w) => (
          <div className="card" key={w.name}>
            <div className="card-title">
              <span>{w.name}</span>
              <Badge tone={w.status === "success" ? "ok" : w.status === "failed" ? "err" : "info"}>
                {w.status.toUpperCase()}
              </Badge>
            </div>
            <div className="stat-sub">schedule: {w.schedule}</div>
            <div className="stat-sub">last: {w.lastRun}</div>
          </div>
        ))}
      </div>

      <FooterNote>
        {DEMO_NOTICE} · EdgeFootball AI v0.1.0 · South Africa · rand · practice balance R10,000 ·
        no real betting
      </FooterNote>
    </>
  );
}
