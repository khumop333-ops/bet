import { DEMO_NOTICE, dataSources, notificationLog, workflowRuns } from "../data/mock";
import { Badge, FooterNote, SectionTitle, StatCard } from "../components/ui";

function PageHead({ title, blurb }: { title: string; blurb: string }) {
  return (
    <div className="hero-strip">
      <div>
        <h2>◈ {title}</h2>
        <p>{blurb}</p>
      </div>
      <Badge>ADMINISTRATION</Badge>
    </div>
  );
}

export function Notifications() {
  const categories = [
    { name: "Morning intelligence report", freq: "Daily 08:00 SAST", on: true },
    { name: "Model predictions ready", freq: "Daily 08:00 SAST", on: true },
    { name: "Market price updates", freq: "On scheduled run", on: true },
    { name: "Significant data changes", freq: "When detected", on: true },
    { name: "Completed match results", freq: "Daily 23:30 SAST", on: true },
    { name: "Portfolio performance", freq: "Daily 23:30 SAST", on: true },
    { name: "Weekly analytical report", freq: "Sunday 20:00 SAST", on: true },
    { name: "Monthly performance report", freq: "1st of month", on: false },
    { name: "System errors", freq: "When detected", on: true },
    { name: "Data source failures", freq: "When detected", on: true },
  ];
  return (
    <>
      <PageHead
        title="NOTIFICATIONS"
        blurb="ntfy.sh is the primary channel — topics live in GitHub Secrets, never in source code."
      />
      <div className="grid grid-3">
        <StatCard label="Provider" value="ntfy" tone="acc" sub="Android push · priority 3" />
        <StatCard label="Topic" value="••••••••••••" sub="NTFY_TOPIC in GitHub Secrets" />
        <StatCard label="Sent this week" value="12" sub="0 failures" tone="pos" />
      </div>
      <SectionTitle>Categories</SectionTitle>
      <div className="grid grid-2">
        <div className="card">
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Notification</th>
                  <th>Frequency</th>
                  <th>State</th>
                </tr>
              </thead>
              <tbody>
                {categories.map((c) => (
                  <tr key={c.name}>
                    <td>{c.name}</td>
                    <td className="muted">{c.freq}</td>
                    <td>
                      <Badge tone={c.on ? "ok" : ""}>{c.on ? "ENABLED" : "DISABLED"}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div className="card">
          <div className="card-title">RECENT SENDS</div>
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Sent (SAST)</th>
                  <th>Category</th>
                  <th>Title</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {notificationLog.map((n, i) => (
                  <tr key={i}>
                    <td className="num muted">{n.sentAt}</td>
                    <td className="muted">{n.category}</td>
                    <td>{n.title}</td>
                    <td>
                      <Badge tone={n.status === "sent" ? "ok" : "err"}>{n.status.toUpperCase()}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="note">
            Privacy: topics are ≥32 random characters and treated as secrets. No personal or financial
            detail is ever pushed — only aggregate platform status.
          </div>
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function DataSources() {
  const tone = (s: string) => (s === "active" ? "ok" : s === "configured" ? "info" : s === "error" ? "err" : "warn");
  return (
    <>
      <PageHead
        title="DATA SOURCES"
        blurb="Everything the platform reads — active, configured, or waiting on a secret."
      />
      <div className="grid grid-4">
        <StatCard label="Active" value={dataSources.filter((d) => d.status === "active").length} tone="pos" sub="reaching production data" />
        <StatCard label="Research mode" value={dataSources.filter((d) => d.status === "configured").length} sub="historical columns only" />
        <StatCard label="Not configured" value={dataSources.filter((d) => d.status === "not configured").length} tone="neg" sub="needs GitHub secret" />
        <StatCard label="Quality gate" value="Good" tone="acc" sub="last report 06:12 SAST" />
      </div>
      <SectionTitle>Registry</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Source</th>
                <th>Purpose</th>
                <th>Status</th>
                <th>Last sync</th>
                <th>Note</th>
              </tr>
            </thead>
            <tbody>
              {dataSources.map((d) => (
                <tr key={d.name}>
                  <td>{d.name}</td>
                  <td className="muted">{d.purpose}</td>
                  <td>
                    <Badge tone={tone(d.status) as "ok" | "info" | "err" | "warn"}>{d.status.toUpperCase()}</Badge>
                  </td>
                  <td className="num muted">{d.lastSync}</td>
                  <td className="muted">{d.note}</td>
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

export function Automation() {
  return (
    <>
      <PageHead
        title="AUTOMATION"
        blurb="GitHub Actions is the scheduler — five workflows run the entire platform without a server."
      />
      <div className="grid grid-4">
        <StatCard label="Workflows" value={workflowRuns.length} sub="all green last run" tone="pos" />
        <StatCard label="Free-tier cost" value="R0" tone="acc" sub="2,000 min/month allowance" />
        <StatCard label="Next run" value="06:30" sub="daily_update · SAST" />
        <StatCard label="Avg duration" value="4m 38s" sub="across all workflows" />
      </div>
      <SectionTitle>Workflow Schedule</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Workflow</th>
                <th>Schedule (SAST)</th>
                <th>Last run</th>
                <th>Status</th>
                <th>Does</th>
              </tr>
            </thead>
            <tbody>
              {workflowRuns.map((w) => (
                <tr key={w.name}>
                  <td style={{ fontFamily: "var(--mono)" }}>{w.name}.yml</td>
                  <td>{w.schedule}</td>
                  <td className="num muted">{w.lastRun}</td>
                  <td>
                    <Badge tone={w.status === "success" ? "ok" : w.status === "failed" ? "err" : "info"}>
                      {w.status.toUpperCase()}
                    </Badge>
                  </td>
                  <td className="muted">
                    {w.name === "system_test"
                      ? "ntfy connection test (manual)"
                      : w.name === "daily_update"
                        ? "download + clean + notify"
                        : w.name === "predictions"
                          ? "train + predict + morning report"
                          : w.name === "results"
                            ? "settle results + backtest"
                            : "retrain engines + weekly report"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="note">
          Manual trigger first (system_test), schedules introduced only after the pipeline proved
          itself — free automation minutes are never wasted.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function SystemHealth() {
  return (
    <>
      <PageHead
        title="SYSTEM HEALTH"
        blurb="One glance: data, models, notifications and storage — all green or why not."
      />
      <div className="grid grid-4">
        <StatCard label="Overall" value="OPERATIONAL" tone="pos" sub="5/5 checks passing" />
        <StatCard label="Data freshness" value="6h 12m" sub="since last download" />
        <StatCard label="Model version" value="dc-0.1.0" sub="trained 13 Dec" tone="info" />
        <StatCard label="Notification lag" value="< 30s" sub="ntfy delivery" />
      </div>
      <SectionTitle>Checks</SectionTitle>
      <div className="grid grid-2">
        <div className="card">
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Check</th>
                  <th>Detail</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {[
                  ["Historical dataset present", "38,412 rows · 10 seasons", "ok"],
                  ["Quality report", "health Good · 0 critical issues", "ok"],
                  ["Model registry", "2 active · 3 candidates", "ok"],
                  ["ntfy connectivity", "last send 08:00 SAST", "ok"],
                  ["GitHub Actions", "5/5 green in last 7 days", "ok"],
                  ["Supabase", "not configured — local JSON ledger in use", "warn"],
                  ["Live odds feed", "historical columns only", "warn"],
                ].map(([check, detail, status]) => (
                  <tr key={check}>
                    <td>{check}</td>
                    <td className="muted">{detail}</td>
                    <td>
                      <Badge tone={status as "ok" | "warn"}>{status === "ok" ? "PASS" : "DEGRADED"}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div className="card">
          <div className="card-title">RESOURCE USAGE</div>
          <div className="kv">
            <div className="kv-row">
              <span className="k">Actions minutes (month)</span>
              <span className="v">312 / 2,000</span>
            </div>
            <div className="kv-row">
              <span className="k">Dataset size</span>
              <span className="v">14.2 MB (processed CSV)</span>
            </div>
            <div className="kv-row">
              <span className="k">Cache hit rate</span>
              <span className="v pos">94%</span>
            </div>
            <div className="kv-row">
              <span className="k">Failed runs (30d)</span>
              <span className="v pos">0</span>
            </div>
            <div className="kv-row">
              <span className="k">Storage</span>
              <span className="v">Git LFS not required</span>
            </div>
          </div>
          <div className="note">
            Data artifacts live in <code>data/</code> (git-ignored) and are rebuilt by the nightly job;
            Git only ever holds code.
          </div>
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function Settings() {
  return (
    <>
      <PageHead
        title="SETTINGS"
        blurb="Platform configuration — locale, risk parameters and model gates."
      />
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">LOCALE & DISPLAY</div>
          <div className="kv">
            <div className="kv-row">
              <span className="k">Platform name</span>
              <span className="v">EdgeFootball AI</span>
            </div>
            <div className="kv-row">
              <span className="k">Coverage</span>
              <span className="v">International football</span>
            </div>
            <div className="kv-row">
              <span className="k">Time zone</span>
              <span className="v">Africa/Johannesburg (SAST)</span>
            </div>
            <div className="kv-row">
              <span className="k">Currency</span>
              <span className="v">ZAR (R)</span>
            </div>
            <div className="kv-row">
              <span className="k">Odds format</span>
              <span className="v">Decimal</span>
            </div>
            <div className="kv-row">
              <span className="k">Interface</span>
              <span className="v">Financial terminal · PWA</span>
            </div>
          </div>
        </div>
        <div className="card">
          <div className="card-title">RISK & MODEL GATES</div>
          <div className="kv">
            <div className="kv-row">
              <span className="k">Starting balance</span>
              <span className="v">R10,000 (simulated)</span>
            </div>
            <div className="kv-row">
              <span className="k">Monthly budget</span>
              <span className="v">R0 real funds</span>
            </div>
            <div className="kv-row">
              <span className="k">Default stake</span>
              <span className="v">1% of balance</span>
            </div>
            <div className="kv-row">
              <span className="k">Minimum EV to enter</span>
              <span className="v acc">+5.0%</span>
            </div>
            <div className="kv-row">
              <span className="k">Kelly fraction</span>
              <span className="v">¼</span>
            </div>
            <div className="kv-row">
              <span className="k">Market retirement gate</span>
              <span className="v">OOS ROI &lt; 0 over 90 days</span>
            </div>
          </div>
        </div>
        <div className="card">
          <div className="card-title">ACTIVE COMPETITIONS · TIER 1</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {[
              "Premier League",
              "Championship",
              "La Liga",
              "Bundesliga",
              "Serie A",
              "Ligue 1",
              "Eredivisie",
              "Primeira Liga",
              "Pro League",
              "Süper Lig",
              "Scottish Premiership",
            ].map((c) => (
              <Badge key={c} tone="info">
                {c}
              </Badge>
            ))}
          </div>
          <div className="note">
            Tier 2 (16 competitions) and tier 3 (11 continental/national) stay dormant until their
            data-quality gate passes.
          </div>
        </div>
        <div className="card">
          <div className="card-title">ACCOUNT</div>
          <div className="kv">
            <div className="kv-row">
              <span className="k">Authentication</span>
              <span className="v">Private account</span>
            </div>
            <div className="kv-row">
              <span className="k">Repository</span>
              <span className="v">khumop333-ops · private</span>
            </div>
            <div className="kv-row">
              <span className="k">Deployment</span>
              <span className="v">Cloudflare Pages (static)</span>
            </div>
            <div className="kv-row">
              <span className="k">Backend</span>
              <span className="v">GitHub Actions + Python 3.12</span>
            </div>
            <div className="kv-row">
              <span className="k">Database</span>
              <span className="v">Supabase (schema ready)</span>
            </div>
            <div className="kv-row">
              <span className="k">Version</span>
              <span className="v acc">0.1.0 · Stage 1</span>
            </div>
          </div>
        </div>
      </div>
      <FooterNote>
        EdgeFootball AI is a research and paper-trading platform. Nothing here constitutes betting
        advice; verify licensing for any operator in your jurisdiction.
      </FooterNote>
    </>
  );
}
