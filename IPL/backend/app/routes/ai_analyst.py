"""GenAI Tactical Analyst endpoint grounded in IPL Knowledge Base statistics."""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from fastapi import APIRouter

from app.config import get_settings
from app.logger import logger
from app.ml.ai_engine import TEAM_ALIASES, get_ai_engine
from app.schemas.schemas import AIAnalystRequest

router = APIRouter()


def _infer_entities_from_question(
    question: str,
    team1: Optional[str],
    team2: Optional[str],
    venue: Optional[str],
) -> tuple[Optional[str], Optional[str], Optional[str], List[Dict[str, Any]]]:
    """Infer team, venue, or player references from question text if not explicitly provided."""
    engine = get_ai_engine()
    q_lower = question.lower()
    q_upper = question.upper()

    found_teams: List[str] = []
    if team1:
        found_teams.append(engine.resolve_team(team1))
    if team2:
        found_teams.append(engine.resolve_team(team2))

    if len(found_teams) < 2:
        for canonical in engine.kb.get("teams", {}):
            if canonical.lower() in q_lower and canonical not in found_teams:
                found_teams.append(canonical)
        for alias, canonical in TEAM_ALIASES.items():
            if len(alias) <= 4:
                # Word-boundary match for short team codes like MI, CSK, RCB
                padded = f" {q_upper} "
                if f" {alias} " in padded and canonical not in found_teams:
                    found_teams.append(canonical)
            elif alias.lower() in q_lower and canonical not in found_teams:
                found_teams.append(canonical)

    t1 = found_teams[0] if len(found_teams) >= 1 else None
    t2 = found_teams[1] if len(found_teams) >= 2 else None

    resolved_venue = venue
    if not resolved_venue:
        for raw_v in engine.kb.get("venues", {}):
            clean_v = engine.clean_venue_name(raw_v)
            first_word = clean_v.split()[0].lower()
            if clean_v.lower() in q_lower or (len(first_word) > 4 and first_word in q_lower):
                resolved_venue = clean_v
                break

    mentioned_players: List[Dict[str, Any]] = []
    for p in engine.get_players():
        pname = p["name"].lower()
        parts = pname.split()
        last_name = parts[-1] if parts else pname
        if pname in q_lower or (len(last_name) >= 4 and last_name in q_lower):
            mentioned_players.append(p)
            if len(mentioned_players) >= 6:
                break

    return t1, t2, resolved_venue, mentioned_players


def _build_fallback_analysis(
    question: str,
    context: Dict[str, Any],
    prematch: Optional[Dict[str, Any]],
    mentioned_players: List[Dict[str, Any]],
) -> str:
    """Build a deterministic, data-grounded tactical summary when Gemini API key is absent."""
    lines: List[str] = ["**Data-Grounded Tactical Summary (IPL Knowledge Base)**"]

    if prematch:
        t1 = prematch["team1"]
        t2 = prematch["team2"]
        lines.append(
            f"- **Matchup Edge ({t1} vs {t2} at {prematch['venue']}):** "
            f"{t1} {prematch['team1_win_pct']}% vs {t2} {prematch['team2_win_pct']}% "
            f"(Predicted winner: **{prematch['predicted_winner']}**, {prematch['confidence_label']} confidence)."
        )
        top_drivers = prematch.get("shap_drivers", [])[:3]
        if top_drivers:
            driver_text = "; ".join(f"{d['label']} ({d['description']})" for d in top_drivers)
            lines.append(f"- **Top SHAP Model Drivers:** {driver_text}.")

    teams_ctx = context.get("teams", {})
    if teams_ctx:
        team_bits = []
        for tname, tdata in teams_ctx.items():
            v_str = (
                f", venue win rate {tdata['venue_win_rate'] * 100:.1f}%"
                if "venue_win_rate" in tdata
                else ""
            )
            team_bits.append(
                f"{tname}: overall win rate {tdata['overall_win_rate'] * 100:.1f}%, "
                f"recent form {tdata['recent_form'] * 100:.0f}%{v_str} ({tdata['matches_played']} matches)"
            )
        lines.append("- **Team Benchmarks:** " + " | ".join(team_bits) + ".")

    h2h = context.get("head_to_head")
    if h2h and h2h.get("matches", 0) > 0:
        lines.append(
            f"- **Head-to-Head ({h2h['matches']} matches):** "
            f"{h2h['team1']} {h2h['team1_win_rate'] * 100:.1f}% vs "
            f"{h2h['team2']} {h2h['team2_win_rate'] * 100:.1f}%."
        )

    venue_ctx = context.get("venue")
    if venue_ctx:
        bat_first = venue_ctx["bat_first_win_rate"] * 100
        chase_wr = (1.0 - venue_ctx["bat_first_win_rate"]) * 100
        toss_advice = "Chase-friendly venue (prefer bowling first)" if chase_wr > bat_first else "Bat-first friendly venue"
        lines.append(
            f"- **Venue Profile ({venue_ctx['name']}):** {venue_ctx['matches_hosted']} matches hosted, "
            f"bat-first win rate {bat_first:.1f}% vs chasing {chase_wr:.1f}%, "
            f"par 1st-innings score ~{venue_ctx['avg_1st_score_t20_norm']} ({toss_advice})."
        )

    if mentioned_players:
        p_bits = [
            f"{p['name']} ({p['role']}: {p['runs']} runs @ SR {p['strike_rate']}, {p['wickets']} wkts @ Econ {p['economy']})"
            for p in mentioned_players
        ]
        lines.append("- **Referenced Players:** " + "; ".join(p_bits) + ".")
    else:
        top_b = context.get("top_batters", [])[:3]
        top_bw = context.get("top_bowlers", [])[:3]
        if top_b or top_bw:
            b_str = ", ".join(f"{b['batter']} ({b['runs']} runs, SR {b['strike_rate']})" for b in top_b)
            bw_str = ", ".join(f"{bw['bowler']} ({bw['wickets']} wkts, Econ {bw['economy']})" for bw in top_bw)
            lines.append(f"- **Historical Leaders:** Top batters: {b_str}. Top bowlers: {bw_str}.")

    lines.append(
        "_Note: Add `GEMINI_API_KEY` to `backend/.env` to enable natural-language synthesis via Gemini 2.5 Flash._"
    )
    return "\n".join(lines)


