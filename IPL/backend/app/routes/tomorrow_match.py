"""Tomorrow match prediction endpoint backed directly by IPLAIEngine (XGBoost + SHAP)."""

from typing import Any, Dict

from fastapi import APIRouter

from app.logger import logger
from app.ml.ai_engine import get_ai_engine
from app.schemas.schemas import TomorrowMatchPredictionRequest

router = APIRouter()


@router.post("/predict_match")
async def predict_tomorrow_match(request: TomorrowMatchPredictionRequest) -> Dict[str, Any]:
    """Predict match outcome probabilities with real XGBoost + SHAP feature attributions."""
    logger.info(
        "Predicting tomorrow match via IPLAIEngine",
        extra={
            "teamA": request.teamA,
            "teamB": request.teamB,
            "matchDate": request.matchDate,
            "stadium": request.stadium,
        },
    )

    engine = get_ai_engine()
    res = engine.predict_prematch(
        team1=request.teamA,
        team2=request.teamB,
        venue=request.stadium,
        toss_winner=request.toss_winner,
        toss_decision=request.toss_decision or "bat",
    )

    ctx = res["context"]
    t1 = res["team1"]
    t2 = res["team2"]

    return {
        "prediction": {
            "teamA": round(res["team1_win_pct"]),
            "teamB": round(res["team2_win_pct"]),
            "teamA_exact": res["team1_win_pct"],
            "teamB_exact": res["team2_win_pct"],
        },
        "team1": t1,
        "team2": t2,
        "venue": res["venue"],
        "predicted_winner": res["predicted_winner"],
        "confidence": res["confidence_label"],
        "confidence_score": res["confidence_score"],
        "shap_drivers": res["shap_drivers"],
        "context": ctx,
        "factors": {
            "team_form": (
                f"{t1} recent form {round(ctx['t1_recent_form'] * 100)}% "
                f"(overall {round(ctx['t1_overall_win_rate'] * 100)}%); "
                f"{t2} recent form {round(ctx['t2_recent_form'] * 100)}% "
                f"(overall {round(ctx['t2_overall_win_rate'] * 100)}%)."
            ),
            "stadium_history": (
                f"{res['venue']} par 1st-innings score ~{ctx['venue_avg_1st_score']}; "
                f"{t1} venue win rate {round(ctx['t1_venue_win_rate'] * 100)}%, "
                f"{t2} venue win rate {round(ctx['t2_venue_win_rate'] * 100)}%."
            ),
            "toss": (
                f"Bat-first win rate at venue {round(ctx['venue_bat_first_win_rate'] * 100)}%; "
                f"chasing win rate {round(ctx['venue_chasing_win_rate'] * 100)}%."
            ),
            "head_to_head": (
                f"{t1} {round(ctx['h2h_t1_win_rate'] * 100)}% vs "
                f"{t2} {round(ctx['h2h_t2_win_rate'] * 100)}% across {ctx['h2h_matches']} IPL matches."
            ),
            "pitch_type": (
                f"Par 1st-innings score ~{ctx['venue_avg_1st_score']}; "
                f"{'chasing favored' if ctx['venue_chasing_win_rate'] >= 0.5 else 'batting first favored'}."
            ),
            "player_form": (
                f"SHAP lead factor: {res['shap_drivers'][0]['label']} ({res['shap_drivers'][0]['description']})"
                if res["shap_drivers"]
                else "Balanced matchup"
            ),
            "top_shap_driver": (
                f"{res['shap_drivers'][0]['label']} ({res['shap_drivers'][0]['description']})"
                if res["shap_drivers"]
                else "Balanced matchup"
            ),
        },
        "model_used": res["model_used"],
    }
