import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  ResponsiveContainer,
  Cell,
} from 'recharts';

const FEATURE_SHORT_LABELS = {
  t1_overall_win_rate: 'Team 1 Overall Win %',
  t2_overall_win_rate: 'Team 2 Overall Win %',
  t1_recent_form: 'Team 1 Recent Form',
  t2_recent_form: 'Team 2 Recent Form',
  t1_venue_win_rate: 'Team 1 Venue Win %',
  t2_venue_win_rate: 'Team 2 Venue Win %',
  h2h_t1_win_rate: 'Head-to-Head Edge',
  venue_bat_first_win_rate: 'Venue Bat-1st Win %',
  venue_avg_1st_score: 'Venue Par 1st Score',
  toss_t1: 'Toss Winner',
  toss_bat: 'Toss Decision (Bat)',
  t1_bats_first: 'Batting Order',
};

function ShapTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const d = payload[0].payload;
  return (
    <div className="bg-slate-950/95 border border-slate-700 rounded-lg px-3 py-2 text-xs shadow-xl max-w-xs">
      <p className="font-semibold text-slate-100 mb-1">{d.label}</p>
      <p className={d.impact_pct >= 0 ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
        {d.impact_pct >= 0 ? '+' : ''}
        {d.impact_pct.toFixed(2)}% probability shift
      </p>
      <p className="text-slate-400 mt-0.5">Favors: {d.favors}</p>
    </div>
  );
}

function ShapChart({ shapDrivers = [], team1 = 'Team 1', team2 = 'Team 2' }) {
  if (!shapDrivers || shapDrivers.length === 0) {
    return null;
  }

  const chartData = shapDrivers.slice(0, 8).map((item) => ({
    ...item,
    shortLabel: FEATURE_SHORT_LABELS[item.feature] || item.feature,
  }));

  return (
    <div className="mt-5 pt-5 border-t border-slate-800">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div>
          <h4 className="text-sm font-bold text-slate-100">
            SHAP Feature Impact Breakdown
          </h4>
          <p className="text-xs text-slate-400">
            Positive shifts favor <span className="text-emerald-400 font-semibold">{team1}</span>; negative shifts favor <span className="text-rose-400 font-semibold">{team2}</span>
          </p>
        </div>
        <div className="flex items-center space-x-3 text-xs">
          <span className="flex items-center space-x-1.5 text-emerald-400">
            <span className="w-2.5 h-2.5 rounded-sm bg-emerald-500 inline-block" />
            <span>{team1}</span>
          </span>
          <span className="flex items-center space-x-1.5 text-rose-400">
            <span className="w-2.5 h-2.5 rounded-sm bg-rose-500 inline-block" />
            <span>{team2}</span>
          </span>
        </div>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={chartData}
            layout="vertical"
            margin={{ top: 4, right: 20, left: 10, bottom: 4 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
            <XAxis
              type="number"
              tick={{ fill: '#94a3b8', fontSize: 11 }}
              tickFormatter={(v) => `${v > 0 ? '+' : ''}${v}%`}
              stroke="#334155"
            />
            <YAxis
              type="category"
              dataKey="shortLabel"
              width={145}
              tick={{ fill: '#cbd5e1', fontSize: 11 }}
              stroke="#334155"
            />
            <Tooltip content={<ShapTooltip />} cursor={{ fill: 'rgba(148, 163, 184, 0.08)' }} />
            <ReferenceLine x={0} stroke="#64748b" strokeWidth={1.5} />
            <Bar dataKey="impact_pct" radius={[4, 4, 4, 4]} barSize={16}>
              {chartData.map((entry, idx) => (
                <Cell
                  key={`shap-cell-${idx}`}
                  fill={entry.impact_pct >= 0 ? '#10b981' : '#f43f5e'}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export default ShapChart;
