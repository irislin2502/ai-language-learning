"""Sentence SRS API.

Endpoints:
    GET  /sentences          — list sentences (filterable by language/level)
    GET  /sentences/review   — SRS review queue for the current user
    POST /sentences/review   — submit review result (SM-2)
    POST /sentences/add      — add sentences to SRS queue
    GET  /sentences/{id}     — sentence detail
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_
from datetime import datetime, timedelta
from typing import Optional

from app.database import get_db
from app.models.sentence import Sentence, UserSentenceState
from app.models.user import User
from app.api.auth import get_current_user
from app.services.srs import calculate_next_review
from pydantic import BaseModel

router = APIRouter()


class SentenceReviewRequest(BaseModel):
    sentence_id: int
    quality: int  # 0-5


class SentenceAddRequest(BaseModel):
    sentence_ids: list[int]


def _serialize_sentence(s: Sentence, state: Optional[UserSentenceState] = None) -> dict:
    return {
        "id": s.id,
        "language": s.language,
        "level": s.level,
        "text": s.text,
        "reading": s.reading,
        "translation_zh": s.translation_zh,
        "translation_en": s.translation_en,
        "notes": s.notes,
        "tags": s.tags,
        "status": state.status if state else "new",
        "next_review": state.next_review.isoformat() if state else None,
    }


@router.get("/sentences")
def list_sentences(
    language: str = "en",
    level: Optional[str] = None,
    q: Optional[str] = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Sentence).filter(Sentence.language == language)
    if level:
        query = query.filter(Sentence.level == level)
    if q:
        like_q = f"%{q}%"
        query = query.filter(
            Sentence.text.ilike(like_q)
            | Sentence.translation_zh.ilike(like_q)
            | Sentence.translation_en.ilike(like_q)
        )
    total = query.count()
    sentences = query.offset((page - 1) * limit).limit(limit).all()

    result = []
    for s in sentences:
        state = db.query(UserSentenceState).filter(
            and_(
                UserSentenceState.user_id == current_user.id,
                UserSentenceState.sentence_id == s.id,
            )
        ).first()
        result.append(_serialize_sentence(s, state))

    return {"code": 0, "data": {"sentences": result, "total": total, "page": page, "limit": limit}, "message": "ok"}


@router.get("/sentences/review")
def get_sentence_review_queue(
    language: str = "en",
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    now = datetime.utcnow()

    # Due reviews
    states = (
        db.query(UserSentenceState)
        .join(Sentence)
        .filter(
            and_(
                UserSentenceState.user_id == current_user.id,
                Sentence.language == language,
                UserSentenceState.next_review <= now,
                UserSentenceState.status != "mastered",
            )
        )
        .limit(limit)
        .all()
    )

    # Fill with new sentences if queue is short
    if len(states) < limit:
        added_ids = [s.sentence_id for s in states]
        all_state_ids = [
            row.sentence_id
            for row in db.query(UserSentenceState).filter(UserSentenceState.user_id == current_user.id).all()
        ]
        new_sentences = (
            db.query(Sentence)
            .filter(
                and_(
                    Sentence.language == language,
                    ~Sentence.id.in_(all_state_ids),
                    ~Sentence.id.in_(added_ids),
                )
            )
            .limit(limit - len(states))
            .all()
        )
        # Auto-create UserSentenceState for new ones
        for s in new_sentences:
            state = UserSentenceState(
                user_id=current_user.id,
                sentence_id=s.id,
                status="new",
                next_review=now,
            )
            db.add(state)
        db.commit()
        for s in new_sentences:
            state = db.query(UserSentenceState).filter(
                and_(UserSentenceState.user_id == current_user.id, UserSentenceState.sentence_id == s.id)
            ).first()
            states.append(state)

    result = []
    for state in states:
        result.append(_serialize_sentence(state.sentence, state))

    return {"code": 0, "data": {"sentences": result, "total": len(result)}, "message": "ok"}


@router.post("/sentences/review")
def submit_sentence_review(
    req: SentenceReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    state = db.query(UserSentenceState).filter(
        and_(
            UserSentenceState.user_id == current_user.id,
            UserSentenceState.sentence_id == req.sentence_id,
        )
    ).first()

    if not state:
        # Auto-create
        state = UserSentenceState(
            user_id=current_user.id,
            sentence_id=req.sentence_id,
            status="new",
        )
        db.add(state)
        db.flush()

    new_ef, new_interval, new_reps = calculate_next_review(
        state.ease_factor, state.interval, state.repetitions, req.quality
    )
    state.ease_factor = new_ef
    state.interval = new_interval
    state.repetitions = new_reps
    state.last_reviewed = datetime.utcnow()
    state.next_review = datetime.utcnow() + timedelta(days=new_interval)

    if new_reps >= 5 and new_ef >= 2.5:
        state.status = "mastered"
    elif new_reps >= 2:
        state.status = "review"
    elif new_reps >= 1:
        state.status = "learning"
    else:
        state.status = "new"

    db.commit()
    db.refresh(state)

    return {
        "code": 0,
        "data": {
            "sentence_id": req.sentence_id,
            "new_interval": new_interval,
            "next_review": state.next_review.isoformat(),
            "status": state.status,
        },
        "message": "ok",
    }


@router.post("/sentences/add")
def add_sentences_to_srs(
    req: SentenceAddRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    added = 0
    skipped = 0
    now = datetime.utcnow()
    for sid in req.sentence_ids:
        exists = db.query(UserSentenceState).filter(
            and_(UserSentenceState.user_id == current_user.id, UserSentenceState.sentence_id == sid)
        ).first()
        if exists:
            skipped += 1
            continue
        state = UserSentenceState(
            user_id=current_user.id,
            sentence_id=sid,
            status="new",
            next_review=now,
        )
        db.add(state)
        added += 1
    db.commit()
    return {"code": 0, "data": {"added": added, "skipped": skipped}, "message": "ok"}


@router.get("/sentences/{sentence_id}")
def get_sentence(
    sentence_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    s = db.query(Sentence).filter(Sentence.id == sentence_id).first()
    if not s:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Sentence not found")
    state = db.query(UserSentenceState).filter(
        and_(UserSentenceState.user_id == current_user.id, UserSentenceState.sentence_id == s.id)
    ).first()
    return {"code": 0, "data": _serialize_sentence(s, state), "message": "ok"}
