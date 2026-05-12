from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Word(Base):
    __tablename__ = "words"
    id = Column(Integer, primary_key=True, index=True)
    language = Column(String, nullable=False, index=True)
    text = Column(String, nullable=False)
    reading = Column(String, nullable=True)
    meaning_zh = Column(String, nullable=True)
    meaning_en = Column(String, nullable=True)
    example_sentence = Column(String, nullable=True)
    example_translation = Column(String, nullable=True)
    audio_path = Column(String, nullable=True)
    level = Column(String, nullable=True)
    part_of_speech = Column(String, nullable=True)
    tags = Column(String, nullable=True)  # comma-separated

class UserWordState(Base):
    __tablename__ = "user_word_states"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    word_id = Column(Integer, ForeignKey("words.id"), nullable=False)
    ease_factor = Column(Float, default=2.5)
    interval = Column(Integer, default=1)
    repetitions = Column(Integer, default=0)
    next_review = Column(DateTime, default=datetime.utcnow)
    last_reviewed = Column(DateTime, nullable=True)
    status = Column(String, default="new")  # new/learning/review/mastered
    user = relationship("User", back_populates="word_states")
    word = relationship("Word")
