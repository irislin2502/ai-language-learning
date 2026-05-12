from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import json

from app.database import get_db
from app.models.lesson import Course, Lesson, LessonCompletion
from app.models.user import User
from app.api.auth import get_current_user

router = APIRouter()

@router.get("/courses")
def get_courses(language: str = "en", type: str = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Course).filter(Course.language == language)
    if type:
        query = query.filter(Course.course_type == type)
    courses = query.order_by(Course.order_index).all()
    result = []
    for c in courses:
        lesson_ids = [l.id for l in c.lessons]
        completed_count = 0
        if lesson_ids:
            completed_count = db.query(LessonCompletion).filter(
                LessonCompletion.user_id == current_user.id,
                LessonCompletion.lesson_id.in_(lesson_ids)
            ).count()
        total = len(c.lessons)
        result.append({
            "id": c.id, "language": c.language, "title": c.title,
            "description": c.description, "level": c.level, "order_index": c.order_index,
            "course_type": c.course_type, "exam_name": c.exam_name,
            "target_score": c.target_score, "exam_date": c.exam_date,
            "lesson_count": total,
            "completed_count": completed_count,
            "progress_pct": int(completed_count / total * 100) if total > 0 else 0
        })
    return {"code": 0, "data": result, "message": "ok"}

@router.get("/courses/{course_id}/lessons")
def get_course_lessons(course_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lessons = db.query(Lesson).filter(Lesson.course_id == course_id).order_by(Lesson.order_index).all()
    lesson_ids = [l.id for l in lessons]
    completed_ids = set()
    if lesson_ids:
        comps = db.query(LessonCompletion).filter(
            LessonCompletion.user_id == current_user.id,
            LessonCompletion.lesson_id.in_(lesson_ids)
        ).all()
        completed_ids = {c.lesson_id for c in comps}
    result = [
        {
            "id": l.id, "title": l.title, "type": l.type,
            "order_index": l.order_index, "completed": l.id in completed_ids
        }
        for l in lessons
    ]
    return {"code": 0, "data": result, "message": "ok"}

@router.get("/lessons/{lesson_id}")
def get_lesson(lesson_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        return {"code": 404, "data": None, "message": "Lesson not found"}
    content = json.loads(lesson.content_json) if lesson.content_json else {}
    completed = db.query(LessonCompletion).filter(
        LessonCompletion.user_id == current_user.id,
        LessonCompletion.lesson_id == lesson_id
    ).first() is not None
    return {"code": 0, "data": {
        "id": lesson.id, "title": lesson.title, "type": lesson.type,
        "content": content, "course_id": lesson.course_id, "completed": completed
    }, "message": "ok"}

@router.post("/lessons/{lesson_id}/complete")
def complete_lesson(lesson_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    try:
        comp = LessonCompletion(user_id=current_user.id, lesson_id=lesson_id)
        db.add(comp)
        db.commit()
    except IntegrityError:
        db.rollback()  # Already completed — idempotent

    # Count total completions for this course
    course_lessons = db.query(Lesson).filter(Lesson.course_id == lesson.course_id).all()
    lesson_ids = [l.id for l in course_lessons]
    completed_count = db.query(LessonCompletion).filter(
        LessonCompletion.user_id == current_user.id,
        LessonCompletion.lesson_id.in_(lesson_ids)
    ).count()
    total = len(lesson_ids)

    return {"code": 0, "data": {
        "lesson_id": lesson_id,
        "course_id": lesson.course_id,
        "course_completed_count": completed_count,
        "course_total": total,
        "course_progress_pct": int(completed_count / total * 100) if total > 0 else 0
    }, "message": "ok"}
