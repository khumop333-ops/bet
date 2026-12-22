import { dataSources, DEMO_NOTICE, notificationLog, workflowRuns } from "../data/mock";
import { Badge, FooterNote, SectionTitle, StatCard } from "../components/ui";

function PageHead({ title, blurb, tone = "info" }: { title: string; blurb: string; tone?: "info" | "warn" | "violet" }) {
  return (
    <div className="hero-strip">
      <div>
        <h2>◈ {title}</h2>
        <p>{blurb}</p>
      </div>
      <Badge tone={tone}>ADMIN</Badge>
    </div>
  );
}

function sourceTone(s: string): "ok" | "info" | "err" | "" {
  if (s === "active") return "ok";
  if (s === "error") return "err";
  if (s === "configured") return "info";
  return "";
}

const runTone = (s: string): "ok" | "err" | "info" | "" =>
  s === "success" ? "ok" : s === "failed" ? "err" : "info";

export function NotificationsAdmin() {
  const delivered = notificationLog.filter((n) => n.status === "sent").length;
  return (
    <>
      <PageHead
        title="PHONE ALERTS"
        blurb="What gets sent to your phone, when, and whether each message arrived."
      />
      <div className="grid grid-4">
        <StatCard label="Service" value="ntfy" tone="acc" sub="private topic" />
        <StatCard label="Messages" value={notificationLog.length} sub="across categories" />
        <StatCard label="Delivered" value={`${delivered}/${notificationLog.length}`} tone="pos" sub="phone received" />
        <StatCard label="Last sent" value={notificationLog[0]?.sentAt.slice(11, 16) ?? "—"} sub="SA time" tone="info" />
      </div>
      <SectionTitle>What you get</SectionTitle>
      <div className="card">
        <div className="kv">
          <div className="kv-row">
            <span className="k">Morning check-in</span>
            <span className="v">every day at 06:00 SA time</span>
          </div>
          <div className="kv-row">
            <span className="k">Results settlement</span>
            <span className="v">after each match finishes</span>
          </div>
          <div className="kv-row">
            <span className="k">Weekly summary</span>
            <span className="v">Sunday 20:00 SA time</span>
          </div>
          <div className="kv-row">
            <span className="k">Problem alert</span>
            <span className="v">only if a job fails</span>
          </div>
        </div>
        <div className="note">To receive these, set the secret NTFY_TOPIC to your private ntfy address.</div>
      </div>
      <SectionTitle>Delivery log</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>When (SA time)</th>
                <th>Message</th>
                <th>Type</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {notificationLog.map((n, i) => (
                <tr key={i}>
                  <td className="num muted">{n.sentAt}</td>
                  <td>{n.title}</td>
                  <td className="muted">{n.category.replace("_", " ")}</td>
                  <td>
                    <Badge tone={n.status === "sent" ? "ok" : "err"}>{n.status.toUpperCase()}</Badge>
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

export function SourcesAdmin() {
  const using = dataSources.filter((s) => s.status !== "not configured").length;
  return (
    <>
      <PageHead
        title="WHERE DATA COMES FROM"
        blurb="The sources we pull match results and prices from — what's in use and what's being set up."
      />
      <div className="grid grid-4">
        <StatCard label="Sources" value={dataSources.length} sub="leagues + prices" />
        <StatCard label="In use" value={using} tone="pos" sub="active or configured" />
        <StatCard label="Not set up" value={dataSources.length - using} tone="info" sub="needs a key" />
        <StatCard label="Last sync" value="06:12" sub="SA time · success" tone="acc" />
      </div>
      <SectionTitle>Sources</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Source</th>
                <th>What it provides</th>
                <th>State</th>
                <th>Last sync</th>
                <th>Note</th>
              </tr>
            </thead>
            <tbody>
              {dataSources.map((s) => (
                <tr key={s.name}>
                  <td>{s.name}</td>
                  <td className="muted">{s.purpose}</td>
                  <td>
                    <Badge tone={sourceTone(s.status)}>{s.status.toUpperCase()}</Badge>
                  </td>
                  <td className="num muted">{s.lastSync}</td>
                  <td className="muted">{s.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="note">
          Licences apply: some sources serve prizes only, not prices you can bet with; the world price
          grid is grey-area — so we keep the local bookmaker check as the real input.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function AutomationAdmin() {
  const okRuns = workflowRuns.filter((w) => w.status === "success").length;
  return (
    <>
      <PageHead
        title="DAILY JOBS"
        blurb="The scheduled tasks that keep data and models fresh. Each run leaves a record."
      />
      <div className="grid grid-4">
        <StatCard label="Jobs running" value={okRuns} sub="all green" tone="pos" />
        <StatCard label="Next data pull" value="06:30" sub="SA time daily" tone="info" />
        <StatCard label="Next training" value="20:00" sub="Sunday SA time" />
        <StatCard label="Next predictions" value="08:00" sub="SA time daily" tone="acc" />
      </div>
      <SectionTitle>Schedule</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Job</th>
                <th>Schedule</th>
                <th>Last run</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {workflowRuns.map((w) => (
                <tr key={w.name}>
                  <td>{w.name}</td>
                  <td className="muted">{w.schedule}</td>
                  <td className="muted">{w.lastRun}</td>
                  <td>
                    <Badge tone={runTone(w.status)}>{w.status.toUpperCase()}</Badge>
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

export function SystemHealth() {
  const services = [
    { name: "Match data pull", status: "up" as const },
    { name: "Predictions engine", status: "up" as const },
    { name: "ntfy alerts", status: "up" as const },
    { name: "Cloud database", status: "up" as const },
    { name: "Model training", status: "degraded" as const },
    { name: "World price feed", status: "down" as const },
  ];
  return (
    <>
      <PageHead title="IS EVERYTHING WORKING?" blurb="A quick health check of every part of the system." tone="warn" />
      <div className="grid grid-4">
        <StatCard label="Services up" value={`${services.filter((s) => s.status === "up").length}/${services.length}`} tone="pos" />
        <StatCard label="Last model run" value="13 Dec" sub="success" tone="info" />
        <StatCard label="Data freshness" value="< 24h" tone="pos" sub="latest pull" />
        <StatCard label="Live prices" value="Partial" tone="info" sub="local only" />
      </div>
      <SectionTitle>Services</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Service</th>
                <th>Status</th>
                <th>Note</th>
              </tr>
            </thead>
            <tbody>
              {services.map((s) => (
                <tr key={s.name}>
                  <td>{s.name}</td>
                  <td>
                    <Badge tone={s.status === "up" ? "ok" : s.status === "degraded" ? "warn" : "err"}>
                      {s.status === "up" ? "WORKING" : s.status === "degraded" ? "SLOW" : "DOWN"}
                    </Badge>
                  </td>
                  <td className="muted">
                    {s.status === "up"
                      ? "Running normally"
                      : s.status === "degraded"
                      ? "Works but taking longer than usual"
                      : "Grey-area source — using local odds instead"}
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

export function SettingsAdmin() {
  const training = workflowRuns.find((w) => w.name === "weekly_training");
  return (
    <>
      <PageHead title="SETTINGS" blurb="The knobs that shape how predictions and picks are made." />
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">PREDICTION SETTINGS</div>
          <div className="kv">
            <div className="kv-row">
              <span className="k">Main method</span>
              <span className="v">Dixon-Coles (time decay)</span>
            </div>
            <div className="kv-row">
              <span className="k">Blend</span>
              <span className="v">35% Poisson / 45% DC / 20% Elo</span>
            </div>
            <div className="kv-row">
              <span className="k">Value bar</span>
              <span className="v">≥ +5% to log a pick</span>
            </div>
            <div className="kv-row">
              <span className="k">Stake size</span>
              <span className="v">1–2% of balance, cautious quarter share</span>
            </div>
          </div>
        </div>
        <div className="card">
          <div className="card-title">SYSTEM</div>
          <div className="kv">
            <div className="kv-row">
              <span className="k">Mode</span>
              <span className="v acc">PRACTICE (no real money)</span>
            </div>
            <div className="kv-row">
              <span className="k">Money</span>
              <span className="v">ZAR (South African rand)</span>
            </div>
            <div className="kv-row">
              <span className="k">Time zone</span>
              <span className="v">South Africa (SAST)</span>
            </div>
            <div className="kv-row">
              <span className="k">Version</span>
              <span className="v">EdgeFootball AI v0.1.0</span>
            </div>
            <div className="kv-row">
              <span className="k">Last model run</span>
              <span className="v">{training?.lastRun ?? "—"}</span>
            </div>
          </div>
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}
