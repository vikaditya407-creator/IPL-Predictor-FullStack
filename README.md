# 🏏 IPL AI Analytics & Explainable Prediction Platform

<div align="center">

**Full-Stack Cricket Intelligence Studio combining XGBoost, Gradient Boosting, TreeSHAP Explainability, Live Cricsheet Auto-Sync, and Grounded GenAI Tactical Analysis.**

[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18.2-61DAFB?style=for-the-badge&logo=react&logoColor=111827)](https://react.dev/)
[![XGBoost](https://img.shields.io/badge/XGBoost-2.1+-EC6C27?style=for-the-badge&logo=xgboost&logoColor=white)](https://xgboost.readthedocs.io/)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-1.6.1-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![TreeSHAP](https://img.shields.io/badge/TreeSHAP-Explainable%20AI-7C3AED?style=for-the-badge)](https://shap.readthedocs.io/)
[![Google Gemini AI](https://img.shields.io/badge/Google%20Gemini-2.5%20Flash-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![Recharts](https://img.shields.io/badge/Recharts-2.10-22B5BF?style=for-the-badge)](https://recharts.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-3.3-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)

</div>

---

## 🌐 Live Cloud Deployment

| Service | Platform | Live Link |
| :--- | :--- | :--- |
| **Live Interactive Dashboard** | Vercel | [https://ipl-predictor-full-stack-liyr.vercel.app/](https://ipl-predictor-full-stack-liyr.vercel.app/) |
| **Live FastAPI Backend & Swagger Docs** | Render | [https://ipl-predictor-fullstack.onrender.com/docs](https://ipl-predictor-fullstack.onrender.com/docs) |

> **Note:** The Render free-tier backend spins down when idle and may take ~30 seconds to wake up on the very first cold-start request.

---

## 🎯 Value Proposition

Most sports prediction demos stop at static notebooks or black-box probabilities. **IPL AI Analytics** bridges offline chronological ML training with a live, self-updating production web application:

- **Transparent Win Probabilities:** Every pre-match prediction is paired with real-time **TreeSHAP** feature attributions (`Team Overall Win %`, `H2H Edge`, `Venue Par Score`, `Recent 5-Match Form`, `Toss & Innings Order`) so users see *why* a team is favored.
- **In-Game Telemetry:** Separate specialized models project **1st-innings final totals** (`GradientBoostingRegressor`) and **2nd-innings live chase win probability** (`XGBClassifier` at **79.13% test accuracy** / **0.8767 ROC-AUC**).
- **Grounded GenAI Analyst (No Hallucinations):** A Retrieval-Augmented tactical engine injects exact knowledge-base splits, venue biases, and SHAP drivers into **Google Gemini 2.5 Flash**—with a deterministic, data-grounded fallback if no API key is configured.
- **Zero-Retrain Season Auto-Sync:** Triggering `POST /api/sync-data` streams the latest ball-by-ball `ipl_csv2.zip` feed from **Cricsheet**, atomically rebuilds `ipl_knowledge_base.json`, and hot-reloads the in-memory `IPLAIEngine`.

---

## 🏗️ End-to-End Architecture & Self-Updating MLOps Flow

```mermaid
flowchart LR
    A["Offline Colab Training<br/>Chronological Train / Test Split"] --> B["Serialized ML Artifacts<br/>*.joblib Models + JSON Metrics & KB"]
    B --> C["FastAPI Inference Engine<br/>IPLAIEngine + TreeSHAP + Grounded RAG"]
    D["Cricsheet Live Feed<br/>ipl_csv2.zip"] -->|"POST /api/sync-data"| E["Atomic KB Builder<br/>data_sync.py -> ipl_knowledge_base.json"]
    E -->|"Hot Reload Singleton"| C
    G["Google Gemini 2.5 Flash<br/>+ Deterministic Fallback"] <-->|"Grounded Context JSON"| C
    C <-->|"REST JSON API"| F["React + Tailwind Dashboard<br/>Recharts Visualizations & Live Simulators"]
```

### Core Components (`IPL/`)

| Layer | Location | Responsibility |
| :--- | :--- | :--- |
| **Inference & XAI** | `IPL/backend/app/ml/ai_engine.py` | Singleton `IPLAIEngine` loading `.joblib` models, `shap.TreeExplainer`, and team/venue/player lookup caches |
| **Live Data Sync** | `IPL/backend/app/ml/data_sync.py` | Downloads Cricsheet `ipl_csv2.zip`, normalizes teams/venues, aggregates stats, and atomically refreshes `ipl_knowledge_base.json` |
| **API Routes** | `IPL/backend/app/routes/` | `/api/metadata`, `/api/sync-data`, `/api/predictions`, `/api/score`, `/api/players`, `/api/ai-analyst`, `/predict_match` |
| **Trained Artifacts** | `IPL/backend/models/` | `match_winner_xgb.joblib`, `score_projector_gbr.joblib`, `live_chase_xgb.joblib`, `evaluation_metrics.json`, `ipl_knowledge_base.json` |
| **Frontend Studio** | `IPL/frontend/src/` | React 18 SPA with Tailwind CSS, Recharts interactive visualizations, searchable selectors, and live telemetry cards |

---

## 📊 Verified Model Evaluation Benchmarks

All models are evaluated on **chronologically held-out test sets** stored in [`IPL/backend/models/evaluation_metrics.json`](IPL/backend/models/evaluation_metrics.json) alongside the indexed corpus in [`IPL/backend/models/ipl_knowledge_base.json`](IPL/backend/models/ipl_knowledge_base.json).

### Indexed Cricket Knowledge Base

| Corpus Metric | Verified Count |
| :--- | :---: |
| **Indexed IPL Matches** | **1,243** |
| **Ball-by-Ball Deliveries Analyzed** | **295,732** |
| **Players Tracked** | **812** |
| **Canonical Franchises / Venues** | **12** teams / **40** venues |

### Chronological Test-Set Performance

| Model | Artifact (`IPL/backend/models/`) | Algorithm | Features | Train / Test Split | Verified Test Metrics |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Live Chase Win Predictor** | `live_chase_xgb.joblib` | `XGBClassifier` | 11 | 15,749 / 3,924 snapshots | **79.13%** Accuracy · **0.8767** ROC-AUC · **0.147** Brier Score |
| **1st Innings Score Projector** | `score_projector_gbr.joblib` | `GradientBoostingRegressor` | 8 | 16,767 / 4,181 snapshots | **36.73** MAE (runs) · **50.08** RMSE (runs) · **0.5268** R² |
| **Pre-Match Winner Classifier** | `match_winner_xgb.joblib` | `XGBClassifier` | 12 | 974 / 244 matches | **51.23%** Accuracy · **0.5244** ROC-AUC · **0.2525** Brier Score |

> **Why the accuracy gap between Pre-Match and Live Chase?** Pre-toss T20 outcomes carry high intrinsic variance (51.23% without playing XI/pitch-report telemetry), whereas ball-by-ball 2nd-innings state (`runs_needed`, `balls_remaining`, `wickets_in_hand`, `crr`, `rrr`, `run_rate_diff`, `runs_last_12`) provides strong predictive signal (**79.13% accuracy**, **0.8767 ROC-AUC**, **0.147 Brier Score**).

---

## 🖼️ Product Showcase & Screenshot Gallery

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="IPL/docs/dashboard.png"><img src="IPL/docs/dashboard.png" alt="IPL Intelligence & Match Prediction Studio Dashboard" /></a>
      <br />
      <strong>1. Intelligence Studio Dashboard</strong><br />
      <sub>Live KPI summary (1,243 matches, 295,732 deliveries, 812 players, 79.13% chase accuracy), one-click Cricsheet sync, Smart Match Predictor, and Grounded RAG Analyst entry point.</sub>
    </td>
    <td width="50%" valign="top">
      <a href="IPL/docs/winner-shap.png"><img src="IPL/docs/winner-shap.png" alt="Pre-Match Winner Prediction and TreeSHAP Drivers" /></a>
      <br />
      <strong>2. Pre-Match Probabilities & TreeSHAP Breakdown</strong><br />
      <sub>Real-time win probability split with venue par score, head-to-head edge, and diverging TreeSHAP impact bars explaining every feature's contribution.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="IPL/docs/ai-analyst.png"><img src="IPL/docs/ai-analyst.png" alt="Ask AI Cricket Analyst Grounded RAG Output" /></a>
      <br />
      <strong>3. Ask AI Cricket Analyst (Grounded RAG)</strong><br />
      <sub>Natural-language tactical briefings powered by Gemini 2.5 Flash (or deterministic KB fallback), strictly grounded in verified SHAP drivers, venue biases, and player records.</sub>
    </td>
    <td width="50%" valign="top">
      <a href="IPL/docs/score-projector.png"><img src="IPL/docs/score-projector.png" alt="1st Innings Score Projector" /></a>
      <br />
      <strong>4. 1st Innings Score Projector</strong><br />
      <sub>Gradient Boosting Regressor projecting final 20-over total with confidence band, Recharts trajectory curve, current vs. projected run rate, and venue par comparison.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="IPL/docs/chase-predictor.png"><img src="IPL/docs/chase-predictor.png" alt="2nd Innings Live Chase Simulator" /></a>
      <br />
      <strong>5. 2nd Innings Live Chase Simulator</strong><br />
      <sub>XGBoost live chase telemetry computing Chasing vs. Defending win %, Pressure Index, runs needed, balls remaining, required run rate, and CRR-RRR differential.</sub>
    </td>
    <td width="50%" valign="top">
      <a href="IPL/docs/players.png"><img src="IPL/docs/players.png" alt="Player Intelligence Hub" /></a>
      <br />
      <strong>6. Player Intelligence Hub</strong><br />
      <sub>Searchable career database across 812 tracked players with Batter/Bowler/All-Rounder filters and dual-axis Recharts Strike Rate vs. Economy comparisons.</sub>
    </td>
  </tr>
</table>

---

## ✨ Key Features

- **Pre-Match Predictor & TreeSHAP Explainability (`/api/predictions`, `/predict_match`):** Computes win probabilities using historical franchise win rates, recent 5-match form, venue win splits, head-to-head records, and toss decisions, explained per prediction via `shap.TreeExplainer` (with native XGBoost `pred_contribs` fallback).
- **1st-Innings Score & 2nd-Innings Chase Simulator (`/api/score`):** Automatically routes between `score_projector_gbr.joblib` (innings 1 trajectory + confidence band) and `live_chase_xgb.joblib` (innings 2 win % + pressure index).
- **Grounded AI Tactical Analyst (`/api/ai-analyst`):** Extracts teams, venues, and player names from free-form questions, builds a grounded JSON context from `ipl_knowledge_base.json` + XGBoost/SHAP output, and synthesizes insights via **Gemini 2.5 Flash** (falling back cleanly to a deterministic summary when `GEMINI_API_KEY` is unset).
- **Player Analytics Hub (`/api/players`):** Fast search and role filtering over 812 indexed IPL players with career batting strike rates, boundaries, and bowling economy metrics.
- **Self-Updating Cricsheet Sync (`POST /api/sync-data`):** Streams `https://cricsheet.org/downloads/ipl_csv2.zip`, parses match info and ball-by-ball CSVs in memory, recomputes team/venue/H2H/player aggregates, atomically writes `ipl_knowledge_base.json`, and reloads `IPLAIEngine` without restarting the server.

---

## 🚀 Local Quickstart

### Prerequisites
- **Python 3.11+**
- **Node.js 18+** & **npm**

### 1. Backend Setup (FastAPI + ML Engine)

```bash
cd IPL/backend

# Create and activate virtual environment
python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# macOS / Linux:
# source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Optional: set GEMINI_API_KEY=your_key in .env to enable Gemini 2.5 Flash synthesis

# Start FastAPI server (http://localhost:8000 | Swagger UI: http://localhost:8000/docs)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Frontend Setup (React + Tailwind + Recharts)

```bash
cd IPL/frontend

# Install dependencies
npm install

# Configure environment variables
cp .env.example .env

# Start development server (http://localhost:3000)
npm start
```

### 3. Live Cricsheet Auto-Sync (`POST /api/sync-data`)

Click **Sync Live Season Data** on the Dashboard or trigger the endpoint directly to pull the latest IPL matches from Cricsheet and hot-reload the knowledge base in place:

```bash
curl -X POST http://localhost:8000/api/sync-data
```

Example response payload:

```json
{
  "status": "synced",
  "total_matches": 1243,
  "total_deliveries": 295732,
  "total_players_tracked": 812,
  "latest_match_date": "2026-05-31",
  "last_synced_at": "2026-12-08T18:38:28.012317+00:00"
}
```

---

## 📁 Project Documentation

For the module-level application setup guide and backend architecture details, see [`IPL/README.md`](IPL/README.md).
