"""Live Cricsheet IPL CSV2 data sync for updating ipl_knowledge_base.json in-memory."""

from __future__ import annotations

import csv
import io
import json
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import requests

from app.logger import logger
from app.ml.ai_engine import TEAM_ALIASES, get_ai_engine

CRICSHEET_IPL_CSV2_URL = "https://cricsheet.org/downloads/ipl_csv2.zip"

CRICSHEET_TEAM_MAP: Dict[str, str] = {
    **TEAM_ALIASES,
    "DECCAN CHARGERS": "Sunrisers Hyderabad",
    "PUNE WARRIORS": "Rising Pune Supergiants",
    "PUNE WARRIORS INDIA": "Rising Pune Supergiants",
    "GUJARAT LIONS": "Gujarat Titans",
}

VENUE_NORMALIZE_MAP: Dict[str, str] = {
    "M.Chinnaswamy Stadium": "M Chinnaswamy Stadium",
    "M Chinnaswamy Stadium": "M Chinnaswamy Stadium",
    "MA Chidambaram Stadium": "MA Chidambaram Stadium",
    "M. A. Chidambaram Stadium": "MA Chidambaram Stadium",
    "Punjab Cricket Association IS Bindra Stadium": "Punjab Cricket Association IS Bindra Stadium",
    "Punjab Cricket Association Stadium": "Punjab Cricket Association Stadium",
    "Rajiv Gandhi International Stadium": "Rajiv Gandhi International Stadium",
    "Arun Jaitley Stadium": "Arun Jaitley Stadium",
    "Feroz Shah Kotla": "Feroz Shah Kotla",
    "Dr DY Patil Sports Academy": "Dr DY Patil Sports Academy",
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium": "Andhra Cricket Association-Visakhapatnam District Cricket Association Stadium",
    "Himachal Pradesh Cricket Association Stadium": "Himachal Pradesh Cricket Association Stadium",
    "Maharashtra Cricket Association Stadium": "Maharashtra Cricket Association Stadium",
    "Sawai Mansingh Stadium": "Sawai Mansingh Stadium",
    "Narendra Modi Stadium": "Narendra Modi Stadium",
    "Sardar Patel Stadium": "Sardar Patel Stadium",
    "Wankhede Stadium": "Wankhede Stadium",
    "Eden Gardens": "Eden Gardens",
    "Brabourne Stadium": "Brabourne Stadium",
    "Barsapara Cricket Stadium": "Barsapara Cricket Stadium",
    "Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium": "Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium",
    "Maharaja Yadavindra Singh International Cricket Stadium": "Maharaja Yadavindra Singh International Cricket Stadium",
}

BOWLER_WICKET_TYPES = {
    "bowled",
    "caught",
    "caught and bowled",
    "lbw",
    "stumped",
    "hit wicket",
}


def normalize_team_name(name: Optional[str]) -> str:
    raw = str(name or "").strip()
    if not raw:
        return ""
    return CRICSHEET_TEAM_MAP.get(raw.upper(), raw)


def normalize_venue_name(venue: Optional[str]) -> str:
    cleaned = str(venue or "").strip().strip('"').strip()
    if not cleaned:
        return "Unknown Venue"
    primary = cleaned.split(",")[0].strip()
    return VENUE_NORMALIZE_MAP.get(primary, primary)


