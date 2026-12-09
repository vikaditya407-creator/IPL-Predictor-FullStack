"""Prediction, metadata, and live simulation API routes backed by IPLAIEngine."""

from datetime import datetime
from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException
import requests
import zipfile

from app.logger import logger
from app.ml.ai_engine import get_ai_engine
from app.ml.data_sync import sync_latest_cricsheet_data
from app.schemas.schemas import (
    PlayerStatsPredictionRequest,
    PredictionRequest,
    ScorePredictionRequest,
)

router = APIRouter()

# In-memory recent prediction log for current server session
prediction_history: List[Dict[str, Any]] = []


@router.get("/metadata", response_model=Dict[str, Any])
async def get_metadata() -> Dict[str, Any]:
    """Return real dataset counts, teams, venues, and model evaluation metrics."""
    engine = get_ai_engine()
    return engine.get_metadata()


@router.post("/sync-data", response_model=Dict[str, Any])
async def sync_data() -> Dict[str, Any]:
    """Download latest Cricsheet IPL CSV2 archive and refresh ipl_knowledge_base.json."""
    try:
        return sync_latest_cricsheet_data()
    except requests.Timeout as exc:
        logger.error(f"Cricsheet sync timed out: {exc}")
        raise HTTPException(
            status_code=504,
            detail="Cricsheet download timed out. Please try again in a moment.",
        ) from exc
    except requests.RequestException as exc:
        logger.error(f"Cricsheet network error: {exc}")
        raise HTTPException(
            status_code=502,
            detail=f"Failed to download latest IPL data from Cricsheet: {exc}",
        ) from exc
    except (zipfile.BadZipFile, ValueError) as exc:
        logger.error(f"Cricsheet archive parsing error: {exc}")
        raise HTTPException(
            status_code=502,
            detail=f"Downloaded Cricsheet archive was invalid or malformed: {exc}",
        ) from exc


@router.get("/predictions", response_model=List[Dict[str, Any]])
async def get_predictions() -> List[Dict[str, Any]]:
    """Get all recent match predictions from the current session."""
    return prediction_history


@router.get("/predictions/{match_id}", response_model=Dict[str, Any])
async def get_prediction(match_id: str) -> Dict[str, Any]:
    """Get a specific match prediction by match_id."""
    prediction = next((p for p in prediction_history if p.get("match_id") == match_id), None)
    if not prediction:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return prediction


@router.post("/predictions", response_model=Dict[str, Any])
async def create_prediction(request: PredictionRequest) -> Dict[str, Any]:
    """Predict pre-match winner probabilities with XGBoost and SHAP explainability."""
    logger.info(f"Pre-match prediction: {request.team1} vs {request.team2} @ {request.venue}")
    engine = get_ai_engine()

    result = engine.predict_prematch(
        team1=request.team1,
        team2=request.team2,
        venue=request.venue,
        toss_winner=request.toss_winner,
        toss_decision=request.toss_decision or "bat",
    )

    t1 = result["team1"]
    t2 = result["team2"]
    match_id = f"{t1.lower().replace(' ', '-')}-vs-{t2.lower().replace(' ', '-')}"

    top_factors = [
        f"{d['label']}: {d['description']}" for d in result["shap_drivers"][:5]
    ]

    prediction = {
        "match_id": match_id,
        "team1": {
            "name": t1,
            "probability": result["team1_win_pct"],
            "win_probability": result["team1_win_probability"],
        },
        "team2": {
            "name": t2,
            "probability": result["team2_win_pct"],
            "win_probability": result["team2_win_probability"],
        },
        "venue": result["venue"],
        "predicted_winner": result["predicted_winner"],
        "confidence": result["confidence_label"],
        "confidence_score": result["confidence_score"],
        "factors": top_factors,
        "shap_drivers": result["shap_drivers"],
        "context": result["context"],
        "model_used": result["model_used"],
        "model_metrics": result["model_metrics"],
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }

    prediction_history.append(prediction)
    return prediction


@router.post("/score", response_model=Dict[str, Any])
async def predict_score(request: ScorePredictionRequest) -> Dict[str, Any]:
    """Predict 1st-innings final score (GBR) or 2nd-innings chase win probability (XGBoost)."""
    resolved_over = (
        request.over
        if request.over is not None
        else (request.overs_completed if request.overs_completed is not None else 10.0)
    )
    resolved_runs_last_12 = (
        request.runs_last_12
        if request.runs_last_12 is not None
        else (request.runs_last_6_balls * 2 if request.runs_last_6_balls is not None else 16)
    )
    resolved_innings = (
        2
        if (request.innings == 2 or (request.target is not None and request.target > 0))
        else 1
    )

    logger.info(
        f"Score/Chase inference: innings={resolved_innings}, over={resolved_over}, "
        f"runs={request.current_runs}/{request.current_wickets}, target={request.target}"
    )
    engine = get_ai_engine()

    result = engine.predict_innings_score(
        over=resolved_over,
        current_runs=request.current_runs,
        current_wickets=request.current_wickets,
        runs_last_12=resolved_runs_last_12,
        venue=request.venue,
        innings=resolved_innings,
        target=request.target,
    )
    result["timestamp"] = datetime.utcnow().isoformat() + "Z"
    return result


@router.post("/player-stats", response_model=Dict[str, Any])
async def predict_player_stats(request: PlayerStatsPredictionRequest) -> Dict[str, Any]:
    """Return data-grounded player performance baseline from the IPL knowledge base."""
    engine = get_ai_engine()
    matches = engine.get_players(search=request.player_name)
    player = matches[0] if matches else None

    if player:
        form_factor = max(0.5, min(1.5, request.recent_form / 75.0))
        base_runs = player.get("avg_runs_per_match", 0.0)
        if base_runs > 60:
            base_runs = base_runs / 2.0
        predicted_runs = int(round(base_runs * form_factor))
        predicted_sr = round(player.get("strike_rate", 125.0) * (0.95 + 0.1 * (request.recent_form / 100.0)), 1)
        wickets_per_match = (
            player.get("wickets", 0) / max(1, player.get("matches", 1))
        )
        if wickets_per_match > 2.0:
            wickets_per_match = wickets_per_match / 2.0
        predicted_wickets = int(round(wickets_per_match * form_factor))
        predicted_economy = float(player.get("economy", 8.0) or 8.0)
    else:
        predicted_runs = int(round(request.recent_form * 0.4))
        predicted_sr = 128.0
        predicted_wickets = 1 if "bowler" in request.role.lower() else 0
        predicted_economy = 8.2

    return {
        "player_name": player["name"] if player else request.player_name,
        "role": player["role"] if player else request.role,
        "predicted_runs": predicted_runs,
        "predicted_wickets": predicted_wickets,
        "predicted_strike_rate": predicted_sr,
        "predicted_economy": predicted_economy,
        "historical_stats": player,
        "factors": [
            f"Recent form input: {request.recent_form}%",
            f"Opponent: {request.opponent_team}",
            f"Venue: {request.venue}",
            "Grounded in IPL Knowledge Base career records" if player else "Baseline role estimate",
        ],
        "model_used": "ipl_knowledge_base_profile",
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }
