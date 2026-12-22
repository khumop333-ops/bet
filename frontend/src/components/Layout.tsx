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
    title: "Home",
    items: [{ to: "/", label: "Home", icon: "◈" }],
  },
  {
    title: "Finding Good Value",
    items: [
      { to: "/market/scanner", label: "Good-value finder", icon: "⌕" },
      { to: "/market/odds", label: "Payout prices (worldwide)", icon: "💱" },
      { to: "/market/movement", label: "Price changes", icon: "⇅" },
      { to: "/market/consensus", label: "What the crowd thinks", icon: "◎" },
      { to: "/market/watchlist", label: "Watch list", icon: "★" },
      { to: "/market/local-odds", label: "My bookmaker check", icon: "🧮" },
    ],
  },
  {
    title: "Match Analysis",
    items: [
      { to: "/analytics/today", label: "Matches today", icon: "⚽" },
      { to: "/analytics/upcoming", label: "Upcoming matches", icon: "📅" },
      { to: "/analytics/teams", label: "Team strength", icon: "♜" },
      { to: "/analytics/leagues", label: "League breakdown", icon: "🗺" },
      { to: "/analytics/predictions", label: "Match predictions", icon: "∴" },
    ],
  },
  {
    title: "The Prediction Engine",
    items: [
      { to: "/lab/models", label: "How we predict", icon: "⚙" },
      { to: "/lab/comparison", label: "Compare the methods", icon: "⇋" },
      { to: "/lab/features", label: "What matters most", icon: "▤" },
      { to: "/lab/calibration", label: "Are the chances honest?", icon: "∿" },
      { to: "/lab/training", label: "Keeping models fresh", icon: "⇅" },
    ],
  },
  {
    title: "Research",
    items: [
      { to: "/research/backtesting", label: "Practice on past matches", icon: "⟲" },
      { to: "/research/strategies", label: "Try different plans", icon: "⚑" },
      { to: "/research/historical", label: "Past match data", icon: "▦" },
      { to: "/research/reports", label: "Reports sent to your phone", icon: "≡" },
    ],
  },
  {
    title: "Your Practice Picks",
    items: [
      { to: "/portfolio/positions", label: "Practice picks journal", icon: "◆" },
      { to: "/portfolio/performance", label: "Results", icon: "▲" },
      { to: "/portfolio/equity", label: "Balance over time", icon: "∿" },
      { to: "/portfolio/drawdown", label: "Biggest dip", icon: "▼" },
      { to: "/portfolio/history", label: "Pick history", icon: "☰" },
    ],
  },
  {
    title: "Settings & Admin",
    items: [
      { to: "/admin/notifications", label: "Phone alerts", icon: "🔔" },
      { to: "/admin/sources", label: "Where data comes from", icon: "⛁" },
      { to: "/admin/automation", label: "Daily jobs", icon: "⏱" },
      { to: "/admin/health", label: "Is everything working?", icon: "♥" },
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
            <small>football predictions, in plain language · v0.1.0</small>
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
              <span className="dot" /> PRACTICE MODE
            </span>
            <span className="badge">rand · SA time</span>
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