@router.post("/ai-analyst")
async def ai_tactical_analyst(request: AIAnalystRequest) -> Dict[str, Any]:
    """Generate tactical IPL cricket insights strictly grounded in the IPL knowledge base."""
    engine = get_ai_engine()
    settings = get_settings()

    t1, t2, resolved_venue, mentioned_players = _infer_entities_from_question(
        request.question, request.team1, request.team2, request.venue
    )
    context = engine.get_tactical_context(team1=t1, team2=t2, venue=resolved_venue)
    if mentioned_players:
        context["mentioned_players"] = mentioned_players

    prematch = None
    if t1 and t2 and t1 != t2:
        try:
            prematch = engine.predict_prematch(t1, t2, resolved_venue)
            context["model_prediction"] = {
                "team1": prematch["team1"],
                "team2": prematch["team2"],
                "venue": prematch["venue"],
                "team1_win_pct": prematch["team1_win_pct"],
                "team2_win_pct": prematch["team2_win_pct"],
                "predicted_winner": prematch["predicted_winner"],
                "top_shap_drivers": prematch["shap_drivers"][:5],
            }
        except Exception as exc:
            logger.warning(f"Prematch enrichment in ai-analyst skipped: {exc}")

    api_key = (settings.gemini_api_key or os.getenv("GEMINI_API_KEY", "")).strip()
    if api_key:
        try:
            import google.generativeai as genai

            genai.configure(api_key=api_key)
            system_prompt = (
                "You are an expert IPL Cricket Tactical Analyst. "
                "Answer concisely using ONLY the verified historical statistics, SHAP drivers, "
                "and venue metrics provided in the JSON context below. "
                "Cite exact percentages, scores, and player figures from the context. "
                "Do NOT invent statistics or claim facts outside the provided context. "
                "Format the response with crisp tactical bullet points (Toss & Venue Strategy, "
                "Matchup Edge, Key Players)."
            )
            model = genai.GenerativeModel(
                model_name="gemini-2.5-flash",
                system_instruction=system_prompt,
            )
            prompt = (
                f"User Question: {request.question}\n\n"
                f"Grounded IPL Context JSON:\n{json.dumps(context, indent=2)}"
            )
            response = model.generate_content(prompt)
            answer_text = (getattr(response, "text", None) or "").strip()
            if answer_text:
                return {
                    "answer": answer_text,
                    "source": "gemini-2.5-flash",
                    "grounded_context": context,
                }
        except Exception as exc:
            logger.error(f"Gemini API call failed, returning grounded fallback: {exc}")

    fallback_text = _build_fallback_analysis(
        request.question, context, prematch, mentioned_players
    )
    return {
        "answer": fallback_text,
        "source": "ipl_knowledge_base_fallback",
        "grounded_context": context,
    }
