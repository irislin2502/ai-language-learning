from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

from app.database import get_db
from app.models.vocab import Word, UserWordState
from app.models.user import User
from app.api.auth import get_current_user
from app.services.srs import calculate_next_review

router = APIRouter()

class ReviewRequest(BaseModel):
    word_id: int
    quality: int  # 0-5

class SRSAddRequest(BaseModel):
    words: list  # list of word strings
    language: str = "en"

@router.get("/words")
def get_words(
    language: str = "en",
    level: Optional[str] = None,
    part_of_speech: Optional[str] = None,
    status: Optional[str] = None,
    q: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Word).filter(Word.language == language)
    if level:
        query = query.filter(Word.level == level)
    if part_of_speech:
        query = query.filter(Word.part_of_speech == part_of_speech)
    if q:
        like_q = f"%{q}%"
        query = query.filter(
            or_(
                Word.text.ilike(like_q),
                Word.meaning_en.ilike(like_q),
                Word.meaning_zh.ilike(like_q),
                Word.reading.ilike(like_q)
            )
        )
    if status:
        # Join UserWordState to filter by status
        if status == "new":
            # "new" = no UserWordState exists for this user+word
            subq = db.query(UserWordState.word_id).filter(
                UserWordState.user_id == current_user.id
            ).subquery()
            query = query.filter(~Word.id.in_(subq))
        else:
            query = query.join(
                UserWordState,
                and_(UserWordState.word_id == Word.id, UserWordState.user_id == current_user.id)
            ).filter(UserWordState.status == status)
    total = query.count()
    words = query.offset((page - 1) * limit).limit(limit).all()
    result = []
    for w in words:
        state = db.query(UserWordState).filter(
            and_(UserWordState.user_id == current_user.id, UserWordState.word_id == w.id)
        ).first()
        result.append({
            "id": w.id, "text": w.text, "reading": w.reading,
            "meaning_zh": w.meaning_zh, "meaning_en": w.meaning_en,
            "example_sentence": w.example_sentence, "example_translation": w.example_translation,
            "audio_path": w.audio_path, "level": w.level,
            "part_of_speech": w.part_of_speech, "tags": w.tags,
            "status": state.status if state else "new"
        })
    return {"code": 0, "data": {"words": result, "total": total, "page": page, "limit": limit}, "message": "ok"}

@router.get("/review")
def get_review_queue(
    language: str = "en",
    limit: int = 20,
    level: str = "",
    mode: str = "due",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    now = datetime.utcnow()

    base_filter = [
        UserWordState.user_id == current_user.id,
        Word.language == language,
        UserWordState.status != "mastered"
    ]
    if level:
        base_filter.append(Word.level == level)

    if mode == "weak":
        # Weakest = lowest ease factor or most 'again' ratings
        states = db.query(UserWordState).join(Word).filter(
            and_(*base_filter)
        ).order_by(UserWordState.ease_factor.asc(), UserWordState.repetitions.asc()).limit(limit).all()
    elif mode == "random":
        import random as _random
        # 先取符合條件的所有 ID，再 Python 側隨機抽樣，避免全表 ORDER BY random()
        candidate_ids = [
            row[0] for row in db.query(UserWordState.id).join(Word).filter(
                and_(*base_filter)
            ).all()
        ]
        sampled_ids = _random.sample(candidate_ids, min(limit, len(candidate_ids)))
        states = db.query(UserWordState).filter(UserWordState.id.in_(sampled_ids)).all() if sampled_ids else []
    else:
        # Default: due for review
        states = db.query(UserWordState).join(Word).filter(
            and_(*base_filter, UserWordState.next_review <= now)
        ).limit(limit).all()

    # Also add new words if queue is short
    if len(states) < limit:
        all_state_word_ids = [s.word_id for s in db.query(UserWordState).filter(
            UserWordState.user_id == current_user.id
        ).all()]
        new_filter = [Word.language == language, ~Word.id.in_(all_state_word_ids)]
        if level:
            new_filter.append(Word.level == level)
        new_words = db.query(Word).filter(and_(*new_filter)).limit(limit - len(states)).all()
        for w in new_words:
            ns = UserWordState(user_id=current_user.id, word_id=w.id)
            db.add(ns)
            db.commit()
            db.refresh(ns)
            states.append(ns)

    result = []
    for s in states:
        w = s.word
        result.append({
            "state_id": s.id, "word_id": w.id, "text": w.text, "reading": w.reading,
            "meaning_zh": w.meaning_zh, "meaning_en": w.meaning_en,
            "example_sentence": w.example_sentence, "example_translation": w.example_translation,
            "audio_path": w.audio_path, "level": w.level,
            "part_of_speech": w.part_of_speech, "status": s.status
        })
    return {"code": 0, "data": result, "message": "ok"}

@router.post("/review")
def submit_review(req: ReviewRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    state = db.query(UserWordState).filter(
        and_(UserWordState.user_id == current_user.id, UserWordState.word_id == req.word_id)
    ).first()
    if not state:
        state = UserWordState(user_id=current_user.id, word_id=req.word_id)
        db.add(state)

    new_ef, new_interval, new_reps = calculate_next_review(
        state.ease_factor, state.interval, state.repetitions, req.quality
    )
    state.ease_factor = new_ef
    state.interval = new_interval
    state.repetitions = new_reps
    state.last_reviewed = datetime.utcnow()

    from datetime import timedelta
    state.next_review = datetime.utcnow() + timedelta(days=new_interval)

    if new_reps == 0:
        state.status = "learning"
    elif new_interval >= 21:
        state.status = "mastered"
    elif new_interval >= 7:
        state.status = "review"
    else:
        state.status = "learning"

    db.commit()
    return {"code": 0, "data": {"next_review": state.next_review.isoformat(), "interval": new_interval}, "message": "ok"}

@router.post("/srs-add")
def srs_add_words(req: SRSAddRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Add words (by text) to the user's SRS queue. Words not found in DB are skipped."""
    added = 0
    skipped = 0
    for word_text in req.words:
        word = db.query(Word).filter(Word.text == word_text, Word.language == req.language).first()
        if not word:
            skipped += 1
            continue
        existing = db.query(UserWordState).filter(
            UserWordState.user_id == current_user.id,
            UserWordState.word_id == word.id
        ).first()
        if not existing:
            ns = UserWordState(user_id=current_user.id, word_id=word.id)
            db.add(ns)
            added += 1
        else:
            skipped += 1
    db.commit()
    return {"code": 0, "data": {"added": added, "skipped": skipped}, "message": "ok"}
