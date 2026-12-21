-- ============================================================================
-- EdgeFootball AI — Supabase / PostgreSQL schema
-- Version 0.1.0
--
-- Apply with the Supabase SQL editor, or:
--   psql "$DATABASE_URL" -f backend/database/schema.sql
-- ============================================================================

create extension if not exists "pgcrypto";

-- --------------------------------------------------------------------------- --
-- Reference data
-- --------------------------------------------------------------------------- --

create table if not exists competitions (
    id              uuid primary key default gen_random_uuid(),
    key             text not null unique,          -- e.g. 'eng-premier-league'
    name            text not null,
    country         text not null,
    tier            int  not null default 1,
    kind            text not null default 'domestic',
    active          boolean not null default true,
    created_at      timestamptz not null default now()
);

create table if not exists teams (
    id              uuid primary key default gen_random_uuid(),
    key             text not null unique,          -- standardised name
    name            text not null,
    country         text,
    created_at      timestamptz not null default now()
);

create table if not exists matches (
    id              uuid primary key default gen_random_uuid(),
    external_id     text unique,                   -- provider fixture id
    competition_id  uuid not null references competitions(id) on delete cascade,
    home_team_id    uuid not null references teams(id),
    away_team_id    uuid not null references teams(id),
    kickoff         timestamptz,
    match_date      date not null,
    home_goals      int check (home_goals >= 0),
    away_goals      int check (away_goals >= 0),
    result          text check (result in ('H','D','A')),
    played          boolean not null default false,
    created_at      timestamptz not null default now(),
    unique (competition_id, match_date, home_team_id, away_team_id)
);

create index if not exists idx_matches_date      on matches (match_date);
create index if not exists idx_matches_competition on matches (competition_id);
create index if not exists idx_matches_kickoff   on matches (kickoff);

-- --------------------------------------------------------------------------- --
-- Odds: one row per bookmaker per market per match per observation time
-- --------------------------------------------------------------------------- --

create table if not exists odds_snapshots (
    id              uuid primary key default gen_random_uuid(),
    match_id        uuid not null references matches(id) on delete cascade,
    bookmaker       text not null,
    market          text not null,                 -- '1X2' | 'over_under_2.5' | 'btts' ...
    selection       text not null,                 -- 'home' | 'draw' | 'away' | 'over' ...
    odds            numeric(8,3) not null check (odds > 1.0),
    observed_at     timestamptz not null default now(),
    is_closing      boolean not null default false,
    source          text default 'manual',
    unique (match_id, bookmaker, market, selection, observed_at)
);

create index if not exists idx_odds_match on odds_snapshots (match_id, bookmaker);

-- --------------------------------------------------------------------------- --
-- Models and predictions
-- --------------------------------------------------------------------------- --

create table if not exists model_runs (
    id              uuid primary key default gen_random_uuid(),
    model_name      text not null,                 -- poisson | dixon_coles | elo | xgboost | ensemble
    trained_at      timestamptz not null default now(),
    training_window_start date,
    training_window_end   date,
    metrics         jsonb not null default '{}'::jsonb,
    artifact_uri    text,
    is_active       boolean not null default false
);

create table if not exists predictions (
    id              uuid primary key default gen_random_uuid(),
    match_id        uuid not null references matches(id) on delete cascade,
    model_run_id    uuid references model_runs(id) on delete set null,
    model_name      text not null,
    prob_home       numeric(6,4) not null check (prob_home between 0 and 1),
    prob_draw       numeric(6,4) not null check (prob_draw between 0 and 1),
    prob_away       numeric(6,4) not null check (prob_away  between 0 and 1),
    expected_home_goals numeric(6,3),
    expected_away_goals numeric(6,3),
    markets         jsonb not null default '{}'::jsonb,   -- OU, BTTS, DC probabilities
    created_at      timestamptz not null default now(),
    unique (match_id, model_name)
);

create index if not exists idx_predictions_match on predictions (match_id);

-- --------------------------------------------------------------------------- --
-- Paper portfolio (simulated bankroll — no real funds)
-- --------------------------------------------------------------------------- --

create table if not exists paper_bets (
    id              uuid primary key default gen_random_uuid(),
    placed_at       timestamptz not null default now(),
    match_id        uuid references matches(id) on delete set null,
    competition     text,
    market          text not null,
    selection       text not null,
    bookmaker       text,
    odds            numeric(8,3) not null check (odds > 1.0),
    stake           numeric(12,2) not null check (stake > 0),
    model_probability numeric(6,4),
    ev_pct          numeric(8,2),
    status          text not null default 'pending'
                    check (status in ('pending','won','lost','void')),
    pnl             numeric(12,2) default 0,
    settled_at      timestamptz,
    ledger_id       text unique,                 -- local portfolio transaction id
    match_key       text                        -- "date|home|away" natural key
);

create index if not exists idx_bets_status on paper_bets (status, placed_at);

create table if not exists equity_snapshots (
    id              uuid primary key default gen_random_uuid(),
    captured_at     timestamptz not null default now(),
    balance         numeric(14,2) not null,
    open_positions  int not null default 0,
    roi_pct         numeric(8,2) default 0
);

-- --------------------------------------------------------------------------- --
-- Operations: data quality, notification log, settings
-- --------------------------------------------------------------------------- --

create table if not exists data_quality_reports (
    id              uuid primary key default gen_random_uuid(),
    created_at      timestamptz not null default now(),
    competition     text,
    season          text,
    rows_in         int default 0,
    rows_out        int default 0,
    duplicates_removed int default 0,
    invalid_scores  int default 0,
    missing_odds    int default 0,
    teams           int default 0,
    health          text,
    details         jsonb default '{}'::jsonb
);

create table if not exists notification_log (
    id              uuid primary key default gen_random_uuid(),
    sent_at         timestamptz not null default now(),
    category        text not null,                 -- morning_report | weekly_report | error | system_test
    title           text,
    status          text not null default 'sent' check (status in ('sent','failed')),
    detail          text
);

create table if not exists app_settings (
    key             text primary key,
    value           jsonb not null,
    updated_at      timestamptz not null default now()
);

-- ============================================================================
-- Row Level Security — private account: only authenticated users see anything
-- ============================================================================

alter table competitions          enable row level security;
alter table teams                 enable row level security;
alter table matches               enable row level security;
alter table odds_snapshots        enable row level security;
alter table model_runs            enable row level security;
alter table predictions           enable row level security;
alter table paper_bets            enable row level security;
alter table equity_snapshots      enable row level security;
alter table data_quality_reports  enable row level security;
alter table notification_log      enable row level security;
alter table app_settings          enable row level security;

-- Full access for the authenticated owner; nothing for anonymous visitors.
do $$
declare
    t text;
begin
    foreach t in array array[
        'competitions','teams','matches','odds_snapshots','model_runs',
        'predictions','paper_bets','equity_snapshots','data_quality_reports',
        'notification_log','app_settings'
    ] loop
        execute format(
            'drop policy if exists "private read"  on %I', t);
        execute format(
            'drop policy if exists "private write" on %I', t);
        execute format(
            'create policy "private read" on %I for select using (auth.role() = ''authenticated'')', t);
        execute format(
            'create policy "private write" on %I for all using (auth.role() = ''authenticated'') with check (auth.role() = ''authenticated'')', t);
    end loop;
end $$;
