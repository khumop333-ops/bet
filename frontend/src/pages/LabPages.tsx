import { calibrationBins, DEMO_NOTICE, featureImportance, modelScores } from "../data/mock";
import { Badge, BarList, FooterNote, SectionTitle, StatCard } from "../components/ui";

function PageHead({ title, blurb }: { title: string; blurb: string }) {
  return (
    <div className="hero-strip">
      <div>
        <h2>◈ {title}</h2>
        <p>{blurb}</p>
      </div>
      <Badge tone="violet">AI LABORATORY</Badge>
    </div>
  );
}

export function PredictionModels() {
  return (
    <>
      <PageHead
        title="PREDICTION MODELS"
        blurb="The model registry — statistical engines today, gradient boosting behind the ML flag."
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
                <span className="k">Log loss</span>
                <span className="v">{m.logLoss.toFixed(4)}</span>
              </div>
              <div className="kv-row">
                <span className="k">Brier score</span>
                <span className="v">{m.brier.toFixed(4)}</span>
              </div>
              <div className="kv-row">
                <span className="k">Calibration ECE</span>
                <span className="v">{m.ece.toFixed(3)}</span>
              </div>
              <div className="kv-row">
                <span className="k">Backtest ROI</span>
                <span className={`v ${m.roiPct >= 0 ? "pos" : "neg"}`}>{m.roiPct >= 0 ? "+" : ""}{m.roiPct.toFixed(2)}%</span>
              </div>
              <div className="kv-row">
                <span className="k">Evaluation sample</span>
                <span className="v">{m.matches.toLocaleString("en-ZA")}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
      <div className="note">
        XGBoost remains optional: install <code>backend/requirements-ml.txt</code> in the training
        workflow to activate Module 06. The statistical engines run with the core dependency set only.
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
        title="MODEL COMPARISON"
        blurb="Head-to-head on identical out-of-sample fixtures — lower log loss wins, ROI breaks ties."
      />
      <div className="grid grid-4">
        <StatCard label="Best log loss" value={bestLoss.toFixed(4)} tone="pos" sub={modelScores.find((m) => m.logLoss === bestLoss)?.model} />
        <StatCard label="Best backtest ROI" value={`+${bestRoi.toFixed(2)}%`} tone="acc" sub={modelScores.find((m) => m.roiPct === bestRoi)?.model} />
        <StatCard label="Evaluation window" value="90 days" sub="1,198 settled selections" />
        <StatCard label="Ensemble weight" value="35/45/20" sub="Poisson / DC / Elo" tone="info" />
      </div>
      <SectionTitle>Leaderboard</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Model</th>
                <th className="num">Log loss ↓</th>
                <th className="num">Brier ↓</th>
                <th className="num">ECE ↓</th>
                <th className="num">ROI ↑</th>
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
        title="FEATURE IMPORTANCE"
        blurb="What the gradient-boosted engine actually uses — split-gain shares from the latest training run."
      />
      <div className="grid grid-3">
        <StatCard label="Features" value={featureImportance.length} sub="numeric only, no leakage columns" />
        <StatCard label="Training rows" value="3,210" sub="tier-1 leagues, 2 seasons" />
        <StatCard label="Validation accuracy" value="54.8%" sub="3-class H/D/A" tone="info" />
      </div>
      <SectionTitle>Split Gain</SectionTitle>
      <div className="card">
        <BarList rows={featureImportance.map((f) => ({ label: f.feature, value: f.importance }))} />
        <div className="note">
          Elo-difference and form features dominate; raw venue is almost redundant once home Elo
          advantage is present — consistent with the literature.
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
        title="PROBABILITY CALIBRATION"
        blurb="Do 60% predictions win 60% of the time? Binned reliability across the evaluation set."
      />
      <div className="grid grid-4">
        <StatCard label="ECE" value={ece.toFixed(3)} tone="pos" sub="lower is better" />
        <StatCard label="Bins" value={calibrationBins.length} sub="equal-width, 10%" />
        <StatCard label="Sample" value={calibrationBins.reduce((s, b) => s + b.count, 0).toLocaleString("en-ZA")} sub="settled selections" />
        <StatCard label="Max deviation" value={`${(Math.max(...calibrationBins.map((b) => Math.abs(b.meanProb - b.observed))) * 100).toFixed(1)}pp`} sub="worst bin" />
      </div>
      <SectionTitle>Reliability Diagram</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Bin</th>
                <th className="num">Mean predicted</th>
                <th className="num">Observed frequency</th>
                <th className="num">Deviation</th>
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
        <div className="note">Blue = mean prediction · white tick = observed frequency. Deviations under 1.5pp are noise.</div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function ModelTraining() {
  return (
    <>
      <PageHead
        title="MODEL TRAINING"
        blurb="Weekly retraining runs automatically — this panel documents the last run and the schedule."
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
              <span className="v">2026-12-13 20:00 SAST</span>
            </div>
            <div className="kv-row">
              <span className="k">Workflow</span>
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
              <span className="k">Wall time</span>
              <span className="v">4m 12s</span>
            </div>
            <div className="kv-row">
              <span className="k">Next scheduled</span>
              <span className="v acc">2026-12-27 20:00 SAST</span>
            </div>
          </div>
        </div>
        <div className="card">
          <div className="card-title">TRAINING PIPELINE</div>
          <ol style={{ margin: 0, paddingLeft: 18, lineHeight: 2, fontSize: 13 }}>
            <li>Download fresh season CSVs (<code>daily_update</code>)</li>
            <li>Clean, de-duplicate, validate scores</li>
            <li>Recompute league strengths (Module 02)</li>
            <li>Refit Dixon-Coles with time decay; grid-search ρ</li>
            <li>Replay Elo through the chronological season</li>
            <li>Backtest out-of-sample; publish metrics</li>
            <li>Push weekly report to your Android (ntfy)</li>
          </ol>
          <div className="note">
            ML training (XGBoost) is a separate opt-in step requiring{" "}
            <code>backend/requirements-ml.txt</code>.
          </div>
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}
