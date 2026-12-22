import { DEMO_NOTICE, fixtures, teamRatings, upcomingRows } from "../data/mock";
import { Badge, FooterNote, ProbBar, SectionTitle, StatCard, Sparkline } from "../components/ui";
import { bestPrices, marketMargin } from "../data/mock";

function PageHead({ title, blurb }: { title: string; blurb: string }) {
  return (
    <div className="hero-strip">
      <div>
        <h2>◈ {title}</h2>
        <p>{blurb}</p>
      </div>
      <Badge tone="violet">HOW WE TURN TEAM STRENGTH INTO CHANCES</Badge>
    </div>
  );
}

export function TodaysMatches() {
  const grouped = fixtures.reduce<Record<string, typeof fixtures>>((acc, f) => {
    (acc[f.competition] ??= []).push(f);
    return acc;
  }, {});

  return (
    <>
      <PageHead
        title="MATCHES TODAY"
        blurb="20 December 2026 · kick-off times in South Africa time, with our predicted chances and best prices."
      />
      <div className="grid grid-4">
        <StatCard label="Matches" value={fixtures.length} sub="11 leagues" />
        <StatCard label="Avg site cut" value={`${(fixtures.reduce((s, f) => s + marketMargin(f), 0) / fixtures.length).toFixed(2)}%`} sub="the site's built-in margin" />
        <StatCard label="Our favourite wins" value={`${((fixtures.filter((f) => f.model.probHome > Math.max(f.model.probDraw, f.model.probAway)).length / fixtures.length) * 100).toFixed(0)}%`} sub="of today's matches" tone="info" />
        <StatCard label="Data quality" value="Good" tone="pos" sub="0 bad rows removed" />
      </div>

      {Object.entries(grouped).map(([comp, list]) => (
        <div key={comp}>
          <SectionTitle>{comp}</SectionTitle>
          <div className="card">
            <div className="table-wrap">
              <table className="data">
                <thead>
                  <tr>
                    <th>Kick-off (SA time)</th>
                    <th>Match</th>
                    <th style={{ width: 160 }}>Our prediction</th>
                    <th className="num">Best Home</th>
                    <th className="num">Best Draw</th>
                    <th className="num">Best Away</th>
                    <th className="num">Fair Home</th>
                    <th className="num">Goals H–A</th>
                  </tr>
                </thead>
                <tbody>
                  {list.map((f) => {
                    const best = bestPrices(f);
                    return (
                      <tr key={f.matchId}>
                        <td className="num muted">{f.kickoffSast.slice(11)}</td>
                        <td>
                          {f.home} <span className="muted">vs</span> {f.away}
                        </td>
                        <td>
                          <ProbBar home={f.model.probHome} draw={f.model.probDraw} away={f.model.probAway} />
                        </td>
                        <td className="num acc">{best.home[1].toFixed(2)}</td>
                        <td className="num">{best.draw[1].toFixed(2)}</td>
                        <td className="num">{best.away[1].toFixed(2)}</td>
                        <td className="num">{(1 / f.model.probHome).toFixed(2)}</td>
                        <td className="num muted">
                          {f.model.homeLambda.toFixed(2)} – {f.model.awayLambda.toFixed(2)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ))}
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function UpcomingFixtures() {
  const rows = [...fixtures].sort((a, b) => a.kickoffSast.localeCompare(b.kickoffSast));
  return (
    <>
      <PageHead
        title="UPCOMING MATCHES"
        blurb="The next week of matches from the top leagues — pulled in automatically."
      />
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Kick-off (SA time)</th>
                <th>League</th>
                <th>Match</th>
                <th className="num">Fair Home</th>
                <th className="num">Fair Draw</th>
                <th className="num">Fair Away</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((f) => (
                <tr key={f.matchId}>
                  <td className="num">{f.kickoffSast}</td>
                  <td className="muted">
                    {f.country} · {f.competition}
                  </td>
                  <td>
                    {f.home} <span className="muted">vs</span> {f.away}
                  </td>
                  <td className="num">{(1 / f.model.probHome).toFixed(2)}</td>
                  <td className="num">{(1 / f.model.probDraw).toFixed(2)}</td>
                  <td className="num">{(1 / f.model.probAway).toFixed(2)}</td>
                  <td>
                    <Badge tone="info">SCHEDULED</Badge>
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

export function TeamRatings() {
  return (
    <>
      <PageHead
        title="TEAM STRENGTH"
        blurb="A score for each team's overall, attacking and defending strength. Updated after every finished match."
      />
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th className="num">#</th>
                <th>Team</th>
                <th>League</th>
                <th className="num">Strength score</th>
                <th className="num">Attack</th>
                <th className="num">Defence</th>
                <th style={{ width: 130 }}>Last 6</th>
                <th className="num">Form</th>
              </tr>
            </thead>
            <tbody>
              {teamRatings.map((t) => (
                <tr key={t.team}>
                  <td className="num muted">{t.rank}</td>
                  <td>{t.team}</td>
                  <td className="muted">{t.competition}</td>
                  <td className="num acc">{t.elo}</td>
                  <td className="num">{t.attack.toFixed(2)}</td>
                  <td className="num">{t.defence.toFixed(2)}</td>
                  <td>
                    <div style={{ display: "flex", gap: 3 }}>
                      {t.trend.map((v, i) => (
                        <span
                          key={i}
                          title={v === 1 ? "Win" : v === 0.5 ? "Draw" : "Loss"}
                          style={{
                            width: 16,
                            height: 16,
                            borderRadius: 3,
                            display: "inline-block",
                            background: v === 1 ? "#16c784" : v === 0.5 ? "#ffb020" : "#ea3943",
                            opacity: 0.35 + 0.65 * v,
                          }}
                        />
                      ))}
                    </div>
                  </td>
                  <td className="num">
                    {t.trend.reduce((s, v) => s + v, 0).toFixed(1)}/6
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

export function LeagueAnalysis() {
  const leagues = Array.from(new Set(fixtures.map((f) => f.competition))).map((name) => {
    const list = fixtures.filter((f) => f.competition === name);
    const avgMargin = list.reduce((s, f) => s + marketMargin(f), 0) / list.length;
    const avgGoals = list.reduce((s, f) => s + f.model.homeLambda + f.model.awayLambda, 0) / list.length;
    return { name, country: list[0].country, fixtures: list.length, avgMargin, avgGoals };
  });

  return (
    <>
      <PageHead
        title="LEAGUE BREAKDOWN"
        blurb="A quick read on each league: how many goals, how big the site's cut is, and how complete our data is."
      />
      <div className="grid grid-3">
        <StatCard label="Leagues we track" value={leagues.length} sub="top tier + featured" tone="acc" />
        <StatCard label="Avg goals per match" value={(leagues.reduce((s, l) => s + l.avgGoals, 0) / leagues.length).toFixed(2)} sub="our estimate" />
        <StatCard label="Biggest-cut league" value={leagues.reduce((a, b) => (a.avgMargin > b.avgMargin ? a : b)).name} sub="biggest site margin" tone="info" />
      </div>
      <SectionTitle>Coverage Table</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>League</th>
                <th>Country</th>
                <th className="num">Matches today</th>
                <th className="num">Avg goals</th>
                <th className="num">Avg site cut</th>
                <th>Data quality</th>
              </tr>
            </thead>
            <tbody>
              {leagues.map((l) => (
                <tr key={l.name}>
                  <td>{l.name}</td>
                  <td className="muted">{l.country}</td>
                  <td className="num">{l.fixtures}</td>
                  <td className="num">{l.avgGoals.toFixed(2)}</td>
                  <td className="num">{l.avgMargin.toFixed(2)}%</td>
                  <td>
                    <Badge tone="ok">GOOD</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="note">
          A league is only added once we have ten clean seasons of data and it passes our quality
          check — lower leagues join later.
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}

export function MatchPredictions() {
  return (
    <>
      <PageHead
        title="MATCH FORECASTS"
        blurb="Our blended forecast (three methods combined) with fair prices and the value we see."
      />
      <div className="grid grid-4">
        <StatCard label="Forecasts ready" value={upcomingRows.length} sub="today's matches" tone="acc" />
        <StatCard label="Average forecast error" value="1.0318" sub="tested on 90 days of unseen matches" />
        <StatCard label="Honesty score" value="0.029" sub="chances are honest" tone="pos" />
        <StatCard label="Bet types per match" value="15" sub="result · two-outcome · goals · both-score · clean-sheet" />
      </div>
      <SectionTitle>Result + Best Home Price</SectionTitle>
      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Kick-off</th>
                <th>Match</th>
                <th style={{ width: 170 }}>Prediction</th>
                <th className="num">Home %</th>
                <th className="num">Draw %</th>
                <th className="num">Away %</th>
                <th className="num">Fair Home</th>
                <th className="num">Best Home</th>
                <th className="num">Value H</th>
              </tr>
            </thead>
            <tbody>
              {upcomingRows.map((r) => (
                <tr key={r.fixture}>
                  <td className="num muted">{r.kickoffSast.slice(11)}</td>
                  <td>
                    {r.fixture} <span className="muted">· {r.competition}</span>
                  </td>
                  <td>
                    <ProbBar home={r.probHome} draw={r.probDraw} away={r.probAway} />
                  </td>
                  <td className="num">{r.probHome.toFixed(3)}</td>
                  <td className="num">{r.probDraw.toFixed(3)}</td>
                  <td className="num">{r.probAway.toFixed(3)}</td>
                  <td className="num">{r.fairHome.toFixed(2)}</td>
                  <td className="num acc">
                    {r.bestHomeOdds.toFixed(2)} <span className="muted">({r.bestHomeBook})</span>
                  </td>
                  <td className={`num ${r.evHome >= 0 ? "pos" : "neg"}`}>
                    {r.evHome >= 0 ? "+" : ""}
                    {r.evHome.toFixed(2)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <SectionTitle>Form Snapshot</SectionTitle>
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">TOP TEAMS · STRENGTH TREND</div>
          {teamRatings.slice(0, 5).map((t) => (
            <div key={t.team} style={{ marginBottom: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5 }}>
                <span>
                  {t.rank}. {t.team}
                </span>
                <span className="acc" style={{ fontFamily: "var(--mono)" }}>
                  {t.elo}
                </span>
              </div>
              <Sparkline values={[...t.trend]} color="#38bdf8" height={24} />
            </div>
          ))}
        </div>
        <div className="card">
          <div className="card-title">HOW IT WORKS</div>
          <div className="kv">
            <div className="kv-row">
              <span className="k">Main method</span>
              <span className="v">Dixon-Coles (time decay ξ=0.00191)</span>
            </div>
            <div className="kv-row">
              <span className="k">Low-score tweak</span>
              <span className="v">-0.148</span>
            </div>
            <div className="kv-row">
              <span className="k">Training window</span>
              <span className="v">10 seasons · 38,412 matches</span>
            </div>
            <div className="kv-row">
              <span className="k">Next refresh</span>
              <span className="v">Sunday 20:00 SA time</span>
            </div>
            <div className="kv-row">
              <span className="k">National-team models</span>
              <span className="v muted">separate — stage 3</span>
            </div>
          </div>
        </div>
      </div>
      <FooterNote>{DEMO_NOTICE}</FooterNote>
    </>
  );
}