def _parse_info_file(raw_bytes: bytes, fallback_id: str) -> Optional[Dict[str, Any]]:
    """Parse a single Cricsheet *_info.csv file into match metadata."""
    text = raw_bytes.decode("utf-8", errors="replace")
    reader = csv.reader(io.StringIO(text))

    teams: List[str] = []
    players: set[str] = set()
    meta: Dict[str, Any] = {
        "match_id": fallback_id,
        "date": None,
        "season": None,
        "venue": "Unknown Venue",
        "winner": None,
        "eliminator": None,
        "toss_winner": None,
        "toss_decision": None,
    }

    for row in reader:
        if len(row) < 3 or row[0] != "info":
            continue
        key = row[1].strip()
        val = row[2].strip()
        if key == "team":
            t = normalize_team_name(val)
            if t and t not in teams:
                teams.append(t)
        elif key == "match_id":
            meta["match_id"] = val
        elif key == "date":
            meta["date"] = val.replace("/", "-")
        elif key == "season":
            meta["season"] = val
        elif key == "venue":
            meta["venue"] = normalize_venue_name(val)
        elif key == "winner":
            meta["winner"] = normalize_team_name(val)
        elif key == "eliminator":
            meta["eliminator"] = normalize_team_name(val)
        elif key == "toss_winner":
            meta["toss_winner"] = normalize_team_name(val)
        elif key == "toss_decision":
            meta["toss_decision"] = val.lower()
        elif key == "player" and len(row) >= 4:
            players.add(row[3].strip())

    if len(teams) < 2:
        return None

    meta["team1"] = teams[0]
    meta["team2"] = teams[1]
    if not meta["winner"] and meta["eliminator"]:
        meta["winner"] = meta["eliminator"]
    meta["players"] = players
    return meta


