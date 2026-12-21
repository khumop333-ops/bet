/** Small shared UI primitives for the terminal. */

import React from "react";

export function StatCard({
  label,
  value,
  sub,
  tone = "",
  hint,
}: {
  label: string;
  value: React.ReactNode;
  sub?: React.ReactNode;
  tone?: "pos" | "neg" | "acc" | "info" | "";
  hint?: string;
}) {
  return (
    <div className="card">
      <div className="card-title">
        <span>{label}</span>
        {hint && <span className="hint">{hint}</span>}
      </div>
      <div className={`stat-value ${tone}`}>{value}</div>
      {sub && <div className="stat-sub">{sub}</div>}
    </div>
  );
}

export function Badge({
  children,
  tone = "",
}: {
  children: React.ReactNode;
  tone?: "ok" | "warn" | "err" | "info" | "violet" | "";
}) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

export function ProbBar({
  home,
  draw,
  away,
}: {
  home: number;
  draw: number;
  away: number;
}) {
  const total = home + draw + away || 1;
  return (
    <div className="prob-bar" title={`H ${(home * 100).toFixed(1)}% · D ${(draw * 100).toFixed(1)}% · A ${(away * 100).toFixed(1)}%`}>
      <span className="h" style={{ width: `${(home / total) * 100}%` }} />
      <span className="d" style={{ width: `${(draw / total) * 100}%` }} />
      <span className="a" style={{ width: `${(away / total) * 100}%` }} />
    </div>
  );
}

export function Sparkline({
  values,
  color = "#16c784",
  height = 36,
}: {
  values: number[];
  color?: string;
  height?: number;
}) {
  if (values.length < 2) return null;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const w = 200;
  const pts = values
    .map((v, i) => {
      const x = (i / (values.length - 1)) * w;
      const y = height - ((v - min) / range) * (height - 4) - 2;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  return (
    <svg className="spark" viewBox={`0 0 ${w} ${height}`} preserveAspectRatio="none" aria-hidden>
      <polyline points={pts} fill="none" stroke={color} strokeWidth="2" strokeLinejoin="round" />
    </svg>
  );
}

/** Line chart with axis labels — used for equity / drawdown curves. */
export function LineChart({
  values,
  color = "#ffb020",
  height = 180,
  format = (v: number) => v.toLocaleString("en-ZA"),
  fill = true,
}: {
  values: number[];
  color?: string;
  height?: number;
  format?: (v: number) => string;
  fill?: boolean;
}) {
  const w = 640;
  const pad = 8;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const pts = values.map((v, i) => {
    const x = pad + (i / (values.length - 1)) * (w - pad * 2);
    const y = height - pad - ((v - min) / range) * (height - pad * 2);
    return [x, y] as const;
  });
  const line = pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const area = `${pad},${height - pad} ${line} ${w - pad},${height - pad}`;
  return (
    <div className="chart-box">
      <svg viewBox={`0 0 ${w} ${height}`} style={{ width: "100%", height: "auto" }} aria-hidden>
        {[0.25, 0.5, 0.75].map((f) => (
          <line
            key={f}
            x1={pad}
            x2={w - pad}
            y1={pad + f * (height - pad * 2)}
            y2={pad + f * (height - pad * 2)}
            stroke="#1f2833"
            strokeDasharray="3 5"
          />
        ))}
        {fill && <polygon points={area} fill={`${color}1a`} />}
        <polyline points={line} fill="none" stroke={color} strokeWidth="2.2" strokeLinejoin="round" />
        <circle cx={pts[pts.length - 1][0]} cy={pts[pts.length - 1][1]} r="3.5" fill={color} />
      </svg>
      <div className="legend-inline">
        <span>
          <i style={{ background: color }} />
          min {format(min)} · max {format(max)} · latest {format(values[values.length - 1])}
        </span>
      </div>
    </div>
  );
}

/** Horizontal bar chart — feature importance. */
export function BarList({
  rows,
  color = "#38bdf8",
  format = (v: number) => v.toFixed(3),
}: {
  rows: { label: string; value: number }[];
  color?: string;
  format?: (v: number) => string;
}) {
  const max = Math.max(...rows.map((r) => r.value), 1e-9);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
      {rows.map((r) => (
        <div key={r.label} style={{ display: "grid", gridTemplateColumns: "190px 1fr 70px", gap: 10, alignItems: "center" }}>
          <span style={{ fontFamily: "var(--mono)", fontSize: 12, color: "var(--text-muted)", overflow: "hidden", textOverflow: "ellipsis" }}>
            {r.label}
          </span>
          <span style={{ background: "var(--panel-2)", borderRadius: 4, height: 14, overflow: "hidden" }}>
            <span style={{ display: "block", height: "100%", width: `${(r.value / max) * 100}%`, background: color }} />
          </span>
          <span style={{ fontFamily: "var(--mono)", fontSize: 12, textAlign: "right" }}>{format(r.value)}</span>
        </div>
      ))}
    </div>
  );
}

export function Trend({ value, suffix = "%" }: { value: number; suffix?: string }) {
  const cls = value > 0 ? "pos" : value < 0 ? "neg" : "muted";
  return (
    <span className={cls} style={{ fontFamily: "var(--mono)" }}>
      {value > 0 ? "+" : ""}
      {value.toFixed(2)}
      {suffix}
    </span>
  );
}

export function SectionTitle({ children }: { children: React.ReactNode }) {
  return <div className="section-title">{children}</div>;
}

export function FooterNote({ children }: { children: React.ReactNode }) {
  return <div className="footer-note">{children}</div>;
}
