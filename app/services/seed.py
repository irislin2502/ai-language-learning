import json
import os
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.vocab import Word
from app.models.lesson import Course, Lesson

def seed_words(db: Session):
    data_dir = os.path.join(os.path.dirname(__file__), "../data")
    for lang, filename in [("en", "en_words.json"), ("ja", "ja_words.json"), ("ko", "ko_words.json")]:
        if db.query(Word).filter(Word.language == lang).count() > 0:
            print(f"Words for '{lang}' already seeded, skipping.")
            continue
        filepath = os.path.join(data_dir, filename)
        with open(filepath, encoding="utf-8") as f:
            words = json.load(f)
        for w in words:
            tags = ",".join(w.get("tags", []))
            word = Word(
                language=lang,
                text=w["text"],
                reading=w.get("reading"),
                meaning_zh=w.get("meaning_zh"),
                meaning_en=w.get("meaning_en"),
                example_sentence=w.get("example_sentence"),
                example_translation=w.get("example_translation"),
                level=w.get("level"),
                part_of_speech=w.get("part_of_speech"),
                tags=tags
            )
            db.add(word)
    db.commit()
    print(f"Seeded {db.query(Word).count()} words.")

def seed_lessons(db: Session):
    data_dir = os.path.join(os.path.dirname(__file__), "../data")
    for lang, filename in [("en", "en_lessons.json"), ("ja", "ja_lessons.json"), ("ko", "ko_lessons.json")]:
        if db.query(Course).filter(Course.language == lang).count() > 0:
            print(f"Lessons for '{lang}' already seeded, skipping.")
            continue
        filepath = os.path.join(data_dir, filename)
        with open(filepath, encoding="utf-8") as f:
            courses = json.load(f)
        for c in courses:
            course = Course(
                language=c["language"],
                title=c["title"],
                description=c.get("description"),
                level=c.get("level"),
                order_index=c.get("order_index", 0)
            )
            db.add(course)
            db.flush()
            for l in c.get("lessons", []):
                lesson = Lesson(
                    course_id=course.id,
                    title=l["title"],
                    type=l["type"],
                    content_json=json.dumps(l.get("content", {}), ensure_ascii=False),
                    order_index=l.get("order_index", 0)
                )
                db.add(lesson)
    db.commit()
    print(f"Seeded {db.query(Course).count()} courses and {db.query(Lesson).count()} lessons.")

from app.services.seed_exam import seed_exam_courses

def seed_all():
    db = SessionLocal()
    try:
        seed_words(db)
        seed_lessons(db)
        seed_exam_courses(db)
    finally:
        db.close()

if __name__ == "__main__":
    from app.database import Base, engine
    Base.metadata.create_all(engine)
    seed_all()
