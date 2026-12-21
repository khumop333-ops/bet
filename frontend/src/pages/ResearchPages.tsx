import { backtestSummary, DEMO_NOTICE, equityCurve, strategyRows } from "../data/mock";
import { Badge, FooterNote, LineChart, SectionTitle, StatCard, Trend } from "../components/ui";

function PageHead({ title, blurb }: { title: string; blurb: string }) {
  return (
    <div className="hero-strip">
      <div>
        <h2>◈ {title}</h2>
        <p>{blurb}</p>
      </div>
      <Badge tone="violet">RESEARCH</Badge>
    </div>
  );
}

export function Backtesting() {
  const s = backtestSummary;
  return (
    <>
      <PageHead
        title="BACKTESTING"
        blurb={`${s.period} · ${s.model} — every selection settled against closing results.`}
      />
      <div className="grid grid-4">
        <StatCard label="Simulated ROI" value={`+${s.roiPct}%`} tone="pos" sub={`${s.settled} settled of ${s.selections}`} />
        <StatCard label="Max drawdown" value={`${s.maxDrawdownPct}%`} tone="neg" sub="peak-to-trough, flat stakes" />
        <StatCard label="Avg estimated EV" value={`${s.avgEvPct}%`} sub="at entry" tone="acc" />
        <StatCard label="Hit rate" value={`${s.hitRatePct}%`} sub={`log loss ${s.logLoss} · CLV +${s.clvPct}%`} />
      </div>

      <SectionTitle>Equity (flat 1% stakes)</SectionTitle>
      <div className="card">
        <LineChart values={equityCurve} color="#16c784" format={(v) => `R${v.toLocaleString("en-ZA")}`} />
      </div>

      <SectionTitle>Quality Metrics</SectionTitle>
      <div className="grid grid-3">
        <div className="card">
          <div className="card-title">FORECAST QUALITY</div>
          <div className="kv">
            <div className="kv-row">
              <span className="k">Log loss</span>
              <span className="v">{s.logLoss}</span>
            </div>
            <div className="kv-row">
              <span className="k">Brier score</span>
              <span className="v">{s.brier}</span>
            </div>
            <div className="kv-row">
              <span className="k">Closing-line value</span>
              <span className="v pos">+{s.clvPct}%</span>
            </div>
          </div>
        </div>
        <div className="card">
          <div className="card-title">SELECTION FUNNEL</div>
          <div className="kv">
            <div className="kv-row">
              <span className="k">Candidates scanned</span>
              <span className="v">18,642</span>
            </div>
            <div className="kv-row">
              <span className="k">Passed EV filter</span>
              <span className="v">1,240</span>
            </div>
            <div className="kv-row">
              <span className="k">Settled</span>
              <span className="v">{s.settled}</span>
            </div>
            <div className="kv-row">
              <span className="k">Pending</span>
              <span className="v">{s.pending}</span>
            </div>
          </div>
        </div>
        <div className="card">
          <div className="card-title">MARKET SPLITS</div>
          <div className="kv">
            <div className="kv-row">
              <span className="k">1X2 ROI</span>
              <span className="v pos">+2.4%</span>
            </div>
            <div className="kv-row">
              <span className="k">Totals ROI</span>
              <span className="v pos">+4.1%</span>
            </div>
            <div className="kv-row">
              <span className="k">BTTS ROI</span>
              <span className="v pos">+3.3%</span>
            </div>
            <div className="kv-row">
              <span className="k">Double chance ROI</span>
              <span className="v neg">-0.8%</span>
            </div>
          </div>
        </div>
      </div>
      <div className="note">
        Out-of-sample only: models train on seasons N-2 and earlier, validate on N-1, test on the
        current season. Markets that fail their test are retired — assumed profitability is never
        enough.
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function StrategyTesting() {
  return (
    <>
      <PageHead
        title="STRATEGY TESTING"
        blurb="Stake-sizing and filter experiments on identical predictions — only survivors advance."
      />
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Strategy</th>
                <th className="num">ROI</th>
                <th className="num">Max DD</th>
                <th className="num">Sharpe</th>
                <th className="num">N</th>
                <th>Verdict</th>
              </tr>
            </thead>
            <tbody>
              {strategyRows.map((r) => (
                <tr key={r.strategy}>
                  <td>{r.strategy}</td>
                  <td className={`num ${r.roiPct >= 0 ? "pos" : "neg"}`}>
                    <Trend value={r.roiPct} />
                  </td>
                  <td className="num">{r.dd}%</td>
                  <td className={`num ${r.sharpe >= 1 ? "pos" : r.sharpe < 0 ? "neg" : ""}`}>{r.sharpe.toFixed(2)}</td>
                  <td className="num muted">{r.n}</td>
                  <td>
                    <Badge
                      tone={
                        r.verdict === "promising"
                          ? "ok"
                          : r.verdict === "rejected"
                            ? "err"
                            : r.verdict === "monitor"
                              ? "warn"
                              : ""
                      }
                    >
                      {r.verdict.toUpperCase()}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="note">
          "Rejected" strategies are removed from live paper trading. Nothing is promoted on ROI alone —
          sample size and drawdown must clear their gates too.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function HistoricalData() {
  const seasons = ["2025/26", "2024/25", "2023/24", "2022/23", "2021/22"];
  return (
    <>
      <PageHead
        title="HISTORICAL DATA"
        blurb="Ten seasons × eleven competitions of matches with bookmaker prices — the foundation of every model."
      />
      <div className="grid grid-4">
        <StatCard label="Matches stored" value="38,412" tone="acc" sub="clean rows after validation" />
        <StatCard label="Seasons" value="10" sub="2016/17 → 2025/26" />
        <StatCard label="Teams" value="324" sub="standardised names" />
        <StatCard label="Health" value="Good" tone="pos" sub="114 rejected · 0.3%" />
      </div>
      <SectionTitle>Recent Seasons</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Season</th>
                <th className="num">Rows</th>
                <th className="num">Valid</th>
                <th className="num">Rejected</th>
                <th className="num">Duplicates</th>
                <th className="num">Odds coverage</th>
                <th>Health</th>
              </tr>
            </thead>
            <tbody>
              {seasons.map((s, i) => {
                const rows = 4012 - i * 37;
                const dupes = 4 + i;
                const invalid = 18 + i * 3;
                return (
                  <tr key={s}>
                    <td>{s}</td>
                    <td className="num">{rows.toLocaleString("en-ZA")}</td>
                    <td className="num pos">{(rows - dupes - invalid).toLocaleString("en-ZA")}</td>
                    <td className="num">{invalid}</td>
                    <td className="num">{dupes}</td>
                    <td className="num">{(97.4 - i * 0.6).toFixed(1)}%</td>
                    <td>
                      <Badge tone="ok">GOOD</Badge>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="note">
          Source: football-data.co.uk free CSV archive (B365, Pinnacle, Interwetten, William Hill,
          Betfair, averages + closing lines). Downloaded nightly by <code>daily_update.yml</code>.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function StatisticalReports() {
  return (
    <>
      <PageHead
        title="STATISTICAL REPORTS"
        blurb="Generated summaries — each one also lands on your phone through ntfy."
      />
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">
            <span>MORNING INTELLIGENCE · 08:00 SAST</span>
            <Badge tone="ok">DAILY</Badge>
          </div>
          <pre style={{ margin: 0, fontFamily: "var(--mono)", fontSize: 12, lineHeight: 1.7, color: "var(--text)" }}>
{`◈ EDGEFOOTBALL AI

MORNING INTELLIGENCE REPORT

Fixtures analysed: 184
Competitions: 23
Markets evaluated: 2,208

Potential pricing differences: 12
Passed data quality checks: 6

Model status: Healthy
Database status: Updated
Odds coverage: Partial

Open dashboard for analysis.`}
          </pre>
        </div>
        <div className="card">
          <div className="card-title">
            <span>WEEKLY PERFORMANCE · SUNDAY</span>
            <Badge tone="info">WEEKLY</Badge>
          </div>
          <pre style={{ margin: 0, fontFamily: "var(--mono)", fontSize: 12, lineHeight: 1.7, color: "var(--text)" }}>
{`◈ WEEKLY PERFORMANCE

Period: Monday - Sunday

Paper selections: 48
Settled: 46
Pending: 2

Simulated ROI: +2.81%
Maximum drawdown: 4.2%
Average estimated EV: 6.8%

Best calibrated model:
Dixon-Coles

Full report available.`}
          </pre>
        </div>
      </div>
      <div className="note">
        Reports are built by <code>backend/notifications/reports.py</code> from live figures — the
        text above is the specification's illustrative format, not fabricated results.
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}
