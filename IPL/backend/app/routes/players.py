"""Player analytics API routes backed by ipl_knowledge_base.json via IPLAIEngine."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query

from app.ml.ai_engine import get_ai_engine

router = APIRouter()


@router.get("/", response_model=List[Dict[str, Any]])
async def get_players(
    search: Optional[str] = Query(default=None, description="Filter players by name"),
    role: Optional[str] = Query(default=None, description="Filter by role: Batter, Bowler, All-rounder"),
) -> List[Dict[str, Any]]:
    """Get real IPL players from the knowledge base."""
    engine = get_ai_engine()
    return engine.get_players(search=search, role=role)


@router.get("/{player_id}", response_model=Dict[str, Any])
async def get_player(player_id: int) -> Dict[str, Any]:
    """Get a single player by ID."""
    engine = get_ai_engine()
    player = engine.get_player_by_id(player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    return player


@router.get("/{player_id}/stats", response_model=Dict[str, Any])
async def get_player_stats(player_id: int) -> Dict[str, Any]:
    """Get detailed career batting and bowling stats for a player."""
    engine = get_ai_engine()
    player = engine.get_player_by_id(player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    return {
        "id": player["id"],
        "player_name": player["name"],
        "role": player["role"],
        "matches": player["matches"],
        "matches_played": player["matches"],
        "runs": player["runs"],
        "runs_scored": player["runs"],
        "balls": player["balls"],
        "fours": player["fours"],
        "sixes": player["sixes"],
        "strike_rate": player["strike_rate"],
        "avg_runs_per_match": player["avg_runs_per_match"],
        "average": player["avg_runs_per_match"],
        "wickets": player["wickets"],
        "runs_conceded": player["runs_conceded"],
        "balls_bowled": player["balls_bowled"],
        "economy": player["economy"],
        "economy_rate": player["economy"],
    }
