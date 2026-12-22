import { DEMO_NOTICE, fixtures, marketMargin, priceMovers, valueBets } from "../data/mock";
import { Badge, FooterNote, ProbBar, SectionTitle, StatCard, Trend } from "../components/ui";

function PageHead({ title, blurb }: { title: string; blurb: string }) {
  return (
    <div className="hero-strip">
      <div>
        <h2>◈ {title}</h2>
        <p>{blurb}</p>
      </div>
      <Badge tone="info">PRICES & VALUE</Badge>
    </div>
  );
}

export function MarketScanner() {
  const positive = valueBets.filter((v) => v.evPct > 0);
  const strong = positive.filter((v) => v.evPct >= 5);
  return (
    <>
      <PageHead
        title="GOOD-VALUE FINDER"
        blurb="Every match and every bet type, checked against our forecast — sorted by how much value we see."
      />
      <div className="grid grid-4">
        <StatCard label="Bet types checked" value={fixtures.length * 3} sub="12 matches · 3 outcomes" />
        <StatCard label="Good-value signals" value={positive.length} tone="pos" sub="our chance × best price" />
        <StatCard label="Strong (≥5%)" value={strong.length} tone="acc" sub="good enough to log as a practice pick" />
        <StatCard label="Avg site cut" value={`${(fixtures.reduce((s, f) => s + marketMargin(f), 0) / fixtures.length).toFixed(2)}%`} sub="margin across sites" />
      </div>

      <SectionTitle>All Signals</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Match</th>
                <th>League</th>
                <th>Bet type</th>
                <th>Site</th>
                <th className="num">Price</th>
                <th className="num">Our chance</th>
                <th className="num">Fair</th>
                <th className="num">Value</th>
                <th>Suggested stake</th>
              </tr>
            </thead>
            <tbody>
              {valueBets.map((b, i) => {
                const p = b.modelProbability;
                const o = b.odds;
                const kelly = Math.max((p * (o - 1) - (1 - p)) / (o - 1), 0) * 0.25;
                return (
                  <tr key={`${b.matchId}-${b.market}-${i}`}>
                    <td>{b.fixture}</td>
                    <td className="muted">{b.competition}</td>
                    <td style={{ textTransform: "uppercase" }}>{b.market}</td>
                    <td>{b.bookmaker}</td>
                    <td className="num acc">{b.odds.toFixed(2)}</td>
                    <td className="num">{(p * 100).toFixed(1)}%</td>
                    <td className="num">{b.fairOdds.toFixed(2)}</td>
                    <td className={`num ${b.evPct >= 0 ? "pos" : "neg"}`}>
                      {b.evPct >= 0 ? "+" : ""}
                      {b.evPct.toFixed(2)}%
                    </td>
                    <td className="num muted">{(kelly * 100).toFixed(1)}%</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="note">
          "Suggested stake" is the share of your practice balance we'd put on this pick — a cautious
          one-quarter of the maths-optimal amount.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function InternationalOdds() {
  return (
    <>
      <PageHead
        title="PAYOUT PRICES (WORLDWIDE)"
        blurb="The prices different betting sites offer for the same match — Pinnacle shown as the fairest (lowest cut)."
      />
      <div className="card">
        <div className="card-title">
          <span>PRICE GRID · STARTING PRICES</span>
          <span className="hint">decimal format</span>
        </div>
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Match</th>
                {["Pinnacle", "Bet365", "William Hill", "Betfair", "Market Average"].map((b) => (
                  <th key={b} className="num" colSpan={3} style={{ textAlign: "center", borderBottom: "none" }}>
                    {b}
                  </th>
                ))}
                <th className="num">Site cut</th>
              </tr>
              <tr>
                <th />
                {["Pinnacle", "Bet365", "William Hill", "Betfair", "Market Average"].map((b) => (
                  <th key={b} className="num">
                    H / D / A
                  </th>
                ))}
                <th className="num">%</th>
              </tr>
            </thead>
            <tbody>
              {fixtures.map((f) => {
                const byName = Object.fromEntries(f.prices.map((p) => [p.bookmaker, p]));
                return (
                  <tr key={f.matchId}>
                    <td>
                      {f.home} <span className="muted">vs</span> {f.away}
                    </td>
                    {["Pinnacle", "Bet365", "William Hill", "Betfair", "Market Average"].map((b) => {
                      const p = byName[b];
                      return (
                        <td key={b} className="num">
                          {p ? `${p.home.toFixed(2)} / ${p.draw.toFixed(2)} / ${p.away.toFixed(2)}` : "—"}
                        </td>
                      );
                    })}
                    <td className="num muted">{marketMargin(f).toFixed(2)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="note">
          These are research sources only — we still need to confirm coverage and licences before
          using them. Pinnacle is shown as the low-cut benchmark.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function PriceMovement() {
  return (
    <>
      <PageHead
        title="PRICE CHANGES"
        blurb="How prices moved from opening to now at the sharpest site. A quick drop often means the smart money arrived."
      />
      <div className="grid grid-3">
        <StatCard label="Prices we track" value={priceMovers.length} sub="since opening" />
        <StatCard label="Sharp drops" value={priceMovers.filter((m) => m.move < -4).length} tone="pos" sub="price fell >4%" />
        <StatCard label="Rises" value={priceMovers.filter((m) => m.move > 0).length} tone="neg" sub="price went up" />
      </div>
      <SectionTitle>Movers</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Match</th>
                <th>Bet type</th>
                <th className="num">Open</th>
                <th className="num">Now</th>
                <th className="num">Move</th>
                <th>Site that moved</th>
                <th>Read</th>
              </tr>
            </thead>
            <tbody>
              {priceMovers.map((m) => (
                <tr key={m.fixture + m.market}>
                  <td>{m.fixture}</td>
                  <td>{m.market}</td>
                  <td className="num">{m.open.toFixed(2)}</td>
                  <td className="num acc">{m.close.toFixed(2)}</td>
                  <td className={`num ${m.move < 0 ? "pos" : "neg"}`}>
                    <Trend value={m.move} />
                  </td>
                  <td className="muted">{m.sharp}</td>
                  <td>
                    <Badge tone={m.move < -4 ? "ok" : m.move > 3 ? "warn" : ""}>
                      {m.move < -4 ? "DROP" : m.move > 3 ? "RISE" : "STEADY"}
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

export function MarketConsensus() {
  return (
    <>
      <PageHead
        title="WHAT THE CROWD THINKS"
        blurb="The average view of all the sites we track (with the cut removed) — the crowd's best guess, next to ours."
      />
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Match</th>
                <th style={{ width: 170 }}>Crowd's pick</th>
                <th className="num">Crowd H</th>
                <th className="num">Crowd D</th>
                <th className="num">Crowd A</th>
                <th className="num">Our H</th>
                <th className="num">Diff H</th>
                <th className="num">Our fair H</th>
              </tr>
            </thead>
            <tbody>
              {fixtures.map((f) => {
                const avg = f.prices[f.prices.length - 1];
                const devig = {
                  h: 1 / avg.home,
                  d: 1 / avg.draw,
                  a: 1 / avg.away,
                };
                const sum = devig.h + devig.d + devig.a;
                const ch = devig.h / sum;
                const cd = devig.d / sum;
                const ca = devig.a / sum;
                const delta = (f.model.probHome - ch) * 100;
                return (
                  <tr key={f.matchId}>
                    <td>
                      {f.home} <span className="muted">vs</span> {f.away}
                    </td>
                    <td>
                      <ProbBar home={ch} draw={cd} away={ca} />
                    </td>
                    <td className="num">{(ch * 100).toFixed(1)}%</td>
                    <td className="num">{(cd * 100).toFixed(1)}%</td>
                    <td className="num">{(ca * 100).toFixed(1)}%</td>
                    <td className="num acc">{(f.model.probHome * 100).toFixed(1)}%</td>
                    <td className={`num ${delta > 0 ? "pos" : "neg"}`}>
                      {delta > 0 ? "+" : ""}
                      {delta.toFixed(1)}pp
                    </td>
                    <td className="num">{(1 / f.model.probHome).toFixed(2)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function Watchlist() {
  const watched = valueBets.filter((v) => v.evPct >= 4).slice(0, 8);
  return (
    <>
      <PageHead
        title="WATCH LIST"
        blurb="Picks that cleared our value bar and are waiting for a price check before we log them."
      />
      <div className="card">
        <div className="card-title">
          <span>VALUE ≥ 4% · WAITING TO CONFIRM</span>
          <span className="hint">refreshes on the daily run</span>
        </div>
        {watched.length === 0 ? (
          <div className="empty">No picks clear the bar today.</div>
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Match</th>
                  <th>Bet type</th>
                  <th className="num">Price</th>
                  <th className="num">Value</th>
                  <th>Best site</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {watched.map((b, i) => (
                  <tr key={i}>
                    <td>{b.fixture}</td>
                    <td style={{ textTransform: "uppercase" }}>{b.market}</td>
                    <td className="num acc">{b.odds.toFixed(2)}</td>
                    <td className="num pos">+{b.evPct.toFixed(2)}%</td>
                    <td>{b.bookmaker}</td>
                    <td>
                      <Badge tone="info">WATCHING</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="note">
          The watch list never places real bets — picks only move to the practice journal after the
          daily job confirms the price.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}
