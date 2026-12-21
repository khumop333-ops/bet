import { DEMO_NOTICE, fixtures, marketMargin, priceMovers, valueBets } from "../data/mock";
import { Badge, FooterNote, ProbBar, SectionTitle, StatCard, Trend } from "../components/ui";

function PageHead({ title, blurb }: { title: string; blurb: string }) {
  return (
    <div className="hero-strip">
      <div>
        <h2>◈ {title}</h2>
        <p>{blurb}</p>
      </div>
      <Badge tone="info">MODULE 05 · MARKET ENGINE</Badge>
    </div>
  );
}

export function MarketScanner() {
  const positive = valueBets.filter((v) => v.evPct > 0);
  const strong = positive.filter((v) => v.evPct >= 5);
  return (
    <>
      <PageHead
        title="MARKET SCANNER"
        blurb="Every fixture × every outcome, priced against the model — sorted by expected value."
      />
      <div className="grid grid-4">
        <StatCard label="Markets scanned" value={fixtures.length * 3} sub="12 fixtures · 3 outcomes" />
        <StatCard label="+EV signals" value={positive.length} tone="pos" sub="model probability × best price" />
        <StatCard label="Strong (≥5%)" value={strong.length} tone="acc" sub="qualify for paper entry" />
        <StatCard label="Avg book margin" value={`${(fixtures.reduce((s, f) => s + marketMargin(f), 0) / fixtures.length).toFixed(2)}%`} sub="overround across books" />
      </div>

      <SectionTitle>All Signals</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Fixture</th>
                <th>Comp</th>
                <th>Market</th>
                <th>Book</th>
                <th className="num">Odds</th>
                <th className="num">Model p</th>
                <th className="num">Fair</th>
                <th className="num">EV</th>
                <th>Kelly ¼</th>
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
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function InternationalOdds() {
  return (
    <>
      <PageHead
        title="INTERNATIONAL ODDS"
        blurb="Global bookmaker matrix for the same fixture — Pinnacle benchmarked against regional and international books."
      />
      <div className="card">
        <div className="card-title">
          <span>PRICE GRID · OPENING LINES</span>
          <span className="hint">decimal · ZAR context</span>
        </div>
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Fixture</th>
                {["Pinnacle", "Bet365", "William Hill", "Betfair", "Market Average"].map((b) => (
                  <th key={b} className="num" colSpan={3} style={{ textAlign: "center", borderBottom: "none" }}>
                    {b}
                  </th>
                ))}
                <th className="num">Margin</th>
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
          Prospective research sources only — API coverage, regional availability and licensing must be
          verified before any integration. Pinnacle shown as the low-margin benchmark.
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
        title="PRICE MOVEMENT"
        blurb="Opening → latest movement on the sharpest book. Large steam moves flag informed money."
      />
      <div className="grid grid-3">
        <StatCard label="Tracked moves" value={priceMovers.length} sub="since opening" />
        <StatCard label="Sharp steamed" value={priceMovers.filter((m) => m.move < -4).length} tone="pos" sub="price shortening >4%" />
        <StatCard label="Drifted" value={priceMovers.filter((m) => m.move > 0).length} tone="neg" sub="price lengthening" />
      </div>
      <SectionTitle>Movers</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Fixture</th>
                <th>Market</th>
                <th className="num">Open</th>
                <th className="num">Latest</th>
                <th className="num">Move</th>
                <th>Sharpest book</th>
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
                      {m.move < -4 ? "STEAM" : m.move > 3 ? "DRIFT" : "STABLE"}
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
        title="MARKET CONSENSUS"
        blurb="De-vigged average of all tracked books — the market's true probability estimate, vs our model."
      />
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Fixture</th>
                <th style={{ width: 170 }}>Consensus 1X2</th>
                <th className="num">Cons. H</th>
                <th className="num">Cons. D</th>
                <th className="num">Cons. A</th>
                <th className="num">Model H</th>
                <th className="num">Δ H</th>
                <th className="num">Model fair H</th>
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
        title="WATCHLIST"
        blurb="Signals that cleared the EV threshold and are awaiting paper entry or price confirmation."
      />
      <div className="card">
        <div className="card-title">
          <span>EV ≥ 4% · AWAITING CONFIRMATION</span>
          <span className="hint">auto-refresh on daily run</span>
        </div>
        {watched.length === 0 ? (
          <div className="empty">No signals clear the threshold today.</div>
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Fixture</th>
                  <th>Market</th>
                  <th className="num">Odds</th>
                  <th className="num">EV</th>
                  <th>Best book</th>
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
                      <Badge tone="info">MONITOR</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="note">
          The watchlist never places real wagers — entries move to the paper portfolio only after the
          daily settlement job confirms the price.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}
