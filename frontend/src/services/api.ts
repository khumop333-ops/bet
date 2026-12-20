/**
 * Data access layer.
 *
 * Today every function resolves the demo dataset in `src/data/mock.ts`.
 * When the Python backend is deployed, point VITE_API_BASE at it and swap
 * each body for a fetch() — the signatures below are the contract the UI
 * already depends on.
 *
 *   const res = await fetch(`${API_BASE}/api/value-bets?minEv=0`);
 *   return res.json();
 */

import {
  backtestSummary,
  calibrationBins,
  dataSources,
  equityCurve,
  drawdownCurve,
  fixtures,
  featureImportance,
  modelScores,
  notificationLog,
  priceMovers,
  portfolioSummary,
  strategyRows,
  teamRatings,
  transactions,
  upcomingRows,
  valueBets,
  workflowRuns,
} from "../data/mock";

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? "";
export const LIVE_MODE = Boolean(API_BASE);

const delay = (ms = 120) => new Promise((r) => setTimeout(r, ms));

export const api = {
  async getFixtures() {
    await delay();
    return fixtures;
  },
  async getValueBets(minEv = 0) {
    await delay();
    return valueBets.filter((b) => b.evPct >= minEv);
  },
  async getTeamRatings() {
    await delay();
    return teamRatings;
  },
  async getUpcomingPredictions() {
    await delay();
    return upcomingRows;
  },
  async getModelScores() {
    await delay();
    return modelScores;
  },
  async getFeatureImportance() {
    await delay();
    return featureImportance;
  },
  async getCalibration() {
    await delay();
    return calibrationBins;
  },
  async getBacktest() {
    await delay();
    return { summary: backtestSummary, strategies: strategyRows };
  },
  async getPortfolio() {
    await delay();
    return { summary: portfolioSummary, transactions };
  },
  async getEquity() {
    await delay();
    return { equity: equityCurve, drawdown: drawdownCurve };
  },
  async getSystemHealth() {
    await delay();
    return { sources: dataSources, workflows: workflowRuns };
  },
  async getNotifications() {
    await delay();
    return notificationLog;
  },
  async getPriceMovers() {
    await delay();
    return priceMovers;
  },
};
