import { DEMO_NOTICE, fixtures, valueBets } from "../data/mock";
import { Badge, FooterNote, SectionTitle, StatCard } from "../components/ui";

export default function LocalOddsPage() {
  const total = valueBets.length;
  const good = valueBets.filter((v) => v.evPct >= 5).length;
  const leagues = fixtures.reduce<Record<string, typeof fixtures>>((acc, f) => {
    (acc[f.competition] ??= []).push(f);
    return acc;
  }, {});

  return (
    <>
      <div className="hero-strip">
        <div>
          <h2>◈ MY BOOKMAKER CHECK</h2>
          <p>
            Compare the prices your local sites offer against our fair price — and see exactly how
            much to stake, using a cautious maths rule.
          </p>
        </div>
        <Badge tone="warn">PRACTICE · NO REAL MONEY</Badge>
      </div>

      <div className="grid grid-4">
        <StatCard label="Leagues" value={Object.keys(leagues).length} sub="tracked locally" />
        <StatCard label="Price checks" value={total} sub="bet types × sites" />
        <StatCard label="Better than fair" value={good} tone="pos" sub="good value flagged" />
        <StatCard label="Stake rule" value="Quarter-Kelly" tone="info" sub="cautious" />
      </div>

      <SectionTitle>The Calculator</SectionTitle>
      <div className="card">
        <div className="card-title">
          <span>BET-SIZE CALCULATOR</span>
          <span className="hint">fill in your numbers</span>
        </div>
        <div className="kv">
          <div className="kv-row">
            <span className="k">Your belief the pick wins</span>
            <span className="v">— %</span>
          </div>
          <div className="kv-row">
            <span className="k">Price your site offers</span>
            <span className="v">—</span>
          </div>
          <div className="kv-row">
            <span className="k">Fair price we'd want</span>
            <span className="v">1 ÷ your belief</span>
          </div>
          <div className="kv-row">
            <span className="k">Value</span>
            <span className="v">(price × belief) − 1</span>
          </div>
          <div className="kv-row">
            <span className="k">Suggested stake</span>
            <span className="v acc">quarter of the maths-optimal share</span>
          </div>
        </div>
        <div className="note">
          Example: a 55% chance at price 2.00 gives value (2.00 × 0.55) − 1 = +10%. The full maths
          rule puts on 11% of balance; we take a quarter → about 2.8% of your practice balance.
        </div>
      </div>

      <SectionTitle>Price check by league</SectionTitle>
      {Object.entries(leagues).map(([league, list]) => {
        const bets = valueBets.filter((v) => list.some((f) => `${f.home} vs ${f.away}` === v.fixture));
        return (
          <div key={league}>
            <SectionTitle>{league}</SectionTitle>
            <div className="card">
              <div className="table-wrap">
                <table className="data">
                  <thead>
                    <tr>
                      <th>Match</th>
                      <th>Bet type</th>
                      <th>Site</th>
                      <th className="num">Price</th>
                      <th className="num">Our fair price</th>
                      <th className="num">Value</th>
                      <th>Verdict</th>
                    </tr>
                  </thead>
                  <tbody>
                    {bets.length === 0 ? (
                      <tr>
                        <td className="muted" colSpan={7}>
                          No bet type beat our fair price in this league right now.
                        </td>
                      </tr>
                    ) : (
                      bets.map((b, i) => (
                        <tr key={`${b.fixture}-${b.market}-${i}`}>
                          <td>{b.fixture}</td>
                          <td style={{ textTransform: "uppercase" }}>{b.market}</td>
                          <td>{b.bookmaker}</td>
                          <td className="num acc">{b.odds.toFixed(2)}</td>
                          <td className="num">{b.fairOdds.toFixed(2)}</td>
                          <td className={`num ${b.evPct >= 0 ? "pos" : "neg"}`}>
                            {b.evPct >= 0 ? "+" : ""}
                            {b.evPct.toFixed(2)}%
                          </td>
                          <td>
                            <Badge tone={b.evPct >= 5 ? "ok" : b.evPct >= 0 ? "info" : ""}>
                              {b.evPct >= 5 ? "GOOD VALUE" : b.evPct >= 0 ? "WORTH A LOOK" : "BELOW FAIR"}
                            </Badge>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        );
      })}
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}