def sync_latest_cricsheet_data(kb_path: Optional[Path] = None) -> Dict[str, Any]:
    """Download ipl_csv2.zip from Cricsheet, rebuild ipl_knowledge_base.json, and reload engine."""
    target_path = (
        Path(kb_path)
        if kb_path
        else Path(__file__).resolve().parents[2] / "models" / "ipl_knowledge_base.json"
    )
    target_path.parent.mkdir(parents=True, exist_ok=True)

    logger.info(f"Downloading Cricsheet IPL CSV2 archive from {CRICSHEET_IPL_CSV2_URL}")
    resp = requests.get(CRICSHEET_IPL_CSV2_URL, timeout=60)
    resp.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        names = zf.namelist()
        info_files = [n for n in names if n.endswith("_info.csv")]

        matches: List[Dict[str, Any]] = []
        all_info_players: set[str] = set()
        for fname in info_files:
            mid = fname.replace("_info.csv", "").split("/")[-1]
            parsed = _parse_info_file(zf.read(fname), mid)
            if parsed:
                all_info_players.update(parsed.pop("players", set()))
                matches.append(parsed)

        # Load ball-by-ball deliveries without double-counting
        if "all_matches.csv" in names:
            deliveries = pd.read_csv(io.BytesIO(zf.read("all_matches.csv")), low_memory=False)
        else:
            ball_files = [
                n for n in names if n.endswith(".csv") and not n.endswith("_info.csv")
            ]
            frames = [pd.read_csv(io.BytesIO(zf.read(f)), low_memory=False) for f in ball_files]
            deliveries = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

    # Sort matches chronologically
    matches.sort(key=lambda m: (m.get("date") or "1900-01-01", str(m.get("match_id"))))
    total_matches = len(matches)
    latest_match_date = matches[-1]["date"] if matches else None

    # Clean deliveries and compute 1st-innings batting team + venue scores
    first_innings_team: Dict[str, str] = {}
    venue_1st_scores: Dict[str, List[int]] = defaultdict(list)
    batters_list: List[Dict[str, Any]] = []
    bowlers_list: List[Dict[str, Any]] = []
    delivery_players: set[str] = set()
    total_deliveries = int(len(deliveries))

    if not deliveries.empty:
        deliveries["match_id_str"] = deliveries["match_id"].astype(str)
        deliveries["norm_venue"] = deliveries["venue"].map(normalize_venue_name)
        deliveries["norm_batting_team"] = deliveries["batting_team"].map(normalize_team_name)
        for col in ["runs_off_bat", "extras", "wides", "noballs", "non_boundary"]:
            if col in deliveries.columns:
                deliveries[col] = pd.to_numeric(deliveries[col], errors="coerce").fillna(0)
            else:
                deliveries[col] = 0
        deliveries["total_runs"] = deliveries["runs_off_bat"] + deliveries["extras"]

        # Unique players across deliveries
        for pcol in ["striker", "non_striker", "bowler"]:
            if pcol in deliveries.columns:
                delivery_players.update(deliveries[pcol].dropna().astype(str).unique())

        # 1st innings team & venue average 1st innings score
        inn1 = deliveries[deliveries["innings"] == 1]
        if not inn1.empty:
            first_innings_team = (
                inn1.groupby("match_id_str")["norm_batting_team"].first().to_dict()
            )
            inn1_totals = (
                inn1.groupby(["match_id_str", "norm_venue"])["total_runs"]
                .sum()
                .reset_index()
            )
            for _, row in inn1_totals.iterrows():
                venue_1st_scores[row["norm_venue"]].append(int(row["total_runs"]))

        # Batter stats
        deliveries["is_legal_bat_ball"] = (deliveries["wides"] == 0).astype(int)
        deliveries["is_four"] = (
            (deliveries["runs_off_bat"] == 4) & (deliveries["non_boundary"] == 0)
        ).astype(int)
        deliveries["is_six"] = (
            (deliveries["runs_off_bat"] == 6) & (deliveries["non_boundary"] == 0)
        ).astype(int)

        bat_agg = (
            deliveries.groupby("striker")
            .agg(
                runs=("runs_off_bat", "sum"),
                balls=("is_legal_bat_ball", "sum"),
                matches=("match_id_str", "nunique"),
                fours=("is_four", "sum"),
                sixes=("is_six", "sum"),
            )
            .reset_index()
        )
        bat_agg = bat_agg[bat_agg["balls"] > 0].sort_values("runs", ascending=False).head(150)
        for _, r in bat_agg.iterrows():
            runs = int(r["runs"])
            balls = int(r["balls"])
            mcount = max(1, int(r["matches"]))
            batters_list.append(
                {
                    "batter": str(r["striker"]),
                    "runs": runs,
                    "balls": balls,
                    "matches": mcount,
                    "fours": int(r["fours"]),
                    "sixes": int(r["sixes"]),
                    "strike_rate": round((runs / balls) * 100.0, 2),
                    "avg_runs_per_match": round(runs / mcount, 2),
                }
            )

        # Bowler stats
        deliveries["is_bowler_wicket"] = (
            deliveries["wicket_type"].fillna("").str.lower().isin(BOWLER_WICKET_TYPES)
        ).astype(int)
        deliveries["bowler_runs"] = (
            deliveries["runs_off_bat"] + deliveries["wides"] + deliveries["noballs"]
        )
        deliveries["is_legal_bowl_ball"] = (
            (deliveries["wides"] == 0) & (deliveries["noballs"] == 0)
        ).astype(int)

        bowl_agg = (
            deliveries.groupby("bowler")
            .agg(
                wickets=("is_bowler_wicket", "sum"),
                runs_conceded=("bowler_runs", "sum"),
                balls=("is_legal_bowl_ball", "sum"),
                matches=("match_id_str", "nunique"),
            )
            .reset_index()
        )
        bowl_agg = bowl_agg[bowl_agg["balls"] > 0].sort_values("wickets", ascending=False).head(150)
        for _, r in bowl_agg.iterrows():
            balls = int(r["balls"])
            runs_c = int(r["runs_conceded"])
            overs = balls / 6.0
            bowlers_list.append(
                {
                    "bowler": str(r["bowler"]),
                    "wickets": int(r["wickets"]),
                    "runs_conceded": runs_c,
                    "balls": balls,
                    "matches": max(1, int(r["matches"])),
                    "economy": round(runs_c / overs, 2) if overs > 0 else 0.0,
                }
            )

    total_players_tracked = len(all_info_players | delivery_players)

    # Aggregate match-level team, venue, venue_team, and H2H stats
    team_played: Dict[str, int] = defaultdict(int)
    team_results: Dict[str, List[int]] = defaultdict(list)
    venue_stats: Dict[str, Dict[str, int]] = defaultdict(lambda: {"hosted": 0, "decisive": 0, "bat1_wins": 0})
    venue_team_wins: Dict[str, List[int]] = defaultdict(list)
    h2h_records: Dict[Tuple[str, str], List[str]] = defaultdict(list)

    for m in matches:
        t1 = m["team1"]
        t2 = m["team2"]
        winner = m.get("winner")
        venue = m["venue"]
        mid = str(m["match_id"])

        venue_stats[venue]["hosted"] += 1
        team_played[t1] += 1
        team_played[t2] += 1

        if winner in (t1, t2):
            team_results[t1].append(1 if winner == t1 else 0)
            team_results[t2].append(1 if winner == t2 else 0)
            venue_team_wins[f"{venue}||{t1}"].append(1 if winner == t1 else 0)
            venue_team_wins[f"{venue}||{t2}"].append(1 if winner == t2 else 0)

            pair = tuple(sorted([t1, t2]))
            h2h_records[pair].append(winner)

            bat_first_team = first_innings_team.get(mid)
            if not bat_first_team and m.get("toss_winner") and m.get("toss_decision"):
                tw = m["toss_winner"]
                td = m["toss_decision"]
                if td == "bat":
                    bat_first_team = tw
                elif td == "field":
                    bat_first_team = t2 if tw == t1 else t1
            if bat_first_team in (t1, t2):
                venue_stats[venue]["decisive"] += 1
                if winner == bat_first_team:
                    venue_stats[venue]["bat1_wins"] += 1

    teams_kb: Dict[str, Dict[str, Any]] = {}
    for team, total_m in team_played.items():
        outcomes = team_results.get(team, [])
        recent = outcomes[-5:]
        teams_kb[team] = {
            "overall_win_rate": round(sum(outcomes) / len(outcomes), 4) if outcomes else 0.5,
            "recent_form": round(sum(recent) / len(recent), 4) if recent else 0.5,
            "matches_played": total_m,
        }

    venues_kb: Dict[str, Dict[str, Any]] = {}
    for venue, st in venue_stats.items():
        scores = venue_1st_scores.get(venue, [])
        avg_1st = round(sum(scores) / len(scores), 1) if scores else 170.0
        bat1_wr = round(st["bat1_wins"] / st["decisive"], 4) if st["decisive"] > 0 else 0.48
        venues_kb[venue] = {
            "bat_first_win_rate": bat1_wr,
            "avg_1st_score": avg_1st,
            "matches_hosted": st["hosted"],
        }

    venue_team_rates_kb: Dict[str, float] = {
        k: round(sum(v) / len(v), 4) for k, v in venue_team_wins.items() if v
    }

    h2h_rates_kb: Dict[str, Dict[str, Any]] = {}
    for (ta, tb), winners in h2h_records.items():
        total_h2h = len(winners)
        wins_a = sum(1 for w in winners if w == ta)
        wins_b = sum(1 for w in winners if w == tb)
        h2h_rates_kb[f"{ta}||{tb}"] = {
            ta: round(wins_a / total_h2h, 4),
            tb: round(wins_b / total_h2h, 4),
            "total": total_h2h,
        }

    last_synced_at = datetime.now(timezone.utc).isoformat()
    kb_payload = {
        "total_matches": total_matches,
        "total_deliveries": total_deliveries,
        "total_players_tracked": total_players_tracked,
        "latest_match_date": latest_match_date,
        "last_synced_at": last_synced_at,
        "teams": teams_kb,
        "venues": venues_kb,
        "venue_team_rates": venue_team_rates_kb,
        "h2h_rates": h2h_rates_kb,
        "batters": batters_list,
        "bowlers": bowlers_list,
    }

    tmp_path = target_path.with_suffix(".tmp.json")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(kb_payload, f, indent=2)
    tmp_path.replace(target_path)

    # Refresh singleton engine immediately
    get_ai_engine().reload()

    logger.info(
        "Synced Cricsheet IPL knowledge base",
        extra={
            "total_matches": total_matches,
            "total_deliveries": total_deliveries,
            "total_players_tracked": total_players_tracked,
            "latest_match_date": latest_match_date,
        },
    )

    return {
        "status": "synced",
        "total_matches": total_matches,
        "total_deliveries": total_deliveries,
        "total_players_tracked": total_players_tracked,
        "latest_match_date": latest_match_date,
        "last_synced_at": last_synced_at,
    }
