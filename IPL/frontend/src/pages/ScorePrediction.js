import React, { useEffect, useState } from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { FiActivity, FiCpu, FiTarget, FiTrendingUp, FiZap } from 'react-icons/fi';
import { fetchMetadata, predictScoreOrChase } from '../services/api';
import SearchableSelect from '../components/SearchableSelect';

function ScoreTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;
  const row = payload[0].payload;
  return (
    <div className="bg-slate-950/95 border border-slate-700 rounded-lg px-3 py-2 text-xs shadow-xl">
      <p className="font-semibold text-slate-200">Over {label}</p>
      <p className="text-orange-400 font-bold">Projected: {row.projected_runs} runs</p>
      {row.actual_runs !== null && (
        <p className="text-sky-400">Current Trajectory: {row.actual_runs} runs</p>
      )}
    </div>
  );
}

function ScorePrediction() {
  const [mode, setMode] = useState(1); // 1 = 1st Innings Score Projector, 2 = 2nd Innings Live Chase
  const [venues, setVenues] = useState([]);
  const [form, setForm] = useState({
    over: 10.0,
    current_runs: 92,
    current_wickets: 2,
    runs_last_12: 20,
    venue: 'Wankhede Stadium',
    target: 185,
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    fetchMetadata()
      .then((data) => {
        if (!active) return;
        setVenues(data?.venues || []);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const venueOptions = venues.map((v) => ({
    value: v.name,
    label: v.name,
    meta: `Par ${v.avg_1st_score}`,
  }));

  const handleField = (field, raw) => {
    if (field === 'venue') {
      setForm((prev) => ({ ...prev, venue: raw }));
      return;
    }
    const num = parseFloat(raw);
    setForm((prev) => ({ ...prev, [field]: Number.isNaN(num) ? 0 : num }));
  };

  const handleSimulate = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const payload = {
        over: form.over,
        current_runs: Math.max(0, Math.round(form.current_runs)),
        current_wickets: Math.min(10, Math.max(0, Math.round(form.current_wickets))),
        runs_last_12: Math.max(0, Math.round(form.runs_last_12)),
        venue: form.venue,
        innings: mode,
        target: mode === 2 ? Math.max(1, Math.round(form.target)) : null,
      };
      const data = await predictScoreOrChase(payload);
      setResult(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Simulation request failed. Check backend status.');
    } finally {
      setLoading(false);
    }
  };

  const pressureBadgeClass = (label) => {
    switch (label) {
      case 'Extreme':
        return 'bg-rose-500/20 text-rose-300 border-rose-500/40';
      case 'High':
        return 'bg-orange-500/20 text-orange-300 border-orange-500/40';
      case 'Moderate':
        return 'bg-amber-500/20 text-amber-300 border-amber-500/40';
      default:
        return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40';
    }
  };

  return (
    <div className="container space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-gradient tracking-tight">
            Score Projector & Live Chase Simulator
          </h1>
          <p className="text-slate-400 text-sm sm:text-base mt-1">
            Switch between 1st-innings Gradient Boosting projection and 2nd-innings XGBoost live chase probability.
          </p>
        </div>

        {/* Mode Toggle */}
        <div className="inline-flex p-1 rounded-xl bg-slate-900 border border-slate-800 self-start">
          <button
            type="button"
            onClick={() => {
              setMode(1);
              setResult(null);
              setError(null);
            }}
            className={`px-4 py-2 rounded-lg text-xs sm:text-sm font-semibold transition-all ${
              mode === 1
                ? 'bg-orange-500 text-slate-950 shadow'
                : 'text-slate-300 hover:text-white'
            }`}
          >
            1st Innings Score Projector
          </button>
          <button
            type="button"
            onClick={() => {
              setMode(2);
              setResult(null);
              setError(null);
            }}
            className={`px-4 py-2 rounded-lg text-xs sm:text-sm font-semibold transition-all ${
              mode === 2
                ? 'bg-sky-500 text-slate-950 shadow'
                : 'text-slate-300 hover:text-white'
            }`}
          >
            2nd Innings Live Chase
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Input Form */}
        <form onSubmit={handleSimulate} className="lg:col-span-5 card space-y-4">
          <h2 className="text-lg font-bold text-white flex items-center space-x-2">
            <FiTarget className="w-5 h-5 text-orange-400" />
            <span>{mode === 1 ? '1st Innings State' : '2nd Innings Chase State'}</span>
          </h2>

          <SearchableSelect
            label="Match Venue"
            value={form.venue}
            onChange={(val) => handleField('venue', val)}
            options={
              venueOptions.length > 0
                ? venueOptions
                : [{ value: form.venue, label: form.venue, meta: '' }]
            }
            placeholder="Select Venue"
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            {mode === 2 && (
              <div className="sm:col-span-2">
                <label className="block text-xs font-semibold uppercase tracking-wider text-sky-400 mb-1.5">
                  Target Score
                </label>
                <input
                  type="number"
                  min="1"
                  max="350"
                  value={form.target}
                  onChange={(e) => handleField('target', e.target.value)}
                  className="input-dark text-sm border-sky-500/40"
                  required
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Current Over (0–20)
              </label>
              <input
                type="number"
                step="0.1"
                min="0.1"
                max="20"
                value={form.over}
                onChange={(e) => handleField('over', e.target.value)}
                className="input-dark text-sm"
                required
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Current Runs
              </label>
              <input
                type="number"
                min="0"
                max="350"
                value={form.current_runs}
                onChange={(e) => handleField('current_runs', e.target.value)}
                className="input-dark text-sm"
                required
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Wickets Lost (0–10)
              </label>
              <input
                type="number"
                min="0"
                max="10"
                value={form.current_wickets}
                onChange={(e) => handleField('current_wickets', e.target.value)}
                className="input-dark text-sm"
                required
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Runs in Last 12 Balls
              </label>
              <input
                type="number"
                min="0"
                max="72"
                value={form.runs_last_12}
                onChange={(e) => handleField('runs_last_12', e.target.value)}
                className="input-dark text-sm"
                required
              />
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
            <span>
              {loading
                ? 'Running ML Model...'
                : mode === 1
                ? 'Project Final Score'
                : 'Calculate Live Chase Win %'}
            </span>
          </button>
        </form>

        {/* Results Panel */}
        <div className="lg:col-span-7 card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-white flex items-center space-x-2">
              <FiTrendingUp className="w-5 h-5 text-sky-400" />
              <span>{mode === 1 ? 'Projected Innings Trajectory' : 'Live Chase Telemetry'}</span>
            </h2>
            {result && (
              <span className="text-xs px-2.5 py-1 rounded-full bg-slate-800 border border-slate-700 text-slate-300">
                {result.model_used}
              </span>
            )}
          </div>

          {result ? (
            <div className="space-y-5">
              {result.innings === 1 ? (
                <>
                  {/* 1st Innings Hero Score */}
                  <div className="p-5 rounded-xl bg-gradient-to-r from-orange-500/15 via-amber-500/10 to-slate-900 border border-orange-500/30 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div>
                      <span className="text-xs uppercase tracking-wider text-orange-300 font-semibold">
                        Projected Final Score ({result.venue})
                      </span>
                      <div className="text-4xl sm:text-5xl font-extrabold text-white mt-1">
                        {result.predicted_final_score}
                      </div>
                      <p className="text-xs text-slate-300 mt-1">
                        Confidence Interval: <strong>{result.confidence_range?.lower} – {result.confidence_range?.upper}</strong> runs (±{result.confidence_range?.mae_runs} MAE)
                      </p>
                    </div>
                    <div className="grid grid-cols-2 gap-3 text-center">
                      <MiniStat label="Projected CRR" value={result.projected_crr} />
                      <MiniStat label="Current CRR" value={result.current_run_rate} />
                      <MiniStat label="Wickets Left" value={result.wickets_in_hand} />
                      <MiniStat label="Venue Par" value={result.venue_avg_1st_score} />
                    </div>
                  </div>

                  {/* 20-Over Trajectory AreaChart */}
                  {result.projected_curve?.length > 0 && (
                    <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3">
                        20-Over Projected Run Curve
                      </h3>
                      <div className="h-64 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <AreaChart
                            data={result.projected_curve}
                            margin={{ top: 8, right: 16, left: 0, bottom: 0 }}
                          >
                            <defs>
                              <linearGradient id="projRunsGrad" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="#f97316" stopOpacity={0.45} />
                                <stop offset="95%" stopColor="#f97316" stopOpacity={0.02} />
                              </linearGradient>
                            </defs>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                            <XAxis
                              dataKey="over"
                              tick={{ fill: '#94a3b8', fontSize: 11 }}
                              stroke="#334155"
                            />
                            <YAxis
                              tick={{ fill: '#94a3b8', fontSize: 11 }}
                              stroke="#334155"
                            />
                            <Tooltip content={<ScoreTooltip />} />
                            <Area
                              type="monotone"
                              dataKey="projected_runs"
                              stroke="#fb923c"
                              strokeWidth={2.5}
                              fill="url(#projRunsGrad)"
                            />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}
                </>
              ) : (
                <>
                  {/* 2nd Innings Chase Probabilities */}
                  <div className="p-5 rounded-xl bg-slate-950/80 border border-slate-800 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <span className="text-xs text-slate-400 block">Chasing Team Win %</span>
                        <span className="text-3xl sm:text-4xl font-extrabold text-emerald-400">
                          {result.chase_win_pct}%
                        </span>
                      </div>
                      <span
                        className={`text-xs font-bold px-3 py-1.5 rounded-full border inline-flex items-center space-x-1.5 ${pressureBadgeClass(
                          result.pressure_label
                        )}`}
                      >
                        <FiActivity className="w-3.5 h-3.5" />
                        <span>
                          Pressure: {result.pressure_label} ({result.pressure_index}/100)
                        </span>
                      </span>
                      <div className="text-right">
                        <span className="text-xs text-slate-400 block">Defending Team Win %</span>
                        <span className="text-3xl sm:text-4xl font-extrabold text-rose-400">
                          {result.defend_win_pct}%
                        </span>
                      </div>
                    </div>

                    <div className="w-full h-4 bg-slate-800 rounded-full overflow-hidden flex">
                      <div
                        className="bg-gradient-to-r from-emerald-500 to-teal-400 transition-all duration-500"
                        style={{ width: `${result.chase_win_pct}%` }}
                      />
                      <div
                        className="bg-gradient-to-r from-rose-500 to-orange-500 transition-all duration-500"
                        style={{ width: `${result.defend_win_pct}%` }}
                      />
                    </div>
                  </div>

                  {/* Chase Metrics Grid */}
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <MiniStat label="Runs Needed" value={result.runs_needed} />
                    <MiniStat label="Balls Left" value={result.balls_remaining} />
                    <MiniStat label="Required RR" value={result.required_run_rate} />
                    <MiniStat
                      label="RR Diff (CRR-RRR)"
                      value={`${result.run_rate_diff >= 0 ? '+' : ''}${result.run_rate_diff}`}
                    />
                  </div>
                </>
              )}

              {/* Factors */}
              {result.factors?.length > 0 && (
                <div className="p-4 rounded-xl bg-slate-950/70 border border-slate-800">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2 flex items-center space-x-1.5">
                    <FiZap className="w-3.5 h-3.5 text-amber-400" />
                    <span>Key Situational Factors</span>
                  </h4>
                  <ul className="text-sm text-slate-300 space-y-1">
                    {result.factors.map((f, idx) => (
                      <li key={idx}>• {f}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-16 text-slate-400">
              <FiTarget className="w-12 h-12 mx-auto mb-3 text-slate-600" />
              <p className="text-sm">
                Enter match state details and run the model to view{' '}
                {mode === 1 ? 'projected final score and 20-over curve' : 'live chase win probability and pressure index'}.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function MiniStat({ label, value }) {
  return (
    <div className="bg-slate-950/90 border border-slate-800 rounded-lg px-3 py-2.5 text-center">
      <div className="text-[11px] text-slate-400">{label}</div>
      <div className="text-lg font-extrabold text-white mt-0.5">{value}</div>
    </div>
  );
}

export default ScorePrediction;
