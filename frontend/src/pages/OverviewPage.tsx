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
          <h2>◈ MORNING BRIEFING · 20 DECEMBER 2026</h2>
          <p>
            {upcomingRows.length} fixtures analysed · 11 competitions · {upcomingRows.length * 9}{" "}
            markets evaluated · model status healthy
          </p>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <Badge tone="ok">
            <span className="dot" /> DATA ENGINE OK
          </Badge>
          <Badge tone="ok">
            <span className="dot" /> NTFY CONNECTED
          </Badge>
          <Badge tone="warn">ODDS COVERAGE · PARTIAL</Badge>
        </div>
      </div>

      <div className="grid grid-4">
        <StatCard
          label="Paper Balance"
          value={`R${portfolioSummary.balance.toLocaleString("en-ZA")}`}
          sub={
            <>
              <Trend value={portfolioSummary.roiPct} /> ROI · {portfolioSummary.openPositions} open
            </>
          }
          tone="acc"
          hint="ZAR"
        />
        <StatCard
          label="+EV Opportunities"
          value={valueBets.length}
          sub={`best ${valueBets[0] ? `+${valueBets[0].evPct.toFixed(1)}% ${valueBets[0].market}` : "—"}`}
          tone="pos"
          hint="model vs market"
        />
        <StatCard
          label="Settled Hit Rate"
          value={`${portfolioSummary.hitRatePct}%`}
          sub={`${portfolioSummary.settledCount} settled · ${settled.filter((s) => s.status === "won").length} won`}
          hint="paper only"
        />
        <StatCard
          label="Active Model"
          value="Dixon-Coles"
          sub={<>log loss {modelScores[1].logLoss} · ECE {modelScores[1].ece}</>}
          tone="info"
          hint="ensemble live"
        />
      </div>

      <SectionTitle>Market Intelligence · Top Value Signals</SectionTitle>
      <div className="card">
        <div className="card-title">
          <span>MODEL EDGE ON BEST AVAILABLE PRICE</span>
          <Link to="/market/scanner" className="hint info">
            open scanner →
          </Link>
        </div>
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Fixture</th>
                <th>Market</th>
                <th>Bookmaker</th>
                <th className="num">Best odds</th>
                <th className="num">Fair odds</th>
                <th className="num">Model p</th>
                <th className="num">EV</th>
                <th>Signal</th>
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
                      {b.evPct >= 5 ? "STRONG" : b.evPct >= 0 ? "VALUE" : "NO EDGE"}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <SectionTitle>Today's Fixtures · Model Probabilities</SectionTitle>
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">
            <span>NEXT UP (SAST)</span>
            <Link to="/analytics/today" className="hint info">
              all matches →
            </Link>
          </div>
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>KO</th>
                  <th>Fixture</th>
                  <th style={{ width: 150 }}>1X2 model</th>
                  <th className="num">H</th>
                  <th className="num">D</th>
                  <th className="num">A</th>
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
            <span>PORTFOLIO EQUITY · 30 SETTLEMENTS</span>
            <Link to="/portfolio/equity" className="hint info">
              full curve →
            </Link>
          </div>
          <div className="stat-value acc">R{portfolioSummary.balance.toLocaleString("en-ZA")}</div>
          <div className="stat-sub">
            start R{portfolioSummary.startBalance.toLocaleString("en-ZA")} · realised{" "}
            <Trend value={portfolioSummary.settledPnl} suffix="" /> ZAR · max DD{" "}
            {portfolioSummary.maxDrawdownPct}%
          </div>
          <Sparkline values={equityCurve} color="#ffb020" height={64} />
          <div className="kv" style={{ marginTop: 10 }}>
            <div className="kv-row">
              <span className="k">Open exposure</span>
              <span className="v">R{portfolioSummary.openStake.toLocaleString("en-ZA")}</span>
            </div>
            <div className="kv-row">
              <span className="k">Open positions</span>
              <span className="v">{pending.length}</span>
            </div>
            <div className="kv-row">
              <span className="k">Operating mode</span>
              <span className="v acc">PAPER · NO REAL FUNDS</span>
            </div>
          </div>
        </div>
      </div>

      <SectionTitle>Automation · Last Runs</SectionTitle>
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
        {DEMO_NOTICE} · EdgeFootball AI v0.1.0 · Africa/Johannesburg · ZAR · paper portfolio R10,000 ·
        no real wagering
      </FooterNote>
    </>
  );
}
