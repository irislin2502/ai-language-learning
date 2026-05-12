from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import json
from datetime import datetime

from app.database import get_db
from app.models.exam import ExamQuestion, MockExam
from app.models.lesson import Course
from app.models.user import User
from app.api.auth import get_current_user

router = APIRouter()


class MockExamSubmit(BaseModel):
    answers: List[int]
    duration_seconds: Optional[int] = None


@router.get("/courses/{course_id}/questions")
def get_course_questions(course_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return {"code": 404, "data": None, "message": "Course not found"}
    questions = db.query(ExamQuestion).filter(ExamQuestion.course_id == course_id).all()
    result = []
    for q in questions:
        result.append({
            "id": q.id,
            "question": q.question,
            "options": json.loads(q.options_json),
            "question_type": q.question_type,
            "difficulty": q.difficulty,
        })
    return {"code": 0, "data": result, "message": "ok"}


@router.post("/courses/{course_id}/mock-exam")
def submit_mock_exam(course_id: int, body: MockExamSubmit, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return {"code": 404, "data": None, "message": "Course not found"}
    questions = db.query(ExamQuestion).filter(ExamQuestion.course_id == course_id).all()
    if not questions:
        return {"code": 400, "data": None, "message": "No questions found for this course"}

    answers = body.answers
    correct = 0
    for i, q in enumerate(questions):
        if i < len(answers) and answers[i] == q.correct_answer:
            correct += 1
    total = len(questions)
    score = int(correct / total * 100) if total > 0 else 0

    mock = MockExam(
        user_id=current_user.id,
        course_id=course_id,
        answers_json=json.dumps(answers),
        score=score,
        duration_seconds=body.duration_seconds,
        created_at=datetime.utcnow()
    )
    db.add(mock)
    db.commit()
    db.refresh(mock)

    return {"code": 0, "data": {
        "id": mock.id,
        "score": score,
        "correct": correct,
        "total": total,
        "created_at": mock.created_at.isoformat()
    }, "message": "ok"}


@router.get("/mock-exams/history")
def get_mock_exam_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    exams = db.query(MockExam).filter(MockExam.user_id == current_user.id).order_by(MockExam.created_at.desc()).all()
    result = []
    for e in exams:
        course = db.query(Course).filter(Course.id == e.course_id).first()
        result.append({
            "id": e.id,
            "course_id": e.course_id,
            "course_title": course.title if course else None,
            "exam_name": course.exam_name if course else None,
            "score": e.score,
            "duration_seconds": e.duration_seconds,
            "created_at": e.created_at.isoformat()
        })
    return {"code": 0, "data": result, "message": "ok"}
