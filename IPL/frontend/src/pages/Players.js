import React, { useEffect, useState } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { FiAward, FiSearch, FiUsers } from 'react-icons/fi';
import { fetchPlayers } from '../services/api';

const ROLE_FILTERS = ['All', 'Batter', 'Bowler', 'All-Rounder'];

function PlayerChartTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;
  const p = payload[0].payload;
  return (
    <div className="bg-slate-950/95 border border-slate-700 rounded-lg px-3 py-2 text-xs shadow-xl">
      <p className="font-bold text-white mb-1">{label}</p>
      <p className="text-slate-400 mb-1">
        {p.role} · {p.matches} matches
      </p>
      <p className="text-orange-400 font-semibold">Strike Rate: {p.strike_rate}</p>
      <p className="text-sky-400 font-semibold">Economy: {p.economy}</p>
    </div>
  );
}

function Players() {
  const [players, setPlayers] = useState([]);
  const [selectedPlayer, setSelectedPlayer] = useState(null);
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('All');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    const timer = setTimeout(async () => {
      try {
        setLoading(true);
        setError(null);
        const data = await fetchPlayers(search, roleFilter);
        if (!active) return;
        setPlayers(data);
        if (data.length > 0) {
          setSelectedPlayer((prev) =>
            prev && data.some((p) => p.id === prev.id)
              ? data.find((p) => p.id === prev.id)
              : data[0]
          );
        } else {
          setSelectedPlayer(null);
        }
      } catch (err) {
        if (!active) return;
        setError(err.response?.data?.detail || 'Failed to fetch players from backend.');
      } finally {
        if (active) setLoading(false);
      }
    }, 200);

    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [search, roleFilter]);

  const chartPlayers = React.useMemo(() => {
    const topSlice = players.slice(0, 8);
    if (selectedPlayer && !topSlice.some((p) => p.id === selectedPlayer.id)) {
      return [selectedPlayer, ...topSlice.slice(0, 7)];
    }
    return topSlice;
  }, [players, selectedPlayer]);

  return (
    <div className="container space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-gradient tracking-tight">
            Player Intelligence Hub
          </h1>
          <p className="text-slate-400 text-sm sm:text-base mt-1">
            Real career IPL batting and bowling metrics indexed from historical ball-by-ball telemetry.
          </p>
        </div>
        <div className="text-xs px-3 py-1.5 rounded-full bg-slate-900 border border-slate-800 text-slate-300 self-start md:self-auto">
          Showing <strong className="text-white">{players.length}</strong> players
        </div>
      </div>

      {/* Search & Role Filters */}
      <div className="card flex flex-col md:flex-row md:items-center justify-between gap-4 py-4">
        <div className="relative flex-1 max-w-md">
          <FiSearch className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search player name (e.g. Kohli, Bumrah, Rashid)..."
            className="input-dark pl-10 text-sm"
          />
        </div>

        <div className="flex flex-wrap gap-2">
          {ROLE_FILTERS.map((role) => {
            const active = roleFilter === role;
            return (
              <button
                key={role}
                type="button"
                onClick={() => setRoleFilter(role)}
                className={`px-3.5 py-1.5 rounded-full text-xs font-semibold border transition-all ${
                  active
                    ? 'bg-orange-500 text-slate-950 border-orange-500 shadow'
                    : 'bg-slate-950/70 text-slate-300 border-slate-700 hover:border-slate-500'
                }`}
              >
                {role}
              </button>
            );
          })}
        </div>
      </div>

      {error && (
        <div className="bg-rose-500/15 border border-rose-500/40 text-rose-200 px-4 py-3 rounded-xl text-sm">
          {error}
        </div>
      )}

      {/* Comparative Recharts BarChart */}
      {chartPlayers.length > 0 && (
        <div className="card">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <div>
              <h2 className="text-lg font-bold text-white">
                Strike Rate vs Economy Comparison
              </h2>
              <p className="text-xs text-slate-400">
                Top {chartPlayers.length} filtered/selected players across batting explosiveness and bowling control.
              </p>
            </div>
          </div>

          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={chartPlayers}
                margin={{ top: 10, right: 20, left: 0, bottom: 10 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis
                  dataKey="name"
                  tick={{ fill: '#cbd5e1', fontSize: 11 }}
                  stroke="#334155"
                  interval={0}
                  angle={-15}
                  textAnchor="end"
                  height={50}
                />
                <YAxis
                  yAxisId="left"
                  tick={{ fill: '#fb923c', fontSize: 11 }}
                  stroke="#334155"
                />
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  tick={{ fill: '#38bdf8', fontSize: 11 }}
                  stroke="#334155"
                />
                <Tooltip content={<PlayerChartTooltip />} cursor={{ fill: 'rgba(148, 163, 184, 0.08)' }} />
                <Legend wrapperStyle={{ fontSize: '12px', color: '#cbd5e1' }} />
                <Bar
                  yAxisId="left"
                  dataKey="strike_rate"
                  name="Strike Rate"
                  fill="#f97316"
                  radius={[4, 4, 0, 0]}
                  barSize={20}
                />
                <Bar
                  yAxisId="right"
                  dataKey="economy"
                  name="Economy Rate"
                  fill="#38bdf8"
                  radius={[4, 4, 0, 0]}
                  barSize={20}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Split Master-Detail Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Player Directory */}
        <div className="lg:col-span-5 card">
          <h2 className="text-lg font-bold text-white mb-4 flex items-center space-x-2">
            <FiUsers className="w-5 h-5 text-orange-400" />
            <span>Player Directory</span>
          </h2>

          {loading ? (
            <div className="py-10 text-center text-sm text-slate-400">Loading players...</div>
          ) : players.length === 0 ? (
            <div className="py-10 text-center text-sm text-slate-400">
              No players matched your filter.
            </div>
          ) : (
            <div className="space-y-2 max-h-[28rem] overflow-y-auto pr-1">
              {players.map((player) => {
                const isSelected = selectedPlayer?.id === player.id;
                return (
                  <button
                    key={player.id}
                    type="button"
                    onClick={() => setSelectedPlayer(player)}
                    className={`w-full text-left p-3.5 rounded-xl border transition-all ${
                      isSelected
                        ? 'bg-orange-500/15 border-orange-500/60 shadow-md'
                        : 'bg-slate-950/70 border-slate-800 hover:border-slate-600'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div>
                        <div className="font-bold text-white text-sm">{player.name}</div>
                        <div className="text-xs text-slate-400 mt-0.5">
                          {player.role} · {player.matches} matches
                        </div>
                      </div>
                      <div className="text-right text-xs">
                        {player.runs > 0 && (
                          <div className="font-semibold text-orange-400">
                            {player.runs.toLocaleString()} runs
                          </div>
                        )}
                        {player.wickets > 0 && (
                          <div className="font-semibold text-sky-400">
                            {player.wickets} wkts
                          </div>
                        )}
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Selected Player Profile */}
        <div className="lg:col-span-7 card">
          {selectedPlayer ? (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-800">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-indigo-500/15 text-indigo-300 border border-indigo-500/30">
                    {selectedPlayer.role}
                  </span>
                  <h2 className="text-2xl font-extrabold text-white mt-2">
                    {selectedPlayer.name}
                  </h2>
                </div>
                <div className="flex items-center space-x-2 text-xs text-slate-300 bg-slate-950/80 border border-slate-800 px-3 py-2 rounded-lg">
                  <FiAward className="w-4 h-4 text-amber-400" />
                  <span>{selectedPlayer.matches} IPL Matches</span>
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3.5">
                <StatTile label="Matches" value={selectedPlayer.matches.toLocaleString()} />
                <StatTile
                  label="Career Runs"
                  value={selectedPlayer.runs.toLocaleString()}
                  accent="text-orange-400"
                />
                <StatTile
                  label="Strike Rate"
                  value={selectedPlayer.strike_rate}
                  accent="text-emerald-400"
                />
                <StatTile
                  label="Avg / Match"
                  value={selectedPlayer.avg_runs_per_match}
                />
                <StatTile
                  label="Wickets"
                  value={selectedPlayer.wickets.toLocaleString()}
                  accent="text-sky-400"
                />
                <StatTile
                  label="Economy"
                  value={selectedPlayer.economy}
                />
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
                <SmallBadge label="Balls Faced" value={selectedPlayer.balls.toLocaleString()} />
                <SmallBadge label="Fours" value={selectedPlayer.fours.toLocaleString()} />
                <SmallBadge label="Sixes" value={selectedPlayer.sixes.toLocaleString()} />
                <SmallBadge
                  label="Balls Bowled"
                  value={selectedPlayer.balls_bowled.toLocaleString()}
                />
              </div>
            </div>
          ) : (
            <div className="py-16 text-center text-slate-400 text-sm">
              Select a player from the directory to view detailed analytics.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function StatTile({ label, value, accent = 'text-white' }) {
  return (
    <div className="bg-slate-950/80 border border-slate-800 rounded-xl p-4">
      <div className="text-xs text-slate-400">{label}</div>
      <div className={`text-2xl font-extrabold mt-1 ${accent}`}>{value}</div>
    </div>
  );
}

function SmallBadge({ label, value }) {
  return (
    <div className="bg-slate-950/60 border border-slate-800/80 rounded-lg px-3 py-2 text-center">
      <div className="text-[11px] text-slate-400">{label}</div>
      <div className="text-sm font-bold text-slate-200 mt-0.5">{value}</div>
    </div>
  );
}

export default Players;
