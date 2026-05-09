from sqlalchemy import Column, Integer, String, DateTime, Boolean
from datetime import datetime
from app.db.database import Base


class QuizSession(Base):
    __tablename__ = "quiz_sessions"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, nullable=False, index=True)

    mode = Column(String, nullable=False, default="solo")
    difficulty = Column(String, nullable=False)
    scope = Column(String, nullable=False)
    total_questions = Column(Integer, nullable=False, default=10)

    is_completed = Column(Boolean, nullable=False, default=False)
    session_xp_awarded = Column(Integer, nullable=False, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)
