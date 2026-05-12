"""Gamification API: complete-lesson XP, profile, daily-checkin."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta

from app.database import get_db
from app.models.user import User, UserProgress
from app.models.gamification import UserXP, DailyCheckin, get_level_info
from app.api.auth import get_current_user

router = APIRouter()

XP_COMPLETE_LESSON = 30
XP_DAILY_CHECKIN = 10
XP_STREAK_BONUS = 5  # extra XP per streak day (capped at 50)


def _get_or_create_xp(db: Session, user_id: int, language: str) -> UserXP:
    xp_obj = db.query(UserXP).filter(
        UserXP.user_id == user_id,
        UserXP.language == language
    ).first()
    if not xp_obj:
        xp_obj = UserXP(user_id=user_id, language=language)
        db.add(xp_obj)
        db.commit()
        db.refresh(xp_obj)
    return xp_obj


def _update_streak(xp_obj: UserXP, today: date) -> int:
    """Update streak_days and return new streak value."""
    last = xp_obj.last_activity_date
    if last is None:
        xp_obj.streak_days = 1
    elif last == today:
        pass  # same day, no change
    elif last == today - timedelta(days=1):
        xp_obj.streak_days += 1
    else:
        xp_obj.streak_days = 1
    xp_obj.last_activity_date = today
    return xp_obj.streak_days


@router.post("/gamification/complete-lesson")
def complete_lesson(
    lesson_id: int,
    language: str = "en",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Award XP for completing a lesson. Returns new XP total and level info."""
    today = date.today()
    xp_obj = _get_or_create_xp(db, current_user.id, language)

    streak = _update_streak(xp_obj, today)
    streak_bonus = min(streak * XP_STREAK_BONUS, 50)
    xp_gained = XP_COMPLETE_LESSON + streak_bonus

    xp_obj.total_xp += xp_gained
    xp_obj.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(xp_obj)

    # Also update legacy UserProgress.xp for dashboard compatibility
    prog = db.query(UserProgress).filter(
        UserProgress.user_id == current_user.id,
        UserProgress.language == language
    ).first()
    if prog:
        prog.xp = xp_obj.total_xp
        prog.streak_days = streak
        db.commit()

    level_info = get_level_info(xp_obj.total_xp)
    return {
        "code": 0,
        "data": {
            "xp_gained": xp_gained,
            "xp_breakdown": {"base": XP_COMPLETE_LESSON, "streak_bonus": streak_bonus},
            "total_xp": xp_obj.total_xp,
            "streak_days": streak,
            **level_info,
        },
        "message": "ok",
    }


@router.get("/gamification/profile")
def gamification_profile(
    language: str = "en",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return user's XP, level, streak, and level thresholds."""
    xp_obj = _get_or_create_xp(db, current_user.id, language)
    level_info = get_level_info(xp_obj.total_xp)

    from app.models.gamification import LEVEL_THRESHOLDS
    return {
        "code": 0,
        "data": {
            "username": current_user.username,
            "language": language,
            "total_xp": xp_obj.total_xp,
            "streak_days": xp_obj.streak_days,
            "level_thresholds": LEVEL_THRESHOLDS,
            **level_info,
        },
        "message": "ok",
    }


@router.post("/gamification/daily-checkin")
def daily_checkin(
    language: str = "en",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Record daily check-in and award XP. Idempotent (returns existing if already checked in today)."""
    today = date.today()

    existing = db.query(DailyCheckin).filter(
        DailyCheckin.user_id == current_user.id,
        DailyCheckin.date == today,
    ).first()
    if existing:
        return {
            "code": 0,
            "data": {
                "already_checked_in": True,
                "xp_earned": 0,
                "date": today.isoformat(),
            },
            "message": "已打卡",
        }

    xp_obj = _get_or_create_xp(db, current_user.id, language)
    streak = _update_streak(xp_obj, today)
    xp_obj.total_xp += XP_DAILY_CHECKIN
    xp_obj.updated_at = datetime.utcnow()

    checkin = DailyCheckin(user_id=current_user.id, date=today, xp_earned=XP_DAILY_CHECKIN)
    db.add(checkin)
    db.commit()

    return {
        "code": 0,
        "data": {
            "already_checked_in": False,
            "xp_earned": XP_DAILY_CHECKIN,
            "date": today.isoformat(),
            "streak_days": streak,
            "total_xp": xp_obj.total_xp,
        },
        "message": "打卡成功",
    }
