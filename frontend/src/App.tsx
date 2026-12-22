import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import OverviewPage from "./pages/OverviewPage";
import {
  InternationalOdds,
  MarketConsensus,
  MarketScanner,
  PriceMovement,
  Watchlist,
} from "./pages/IntelligencePages";
import LocalOddsDesk from "./pages/LocalOddsPage";
import {
  LeagueAnalysis,
  MatchPredictions,
  TeamRatings,
  TodaysMatches,
  UpcomingFixtures,
} from "./pages/AnalyticsPages";
import {
  FeatureImportance,
  ModelComparison,
  ModelTraining,
  PredictionModels,
  ProbabilityCalibration,
} from "./pages/LabPages";
import {
  Backtesting,
  HistoricalData,
  StatisticalReports,
  StrategyTesting,
} from "./pages/ResearchPages";
import {
  Drawdown,
  EquityCurve,
  PaperPortfolio,
  Performance,
  TransactionHistory,
} from "./pages/PortfolioPages";
import {
  AutomationAdmin,
  SourcesAdmin,
  NotificationsAdmin,
  SettingsAdmin,
  SystemHealth,
} from "./pages/AdminPages";

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<OverviewPage />} />

        <Route path="/market/scanner" element={<MarketScanner />} />
        <Route path="/market/odds" element={<InternationalOdds />} />
        <Route path="/market/movement" element={<PriceMovement />} />
        <Route path="/market/consensus" element={<MarketConsensus />} />
        <Route path="/market/watchlist" element={<Watchlist />} />
        <Route path="/market/local-odds" element={<LocalOddsDesk />} />

        <Route path="/analytics/today" element={<TodaysMatches />} />
        <Route path="/analytics/upcoming" element={<UpcomingFixtures />} />
        <Route path="/analytics/teams" element={<TeamRatings />} />
        <Route path="/analytics/leagues" element={<LeagueAnalysis />} />
        <Route path="/analytics/predictions" element={<MatchPredictions />} />

        <Route path="/lab/models" element={<PredictionModels />} />
        <Route path="/lab/comparison" element={<ModelComparison />} />
        <Route path="/lab/features" element={<FeatureImportance />} />
        <Route path="/lab/calibration" element={<ProbabilityCalibration />} />
        <Route path="/lab/training" element={<ModelTraining />} />

        <Route path="/research/backtesting" element={<Backtesting />} />
        <Route path="/research/strategies" element={<StrategyTesting />} />
        <Route path="/research/historical" element={<HistoricalData />} />
        <Route path="/research/reports" element={<StatisticalReports />} />

        <Route path="/portfolio/positions" element={<PaperPortfolio />} />
        <Route path="/portfolio/performance" element={<Performance />} />
        <Route path="/portfolio/equity" element={<EquityCurve />} />
        <Route path="/portfolio/drawdown" element={<Drawdown />} />
        <Route path="/portfolio/history" element={<TransactionHistory />} />

        <Route path="/admin/notifications" element={<NotificationsAdmin />} />
        <Route path="/admin/sources" element={<SourcesAdmin />} />
        <Route path="/admin/automation" element={<AutomationAdmin />} />
        <Route path="/admin/health" element={<SystemHealth />} />
        <Route path="/admin/settings" element={<SettingsAdmin />} />

        <Route
          path="*"
          element={
            <div className="empty">
              404 — module not found in this build. Use the sidebar to navigate.
            </div>
          }
        />
      </Routes>
    </Layout>
  );
}
