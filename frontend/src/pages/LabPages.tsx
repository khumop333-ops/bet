import { calibrationBins, DEMO_NOTICE, featureImportance, modelScores } from "../data/mock";
import { Badge, BarList, FooterNote, SectionTitle, StatCard } from "../components/ui";

function PageHead({ title, blurb }: { title: string; blurb: string }) {
  return (
    <div className="hero-strip">
      <div>
        <h2>◈ {title}</h2>
        <p>{blurb}</p>
      </div>
      <Badge tone="violet">THE PREDICTION ENGINE</Badge>
    </div>
  );
}

const featureLabel: Record<string, string> = {
  elo_difficulty_adjusted: "Strength difference (adjusted)",
  home_elo_advantage: "Home strength advantage",
  form_5_home: "Home form (last 5)",
  form_5_away: "Away form (last 5)",
  rest_days_home: "Home rest days",
  rest_days_away: "Away rest days",
  attack_strength_home: "Home attack strength",
  defence_strength_away: "Away defence strength",
  xg_diff_last_5: "Expected-goals gap (last 5)",
  venue: "Venue",
};

export function PredictionModels() {
  return (
    <>
      <PageHead
        title="HOW WE PREDICT"
        blurb="The set of methods we use to forecast matches — statistical engines now, machine learning optional."
      />
      <div className="grid grid-3">
        {modelScores.map((m) => (
          <div className="card" key={m.model}>
            <div className="card-title">
              <span>{m.model}</span>
              <Badge tone={m.status === "active" ? "ok" : m.status === "candidate" ? "info" : ""}>
                {m.status.toUpperCase()}
              </Badge>
            </div>
            <div className="kv">
              <div className="kv-row">
                <span className="k">Forecast error</span>
                <span className="v">{m.logLoss.toFixed(4)} <span className="muted">· lower is better</span></span>
              </div>
              <div className="kv-row">
                <span className="k">Overall guess error</span>
                <span className="v">{m.brier.toFixed(4)} <span className="muted">· lower is better</span></span>
              </div>
              <div className="kv-row">
                <span className="k">Honesty score</span>
                <span className="v">{m.ece.toFixed(3)} <span className="muted">· closer to 0 is better</span></span>
              </div>
              <div className="kv-row">
                <span className="k">Practice profit</span>
                <span className={`v ${m.roiPct >= 0 ? "pos" : "neg"}`}>{m.roiPct >= 0 ? "+" : ""}{m.roiPct.toFixed(2)}%</span>
              </div>
              <div className="kv-row">
                <span className="k">Test sample</span>
                <span className="v">{m.matches.toLocaleString("en-ZA")}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
      <div className="note">
        XGBoost is still optional: add backend/requirements-ml.txt to the training job to switch on
        Module 06. The statistical engines run with the basic setup only.
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function ModelComparison() {
  const bestLoss = Math.min(...modelScores.map((m) => m.logLoss));
  const bestRoi = Math.max(...modelScores.map((m) => m.roiPct));
  return (
    <>
      <PageHead
        title="COMPARE THE METHODS"
        blurb="Side by side on the same unseen matches — lower forecast error wins, profit breaks ties."
      />
      <div className="grid grid-4">
        <StatCard label="Best forecast error" value={bestLoss.toFixed(4)} tone="pos" sub={modelScores.find((m) => m.logLoss === bestLoss)?.model} />
        <StatCard label="Best practice profit" value={`+${bestRoi.toFixed(2)}%`} tone="acc" sub={modelScores.find((m) => m.roiPct === bestRoi)?.model} />
        <StatCard label="Test window" value="90 days" sub="1,198 finished picks" />
        <StatCard label="Blend weight" value="35/45/20" sub="Poisson / DC / Elo" tone="info" />
      </div>
      <SectionTitle>Leaderboard</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Method</th>
                <th className="num">Forecast error ↓</th>
                <th className="num">Guess error ↓</th>
                <th className="num">Honesty ↓</th>
                <th className="num">Profit ↑</th>
                <th className="num">Matches</th>
                <th>Verdict</th>
              </tr>
            </thead>
            <tbody>
              {[...modelScores]
                .sort((a, b) => a.logLoss - b.logLoss)
                .map((m, i) => (
                  <tr key={m.model}>
                    <td>
                      {i === 0 && <span className="acc">★ </span>}
                      {m.model}
                    </td>
                    <td className={`num ${m.logLoss === bestLoss ? "pos" : ""}`}>{m.logLoss.toFixed(4)}</td>
                    <td className="num">{m.brier.toFixed(4)}</td>
                    <td className="num">{m.ece.toFixed(3)}</td>
                    <td className={`num ${m.roiPct >= 0 ? "pos" : "neg"}`}>+{m.roiPct.toFixed(2)}%</td>
                    <td className="num muted">{m.matches.toLocaleString("en-ZA")}</td>
                    <td>
                      <Badge tone={m.status === "active" ? "ok" : "info"}>{m.status.toUpperCase()}</Badge>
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

export function FeatureImportance() {
  return (
    <>
      <PageHead
        title="WHAT MATTERS MOST"
        blurb="What the machine-learning engine actually leans on — the share of influence from the latest training run."
      />
      <div className="grid grid-3">
        <StatCard label="Factors" value={featureImportance.length} sub="numbers only, no cheating" />
        <StatCard label="Training rows" value="3,210" sub="top leagues, 2 seasons" />
        <StatCard label="Check accuracy" value="54.8%" sub="3 outcomes H/D/A" tone="info" />
      </div>
      <SectionTitle>Influence</SectionTitle>
      <div className="card">
        <BarList rows={featureImportance.map((f) => ({ label: featureLabel[f.feature] ?? f.feature, value: f.importance }))} />
        <div className="note">
          Team-strength difference and recent form dominate; the venue barely matters once home
          strength is in — which matches what research says.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function ProbabilityCalibration() {
  const ece = calibrationBins.reduce(
    (s, b) => s + (b.count / calibrationBins.reduce((t, x) => t + x.count, 0)) * Math.abs(b.meanProb - b.observed),
    0
  );
  return (
    <>
      <PageHead
        title="ARE THE CHANCES HONEST?"
        blurb="When we say 60%, does it win 60% of the time? A check across all our past calls."
      />
      <div className="grid grid-4">
        <StatCard label="Error in chances" value={ece.toFixed(3)} tone="pos" sub="lower is better" />
        <StatCard label="Buckets" value={calibrationBins.length} sub="ten equal slices" />
        <StatCard label="Sample" value={calibrationBins.reduce((s, b) => s + b.count, 0).toLocaleString("en-ZA")} sub="finished picks" />
        <StatCard label="Biggest miss" value={`${(Math.max(...calibrationBins.map((b) => Math.abs(b.meanProb - b.observed))) * 100).toFixed(1)}pp`} sub="worst bucket" />
      </div>
      <SectionTitle>Honesty Chart</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Bucket</th>
                <th className="num">Said chance</th>
                <th className="num">Actually happened</th>
                <th className="num">Miss</th>
                <th className="num">Count</th>
                <th style={{ width: 220 }}>Bar</th>
              </tr>
            </thead>
            <tbody>
              {calibrationBins.map((b) => {
                const dev = (b.observed - b.meanProb) * 100;
                return (
                  <tr key={b.bin}>
                    <td className="num">{b.bin}</td>
                    <td className="num">{(b.meanProb * 100).toFixed(1)}%</td>
                    <td className="num">{(b.observed * 100).toFixed(1)}%</td>
                    <td className={`num ${Math.abs(dev) < 1.5 ? "pos" : "warn"}`}>
                      {dev > 0 ? "+" : ""}
                      {dev.toFixed(1)}pp
                    </td>
                    <td className="num muted">{b.count}</td>
                    <td>
                      <div className="prob-bar" style={{ minWidth: 180 }}>
                        <span className="h" style={{ width: `${b.meanProb * 100}%`, background: "#38bdf8" }} />
                        <span
                          className="d"
                          style={{ width: 2, background: "#fff", marginLeft: `${b.observed * 100 - 1}%` }}
                        />
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="note">Blue = what we predicted · white tick = what actually happened. Misses under 1.5 points are just noise.</div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function ModelTraining() {
  return (
    <>
      <PageHead
        title="KEEPING MODELS FRESH"
        blurb="Models refresh themselves every week — this panel shows the last run and what's planned."
      />
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">
            <span>LAST TRAINING RUN</span>
            <Badge tone="ok">SUCCESS</Badge>
          </div>
          <div className="kv">
            <div className="kv-row">
              <span className="k">Triggered</span>
              <span className="v">2026-12-13 20:00 SA time</span>
            </div>
            <div className="kv-row">
              <span className="k">Job</span>
              <span className="v">weekly_training.yml</span>
            </div>
            <div className="kv-row">
              <span className="k">Models trained</span>
              <span className="v">poisson · dixon_coles · elo</span>
            </div>
            <div className="kv-row">
              <span className="k">Training matches</span>
              <span className="v">34,570</span>
            </div>
            <div className="kv-row">
              <span className="k">Time taken</span>
              <span className="v">4m 12s</span>
            </div>
            <div className="kv-row">
              <span className="k">Next run</span>
              <span className="v acc">2026-12-27 20:00 SA time</span>
            </div>
          </div>
        </div>
        <div className="card">
          <div className="card-title">TRAINING STEPS</div>
          <ol style={{ margin: 0, paddingLeft: 18, lineHeight: 2, fontSize: 13 }}>
            <li>Download fresh season files (daily_update)</li>
            <li>Clean, de-duplicate, check scores</li>
            <li>Recalculate league strengths</li>
            <li>Refit Dixon-Coles with time decay; tune ρ</li>
            <li>Replay Elo through the season in order</li>
            <li>Test on unseen matches; publish scores</li>
            <li>Send weekly report to your phone (ntfy)</li>
          </ol>
          <div className="note">
            Machine-learning training (XGBoost) is a separate optional step that needs{" "}
            <code>backend/requirements-ml.txt</code>.
          </div>
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}
