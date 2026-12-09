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

**IPL AI Analytics** pairs chronologically trained tabular ML models with real-time explainability, interactive match simulation, and grounded generative AI:

- **Explainable Pre-Match Forecasting:** Every prediction outputs **TreeSHAP** driver attributions alongside franchise form, venue bias, and head-to-head splits.
- **Dual Innings Telemetry:** Predicts **1st-innings final scores** (`GradientBoostingRegressor`) and **2nd-innings live chase win probability** (`XGBClassifier` achieving **79.13% test accuracy** and **0.8767 ROC-AUC**).
- **Grounded RAG Tactical Analyst:** Enriches **Google Gemini 2.5 Flash** prompts with live `ipl_knowledge_base.json` statistics and SHAP outputs, with a deterministic summary fallback when `GEMINI_API_KEY` is absent.
- **Self-Updating Knowledge Base:** `POST /api/sync-data` fetches Cricsheet's latest `ipl_csv2.zip`, recomputes team/venue/player telemetry, and hot-reloads the running FastAPI singleton.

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

### Directory Layout

```text
IPL/
├── backend/
│   ├── app/
│   │   ├── ml/
│   │   │   ├── ai_engine.py         # IPLAIEngine (XGBoost, GBR, TreeSHAP, KB lookups)
│   │   │   └── data_sync.py         # Live Cricsheet ipl_csv2.zip sync & atomic KB rebuild
│   │   ├── routes/
│   │   │   ├── predictions.py       # /api/metadata, /api/sync-data, /api/predictions, /api/score
│   │   │   ├── ai_analyst.py        # /api/ai-analyst (Gemini 2.5 Flash + grounded fallback)
│   │   │   ├── players.py           # /api/players search & career telemetry
│   │   │   └── tomorrow_match.py    # /predict_match endpoint
│   │   ├── schemas/                 # Pydantic request/response schemas
│   │   ├── config.py                # Environment & model path settings
│   │   └── main.py                  # FastAPI entrypoint & CORS configuration
│   ├── models/
│   │   ├── match_winner_xgb.joblib  # Pre-match XGBClassifier
│   │   ├── score_projector_gbr.joblib # 1st-innings GradientBoostingRegressor
│   │   ├── live_chase_xgb.joblib    # 2nd-innings live chase XGBClassifier
│   │   ├── evaluation_metrics.json  # Chronological test-set benchmarks
│   │   └── ipl_knowledge_base.json  # Aggregated teams, venues, H2H, & 812 player profiles
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/              # Navbar, SearchableSelect, ShapChart
│   │   ├── pages/                   # Dashboard, Predictor, ScorePrediction, Players
│   │   ├── services/api.js          # Axios REST client
│   │   └── App.js                   # React Router configuration
│   ├── package.json
│   └── .env.example
└── docs/                            # UI screenshots for showcase
```

---

## 📊 Verified Model Evaluation Benchmarks

Metrics are verified against chronological test-set evaluations in [`backend/models/evaluation_metrics.json`](backend/models/evaluation_metrics.json) and corpus counts in [`backend/models/ipl_knowledge_base.json`](backend/models/ipl_knowledge_base.json).

### Indexed Cricket Knowledge Base

| Corpus Metric | Verified Count |
| :--- | :---: |
| **Indexed IPL Matches** | **1,243** |
| **Ball-by-Ball Deliveries Analyzed** | **295,732** |
| **Players Tracked** | **812** |
| **Canonical Franchises / Venues** | **12** teams / **40** venues |

### Chronological Test-Set Performance

| Model | Artifact (`backend/models/`) | Algorithm | Features | Train / Test Split | Verified Test Metrics |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Live Chase Win Predictor** | `live_chase_xgb.joblib` | `XGBClassifier` | 11 | 15,749 / 3,924 snapshots | **79.13%** Accuracy · **0.8767** ROC-AUC · **0.147** Brier Score |
| **1st Innings Score Projector** | `score_projector_gbr.joblib` | `GradientBoostingRegressor` | 8 | 16,767 / 4,181 snapshots | **36.73** MAE (runs) · **50.08** RMSE (runs) · **0.5268** R² |
| **Pre-Match Winner Classifier** | `match_winner_xgb.joblib` | `XGBClassifier` | 12 | 974 / 244 matches | **51.23%** Accuracy · **0.5244** ROC-AUC · **0.2525** Brier Score |

---

