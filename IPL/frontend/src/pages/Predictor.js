import React, { useEffect, useState } from 'react';
import { FiAward, FiCpu, FiLayers, FiTarget, FiTrendingUp } from 'react-icons/fi';
import { fetchMetadata, predictMatch } from '../services/api';
import SearchableSelect from '../components/SearchableSelect';
import ShapChart from '../components/ShapChart';

function Predictor() {
  const [metadata, setMetadata] = useState(null);
  const [form, setForm] = useState({
    team1: 'Royal Challengers Bengaluru',
    team2: 'Kolkata Knight Riders',
    venue: 'M Chinnaswamy Stadium',
    toss_winner: '',
    toss_decision: 'field',
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    fetchMetadata()
      .then((data) => {
        if (!active) return;
        setMetadata(data);
      })
      .catch(() => {
        if (!active) return;
        setError('Unable to load teams and venues from /api/metadata.');
      });
    return () => {
      active = false;
    };
  }, []);

  const teamOptions = (metadata?.teams || []).map((t) => ({
    value: t.name,
    label: t.name,
    meta: `${(t.overall_win_rate * 100).toFixed(1)}% WR`,
  }));

  const venueOptions = (metadata?.venues || []).map((v) => ({
    value: v.name,
    label: v.name,
    meta: `Par ${v.avg_1st_score}`,
  }));

  const handlePredict = async (e) => {
    e.preventDefault();
    if (form.team1 === form.team2) {
      setError('Team 1 and Team 2 must be different.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await predictMatch({
        team1: form.team1,
        team2: form.team2,
        venue: form.venue,
        toss_winner: form.toss_winner || null,
        toss_decision: form.toss_decision,
      });
      setResult(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to predict match outcome.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container space-y-6">
      <div>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-gradient tracking-tight">
          Pre-Match Winner Predictor
        </h1>
        <p className="text-slate-400 text-sm sm:text-base mt-1">
          XGBoost win probability model with TreeSHAP feature attribution and venue/H2H telemetry.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Controls */}
        <form onSubmit={handlePredict} className="lg:col-span-5 card space-y-4">
          <h2 className="text-lg font-bold text-white flex items-center space-x-2">
            <FiTarget className="w-5 h-5 text-orange-400" />
            <span>Match Configuration</span>
          </h2>

          <SearchableSelect
            label="Team 1"
            value={form.team1}
            onChange={(val) => setForm((prev) => ({ ...prev, team1: val }))}
            options={teamOptions}
            placeholder="Select Team 1"
          />

          <SearchableSelect
            label="Team 2"
            value={form.team2}
            onChange={(val) => setForm((prev) => ({ ...prev, team2: val }))}
            options={teamOptions}
            placeholder="Select Team 2"
          />

          <SearchableSelect
            label="Venue"
            value={form.venue}
            onChange={(val) => setForm((prev) => ({ ...prev, venue: val }))}
            options={venueOptions}
            placeholder="Select Venue"
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Toss Winner
              </label>
              <select
                value={form.toss_winner}
                onChange={(e) => setForm((prev) => ({ ...prev, toss_winner: e.target.value }))}
                className="input-dark text-sm"
              >
                <option value="">Unspecified</option>
                <option value={form.team1}>{form.team1}</option>
                <option value={form.team2}>{form.team2}</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Toss Decision
              </label>
              <select
                value={form.toss_decision}
                onChange={(e) => setForm((prev) => ({ ...prev, toss_decision: e.target.value }))}
                className="input-dark text-sm"
              >
                <option value="field">Field / Bowl First</option>
                <option value="bat">Bat First</option>
              </select>
            </div>
          </div>

          {error && (
            <div className="bg-rose-500/15 border border-rose-500/40 text-rose-200 px-3 py-2.5 rounded-lg text-sm">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="btn-primary w-full flex items-center justify-center space-x-2"
          >
            <FiCpu className="w-4 h-4" />
            <span>{loading ? 'Calculating Probabilities...' : 'Predict Match Winner'}</span>
          </button>
        </form>

        {/* Results */}
        <div className="lg:col-span-7 card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-white flex items-center space-x-2">
              <FiAward className="w-5 h-5 text-emerald-400" />
              <span>Model Output & Explainability</span>
            </h2>
            {result && (
              <span className="text-xs px-2.5 py-1 rounded-full bg-slate-800 border border-slate-700 text-slate-300">
                {result.model_used}
              </span>
            )}
          </div>

          {result ? (
            <div className="space-y-6">
              {/* Win Probability Gauge / Split */}
              <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800">
                <div className="flex items-center justify-between gap-2 mb-3">
                  <div>
                    <div className="text-xs text-slate-400">{result.team1.name}</div>
                    <div className="text-3xl font-extrabold text-emerald-400">
                      {result.team1.probability}%
                    </div>
                  </div>
                  <div className="text-center">
                    <div className="text-[11px] uppercase tracking-wider text-slate-400">
                      Projected Winner
                    </div>
                    <div className="text-base font-bold text-orange-400 mt-0.5">
                      {result.predicted_winner}
                    </div>
                    <div className="text-xs text-slate-400">Confidence: {result.confidence}</div>
                  </div>
                  <div className="text-right">
                    <div className="text-xs text-slate-400">{result.team2.name}</div>
                    <div className="text-3xl font-extrabold text-rose-400">
                      {result.team2.probability}%
                    </div>
                  </div>
                </div>

                <div className="w-full h-4 bg-slate-800 rounded-full overflow-hidden flex">
                  <div
                    className="bg-gradient-to-r from-emerald-500 to-teal-400 transition-all duration-500"
                    style={{ width: `${result.team1.probability}%` }}
                  />
                  <div
                    className="bg-gradient-to-r from-rose-500 to-orange-500 transition-all duration-500"
                    style={{ width: `${result.team2.probability}%` }}
                  />
                </div>
              </div>

              {/* Pre-Match Context Cards */}
              {result.context && (
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <ContextMetricCard
                    icon={<FiLayers className="w-4 h-4 text-sky-400" />}
                    title="Venue Bat-First Win %"
                    primary={`${(result.context.venue_bat_first_win_rate * 100).toFixed(1)}%`}
                    secondary={`Chasing: ${(result.context.venue_chasing_win_rate * 100).toFixed(1)}%`}
                  />
                  <ContextMetricCard
                    icon={<FiTrendingUp className="w-4 h-4 text-orange-400" />}
                    title="Venue Avg 1st Score"
                    primary={`${result.context.venue_avg_1st_score}`}
                    secondary={`At ${result.venue}`}
                  />
                  <ContextMetricCard
                    icon={<FiTarget className="w-4 h-4 text-emerald-400" />}
                    title="Recent 5-Match Form"
                    primary={`${(result.context.t1_recent_form * 100).toFixed(0)}% vs ${(result.context.t2_recent_form * 100).toFixed(0)}%`}
                    secondary={`H2H (${result.context.h2h_matches}): ${(result.context.h2h_t1_win_rate * 100).toFixed(0)}% vs ${(result.context.h2h_t2_win_rate * 100).toFixed(0)}%`}
                  />
                </div>
              )}

              {/* SHAP Chart */}
              <ShapChart
                shapDrivers={result.shap_drivers}
                team1={result.team1.name}
                team2={result.team2.name}
              />
            </div>
          ) : (
            <div className="text-center py-16 text-slate-400">
              <FiTarget className="w-12 h-12 mx-auto mb-3 text-slate-600" />
              <p className="text-sm">
                Select two teams and a venue, then click <strong className="text-slate-200">Predict Match Winner</strong> to inspect live XGBoost probabilities and SHAP drivers.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function ContextMetricCard({ icon, title, primary, secondary }) {
  return (
    <div className="bg-slate-950/80 border border-slate-800 rounded-xl p-3.5">
      <div className="flex items-center space-x-2 text-xs font-semibold text-slate-400 mb-1.5">
        {icon}
        <span>{title}</span>
      </div>
      <div className="text-xl font-extrabold text-white">{primary}</div>
      <div className="text-xs text-slate-400 mt-0.5 truncate">{secondary}</div>
    </div>
  );
}

export default Predictor;
