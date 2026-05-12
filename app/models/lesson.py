from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Course(Base):
    __tablename__ = "courses"
    id = Column(Integer, primary_key=True, index=True)
    language = Column(String, nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    level = Column(String, nullable=True)
    order_index = Column(Integer, default=0)
    course_type = Column(String, nullable=False, server_default="general")
    exam_name = Column(String, nullable=True)
    target_score = Column(Integer, nullable=True)
    exam_date = Column(String, nullable=True)
    lessons = relationship("Lesson", back_populates="course")

class Lesson(Base):
    __tablename__ = "lessons"
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    title = Column(String, nullable=False)
    type = Column(String, nullable=False)  # vocab/reading/listening/grammar/speaking
    content_json = Column(Text, nullable=True)
    order_index = Column(Integer, default=0)
    course = relationship("Course", back_populates="lessons")

class LessonCompletion(Base):
    __tablename__ = "lesson_completions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=False)
    completed_at = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_user_lesson"),)