## 🖼️ Product Showcase & Screenshot Gallery

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/dashboard.png"><img src="docs/dashboard.png" alt="IPL Intelligence & Match Prediction Studio Dashboard" /></a>
      <br />
      <strong>1. Intelligence Studio Dashboard</strong><br />
      <sub>Live KPI summary (1,243 matches, 295,732 deliveries, 812 players, 79.13% chase accuracy), one-click Cricsheet sync, Smart Match Predictor, and Grounded RAG Analyst entry point.</sub>
    </td>
    <td width="50%" valign="top">
      <a href="docs/winner-shap.png"><img src="docs/winner-shap.png" alt="Pre-Match Winner Prediction and TreeSHAP Drivers" /></a>
      <br />
      <strong>2. Pre-Match Probabilities & TreeSHAP Breakdown</strong><br />
      <sub>Real-time win probability split with venue par score, head-to-head edge, and diverging TreeSHAP impact bars explaining every feature's contribution.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/ai-analyst.png"><img src="docs/ai-analyst.png" alt="Ask AI Cricket Analyst Grounded RAG Output" /></a>
      <br />
      <strong>3. Ask AI Cricket Analyst (Grounded RAG)</strong><br />
      <sub>Natural-language tactical briefings powered by Gemini 2.5 Flash (or deterministic KB fallback), strictly grounded in verified SHAP drivers, venue biases, and player records.</sub>
    </td>
    <td width="50%" valign="top">
      <a href="docs/score-projector.png"><img src="docs/score-projector.png" alt="1st Innings Score Projector" /></a>
      <br />
      <strong>4. 1st Innings Score Projector</strong><br />
      <sub>Gradient Boosting Regressor projecting final 20-over total with confidence band, Recharts trajectory curve, current vs. projected run rate, and venue par comparison.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/chase-predictor.png"><img src="docs/chase-predictor.png" alt="2nd Innings Live Chase Simulator" /></a>
      <br />
      <strong>5. 2nd Innings Live Chase Simulator</strong><br />
      <sub>XGBoost live chase telemetry computing Chasing vs. Defending win %, Pressure Index, runs needed, balls remaining, required run rate, and CRR-RRR differential.</sub>
    </td>
    <td width="50%" valign="top">
      <a href="docs/players.png"><img src="docs/players.png" alt="Player Intelligence Hub" /></a>
      <br />
      <strong>6. Player Intelligence Hub</strong><br />
      <sub>Searchable career database across 812 tracked players with Batter/Bowler/All-Rounder filters and dual-axis Recharts Strike Rate vs. Economy comparisons.</sub>
    </td>
  </tr>
</table>

---

## ✨ Key Features

- **Pre-Match Predictor & TreeSHAP Explainability (`POST /api/predictions`, `POST /predict_match`):** Evaluates franchise win rates, 5-match recent form, venue splits, head-to-head history, and toss decisions with per-prediction `shap.TreeExplainer` attributions.
- **1st-Innings Score & 2nd-Innings Chase Simulator (`POST /api/score`):** Projects final 1st-innings score (`score_projector_gbr.joblib`) or live 2nd-innings chase win probability & pressure index (`live_chase_xgb.joblib`).
- **Grounded AI Tactical Analyst (`POST /api/ai-analyst`):** Resolves teams, venues, and players from natural-language questions, enriches context with knowledge-base metrics and XGBoost/SHAP results, and queries **Gemini 2.5 Flash** (or returns a deterministic grounded summary if `GEMINI_API_KEY` is omitted).
- **Player Intelligence Hub (`GET /api/players`):** Filters and ranks 812 IPL players by role with batting strike rate, boundaries, and bowling economy charts.
- **Live Cricsheet Auto-Sync (`POST /api/sync-data`):** Downloads `https://cricsheet.org/downloads/ipl_csv2.zip`, updates `ipl_knowledge_base.json` atomically, and refreshes the in-memory `IPLAIEngine` immediately.

---

## 🚀 Local Quickstart

### Prerequisites
- **Python 3.11+**
- **Node.js 18+** & **npm**

### 1. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# macOS / Linux:
# source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Optional: add GEMINI_API_KEY=your_key to enable Gemini 2.5 Flash responses

# Start FastAPI server (http://localhost:8000 | Docs: http://localhost:8000/docs)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Configure environment variables
cp .env.example .env

# Start React app (http://localhost:3000)
npm start
```

### 3. Live Cricsheet Auto-Sync (`POST /api/sync-data`)

Trigger a live refresh either from the **Sync Live Season Data** button on the Dashboard or via HTTP:

```bash
curl -X POST http://localhost:8000/api/sync-data
```

When invoked, `sync_latest_cricsheet_data()` streams the official Cricsheet IPL CSV2 archive, normalizes team and venue aliases, recalculates historical win rates, venue par scores, H2H records, and career player stats across all matches, atomically overwrites `backend/models/ipl_knowledge_base.json`, and reloads the `IPLAIEngine` singleton with zero server downtime.
