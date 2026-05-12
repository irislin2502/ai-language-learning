from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Sentence(Base):
    """A sentence for SRS practice."""
    __tablename__ = "sentences"

    id = Column(Integer, primary_key=True, index=True)
    language = Column(String, nullable=False, index=True)  # "en" / "ja"
    level = Column(String, nullable=True)          # A1, A2, N5, etc.
    text = Column(String, nullable=False)           # The sentence
    reading = Column(String, nullable=True)         # Ruby/furigana for Japanese
    translation_zh = Column(String, nullable=True)  # Chinese translation
    translation_en = Column(String, nullable=True)  # English translation (for ja)
    notes = Column(String, nullable=True)           # Grammar notes
    tags = Column(String, nullable=True)            # comma-separated


class UserSentenceState(Base):
    """Per-user SRS state for a sentence."""
    __tablename__ = "user_sentence_states"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    sentence_id = Column(Integer, ForeignKey("sentences.id"), nullable=False)
    ease_factor = Column(Float, default=2.5)
    interval = Column(Integer, default=1)          # days until next review
    repetitions = Column(Integer, default=0)
    next_review = Column(DateTime, default=datetime.utcnow)
    last_reviewed = Column(DateTime, nullable=True)
    status = Column(String, default="new")          # new/learning/review/mastered

    user = relationship("User")
    sentence = relationship("Sentence")
