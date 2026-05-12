import os
from sqlalchemy import text
from app.database import engine

def run_migration():
    """Add exam prep columns to courses table if not present."""
    with engine.connect() as conn:
        # Get existing columns
        result = conn.execute(text("PRAGMA table_info(courses)"))
        existing = {row[1] for row in result.fetchall()}

        if "course_type" not in existing:
            conn.execute(text("ALTER TABLE courses ADD COLUMN course_type VARCHAR DEFAULT 'general' NOT NULL"))
        if "exam_name" not in existing:
            conn.execute(text("ALTER TABLE courses ADD COLUMN exam_name VARCHAR"))
        if "target_score" not in existing:
            conn.execute(text("ALTER TABLE courses ADD COLUMN target_score INTEGER"))
        if "exam_date" not in existing:
            conn.execute(text("ALTER TABLE courses ADD COLUMN exam_date VARCHAR"))
        conn.commit()
    print("Migration add_exam_prep done.")

if __name__ == "__main__":
    run_migration()
