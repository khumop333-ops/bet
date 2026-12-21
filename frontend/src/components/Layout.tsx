import { useEffect, useState } from "react";
import { NavLink, useLocation } from "react-router-dom";

interface NavItem {
  to: string;
  label: string;
  icon: string;
}

interface NavGroup {
  title: string;
  items: NavItem[];
}

/** Navigation mirrors the specification's dashboard structure. */
export const navGroups: NavGroup[] = [
  {
    title: "Overview",
    items: [{ to: "/", label: "Command Center", icon: "◈" }],
  },
  {
    title: "Market Intelligence",
    items: [
      { to: "/market/scanner", label: "Market Scanner", icon: "⌕" },
      { to: "/market/odds", label: "International Odds", icon: "💱" },
      { to: "/market/movement", label: "Price Movement", icon: "⇅" },
      { to: "/market/consensus", label: "Market Consensus", icon: "◎" },
      { to: "/market/watchlist", label: "Watchlist", icon: "★" },
      { to: "/market/local-odds", label: "Local Odds Desk", icon: "🧮" },
    ],
  },
  {
    title: "Football Analytics",
    items: [
      { to: "/analytics/today", label: "Today's Matches", icon: "⚽" },
      { to: "/analytics/upcoming", label: "Upcoming Fixtures", icon: "📅" },
      { to: "/analytics/teams", label: "Team Ratings", icon: "♜" },
      { to: "/analytics/leagues", label: "League Analysis", icon: "🗺" },
      { to: "/analytics/predictions", label: "Match Predictions", icon: "∴" },
    ],
  },
  {
    title: "AI Laboratory",
    items: [
      { to: "/lab/models", label: "Prediction Models", icon: "⚙" },
      { to: "/lab/comparison", label: "Model Comparison", icon: "⇋" },
      { to: "/lab/features", label: "Feature Importance", icon: "▤" },
      { to: "/lab/calibration", label: "Probability Calibration", icon: "∿" },
      { to: "/lab/training", label: "Model Training", icon: "⇅" },
    ],
  },
  {
    title: "Research",
    items: [
      { to: "/research/backtesting", label: "Backtesting", icon: "⟲" },
      { to: "/research/strategies", label: "Strategy Testing", icon: "⚑" },
      { to: "/research/historical", label: "Historical Data", icon: "▦" },
      { to: "/research/reports", label: "Statistical Reports", icon: "≡" },
    ],
  },
  {
    title: "Portfolio",
    items: [
      { to: "/portfolio/positions", label: "Paper Portfolio", icon: "◆" },
      { to: "/portfolio/performance", label: "Performance", icon: "▲" },
      { to: "/portfolio/equity", label: "Equity Curve", icon: "∿" },
      { to: "/portfolio/drawdown", label: "Drawdown", icon: "▼" },
      { to: "/portfolio/history", label: "Transaction History", icon: "☰" },
    ],
  },
  {
    title: "Administration",
    items: [
      { to: "/admin/notifications", label: "Notifications", icon: "🔔" },
      { to: "/admin/sources", label: "Data Sources", icon: "⛁" },
      { to: "/admin/automation", label: "Automation", icon: "⏱" },
      { to: "/admin/health", label: "System Health", icon: "♥" },
      { to: "/admin/settings", label: "Settings", icon: "✎" },
    ],
  },
];

function useSastClock() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  const time = now.toLocaleTimeString("en-ZA", {
    hour12: false,
    timeZone: "Africa/Johannesburg",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
  const date = now.toLocaleDateString("en-ZA", {
    timeZone: "Africa/Johannesburg",
    weekday: "short",
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
  return { time, date };
}

function titleFor(pathname: string): string {
  for (const g of navGroups) {
    for (const item of g.items) {
      if (item.to === pathname) return `${g.title} · ${item.label}`;
      if (item.to !== "/" && pathname.startsWith(item.to)) return `${g.title} · ${item.label}`;
    }
  }
  return "EdgeFootball AI";
}

export default function Layout({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const { time, date } = useSastClock();

  useEffect(() => {
    setOpen(false);
  }, [location.pathname]);

  return (
    <div className="app">
      <div className={`scrim ${open ? "show" : ""}`} onClick={() => setOpen(false)} />
      <aside className={`sidebar ${open ? "open" : ""}`}>
        <div className="brand">
          <span className="glyph">◈</span>
          <span>
            EDGEFOOTBALL AI
            <small>INTELLIGENCE TERMINAL · v0.1.0</small>
          </span>
        </div>
        <nav>
          {navGroups.map((group) => (
            <div className="nav-group" key={group.title}>
              <div className="nav-group-title">{group.title}</div>
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/"}
                  className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
                >
                  <span className="icon">{item.icon}</span>
                  {item.label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
      </aside>

      <div className="main">
        <header className="topbar">
          <div className="topbar-left">
            <button className="menu-btn" onClick={() => setOpen(true)} aria-label="Open menu">
              ☰
            </button>
            <div className="page-title">{titleFor(location.pathname)}</div>
          </div>
          <div className="topbar-right">
            <span className="badge ok">
              <span className="dot" /> PAPER MODE
            </span>
            <span className="badge">ZAR · SAST</span>
            <span className="clock">
              <span className="date-part">{date} · </span>
              {time}
            </span>
          </div>
        </header>
        <main className="content">{children}</main>
      </div>
    </div>
  );
}
