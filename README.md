# ⚽ EdgeFootball AI

### International Football Intelligence & Analytics Platform

**Project version:** 0.1.0 · **Development status:** 🟢 All 15 stages complete
**Monthly budget:** R0 · **Device:** Android · **Deployment:** Cloud (GitHub Actions + Cloudflare Pages)
**Notification provider:** ntfy · **Database:** Supabase (schema ready)

---

## 1. Final project configuration

| Component | Configuration |
|---|---|
| Platform name | EdgeFootball AI |
| Coverage | International football |
| Bookmakers | Global and South African (research benchmarks) |
| Odds format | Decimal |
| Currency | ZAR |
| Time zone | Africa/Johannesburg |
| Interface | Professional financial terminal (PWA) |
| Operating system | Android |
| Application type | Progressive Web App (PWA) |
| Notifications | ntfy |
| Backend | Python 3.12 |
| Frontend | React + TypeScript + Vite |
| Database | Supabase (PostgreSQL) |
| Automation | GitHub Actions |
| Hosting | Cloudflare Pages |
| Authentication | Private account |
| Initial portfolio | R10,000 simulated |
| Initial monthly cost | R0 |

---

## 2. What is built in this repository

### Backend (`backend/`) — the intelligence engine

| Module | File(s) | Status |
|---|---|---|
| 01 · Data Engine | `data/historical.py`, `data/cleaning.py`, `data/fixtures.py`, `data/odds.py`, `data/results.py` | ✅ |
| 02 · Strength Engine | `models/poisson.py` (`compute_strengths`) | ✅ |
| 03 · Probability Engine | `analytics/probabilities.py`, score-matrix markets | ✅ |
| 04 · Pricing Engine | `analytics/fair_odds.py` | ✅ |
| 05 · Market Engine | `analytics/bookmaker_margin.py`, `analytics/expected_value.py`, `data/odds.py` | ✅ |
| 06 · Machine Learning | `models/xgboost_model.py` (optional deps) | ✅ (opt-in) |
| 07 · Simulation | Poisson score matrix (foundation) | 🟡 |
| 08 · Evaluation Engine | `analytics/backtesting.py` | ✅ |
| 09 · Notification Engine | `notifications/ntfy.py`, `notifications/reports.py` | ✅ |

**Prediction models**

- `models/poisson.py` — attack/defence strengths with sample-size shrinkage
- `models/dixon_coles.py` — time-decayed weighted fit (ξ = 0.00191/day), ρ grid-searched on the exact DC log-likelihood, τ correction for 0-0/1-0/0-1/1-1 cells
- `models/elo.py` — K-factor with goal-difficulty damping, home advantage, Poisson bridge for full market coverage
- `models/ensemble.py` — weighted probability averaging (default 35/45/20)
- `models/xgboost_model.py` — engineered features + gradient boosting when ML extras are installed

**Analytics**

