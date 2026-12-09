"""SQLAlchemy ORM models for database tables"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database.connection import Base


class Match(Base):
    """IPL Match record"""
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, index=True)
    season = Column(Integer, nullable=False, index=True)
    match_date = Column(DateTime, nullable=False, index=True)
    team1 = Column(String(50), nullable=False)
    team2 = Column(String(50), nullable=False)
    venue = Column(String(100), nullable=False)
    winner = Column(String(50))
    winner_runs = Column(Integer)
    winner_wickets = Column(Integer)
    toss_winner = Column(String(50))
    toss_decision = Column(String(10))
    player_of_match = Column(String(100))
    team1_runs = Column(Integer)
    team2_runs = Column(Integer)
    umpire1 = Column(String(100))
    umpire2 = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    predictions = relationship("MatchPrediction", back_populates="match", cascade="all, delete-orphan")
    balls = relationship("Ball", back_populates="match", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_season_date", "season", "match_date"),
        Index("idx_teams", "team1", "team2"),
    )


class Ball(Base):
    """Ball-by-ball records"""
    __tablename__ = "balls"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False)
    over = Column(Integer, nullable=False)
    ball = Column(Integer, nullable=False)
    batter = Column(String(100), nullable=False)
    bowler = Column(String(100), nullable=False)
    non_striker = Column(String(100))
    runs_batter = Column(Integer, default=0)
    runs_extra = Column(Integer, default=0)
    extra_type = Column(String(20))
    is_wicket = Column(Boolean, default=False)
    dismissal_kind = Column(String(50))
    fielder = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    match = relationship("Match", back_populates="balls")

    __table_args__ = (
        Index("idx_match_over", "match_id", "over"),
        Index("idx_player", "batter", "bowler"),
    )


class Player(Base):
    """Player information"""
    __tablename__ = "players"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    role = Column(String(20), nullable=False)  # Batter, Bowler, All-rounder
    batting_hand = Column(String(10))  # Right, Left
    bowling_arm = Column(String(10))  # Right, Left
    bowling_type = Column(String(50))
    country = Column(String(50), nullable=False)
    is_active = Column(Boolean, default=True)
    career_runs = Column(Integer, default=0)
    career_wickets = Column(Integer, default=0)
    career_matches = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    stats = relationship("PlayerStats", back_populates="player", cascade="all, delete-orphan")


class PlayerStats(Base):
    """Player statistics per season"""
    __tablename__ = "player_stats"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False)
    season = Column(Integer, nullable=False)
    matches_played = Column(Integer, default=0)
    runs_scored = Column(Integer, default=0)
    strike_rate = Column(Float, default=0.0)
    average = Column(Float, default=0.0)
    wickets = Column(Integer, default=0)
    economy_rate = Column(Float, default=0.0)
    bowling_average = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    player = relationship("Player", back_populates="stats")

    __table_args__ = (
        Index("idx_player_season", "player_id", "season"),
    )


class MatchPrediction(Base):
    """Stored predictions for matches"""
    __tablename__ = "match_predictions"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False)
    team1_win_probability = Column(Float, nullable=False)
    team2_win_probability = Column(Float, nullable=False)
    predicted_winner = Column(String(50))
    confidence_score = Column(Float)
    model_version = Column(String(50))
    prediction_date = Column(DateTime, default=datetime.utcnow)
    actual_result = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    match = relationship("Match", back_populates="predictions")


class ViewershipEstimate(Base):
    """Viewership predictions"""
    __tablename__ = "viewership_estimates"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False)
    predicted_live_viewers = Column(Integer)
    predicted_total_viewers = Column(Integer)
    confidence_score = Column(Float)
    model_version = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    actual_viewers = Column(Integer)
