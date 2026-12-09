import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FiActivity,
  FiBarChart2,
  FiCheckCircle,
  FiCpu,
  FiDatabase,
  FiMessageSquare,
  FiRefreshCw,
  FiSend,
  FiTarget,
  FiTrendingUp,
  FiUsers,
} from 'react-icons/fi';
import {
  askAiAnalyst,
  fetchMetadata,
  predictTomorrowMatch,
  syncLiveData,
} from '../services/api';
import SearchableSelect from '../components/SearchableSelect';
import ShapChart from '../components/ShapChart';

const QUICK_PROMPTS = [
  'Analyze pitch & chasing edge at this venue',
  'Key players to watch in this matchup',
  'What toss decision maximizes win probability?',
  'Compare head-to-head and recent form edge',
];

function Dashboard() {
  const [metadata, setMetadata] = useState(null);
  const [metaLoading, setMetaLoading] = useState(true);
  const [metaError, setMetaError] = useState(null);

  const tomorrowIso = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
  const [matchForm, setMatchForm] = useState({
    teamA: 'Mumbai Indians',
    teamB: 'Chennai Super Kings',
    matchDate: tomorrowIso,
    stadium: 'Wankhede Stadium',
    toss_winner: '',
    toss_decision: 'field',
  });
  const [matchPrediction, setMatchPrediction] = useState(null);
  const [predictingMatch, setPredictingMatch] = useState(false);
  const [matchPredictionError, setMatchPredictionError] = useState(null);

  const [analystQuestion, setAnalystQuestion] = useState('');
  const [analystResponse, setAnalystResponse] = useState(null);
  const [analystLoading, setAnalystLoading] = useState(false);
  const [analystError, setAnalystError] = useState(null);

  const [syncingData, setSyncingData] = useState(false);
  const [syncNotice, setSyncNotice] = useState(null);
  const [syncError, setSyncError] = useState(null);

  const loadMetadata = async () => {
    try {
      setMetaLoading(true);
      const data = await fetchMetadata();
      setMetadata(data);
      setMetaError(null);
      if (data?.teams?.length >= 2) {
        setMatchForm((prev) => ({
          ...prev,
          teamA: prev.teamA || data.teams[0].name,
          teamB: prev.teamB || data.teams[1].name,
          stadium: prev.stadium || data.venues?.[0]?.name || 'Wankhede Stadium',
        }));
      }
    } catch (err) {
      setMetaError('Unable to reach backend API (/api/metadata). Ensure FastAPI is running.');
    } finally {
      setMetaLoading(false);
    }
  };

  useEffect(() => {
    loadMetadata();
  }, []);

  const handleSyncLiveData = async () => {
    setSyncingData(true);
    setSyncError(null);
    setSyncNotice(null);
    try {
      const syncRes = await syncLiveData();
      await loadMetadata();
      setSyncNotice(syncRes);
    } catch (err) {
      setSyncError(
        err.response?.data?.detail || 'Failed to sync Cricsheet data. Check backend internet access.'
      );
    } finally {
      setSyncingData(false);
    }
  };

  const teamOptions = (metadata?.teams || []).map((t) => ({
    value: t.name,
    label: t.name,
    meta: `${(t.overall_win_rate * 100).toFixed(1)}% WR`,
  }));

  const venueOptions = (metadata?.venues || []).map((v) => ({
    value: v.name,
    label: v.name,
    meta: `${v.matches_hosted} matches`,
  }));

  const handlePredictMatch = async (e) => {
    e.preventDefault();
    if (matchForm.teamA === matchForm.teamB) {
      setMatchPredictionError('Please choose two different teams.');
      return;
    }
    setPredictingMatch(true);
    setMatchPredictionError(null);
    try {
      const payload = {
        teamA: matchForm.teamA,
        teamB: matchForm.teamB,
        matchDate: matchForm.matchDate,
        stadium: matchForm.stadium,
        toss_winner: matchForm.toss_winner || null,
        toss_decision: matchForm.toss_decision,
      };
      const data = await predictTomorrowMatch(payload);
      setMatchPrediction(data);
    } catch (err) {
      setMatchPredictionError(
        err.response?.data?.detail || 'Prediction request failed. Verify the FastAPI server is online.'
      );
    } finally {
      setPredictingMatch(false);
    }
  };

  const handleAskAnalyst = async (promptText) => {
    const q = (promptText ?? analystQuestion).trim();
    if (!q) return;
    setAnalystQuestion(q);
    setAnalystLoading(true);
    setAnalystError(null);
    try {
      const data = await askAiAnalyst({
        question: q,
        team1: matchForm.teamA,
        team2: matchForm.teamB,
        venue: matchForm.stadium,
      });
      setAnalystResponse(data);
    } catch (err) {
      setAnalystError(
        err.response?.data?.detail || 'AI Analyst request failed. Verify the FastAPI server is online.'
      );
    } finally {
      setAnalystLoading(false);
    }
  };

  const deliveriesFormatted = metadata?.total_deliveries
    ? `${Math.round(metadata.total_deliveries / 1000)}K+`
    : '—';

  const chaseAccuracyDisplay = metadata?.live_chase_accuracy
    ? `${metadata.live_chase_accuracy}%`
    : '—';

  const chaseAucDisplay = metadata?.live_chase_roc_auc
    ? `${Number(metadata.live_chase_roc_auc).toFixed(3)} ROC-AUC`
    : 'Evaluating';

  return (
    <div className="container space-y-8">
      {/* Hero Header */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="inline-flex items-center space-x-2 text-xs font-semibold uppercase tracking-widest text-orange-400 bg-orange-500/10 border border-orange-500/25 px-3 py-1 rounded-full mb-3">
            <FiCpu className="w-3.5 h-3.5" />
            <span>XGBoost · Gradient Boosting · TreeSHAP · Gemini AI</span>
          </span>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-gradient tracking-tight">
            IPL Intelligence & Match Prediction Studio
          </h1>
          <p className="text-slate-400 mt-1.5 text-sm sm:text-base">
            Real-time win probabilities, ball-by-ball chase analytics, and data-grounded tactical briefings.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <button
            type="button"
            onClick={handleSyncLiveData}
            disabled={syncingData}
            className="btn-secondary text-sm flex items-center space-x-2 border-emerald-500/40 hover:border-emerald-400 text-emerald-300"
          >
            <FiRefreshCw className={`w-4 h-4 ${syncingData ? 'animate-spin' : ''}`} />
            <span>{syncingData ? 'Syncing Cricsheet...' : 'Sync Live Season Data'}</span>
          </button>
          <Link to="/match-predictor" className="btn-secondary text-sm flex items-center space-x-2">
            <FiTarget className="w-4 h-4 text-orange-400" />
            <span>Full Predictor</span>
          </Link>
          <Link to="/score-simulator" className="btn-primary text-sm flex items-center space-x-2">
            <FiTrendingUp className="w-4 h-4" />
            <span>Live Score & Chase</span>
          </Link>
        </div>
      </div>

      {syncNotice && (
        <div className="bg-emerald-500/10 border border-emerald-500/40 rounded-xl px-4 py-3 text-emerald-200 text-sm flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center space-x-2">
            <FiCheckCircle className="w-4 h-4 text-emerald-400 shrink-0" />
            <span>
              Synced live Cricsheet corpus: <strong>{syncNotice.total_matches?.toLocaleString()} matches</strong> ·{' '}
              <strong>{syncNotice.total_deliveries?.toLocaleString()} deliveries</strong>
              {syncNotice.latest_match_date ? ` (latest match: ${syncNotice.latest_match_date})` : ''}.
            </span>
          </div>
          <button
            type="button"
            onClick={() => setSyncNotice(null)}
            className="text-xs text-emerald-300 hover:text-white underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {syncError && (
        <div className="bg-rose-500/10 border border-rose-500/40 rounded-xl px-4 py-3 text-rose-200 text-sm">
          {syncError}
        </div>
      )}

      {metaError && (
        <div className="bg-rose-500/10 border border-rose-500/40 rounded-xl p-4 text-rose-200 text-sm">
          {metaError}
        </div>
      )}

      {/* Real KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          title="Indexed IPL Matches"
          value={metaLoading ? '...' : (metadata?.total_matches?.toLocaleString() ?? '—')}
          subtext="Historical Kaggle corpus"
          icon={<FiBarChart2 className="w-5 h-5 text-sky-400" />}
          accent="border-sky-500/30"
        />
        <KpiCard
          title="Deliveries Analyzed"
          value={metaLoading ? '...' : deliveriesFormatted}
          subtext="Ball-by-ball training snapshots"
          icon={<FiDatabase className="w-5 h-5 text-indigo-400" />}
          accent="border-indigo-500/30"
        />
        <KpiCard
          title="Players Tracked"
          value={metaLoading ? '...' : (metadata?.total_players_tracked?.toLocaleString() ?? '—')}
          subtext="Batters, bowlers & all-rounders"
          icon={<FiUsers className="w-5 h-5 text-emerald-400" />}
          accent="border-emerald-500/30"
        />
        <KpiCard
          title="Live Chase Win Accuracy"
          value={metaLoading ? '...' : chaseAccuracyDisplay}
          subtext={metaLoading ? 'Loading metrics...' : chaseAucDisplay}
          icon={<FiActivity className="w-5 h-5 text-orange-400" />}
          accent="border-orange-500/30"
        />
      </div>

      {/* Main Two-Column Intelligence Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* Smart Match Predictor Card */}
        <div className="xl:col-span-7 card">
          <div className="flex items-center justify-between mb-5">
            <div>
              <h2 className="text-xl font-bold text-white flex items-center space-x-2">
                <FiTarget className="w-5 h-5 text-orange-400" />
                <span>Smart Match Predictor (XGBoost + SHAP)</span>
              </h2>
              <p className="text-xs text-slate-400 mt-1">
                Powered by historical venue win rates, head-to-head splits, and recent 5-match form.
              </p>
            </div>
          </div>

          <form onSubmit={handlePredictMatch} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <SearchableSelect
                label="Team A"
                value={matchForm.teamA}
                onChange={(val) => setMatchForm((prev) => ({ ...prev, teamA: val }))}
                options={teamOptions}
                placeholder="Select Team A"
              />
              <SearchableSelect
                label="Team B"
                value={matchForm.teamB}
                onChange={(val) => setMatchForm((prev) => ({ ...prev, teamB: val }))}
                options={teamOptions}
                placeholder="Select Team B"
              />
              <SearchableSelect
                label="Stadium / Venue"
                value={matchForm.stadium}
                onChange={(val) => setMatchForm((prev) => ({ ...prev, stadium: val }))}
                options={venueOptions}
                placeholder="Select Stadium"
              />
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                  Match Date
                </label>
                <input
                  type="date"
                  value={matchForm.matchDate}
                  onChange={(e) => setMatchForm((prev) => ({ ...prev, matchDate: e.target.value }))}
                  className="input-dark text-sm"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                  Toss Winner (Optional)
                </label>
                <select
                  value={matchForm.toss_winner}
                  onChange={(e) => setMatchForm((prev) => ({ ...prev, toss_winner: e.target.value }))}
                  className="input-dark text-sm"
                >
                  <option value="">Not decided yet</option>
                  <option value={matchForm.teamA}>{matchForm.teamA}</option>
                  <option value={matchForm.teamB}>{matchForm.teamB}</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                  Toss Decision
                </label>
                <select
                  value={matchForm.toss_decision}
                  onChange={(e) => setMatchForm((prev) => ({ ...prev, toss_decision: e.target.value }))}
                  className="input-dark text-sm"
                >
                  <option value="field">Bowl / Field First</option>
                  <option value="bat">Bat First</option>
                </select>
              </div>
            </div>

            <button
              type="submit"
              disabled={predictingMatch}
              className="btn-primary w-full sm:w-auto flex items-center justify-center space-x-2"
            >
              <FiCpu className="w-4 h-4" />
              <span>{predictingMatch ? 'Running XGBoost + SHAP...' : 'Run Match Prediction'}</span>
            </button>
          </form>

          {matchPredictionError && (
            <div className="mt-4 bg-rose-500/15 border border-rose-500/40 text-rose-200 px-4 py-3 rounded-lg text-sm">
              {matchPredictionError}
            </div>
          )}

          {matchPrediction && (
            <div className="mt-6 pt-5 border-t border-slate-800 space-y-5">
              {/* Win Probability Split Bar */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <div>
                    <span className="text-xs text-slate-400 block">{matchPrediction.team1}</span>
                    <span className="text-2xl font-extrabold text-emerald-400">
                      {matchPrediction.prediction.teamA_exact ?? matchPrediction.prediction.teamA}%
                    </span>
                  </div>
                  <div className="text-center">
                    <span className="text-xs uppercase tracking-wider px-2.5 py-1 rounded-full bg-slate-800 border border-slate-700 text-slate-300">
                      Winner: <strong className="text-orange-400">{matchPrediction.predicted_winner}</strong> ({matchPrediction.confidence})
                    </span>
                  </div>
                  <div className="text-right">
                    <span className="text-xs text-slate-400 block">{matchPrediction.team2}</span>
                    <span className="text-2xl font-extrabold text-rose-400">
                      {matchPrediction.prediction.teamB_exact ?? matchPrediction.prediction.teamB}%
                    </span>
                  </div>
                </div>

                <div className="w-full h-3.5 bg-slate-800 rounded-full overflow-hidden flex">
                  <div
                    className="bg-gradient-to-r from-emerald-500 to-teal-400 transition-all duration-500"
                    style={{
                      width: `${matchPrediction.prediction.teamA_exact ?? matchPrediction.prediction.teamA}%`,
                    }}
                  />
                  <div
                    className="bg-gradient-to-r from-rose-500 to-orange-500 transition-all duration-500"
                    style={{
                      width: `${matchPrediction.prediction.teamB_exact ?? matchPrediction.prediction.teamB}%`,
                    }}
                  />
                </div>
              </div>

              {/* Venue & H2H Context Badges */}
              {matchPrediction.context && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                  <ContextBadge
                    label="Venue Par Score"
                    value={`${matchPrediction.context.venue_avg_1st_score}`}
                  />
                  <ContextBadge
                    label="Bat-1st Win %"
                    value={`${(matchPrediction.context.venue_bat_first_win_rate * 100).toFixed(1)}%`}
                  />
                  <ContextBadge
                    label="H2H Matches"
                    value={`${matchPrediction.context.h2h_matches}`}
                  />
                  <ContextBadge
                    label="H2H Edge"
                    value={`${(matchPrediction.context.h2h_t1_win_rate * 100).toFixed(0)}% vs ${(matchPrediction.context.h2h_t2_win_rate * 100).toFixed(0)}%`}
                  />
                </div>
              )}

              {/* SHAP BarChart */}
              <ShapChart
                shapDrivers={matchPrediction.shap_drivers}
                team1={matchPrediction.team1}
                team2={matchPrediction.team2}
              />
            </div>
          )}
        </div>

        {/* Embedded AI Cricket Analyst Copilot Panel */}
        <div
          id="ai-analyst"
          className="xl:col-span-5 rounded-xl border border-indigo-500/30 bg-gradient-to-b from-slate-900/95 via-slate-900/90 to-slate-950/95 backdrop-blur-xl p-6 shadow-2xl"
        >
          <div className="flex items-start justify-between gap-3 mb-4">
            <div>
              <h2 className="text-xl font-bold text-white flex items-center space-x-2">
                <FiMessageSquare className="w-5 h-5 text-sky-400" />
                <span>Ask AI Cricket Analyst</span>
              </h2>
              <p className="text-xs text-slate-400 mt-1">
                Grounded in {matchForm.teamA} vs {matchForm.teamB} at {matchForm.stadium}.
              </p>
            </div>
            <span className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-sky-500/15 text-sky-300 border border-sky-500/30">
              Grounded RAG
            </span>
          </div>

          {/* Quick Tactical Prompts */}
          <div className="flex flex-wrap gap-2 mb-4">
            {QUICK_PROMPTS.map((prompt) => (
              <button
                key={prompt}
                type="button"
                disabled={analystLoading}
                onClick={() => handleAskAnalyst(prompt)}
                className="text-xs text-left px-3 py-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700/90 border border-slate-700 text-slate-200 transition-colors disabled:opacity-50"
              >
                {prompt}
              </button>
            ))}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleAskAnalyst();
            }}
            className="flex space-x-2"
          >
            <input
              type="text"
              value={analystQuestion}
              onChange={(e) => setAnalystQuestion(e.target.value)}
              placeholder="Ask about pitch bias, H2H, or key batters..."
              className="input-dark text-sm flex-1"
            />
            <button
              type="submit"
              disabled={analystLoading || !analystQuestion.trim()}
              className="btn-primary px-4 flex items-center justify-center"
              aria-label="Send question to AI Analyst"
            >
              <FiSend className="w-4 h-4" />
            </button>
          </form>

          {analystLoading && (
            <div className="mt-4 p-4 rounded-lg bg-slate-950/70 border border-slate-800 text-xs text-slate-300 flex items-center space-x-2.5">
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-sky-400" />
              <span>Retrieving historical IPL stats & synthesizing tactical briefing...</span>
            </div>
          )}

          {analystError && (
            <div className="mt-4 bg-rose-500/15 border border-rose-500/40 text-rose-200 px-3 py-2.5 rounded-lg text-xs">
              {analystError}
            </div>
          )}

          {analystResponse && !analystLoading && (
            <div className="mt-4 space-y-3">
              <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800 text-sm text-slate-200 whitespace-pre-line leading-relaxed max-h-80 overflow-y-auto">
                {analystResponse.answer}
              </div>

              <div className="flex flex-wrap items-center gap-2 text-[11px]">
                <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/30">
                  Source: {analystResponse.source}
                </span>
                {analystResponse.grounded_context?.venue && (
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                    {analystResponse.grounded_context.venue.name}: Par ~{analystResponse.grounded_context.venue.avg_1st_score_t20_norm}
                  </span>
                )}
                {analystResponse.grounded_context?.head_to_head?.matches > 0 && (
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                    H2H Sample: {analystResponse.grounded_context.head_to_head.matches} matches
                  </span>
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Executive Quick Launchers */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <LauncherCard
          title="Score & Live Chase Simulator"
          description="Project 1st-innings totals (GBR) with over-by-over curves or compute 2nd-innings chase win probabilities (XGBoost)."
          to="/score-simulator"
          cta="Open Simulator"
        />
        <LauncherCard
          title="Player Intelligence Hub"
          description="Search 300+ tracked batters & bowlers with real strike rates, economy rates, and comparative Recharts."
          to="/players"
          cta="Explore Players"
        />
        <div className="card flex flex-col justify-between hover:border-sky-500/40">
          <div>
            <h3 className="text-lg font-bold text-white mb-1.5">AI Tactical Analyst</h3>
            <p className="text-sm text-slate-400 mb-4">
              Jump straight to the grounded cricket copilot above for venue toss strategy and matchup breakdowns.
            </p>
          </div>
          <a
            href="#ai-analyst"
            className="text-sm font-semibold text-sky-400 hover:text-sky-300 inline-flex items-center space-x-1"
          >
            <span>Ask AI Analyst →</span>
          </a>
        </div>
      </div>
    </div>
  );
}

function KpiCard({ title, value, subtext, icon, accent }) {
  return (
    <div className={`card border ${accent} flex flex-col justify-between`}>
      <div className="flex items-center justify-between mb-3">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">{title}</span>
        <div className="p-2 rounded-lg bg-slate-800/80">{icon}</div>
      </div>
      <div>
        <div className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">{value}</div>
        <p className="text-xs text-slate-400 mt-1">{subtext}</p>
      </div>
    </div>
  );
}

function ContextBadge({ label, value }) {
  return (
    <div className="bg-slate-950/80 border border-slate-800 rounded-lg px-3 py-2">
      <div className="text-[11px] text-slate-400">{label}</div>
      <div className="text-sm font-bold text-slate-100 mt-0.5">{value}</div>
    </div>
  );
}

function LauncherCard({ title, description, to, cta }) {
  return (
    <div className="card flex flex-col justify-between hover:border-orange-500/40">
      <div>
        <h3 className="text-lg font-bold text-white mb-1.5">{title}</h3>
        <p className="text-sm text-slate-400 mb-4">{description}</p>
      </div>
      <Link to={to} className="text-sm font-semibold text-orange-400 hover:text-orange-300">
        {cta} →
      </Link>
    </div>
  );
}

export default Dashboard;