- `expected_value.py` — `EV% = (p × odds − 1) × 100` (the specification's formula), Kelly staking, value scanning
- `bookmaker_margin.py` — overround, proportional de-vig, consensus, best-price, per-book comparison
- `backtesting.py` — ROI, log loss, Brier, calibration bins, equity curve, max drawdown
- `portfolio.py` — R10,000 paper ledger with placement, settlement, drawdown, JSON persistence

**Database** — `database/schema.sql` (Supabase/Postgres with RLS) + `database/connection.py`
(REST client, standard library only).

**CLI** — `python -m backend.main …`:

```text
system-test        Send the Stage 1 ntfy connection test
download           Download + clean 10 seasons of matches
quality-report     Print the data-quality report
train              Train poisson | dixon_coles | elo | xgboost
predict            Generate today's predictions (JSON + artefact)
backtest           Out-of-sample Dixon-Coles evaluation
morning-report     08:00 SAST intelligence notification
weekly-report      Sunday performance notification
daily-update       Nightly: download → clean → notify
sync               Push dataset + ledger to Supabase
sync-predictions   Push the prediction set to Supabase
sync-odds          Push recent bookmaker odds to Supabase
compare-odds       Bookmaker comparison / +EV value scan
fetch-live-odds    Pull live h2h prices from The Odds API (11 majors)
portfolio-place    Place paper value bets (quarter-Kelly, simulated)
portfolio-settle   Settle pending paper bets against results
local-odds-scan    Hollywoodbets public fixture prices vs signals (experiment)
```

### Frontend (`frontend/`) — the terminal

React 18 + TypeScript + Vite PWA, dark financial-terminal theme, ZAR/SAST formatting,
offline service worker, and the full navigation from the specification. The dashboard
reads **live Supabase tables** at boot (publishable key, RLS public-SELECT on the
dashboard views only) and falls back to demo placeholders wherever a section has no
data yet:

- **Overview** — command center with morning briefing, value signals, equity snapshot
- **Market Intelligence** — scanner, international odds grid, price movement, consensus, watchlist
- **Football Analytics** — today's matches, fixtures, team ratings, league analysis, predictions
- **AI Laboratory** — registry, comparison leaderboard, feature importance, calibration, training log
- **Research** — backtest report, strategy tests, historical data, statistical reports
- **Portfolio** — paper positions, performance, equity curve, drawdown, full ledger
- **Administration** — notifications, data sources, automation, system health, settings

### Automation (`.github/workflows/`)

| Workflow | Schedule (SAST) | Purpose |
|---|---|---|
| `system_test.yml` | manual | Stage 1 ntfy connection test |
| `daily_update.yml` | 06:30 daily | Download + clean + notify |
| `predictions.yml` | 08:00 daily | Train + predict + morning report + paper bets |
| `results.yml` | 23:30 daily | Settle results + backtest + paper settlement |
| `weekly_training.yml` | Sun 20:00 | Retrain all engines + weekly report |
| `odds_check.yml` | 23:45 daily | Live-odds API pull + availability notice |
| `local_odds.yml` | manual (dispatch) | Hollywoodbets local-price scan — EXPERIMENT, not scheduled |

### Tests (`tests/`)

148 tests covering the specification's worked EV example, Dixon-Coles τ values, shrinkage,
margin/de-vig maths, settlement, portfolio ledger, cleaning pipeline, and every ntfy message
format — with zero live network calls.

```bash
python -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
.venv/bin/python -m pytest tests/ -q      # 94 passed
```

---

## 3. International bookmakers (research benchmarks)

Pinnacle (margin benchmark) · Bet365 · Betfair Exchange · William Hill · Unibet · 888sport ·
Betway · Hollywoodbets · Sportingbet · 1xBet — plus market average/max columns.

These are prospective data sources, not confirmed integrations or endorsements. API coverage,
regional availability and licensing need verification. Any actual wagering must be through
operators licensed for your jurisdiction.

**Why international pricing matters** — five books, one outcome:

| Book | Odds | Implied p | EV at model p = 55% |
|---|---:|---:|---:|
| A | 1.75 | 57.14% | −3.75% |
| B | 1.80 | 55.56% | −1.00% |
| C | 1.85 | 54.05% | +1.75% |
| D | 1.90 | 52.63% | +4.50% |
| E | 1.95 | 51.28% | +7.25% |

The outcome hasn't changed — the available price has. The platform separates **model fair odds**,
**market consensus**, **best international price**, **best local price**, **bookmaker margin**,
**opening/closing lines**, **price movement** and **timestamps**, so the model is judged
independently of any single bookmaker's availability.

---

## 4. Competition coverage

**Tier 1 (active):** England PL & Championship · La Liga · Bundesliga · Serie A · Ligue 1 ·
Eredivisie · Primeira Liga · Belgian Pro League · Süper Lig · Scottish Premiership

**Tier 2 (gated):** Brazil · Argentina · MLS · Japan · Korea · Norway · Sweden · Denmark ·
Austria · South Africa · League One/Two · Bundesliga 2 · Segunda · Serie B · Switzerland

**Tier 3 (gated):** UEFA UCL/UEL/UECL · CAF CL · Libertadores · World Cup & qualifiers ·
AFCON · Euros · Nations League · Copa América

A competition activates only after ten clean seasons pass the quality gate. National-team models
run separately (different selection dynamics from clubs).

---

## 5. Stage 1 — connect your Android phone

1. **Install ntfy** from the Play Store ([ntfy.sh](https://ntfy.sh)), allow notifications.
2. **Create a topic**: `+` → generate ≥32 random alphanumeric characters
   (`edgefootball-<32-random>`) → subscribe → keep it safe (password manager).
   You never share the topic with anyone, including this repository.
3. **GitHub secret**: repository → *Settings → Secrets and variables → Actions → New repository
   secret* → name `NTFY_TOPIC`, value = your topic (not the URL).
4. **Run the test**: *Actions → EdgeFootball AI - System Test → Run workflow → main*.
5. Your phone should receive the **SYSTEM CONNECTION TEST** message within seconds.

### What runs in the cloud

```yaml
# .github/workflows/system_test.yml (excerpt)
- name: Run notification engine
  env:
    NTFY_TOPIC: ${{ secrets.NTFY_TOPIC }}
  run: python backend/notifications/ntfy.py
```

No database, no paid API, no server — GitHub's free Actions minutes only.

---

## 6. Local development

```bash
# Backend
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/python -m pytest tests/ -q
.venv/bin/python -m backend.main --help

# Frontend
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run build      # type-check + production bundle
```

Optional ML extras: `.venv/bin/pip install -r backend/requirements-ml.txt`

---

## 7. Development milestones

| Stage | Deliverable | Status |
|---|---|---|
| 01 | Cloud infrastructure + ntfy pipeline | ✅ |
| 02 | Android notification integration | ✅ |
| 03 | Automated football data collection | ✅ (runs in Actions) |
| 04 | Supabase database | ✅ (schema + nightly sync) |
| 05 | Team rating system | ✅ |
| 06 | Statistical prediction engine | ✅ |
| 07 | Automated fair odds calculation | ✅ |
| 08 | Historical backtesting | ✅ |
| 09 | Professional frontend | ✅ (PWA build) |
| 10 | International odds integration | ✅ (comparison engine + DB sync) |
| 11 | Machine learning | ✅ opt-in engine |
| 12 | Automatic fixture predictions | ✅ CLI + workflow |
| 13 | Portfolio analytics | ✅ paper ledger |
| 14 | Automated reporting | ✅ morning/weekly reports |
| 15 | Production testing | ✅ |

---

## 8. Safety notes

- **Paper only.** The R10,000 portfolio is simulated; no real funds, no wagering links.
- **Automated staking rules.** Quarter-Kelly stakes (25% fraction, capped at 5% of
  balance), max 5 bets/day, EV ≥ 2% vs best price, odds 1.20–6.00, upcoming fixtures
  only — and results are never read from future-dated rows.
- **Secrets stay in GitHub Secrets.** The ntfy topic never appears in source code.
- **No sensitive payloads.** Notifications carry aggregate platform status only.
- **Data honesty.** Dashboard demo figures are labelled as such until the live engine streams in.

---

*EdgeFootball AI — research and paper-trading platform. Nothing here is betting advice.*
