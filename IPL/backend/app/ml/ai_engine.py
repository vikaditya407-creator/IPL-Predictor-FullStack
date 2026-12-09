"""Unified Real ML + SHAP Explainability + IPL Knowledge Base Engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
import shap
import xgboost as xgb

from app.logger import logger


TEAM_ALIASES: Dict[str, str] = {
    "MI": "Mumbai Indians",
    "MUMBAI INDIANS": "Mumbai Indians",
    "CSK": "Chennai Super Kings",
    "CHENNAI SUPER KINGS": "Chennai Super Kings",
    "RCB": "Royal Challengers Bengaluru",
    "ROYAL CHALLENGERS BANGALORE": "Royal Challengers Bengaluru",
    "ROYAL CHALLENGERS BENGALURU": "Royal Challengers Bengaluru",
    "KKR": "Kolkata Knight Riders",
    "KOLKATA KNIGHT RIDERS": "Kolkata Knight Riders",
    "SRH": "Sunrisers Hyderabad",
    "SUNRISERS HYDERABAD": "Sunrisers Hyderabad",
    "DC": "Delhi Capitals",
    "DD": "Delhi Capitals",
    "DELHI CAPITALS": "Delhi Capitals",
    "DELHI DAREDEVILS": "Delhi Capitals",
    "RR": "Rajasthan Royals",
    "RAJASTHAN ROYALS": "Rajasthan Royals",
    "GT": "Gujarat Titans",
    "GUJARAT TITANS": "Gujarat Titans",
    "LSG": "Lucknow Super Giants",
    "LUCKNOW SUPER GIANTS": "Lucknow Super Giants",
    "PBKS": "Punjab Kings",
    "KXIP": "Punjab Kings",
    "PUNJAB KINGS": "Punjab Kings",
    "KINGS XI PUNJAB": "Punjab Kings",
    "KTK": "Kochi Tuskers Kerala",
    "KOCHI TUSKERS KERALA": "Kochi Tuskers Kerala",
    "RPS": "Rising Pune Supergiants",
    "RISING PUNE SUPERGIANT": "Rising Pune Supergiants",
    "RISING PUNE SUPERGIANTS": "Rising Pune Supergiants",
}

VENUE_ALIASES: Dict[str, str] = {
    "WANKHEDE": "Wankhede Stadium",
    "CHINNASWAMY": "M Chinnaswamy Stadium",
    "M. CHINNASWAMY STADIUM": "M Chinnaswamy Stadium",
    "CHEPAUK": "MA Chidambaram Stadium",
    "EDEN": "Eden Gardens",
    "KOTLA": "Feroz Shah Kotla",
    "FEROZ SHAH KOTLA": "Feroz Shah Kotla",
    "ARUN JAITLEY": "Arun Jaitley Stadium",
    "NARENDRA MODI": "Narendra Modi Stadium",
    "MOTERA": "Sardar Patel Stadium",
    "UPPAL": "Rajiv Gandhi International Stadium",
    "SAWAI MANSINGH": "Sawai Mansingh Stadium",
    "EKANA": "Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium",
    "MOHALI": "Punjab Cricket Association IS Bindra Stadium",
    "DHARAMSHALA": "Himachal Pradesh Cricket Association Stadium",
    "DUBAI": "Dubai International Cricket Stadium",
    "SHARJAH": "Sharjah Cricket Stadium",
    "ABU DHABI": "Sheikh Zayed Stadium",
}


class IPLAIEngine:
    """Singleton-style engine loading trained joblib models, SHAP explainer, and IPL KB."""

    def __init__(self, models_dir: Optional[Path] = None) -> None:
        self.models_dir = models_dir or Path(__file__).resolve().parents[2] / "models"
        self.winner_model = None
        self.score_model = None
        self.chase_model = None
        self.winner_explainer = None
        self.metrics: Dict[str, Any] = {}
        self.kb: Dict[str, Any] = {}
        self._venue_lookup: Dict[str, str] = {}
        self._team_lookup: Dict[str, str] = {}
        self._players_cache: List[Dict[str, Any]] = []
        self._load_artifacts()

    def _load_artifacts(self) -> None:
        """Load trained joblib models, metrics JSON, knowledge base JSON, and SHAP explainer."""
        winner_path = self.models_dir / "match_winner_xgb.joblib"
        score_path = self.models_dir / "score_projector_gbr.joblib"
        chase_path = self.models_dir / "live_chase_xgb.joblib"
        metrics_path = self.models_dir / "evaluation_metrics.json"
        kb_path = self.models_dir / "ipl_knowledge_base.json"

        self.winner_model = joblib.load(winner_path)
        self.score_model = joblib.load(score_path)
        self.chase_model = joblib.load(chase_path)

        with open(metrics_path, "r", encoding="utf-8") as f:
            self.metrics = json.load(f)

        with open(kb_path, "r", encoding="utf-8") as f:
            self.kb = json.load(f)

        # Build lookup tables for clean resolution
        for team_name in self.kb.get("teams", {}):
            self._team_lookup[team_name.strip().upper()] = team_name

        for raw_venue in self.kb.get("venues", {}):
            cleaned = self.clean_venue_name(raw_venue)
            self._venue_lookup[cleaned.upper()] = raw_venue
            self._venue_lookup[raw_venue.strip().upper()] = raw_venue

        # Initialize SHAP TreeExplainer if compatible with loaded XGBoost serialization
        try:
            self.winner_explainer = shap.TreeExplainer(self.winner_model)
        except Exception as exc:
            logger.warning(
                f"shap.TreeExplainer init fell back to XGBoost native pred_contribs TreeSHAP: {exc}"
            )
            self.winner_explainer = None

        self._players_cache = self._build_players_list()
        logger.info(
            "IPLAIEngine loaded all ML artifacts",
            extra={
                "teams": len(self.kb.get("teams", {})),
                "venues": len(self.kb.get("venues", {})),
                "players": len(self._players_cache),
            },
        )

    def reload(self) -> None:
        """Reload knowledge base JSON and lookup caches after live data sync."""
        self._venue_lookup.clear()
        self._team_lookup.clear()
        self._load_artifacts()

    @staticmethod
    def clean_venue_name(raw_venue: str) -> str:
        return str(raw_venue).strip().strip('"').strip()

    def resolve_team(self, team: str) -> str:
        key = str(team or "").strip().upper()
        if key in TEAM_ALIASES:
            return TEAM_ALIASES[key]
        if key in self._team_lookup:
            return self._team_lookup[key]
        for upper_name, canonical in self._team_lookup.items():
            if key and (key in upper_name or upper_name in key):
                return canonical
        return str(team).strip()

    def resolve_venue(self, venue: Optional[str]) -> Optional[str]:
        if not venue:
            return self._venue_lookup.get("WANKHEDE STADIUM")
        key = self.clean_venue_name(venue).upper()
        if key in self._venue_lookup:
            return self._venue_lookup[key]
        if key in VENUE_ALIASES:
            alias_key = VENUE_ALIASES[key].upper()
            if alias_key in self._venue_lookup:
                return self._venue_lookup[alias_key]
        for alias_key, target_name in VENUE_ALIASES.items():
            if alias_key in key:
                target_upper = target_name.upper()
                if target_upper in self._venue_lookup:
                    return self._venue_lookup[target_upper]
        for clean_upper, raw_key in self._venue_lookup.items():
            if key and (key in clean_upper or clean_upper in key):
                return raw_key
        return None

    def _get_h2h_stats(self, t1: str, t2: str) -> tuple[float, int]:
        h2h_rates = self.kb.get("h2h_rates", {})
        entry = h2h_rates.get(f"{t1}||{t2}") or h2h_rates.get(f"{t2}||{t1}")
        if not entry:
            return 0.5, 0
        return float(entry.get(t1, 0.5)), int(entry.get("total", 0))

    def _compute_winner_shap(self, features_df: pd.DataFrame) -> np.ndarray:
        """Compute TreeSHAP feature contributions for class 1 (team1 win)."""
        if self.winner_explainer is not None:
            shap_vals = self.winner_explainer.shap_values(features_df)
            if isinstance(shap_vals, list):
                shap_vals = shap_vals[1] if len(shap_vals) > 1 else shap_vals[0]
            arr = np.asarray(shap_vals)
            if arr.ndim == 3:
                arr = arr[0, :, 1] if arr.shape[2] > 1 else arr[0, :, 0]
            elif arr.ndim == 2:
                arr = arr[0]
            return arr.astype(float)

        # XGBoost native C++ TreeSHAP fallback (identical algorithm)
        dmatrix = xgb.DMatrix(features_df)
        contribs = self.winner_model.get_booster().predict(dmatrix, pred_contribs=True)[0]
        return contribs[:-1].astype(float)

    def predict_prematch(
        self,
        team1: str,
        team2: str,
        venue: Optional[str] = None,
        toss_winner: Optional[str] = None,
        toss_decision: str = "bat",
    ) -> Dict[str, Any]:
        """Run pre-match XGBoost prediction and SHAP feature contribution breakdown."""
        t1 = self.resolve_team(team1)
        t2 = self.resolve_team(team2)
        raw_venue = self.resolve_venue(venue)
        display_venue = self.clean_venue_name(raw_venue) if raw_venue else (venue or "Neutral Venue")

        teams_kb = self.kb.get("teams", {})
        venues_kb = self.kb.get("venues", {})
        venue_team_kb = self.kb.get("venue_team_rates", {})

        t1_stats = teams_kb.get(t1, {})
        t2_stats = teams_kb.get(t2, {})
        venue_stats = venues_kb.get(raw_venue, {}) if raw_venue else {}

        t1_overall = float(t1_stats.get("overall_win_rate", 0.5))
        t2_overall = float(t2_stats.get("overall_win_rate", 0.5))
        t1_form = float(t1_stats.get("recent_form", 0.5))
        t2_form = float(t2_stats.get("recent_form", 0.5))

        t1_venue_wr = float(
            venue_team_kb.get(f"{raw_venue}||{t1}", t1_overall) if raw_venue else t1_overall
        )
        t2_venue_wr = float(
            venue_team_kb.get(f"{raw_venue}||{t2}", t2_overall) if raw_venue else t2_overall
        )
        h2h_t1_wr, h2h_total = self._get_h2h_stats(t1, t2)

        venue_bat_first_wr = float(venue_stats.get("bat_first_win_rate", 0.48))
        raw_venue_avg_score = float(venue_stats.get("avg_1st_score", 170.0))
        model_venue_avg = (
            raw_venue_avg_score if raw_venue_avg_score > 250 else raw_venue_avg_score * 2.0
        )

        resolved_toss_winner = self.resolve_team(toss_winner) if toss_winner else None
        toss_t1 = 1 if resolved_toss_winner == t1 else 0
        toss_bat = 1 if str(toss_decision or "bat").strip().lower().startswith("bat") else 0
        if resolved_toss_winner is None:
            t1_bats_first = 1 if toss_bat == 1 else 0
        else:
            t1_bats_first = 1 if ((toss_t1 == 1 and toss_bat == 1) or (toss_t1 == 0 and toss_bat == 0)) else 0

        feature_row = {
            "t1_overall_win_rate": t1_overall,
            "t2_overall_win_rate": t2_overall,
            "t1_recent_form": t1_form,
            "t2_recent_form": t2_form,
            "t1_venue_win_rate": t1_venue_wr,
            "t2_venue_win_rate": t2_venue_wr,
            "h2h_t1_win_rate": h2h_t1_wr,
            "venue_bat_first_win_rate": venue_bat_first_wr,
            "venue_avg_1st_score": model_venue_avg,
            "toss_t1": float(toss_t1),
            "toss_bat": float(toss_bat),
            "t1_bats_first": float(t1_bats_first),
        }

        winner_features = self.metrics.get("winner_features", list(feature_row.keys()))
        df = pd.DataFrame([feature_row])[winner_features]

        proba = self.winner_model.predict_proba(df)[0]
        prob_t1 = float(proba[1])
        prob_t2 = float(proba[0])

        shap_vals = self._compute_winner_shap(df)
        prob_scale = prob_t1 * (1.0 - prob_t1)

        label_map = {
            "t1_overall_win_rate": f"{t1} Overall Win Rate ({t1_overall * 100:.1f}%)",
            "t2_overall_win_rate": f"{t2} Overall Win Rate ({t2_overall * 100:.1f}%)",
            "t1_recent_form": f"{t1} Recent Form ({t1_form * 100:.0f}%)",
            "t2_recent_form": f"{t2} Recent Form ({t2_form * 100:.0f}%)",
            "t1_venue_win_rate": f"{t1} Win Rate at {display_venue} ({t1_venue_wr * 100:.1f}%)",
            "t2_venue_win_rate": f"{t2} Win Rate at {display_venue} ({t2_venue_wr * 100:.1f}%)",
            "h2h_t1_win_rate": f"Head-to-Head ({t1} {h2h_t1_wr * 100:.1f}% across {h2h_total} matches)",
            "venue_bat_first_win_rate": f"Venue Bat-First Win Rate ({venue_bat_first_wr * 100:.1f}%)",
            "venue_avg_1st_score": f"Venue Scoring Environment ({round(raw_venue_avg_score / 2 if raw_venue_avg_score > 250 else raw_venue_avg_score)} par)",
            "toss_t1": f"Toss Winner ({t1 if toss_t1 else t2})",
            "toss_bat": f"Toss Decision ({'Bat' if toss_bat else 'Field'})",
            "t1_bats_first": f"Innings Order ({t1 if t1_bats_first else t2} bats 1st)",
        }

        shap_drivers = []
        for feat, sval in zip(winner_features, shap_vals):
            impact_pct = round(float(sval) * prob_scale * 100.0, 2)
            favored_team = t1 if sval >= 0 else t2
            shap_drivers.append(
                {
                    "feature": feat,
                    "label": label_map.get(feat, feat),
                    "value": round(float(feature_row[feat]), 4),
                    "shap_value": round(float(sval), 4),
                    "impact_pct": impact_pct,
                    "abs_impact_pct": abs(impact_pct),
                    "favors": favored_team,
                    "description": f"{'+' if impact_pct >= 0 else ''}{impact_pct:.2f}% toward {t1} ({favored_team} edge)",
                }
            )

        shap_drivers.sort(key=lambda item: item["abs_impact_pct"], reverse=True)

        predicted_winner = t1 if prob_t1 >= prob_t2 else t2
        margin = abs(prob_t1 - prob_t2)
        confidence_label = "High" if margin >= 0.20 else ("Medium" if margin >= 0.08 else "Low")
        display_avg_score = round(
            raw_venue_avg_score / 2.0 if raw_venue_avg_score > 250 else raw_venue_avg_score, 1
        )

        return {
            "team1": t1,
            "team2": t2,
            "venue": display_venue,
            "team1_win_probability": round(prob_t1, 4),
            "team2_win_probability": round(prob_t2, 4),
            "team1_win_pct": round(prob_t1 * 100.0, 1),
            "team2_win_pct": round(prob_t2 * 100.0, 1),
            "predicted_winner": predicted_winner,
            "confidence_score": round(max(prob_t1, prob_t2), 4),
            "confidence_label": confidence_label,
            "shap_drivers": shap_drivers,
            "context": {
                "t1_overall_win_rate": t1_overall,
                "t2_overall_win_rate": t2_overall,
                "t1_recent_form": t1_form,
                "t2_recent_form": t2_form,
                "t1_venue_win_rate": t1_venue_wr,
                "t2_venue_win_rate": t2_venue_wr,
                "h2h_t1_win_rate": h2h_t1_wr,
                "h2h_t2_win_rate": round(1.0 - h2h_t1_wr, 4),
                "h2h_matches": h2h_total,
                "venue_bat_first_win_rate": venue_bat_first_wr,
                "venue_chasing_win_rate": round(1.0 - venue_bat_first_wr, 4),
                "venue_avg_1st_score": display_avg_score,
                "toss_winner": resolved_toss_winner or ("Unspecified" if not toss_winner else toss_winner),
                "toss_decision": "bat" if toss_bat else "field",
                "t1_bats_first": bool(t1_bats_first),
            },
            "model_used": "match_winner_xgb.joblib + TreeSHAP",
            "model_metrics": self.metrics.get("match_winner_metrics", {}),
        }

    def predict_innings_score(
        self,
        over: float,
        current_runs: int,
        current_wickets: int,
        runs_last_12: int,
        venue: Optional[str] = None,
        innings: int = 1,
        target: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Project 1st-innings final score (GBR) or 2nd-innings live chase probability (XGBoost)."""
        raw_venue = self.resolve_venue(venue)
        display_venue = self.clean_venue_name(raw_venue) if raw_venue else (venue or "Wankhede Stadium")
        venue_stats = self.kb.get("venues", {}).get(raw_venue, {}) if raw_venue else {}
        raw_venue_avg_score = float(venue_stats.get("avg_1st_score", 170.0))
        display_venue_avg = round(
            raw_venue_avg_score / 2.0 if raw_venue_avg_score > 250 else raw_venue_avg_score, 1
        )
        model_venue_avg = (
            raw_venue_avg_score if raw_venue_avg_score > 250 else raw_venue_avg_score * 2.0
        )

        # Normalize cricket overs notation (e.g. 12.4 -> 12 + 4/6 = 12.667 overs)
        whole_overs = int(over)
        part_balls = round((over - whole_overs) * 10)
        if 0 <= part_balls <= 5 and abs((over - whole_overs) * 10 - part_balls) < 0.05:
            balls_bowled = whole_overs * 6 + part_balls
        else:
            balls_bowled = int(round(over * 6))
        balls_bowled = max(1, min(120, balls_bowled))
        overs_float = balls_bowled / 6.0
        balls_remaining = max(0, 120 - balls_bowled)
        wickets_in_hand = max(0, 10 - int(current_wickets))
        current_crr = float(current_runs) / overs_float

        # Calibrate normal T20 scale (<=280) to trained model's 2x feature scale
        raw_mae = float(self.metrics.get("score_projector_metrics", {}).get("mae_runs", 18.0))
        scale = 2.0 if raw_mae > 25 else 1.0

        score_features = self.metrics.get(
            "score_features",
            [
                "over",
                "cum_runs",
                "cum_wickets",
                "wickets_in_hand",
                "crr",
                "runs_last_12",
                "balls_remaining",
                "venue_avg_score",
            ],
        )

        if innings == 2 and target is not None:
            runs_needed = max(0, int(target) - int(current_runs))
            overs_remaining = balls_remaining / 6.0
            rrr = (runs_needed / overs_remaining) if overs_remaining > 0 else (99.0 if runs_needed > 0 else 0.0)
            run_rate_diff = current_crr - rrr

            chase_scale = scale if target <= 300 else 1.0
            chase_row = {
                "over": overs_float,
                "cum_runs": float(current_runs) * chase_scale,
                "target": float(target) * chase_scale,
                "runs_needed": float(runs_needed) * chase_scale,
                "balls_remaining": float(balls_remaining),
                "wickets_in_hand": float(wickets_in_hand),
                "crr": current_crr * chase_scale,
                "rrr": rrr * chase_scale,
                "run_rate_diff": run_rate_diff * chase_scale,
                "runs_last_12": float(runs_last_12) * chase_scale,
                "venue_avg_score": model_venue_avg,
            }
            chase_features = self.metrics.get("chase_features", list(chase_row.keys()))
            df_chase = pd.DataFrame([chase_row])[chase_features]

            if runs_needed <= 0:
                chase_prob = 1.0
            elif wickets_in_hand <= 0 or balls_remaining <= 0:
                chase_prob = 0.0
            else:
                chase_prob = float(self.chase_model.predict_proba(df_chase)[0][1])

            defend_prob = 1.0 - chase_prob
            pressure_raw = (
                (rrr - current_crr) * 7.0
                + (10 - wickets_in_hand) * 5.0
                + max(0.0, rrr - 9.0) * 3.0
                + defend_prob * 30.0
            )
            pressure_index = round(min(100.0, max(0.0, pressure_raw)), 1)
            pressure_label = (
                "Extreme" if pressure_index >= 75 else ("High" if pressure_index >= 50 else ("Moderate" if pressure_index >= 25 else "Low"))
            )

            # Projected innings 2 total if wickets remain
            projected_score = int(round(current_runs + current_crr * overs_remaining))
            projected_curve = self._build_projected_curve(
                overs_float, current_runs, projected_score
            )

            return {
                "innings": 2,
                "venue": display_venue,
                "venue_avg_1st_score": display_venue_avg,
                "target": int(target),
                "current_runs": int(current_runs),
                "current_wickets": int(current_wickets),
                "wickets_in_hand": wickets_in_hand,
                "runs_needed": runs_needed,
                "balls_remaining": balls_remaining,
                "remaining_overs": round(overs_remaining, 2),
                "current_run_rate": round(current_crr, 2),
                "required_run_rate": round(rrr, 2),
                "run_rate_diff": round(run_rate_diff, 2),
                "chase_win_probability": round(chase_prob, 4),
                "defend_win_probability": round(defend_prob, 4),
                "chase_win_pct": round(chase_prob * 100.0, 1),
                "defend_win_pct": round(defend_prob * 100.0, 1),
                "pressure_index": pressure_index,
                "pressure_label": pressure_label,
                "predicted_score": projected_score,
                "predicted_final_score": projected_score,
                "projected_run_rate": round(projected_score / 20.0, 2),
                "projected_curve": projected_curve,
                "confidence_interval": {
                    "lower": max(current_runs, projected_score - 15),
                    "upper": projected_score + 15,
                },
                "factors": [
                    f"Target: {target} ({runs_needed} needed off {balls_remaining} balls)",
                    f"Required Run Rate: {rrr:.2f} vs Current RR: {current_crr:.2f}",
                    f"Wickets in hand: {wickets_in_hand} | Pressure: {pressure_label} ({pressure_index}/100)",
                ],
                "model_used": "live_chase_xgb.joblib",
                "model_metrics": self.metrics.get("live_chase_metrics", {}),
            }

        # Innings 1: Score Projector GBR
        inn1_scale = scale if current_runs <= 280 else 1.0
        score_row = {
            "over": overs_float,
            "cum_runs": float(current_runs) * inn1_scale,
            "cum_wickets": float(current_wickets),
            "wickets_in_hand": float(wickets_in_hand),
            "crr": current_crr * inn1_scale,
            "runs_last_12": float(runs_last_12) * inn1_scale,
            "balls_remaining": float(balls_remaining),
            "venue_avg_score": model_venue_avg,
        }
        df_score = pd.DataFrame([score_row])[score_features]
        raw_pred = float(self.score_model.predict(df_score)[0])
        predicted_final = int(round(max(float(current_runs), raw_pred / inn1_scale)))

        mae_runs = round(raw_mae / inn1_scale, 1)
        lower_bound = max(int(current_runs), int(round(predicted_final - mae_runs)))
        upper_bound = int(round(predicted_final + mae_runs))
        projected_crr = round(predicted_final / 20.0, 2)
        projected_curve = self._build_projected_curve(
            overs_float, current_runs, predicted_final
        )

        return {
            "innings": 1,
            "venue": display_venue,
            "venue_avg_1st_score": display_venue_avg,
            "current_runs": int(current_runs),
            "current_wickets": int(current_wickets),
            "wickets_in_hand": wickets_in_hand,
            "remaining_overs": round(balls_remaining / 6.0, 2),
            "balls_remaining": balls_remaining,
            "predicted_score": predicted_final,
            "predicted_final_score": predicted_final,
            "confidence_range": {
                "lower": lower_bound,
                "upper": upper_bound,
                "mae_runs": mae_runs,
            },
            "confidence_interval": {
                "lower": lower_bound,
                "upper": upper_bound,
            },
            "current_run_rate": round(current_crr, 2),
            "projected_crr": projected_crr,
            "projected_run_rate": projected_crr,
            "predicted_wickets": min(10, int(current_wickets) + max(1, round((20.0 - overs_float) * 0.25))),
            "projected_curve": projected_curve,
            "factors": [
                f"Current Run Rate: {current_crr:.2f} RPO | Projected RR: {projected_crr:.2f} RPO",
                f"Wickets in hand: {wickets_in_hand} | Last 12 balls: {runs_last_12} runs",
                f"Venue ({display_venue}) par 1st-innings score: {display_venue_avg}",
            ],
            "model_used": "score_projector_gbr.joblib",
            "model_metrics": self.metrics.get("score_projector_metrics", {}),
        }

    @staticmethod
    def _build_projected_curve(
        current_over: float, current_runs: int, predicted_final: int
    ) -> List[Dict[str, Any]]:
        """Build smooth over-by-over trajectory (overs 1..20) for charting."""
        curve: List[Dict[str, Any]] = []
        current_over_clamped = max(0.5, min(20.0, current_over))
        current_int_over = int(round(current_over_clamped))
        remaining_overs = max(0.1, 20.0 - current_over_clamped)
        remaining_runs = max(0, predicted_final - current_runs)

        for ov in range(1, 21):
            if ov <= current_int_over:
                # Proportional pace up to current state
                frac = ov / max(1, current_int_over)
                val = int(round(current_runs * frac))
                curve.append(
                    {
                        "over": ov,
                        "projected_runs": val,
                        "actual_runs": val,
                    }
                )
            else:
                frac = (ov - current_over_clamped) / remaining_overs
                # Slight death-overs acceleration curve (power 1.08)
                val = int(round(current_runs + remaining_runs * (min(1.0, frac) ** 1.08)))
                curve.append(
                    {
                        "over": ov,
                        "projected_runs": min(predicted_final, val) if ov < 20 else predicted_final,
                        "actual_runs": None,
                    }
                )
        return curve

    def _build_players_list(self) -> List[Dict[str, Any]]:
        """Merge batters and bowlers from knowledge base into unified player records."""
        merged: Dict[str, Dict[str, Any]] = {}

        for b in self.kb.get("batters", []):
            name = b.get("batter")
            if not name:
                continue
            merged[name] = {
                "name": name,
                "role": "Batter",
                "matches": int(b.get("matches", 0)),
                "runs": int(b.get("runs", 0)),
                "balls": int(b.get("balls", 0)),
                "fours": int(b.get("fours", 0)),
                "sixes": int(b.get("sixes", 0)),
                "strike_rate": float(b.get("strike_rate", 0.0)),
                "avg_runs_per_match": float(b.get("avg_runs_per_match", 0.0)),
                "wickets": 0,
                "runs_conceded": 0,
                "balls_bowled": 0,
                "economy": 0.0,
            }

        for bw in self.kb.get("bowlers", []):
            name = bw.get("bowler")
            if not name:
                continue
            if name in merged:
                merged[name]["role"] = (
                    "All-rounder"
                    if merged[name]["runs"] >= 400 and int(bw.get("wickets", 0)) >= 25
                    else ("Bowler" if int(bw.get("wickets", 0)) > merged[name]["runs"] / 15 else "Batter")
                )
                merged[name]["matches"] = max(merged[name]["matches"], int(bw.get("matches", 0)))
                merged[name]["wickets"] = int(bw.get("wickets", 0))
                merged[name]["runs_conceded"] = int(bw.get("runs_conceded", 0))
                merged[name]["balls_bowled"] = int(bw.get("balls", 0))
                merged[name]["economy"] = float(bw.get("economy", 0.0))
            else:
                merged[name] = {
                    "name": name,
                    "role": "Bowler",
                    "matches": int(bw.get("matches", 0)),
                    "runs": 0,
                    "balls": 0,
                    "fours": 0,
                    "sixes": 0,
                    "strike_rate": 0.0,
                    "avg_runs_per_match": 0.0,
                    "wickets": int(bw.get("wickets", 0)),
                    "runs_conceded": int(bw.get("runs_conceded", 0)),
                    "balls_bowled": int(bw.get("balls", 0)),
                    "economy": float(bw.get("economy", 0.0)),
                }

        players = sorted(
            merged.values(),
            key=lambda p: (p["runs"] + p["wickets"] * 25),
            reverse=True,
        )
        for idx, p in enumerate(players, start=1):
            p["id"] = idx
        return players

    def get_players(
        self, search: Optional[str] = None, role: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Return real players from knowledge base filtered by search and/or role."""
        result = self._players_cache
        if search:
            q = search.strip().lower()
            result = [p for p in result if q in p["name"].lower()]
        if role and role.strip().lower() not in ("all", ""):
            r = role.strip().lower()
            result = [p for p in result if p["role"].lower() == r]
        return result

    def get_player_by_id(self, player_id: int) -> Optional[Dict[str, Any]]:
        return next((p for p in self._players_cache if p["id"] == player_id), None)

    def get_metadata(self) -> Dict[str, Any]:
        """Return real dataset counts, team/venue metadata, and model evaluation metrics."""
        venues_clean = []
        for raw_name, vstats in self.kb.get("venues", {}).items():
            raw_avg = float(vstats.get("avg_1st_score", 0.0))
            venues_clean.append(
                {
                    "name": self.clean_venue_name(raw_name),
                    "matches_hosted": int(vstats.get("matches_hosted", 0)),
                    "bat_first_win_rate": float(vstats.get("bat_first_win_rate", 0.5)),
                    "avg_1st_score": round(raw_avg / 2.0 if raw_avg > 250 else raw_avg, 1),
                }
            )
        venues_clean.sort(key=lambda v: v["matches_hosted"], reverse=True)

        teams_list = [
            {
                "name": name,
                "overall_win_rate": float(tstats.get("overall_win_rate", 0.5)),
                "recent_form": float(tstats.get("recent_form", 0.5)),
                "matches_played": int(tstats.get("matches_played", 0)),
            }
            for name, tstats in self.kb.get("teams", {}).items()
        ]
        teams_list.sort(key=lambda t: t["matches_played"], reverse=True)

        chase_m = self.metrics.get("live_chase_metrics", {})
        score_m = self.metrics.get("score_projector_metrics", {})
        winner_m = self.metrics.get("match_winner_metrics", {})

        return {
            "total_matches": int(self.kb.get("total_matches", 0)),
            "total_deliveries": int(self.kb.get("total_deliveries", 0)),
            "total_players_tracked": int(self.kb.get("total_players_tracked", 0)),
            "latest_match_date": self.kb.get("latest_match_date"),
            "last_synced_at": self.kb.get("last_synced_at"),
            "live_chase_roc_auc": chase_m.get("roc_auc"),
            "live_chase_accuracy": chase_m.get("test_accuracy"),
            "score_mae_runs": score_m.get("mae_runs"),
            "score_r2": score_m.get("r2_score"),
            "match_winner_accuracy": winner_m.get("test_accuracy"),
            "match_winner_roc_auc": winner_m.get("roc_auc"),
            "teams": teams_list,
            "venues": venues_clean,
            "evaluation_metrics": self.metrics,
        }

    def get_tactical_context(
        self,
        team1: Optional[str] = None,
        team2: Optional[str] = None,
        venue: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Extract grounded stats from the knowledge base for the AI Tactical Analyst."""
        teams_kb = self.kb.get("teams", {})
        venues_kb = self.kb.get("venues", {})
        venue_team_kb = self.kb.get("venue_team_rates", {})

        t1 = self.resolve_team(team1) if team1 else None
        t2 = self.resolve_team(team2) if team2 else None
        raw_venue = self.resolve_venue(venue) if venue else None
        clean_venue = self.clean_venue_name(raw_venue) if raw_venue else None

        context: Dict[str, Any] = {
            "dataset_scope": {
                "total_matches": self.kb.get("total_matches"),
                "total_deliveries": self.kb.get("total_deliveries"),
                "total_players_tracked": self.kb.get("total_players_tracked"),
            },
            "teams": {},
            "venue": None,
            "head_to_head": None,
            "top_batters": self.kb.get("batters", [])[:8],
            "top_bowlers": self.kb.get("bowlers", [])[:8],
        }

        for t in [t1, t2]:
            if t and t in teams_kb:
                entry = dict(teams_kb[t])
                if raw_venue and f"{raw_venue}||{t}" in venue_team_kb:
                    entry["venue_win_rate"] = venue_team_kb[f"{raw_venue}||{t}"]
                context["teams"][t] = entry

        if raw_venue and raw_venue in venues_kb:
            vinfo = dict(venues_kb[raw_venue])
            raw_avg = float(vinfo.get("avg_1st_score", 0.0))
            vinfo["avg_1st_score_t20_norm"] = round(raw_avg / 2.0 if raw_avg > 250 else raw_avg, 1)
            vinfo["name"] = clean_venue
            context["venue"] = vinfo

        if t1 and t2:
            h2h_t1_wr, h2h_total = self._get_h2h_stats(t1, t2)
            context["head_to_head"] = {
                "team1": t1,
                "team2": t2,
                "team1_win_rate": h2h_t1_wr,
                "team2_win_rate": round(1.0 - h2h_t1_wr, 4),
                "matches": h2h_total,
            }

        return context


_engine_instance: Optional[IPLAIEngine] = None


def get_ai_engine() -> IPLAIEngine:
    """Get singleton IPLAIEngine instance."""
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = IPLAIEngine()
    return _engine_instance
