"""API routes module"""

from .predictions import router as predictions
from .players import router as players
from .tomorrow_match import router as tomorrow_match
from .ai_analyst import router as ai_analyst

__all__ = ["predictions", "players", "tomorrow_match", "ai_analyst"]
