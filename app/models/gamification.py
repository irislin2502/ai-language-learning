"""Gamification models: UserXP, LevelThreshold, DailyCheckin."""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, Date
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


LEVEL_THRESHOLDS = [
    {"level": 1, "name": "初學者", "min_xp": 0},
    {"level": 2, "name": "基礎學習者", "min_xp": 500},
    {"level": 3, "name": "進階學習者", "min_xp": 1500},
    {"level": 4, "name": "精通學習者", "min_xp": 3000},
]


def get_level_info(xp: int) -> dict:
    """Return current level info and progress to next level."""
    current = LEVEL_THRESHOLDS[0]
    for t in LEVEL_THRESHOLDS:
        if xp >= t["min_xp"]:
            current = t
        else:
            break

    idx = LEVEL_THRESHOLDS.index(current)
    if idx + 1 < len(LEVEL_THRESHOLDS):
        next_level = LEVEL_THRESHOLDS[idx + 1]
        xp_to_next = next_level["min_xp"] - xp
        progress_pct = int(
            (xp - current["min_xp"]) / (next_level["min_xp"] - current["min_xp"]) * 100
        )
    else:
        next_level = None
        xp_to_next = 0
        progress_pct = 100

    return {
        "level": current["level"],
        "level_name": current["name"],
        "xp": xp,
        "min_xp": current["min_xp"],
        "next_level": next_level["level"] if next_level else None,
        "next_level_name": next_level["name"] if next_level else None,
        "xp_to_next": xp_to_next,
        "progress_pct": progress_pct,
    }


class UserXP(Base):
    """Tracks total XP and derived level for a user (per language)."""
    __tablename__ = "user_xp"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    language = Column(String, nullable=False, default="en")
    total_xp = Column(Integer, default=0, nullable=False)
    streak_days = Column(Integer, default=0, nullable=False)
    last_activity_date = Column(Date, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User")


class DailyCheckin(Base):
    """One row per user per calendar date — tracks streak."""
    __tablename__ = "daily_checkins"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date = Column(Date, nullable=False)
    xp_earned = Column(Integer, default=10)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User")
