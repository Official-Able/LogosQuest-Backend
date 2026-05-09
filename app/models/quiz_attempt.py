from sqlalchemy import Column, Integer, String, Boolean, DateTime
from datetime import datetime
from app.db.database import Base


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    difficulty = Column(String, nullable=False)
    scope = Column(String, nullable=False)
    question = Column(String, nullable=False)
    selected_answer = Column(String, nullable=False)
    correct_answer = Column(String, nullable=False)
    is_correct = Column(Boolean, nullable=False)
    xp_awarded = Column(Integer, nullable=False, default=0)
    citation = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)