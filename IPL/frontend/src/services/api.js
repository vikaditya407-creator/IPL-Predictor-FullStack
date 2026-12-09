import axios from 'axios';

const RAW_API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
export const API_BASE_URL = RAW_API_URL.replace(/\/api\/?$/, '').replace(/\/+$/, '');

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

/**
 * Fetch IPL dataset counts, teams, venues, and model evaluation metrics.
 */
export const fetchMetadata = async () => {
  const { data } = await api.get('/api/metadata');
  return data;
};

/**
 * Run pre-match XGBoost + SHAP prediction on POST /api/predictions.
 * @param {{ team1: string, team2: string, venue?: string, toss_winner?: string, toss_decision?: string }} payload
 */
export const predictMatch = async (payload) => {
  const { data } = await api.post('/api/predictions', payload);
  return data;
};

/**
 * Run tomorrow/pre-match prediction with SHAP drivers on POST /predict_match.
 * @param {{ teamA: string, teamB: string, matchDate: string, stadium: string, toss_winner?: string, toss_decision?: string }} payload
 */
export const predictTomorrowMatch = async (payload) => {
  const { data } = await api.post('/predict_match', payload);
  return data;
};

/**
 * Run 1st-innings GBR score projection or 2nd-innings live chase XGBoost prediction.
 * @param {{ over: number, current_runs: number, current_wickets: number, runs_last_12: number, venue?: string, innings?: number, target?: number|null }} payload
 */
export const predictScoreOrChase = async (payload) => {
  const { data } = await api.post('/api/score', payload);
  return data;
};

/**
 * Fetch real IPL players filtered by optional search query and role.
 * @param {string} [search]
 * @param {string} [role]
 */
export const fetchPlayers = async (search = '', role = '') => {
  const params = {};
  if (search && search.trim()) params.search = search.trim();
  if (role && role !== 'All') params.role = role;
  const { data } = await api.get('/api/players/', { params });
  return data;
};

/**
 * Fetch detailed stats for a specific player ID.
 * @param {number|string} playerId
 */
export const fetchPlayerStats = async (playerId) => {
  const { data } = await api.get(`/api/players/${playerId}/stats`);
  return data;
};

/**
 * Trigger live Cricsheet IPL CSV2 sync to refresh knowledge base & KPIs.
 */
export const syncLiveData = async () => {
  const { data } = await api.post('/api/sync-data', {}, { timeout: 120000 });
  return data;
};

/**
 * Ask the grounded GenAI Cricket Tactical Analyst.
 * @param {{ question: string, team1?: string, team2?: string, venue?: string }} payload
 */
export const askAiAnalyst = async (payload) => {
  const { data } = await api.post('/api/ai-analyst', payload);
  return data;
};

export const predictionAPI = {
  fetchMetadata,
  syncLiveData,
  predictMatch,
  predictTomorrowMatch,
  predictScoreOrChase,
  fetchPlayers,
  fetchPlayerStats,
  askAiAnalyst,
};

export default api;
