import { backtestSummary, DEMO_NOTICE, equityCurve, notificationLog, strategyRows } from "../data/mock";
import { Badge, FooterNote, LineChart, SectionTitle, StatCard } from "../components/ui";

function PageHead({ title, blurb }: { title: string; blurb: string }) {
  return (
    <div className="hero-strip">
      <div>
        <h2>◈ {title}</h2>
        <p>{blurb}</p>
      </div>
      <Badge tone="info">RESEARCH</Badge>
    </div>
  );
}

export function Backtesting() {
  return (
    <>
      <PageHead
        title="PRACTICE ON PAST MATCHES"
        blurb="We replay our model on old, unseen matches to see how the picks would have done — no hindsight, no sneak-peeking."
      />
      <div className="grid grid-4">
        <StatCard label="Test matches" value={backtestSummary.selections.toLocaleString("en-ZA")} sub={`${backtestSummary.settled} settled · ${backtestSummary.pending} waiting`} />
        <StatCard label="Profit" value={`+${backtestSummary.roiPct.toFixed(2)}%`} tone="pos" sub="on stakes" />
        <StatCard label="Win rate" value={`${backtestSummary.hitRatePct}%`} sub="finished picks" />
        <StatCard label="Biggest dip" value={`${backtestSummary.maxDrawdownPct}%`} tone="neg" sub="worst stretch" />
      </div>
      <SectionTitle>Balance line (test)</SectionTitle>
      <div className="card">
        <LineChart values={equityCurve} color="#ffb020" format={(v) => `R${v.toLocaleString("en-ZA")}`} />
        <div className="note">
          Forecast error on this replay: {backtestSummary.logLoss.toFixed(4)} · average value taken in{" "}
          {backtestSummary.avgEvPct.toFixed(1)}% · final-price check {backtestSummary.clvPct.toFixed(2)}%.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function StrategyTesting() {
  const best = [...strategyRows].sort((a, b) => b.roiPct - a.roiPct)[0];
  const smallest = [...strategyRows].sort((a, b) => a.dd - b.dd)[0];
  const bestWin = [...strategyRows].sort((a, b) => b.roiPct - a.roiPct)[0];
  return (
    <>
      <PageHead
        title="TRY DIFFERENT PLANS"
        blurb="Same model, different rules — compare staking styles on the same past matches."
      />
      <div className="grid grid-4">
        <StatCard label="Plans tested" value={strategyRows.length} sub="same test window" />
        <StatCard label="Best profit" value={`+${best.roiPct.toFixed(2)}%`} tone="pos" sub={best.strategy} />
        <StatCard label="Smallest dip" value={`${smallest.dd.toFixed(1)}%`} tone="acc" sub={smallest.strategy} />
        <StatCard label="Best win rate" value={`${bestWin.roiPct.toFixed(1)}%`} sub={bestWin.strategy} />
      </div>
      <SectionTitle>Plan comparison</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Plan</th>
                <th className="num">Profit</th>
                <th className="num">Biggest dip</th>
                <th className="num">Score</th>
                <th className="num">Picks</th>
                <th>Verdict</th>
              </tr>
            </thead>
            <tbody>
              {strategyRows.map((c) => (
                <tr key={c.strategy}>
                  <td>{c.strategy}</td>
                  <td className={`num ${c.roiPct >= 0 ? "pos" : "neg"}`}>+{c.roiPct.toFixed(2)}%</td>
                  <td className="num neg">{c.dd.toFixed(1)}%</td>
                  <td className="num">{c.sharpe.toFixed(2)}</td>
                  <td className="num">{c.n}</td>
                  <td>
                    <Badge tone={c.verdict === "rejected" ? "err" : c.verdict === "baseline" ? "" : "ok"}>
                      {c.verdict.toUpperCase()}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function HistoricalData() {
  return (
    <>
      <PageHead
        title="PAST MATCH DATA"
        blurb="Coverage of the seasons we've pulled in for training and testing."
      />
      <div className="grid grid-4">
        <StatCard label="Test window" value="90 days" sub="1,198 finished picks" />
        <StatCard label="Seasons stored" value="21" sub="2004/05 – 2024/25" />
        <StatCard label="Total records" value="38,412" tone="pos" sub="clean, passed checks" />
        <StatCard label="Removed (bad)" value="0" tone="neg" sub="none failed this run" />
      </div>
      <SectionTitle>By league (today's sample)</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>League</th>
                <th className="num">Matches tracked</th>
              </tr>
            </thead>
            <tbody>
              {[
                ["Premier League", 3],
                ["La Liga", 2],
                ["Bundesliga", 2],
                ["Serie A", 2],
                ["Ligue 1", 1],
                ["Eredivisie", 1],
                ["Süper Lig", 1],
              ].map(([l, c]) => (
                <tr key={l as string}>
                  <td>{l}</td>
                  <td className="num">{c}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="note">
          This is the demo sample. In live mode the counts come from the full season archive (thousands
          of matches per league).
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function StatisticalReports() {
  const received = notificationLog.filter((r) => r.status === "sent").length;
  return (
    <>
      <PageHead
        title="REPORTS SENT TO YOUR PHONE"
        blurb="The automatic messages the system has sent to your phone via ntfy — and whether they arrived."
      />
      <div className="grid grid-4">
        <StatCard label="Messages sent" value={notificationLog.length} sub="across categories" />
        <StatCard label="Delivered" value={`${received}/${notificationLog.length}`} tone="pos" sub="phone received" />
        <StatCard label="Categories" value={new Set(notificationLog.map((r) => r.category)).size} sub="morning · results · weekly · data" />
        <StatCard label="Last sent" value={notificationLog[0]?.sentAt.slice(0, 16) ?? "—"} sub="SA time" tone="info" />
      </div>
      <SectionTitle>Delivery log</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>When (SA time)</th>
                <th>Report</th>
                <th>Type</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {notificationLog.map((r, i) => (
                <tr key={i}>
                  <td className="num muted">{r.sentAt}</td>
                  <td>{r.title}</td>
                  <td className="muted">{r.category.replace("_", " ")}</td>
                  <td>
                    <Badge tone={r.status === "sent" ? "ok" : "err"}>
                      {r.status.toUpperCase()}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="note">
          Every report is sent only to the private ntfy address you set in the secret NTFY_TOPIC —
          nothing is posted publicly.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}
