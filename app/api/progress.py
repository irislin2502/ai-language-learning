from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta

from app.database import get_db
from app.models.user import User, UserProgress, StudySession
from app.models.vocab import UserWordState
from app.api.auth import get_current_user

router = APIRouter()

@router.get("/dashboard")
def dashboard(language: str = "en", db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    prog = db.query(UserProgress).filter(
        UserProgress.user_id == current_user.id,
        UserProgress.language == language
    ).first()
    if not prog:
        prog = UserProgress(user_id=current_user.id, language=language)
        db.add(prog)
        db.commit()
        db.refresh(prog)

    # Count due words (filtered by language via join)
    now = datetime.utcnow()
    from app.models.vocab import Word
    due_count = db.query(UserWordState).join(Word).filter(
        UserWordState.user_id == current_user.id,
        Word.language == language,
        UserWordState.next_review <= now,
        UserWordState.status != "mastered"
    ).count()

    # Recent 7 days sessions
    seven_days = [
        {"date": (datetime.utcnow() - timedelta(days=i)).strftime("%Y-%m-%d"), "xp": 0, "words": 0}
        for i in range(6, -1, -1)
    ]
    sessions = db.query(StudySession).filter(
        StudySession.user_id == current_user.id,
        StudySession.language == language,
        StudySession.created_at >= datetime.utcnow() - timedelta(days=7)
    ).all()
    for s in sessions:
        date_str = s.created_at.strftime("%Y-%m-%d")
        for d in seven_days:
            if d["date"] == date_str:
                d["words"] += s.words_studied
                d["xp"] += s.score

    return {"code": 0, "data": {
        "language": language,
        "total_words_learned": prog.total_words_learned,
        "streak_days": prog.streak_days,
        "xp": prog.xp,
        "due_count": due_count,
        "daily_goal": 50,
        "recent_activity": seven_days
    }, "message": "ok"}

@router.get("/history")
def history(language: str = "en", db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    sessions = db.query(StudySession).filter(
        StudySession.user_id == current_user.id,
        StudySession.language == language
    ).order_by(StudySession.created_at.desc()).limit(20).all()
    result = [{
        "id": s.id, "session_type": s.session_type, "words_studied": s.words_studied,
        "score": s.score, "duration_seconds": s.duration_seconds,
        "created_at": s.created_at.isoformat()
    } for s in sessions]
    return {"code": 0, "data": result, "message": "ok"}

@router.get("/calendar")
def calendar_view(
    year: int,
    month: int,
    language: str = "en",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Return daily check-in records for a given month."""
    from calendar import monthrange
    _, days_in_month = monthrange(year, month)
    start = datetime(year, month, 1)
    end = datetime(year, month, days_in_month, 23, 59, 59)

    sessions = db.query(StudySession).filter(
        StudySession.user_id == current_user.id,
        StudySession.language == language,
        StudySession.created_at >= start,
        StudySession.created_at <= end
    ).all()

    active_days: dict = {}
    for s in sessions:
        day = s.created_at.day
        if day not in active_days:
            active_days[day] = {"words": 0, "xp": 0, "sessions": 0}
        active_days[day]["words"] += s.words_studied
        active_days[day]["xp"] += s.score
        active_days[day]["sessions"] += 1

    calendar_data = []
    for d in range(1, days_in_month + 1):
        entry = {"day": d, "date": f"{year:04d}-{month:02d}-{d:02d}", "has_activity": d in active_days}
        if d in active_days:
            entry.update(active_days[d])
        else:
            entry.update({"words": 0, "xp": 0, "sessions": 0})
        calendar_data.append(entry)

    return {"code": 0, "data": {
        "year": year,
        "month": month,
        "days_in_month": days_in_month,
        "calendar": calendar_data
    }, "message": "ok"}


@router.get("/streak")
def get_streak(
    language: str = "en",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Calculate streak from StudySession records (consecutive days with activity)."""
    sessions = db.query(StudySession).filter(
        StudySession.user_id == current_user.id,
        StudySession.language == language
    ).order_by(StudySession.created_at.desc()).all()

    active_dates = set()
    for s in sessions:
        active_dates.add(s.created_at.date())

    today = datetime.utcnow().date()
    streak = 0

    # Count consecutive days ending today
    check_date = today
    while check_date in active_dates:
        streak += 1
        check_date = check_date - timedelta(days=1)

    # If today has no activity, count from yesterday (streak still alive)
    if today not in active_dates and streak == 0:
        check_date = today - timedelta(days=1)
        while check_date in active_dates:
            streak += 1
            check_date = check_date - timedelta(days=1)

    # Longest streak
    longest = 0
    if active_dates:
        sorted_dates = sorted(active_dates)
        current_run = 1
        for i in range(1, len(sorted_dates)):
            if (sorted_dates[i] - sorted_dates[i-1]).days == 1:
                current_run += 1
            else:
                longest = max(longest, current_run)
                current_run = 1
        longest = max(longest, current_run)

    # Sync to UserProgress
    prog = db.query(UserProgress).filter(
        UserProgress.user_id == current_user.id,
        UserProgress.language == language
    ).first()
    if prog and prog.streak_days != streak:
        prog.streak_days = streak
        db.commit()

    return {"code": 0, "data": {
        "language": language,
        "current_streak": streak,
        "longest_streak": longest,
        "total_active_days": len(active_dates),
        "last_active": max(active_dates).isoformat() if active_dates else None
    }, "message": "ok"}


@router.get("/stats")
def learning_stats(
    language: str = "en",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Return detailed learning statistics: SRS mastery breakdown, level distribution."""
    from app.models.vocab import Word
    from sqlalchemy import case

    # SRS mastery breakdown
    status_counts = db.query(
        UserWordState.status,
        func.count(UserWordState.id).label("count")
    ).join(Word).filter(
        UserWordState.user_id == current_user.id,
        Word.language == language
    ).group_by(UserWordState.status).all()

    mastery = {"new": 0, "learning": 0, "review": 0, "mastered": 0}
    for row in status_counts:
        if row.status in mastery:
            mastery[row.status] = row.count

    # Level distribution of learned words (status != new)
    level_counts = db.query(
        Word.level,
        func.count(UserWordState.id).label("count")
    ).join(UserWordState, Word.id == UserWordState.word_id).filter(
        UserWordState.user_id == current_user.id,
        Word.language == language,
        UserWordState.status != "new"
    ).group_by(Word.level).all()

    levels = {}
    for row in level_counts:
        lvl = row.level or "unknown"
        levels[lvl] = row.count

    # Total words in system (by language and level)
    total_by_level = db.query(
        Word.level,
        func.count(Word.id).label("count")
    ).filter(Word.language == language).group_by(Word.level).all()

    total_levels = {}
    for row in total_by_level:
        lvl = row.level or "unknown"
        total_levels[lvl] = row.count

    # Average ease factor (indicates difficulty)
    avg_ease = db.query(func.avg(UserWordState.ease_factor)).join(Word).filter(
        UserWordState.user_id == current_user.id,
        Word.language == language
    ).scalar()

    # Study session summary (last 30 days)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    session_summary = db.query(
        func.count(StudySession.id).label("total_sessions"),
        func.sum(StudySession.words_studied).label("total_words"),
        func.sum(StudySession.duration_seconds).label("total_duration"),
        func.avg(StudySession.score).label("avg_score")
    ).filter(
        StudySession.user_id == current_user.id,
        StudySession.language == language,
        StudySession.created_at >= thirty_days_ago
    ).first()

    return {"code": 0, "data": {
        "language": language,
        "mastery_breakdown": mastery,
        "total_tracked": sum(mastery.values()),
        "level_distribution": levels,
        "total_by_level": total_levels,
        "avg_ease_factor": round(float(avg_ease or 2.5), 2),
        "last_30_days": {
            "sessions": session_summary.total_sessions or 0,
            "words_studied": session_summary.total_words or 0,
            "total_minutes": round((session_summary.total_duration or 0) / 60, 1),
            "avg_score": round(float(session_summary.avg_score or 0), 1)
        }
    }, "message": "ok"}


@router.get("/today")
def today_progress(
    language: str = "en",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Return today's study progress (words studied, XP earned)."""
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    sessions = db.query(StudySession).filter(
        StudySession.user_id == current_user.id,
        StudySession.language == language,
        StudySession.created_at >= today_start
    ).all()
    today_words = sum(s.words_studied for s in sessions)
    today_xp = sum(s.score for s in sessions)
    return {"code": 0, "data": {
        "language": language,
        "today_words": today_words,
        "today_xp": today_xp,
        "sessions_today": len(sessions)
    }, "message": "ok"}


@router.post("/session")
def save_session(
    language: str,
    session_type: str,
    words_studied: int,
    score: int = 0,
    duration_seconds: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = StudySession(
        user_id=current_user.id, language=language,
        session_type=session_type, words_studied=words_studied,
        score=score, duration_seconds=duration_seconds
    )
    db.add(session)

    prog = db.query(UserProgress).filter(
        UserProgress.user_id == current_user.id,
        UserProgress.language == language
    ).first()
    if prog:
        prog.xp += score
        prog.total_words_learned += words_studied
        prog.updated_at = datetime.utcnow()
    db.commit()
    return {"code": 0, "data": {"session_id": session.id}, "message": "ok"}
