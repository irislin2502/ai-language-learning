from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from datetime import datetime
from app.database import Base

class ExamQuestion(Base):
    __tablename__ = "exam_questions"
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    question = Column(Text, nullable=False)
    options_json = Column(Text, nullable=False)  # JSON array of strings
    correct_answer = Column(Integer, nullable=False)  # index
    explanation = Column(Text, nullable=True)
    question_type = Column(String, nullable=False, default="single_choice")
    difficulty = Column(String, nullable=False, default="medium")
    created_at = Column(DateTime, default=datetime.utcnow)

class MockExam(Base):
    __tablename__ = "mock_exams"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    answers_json = Column(Text, nullable=False)  # JSON array of ints
    score = Column(Integer, nullable=False)
    duration_seconds = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
