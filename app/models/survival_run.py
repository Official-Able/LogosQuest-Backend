from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.db.database import Base

class SurvivalRun(Base):
    __tablename__ = "survival_runs"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False)

    status = Column(String, default="active")  # active, completed, abandoned
    scope = Column(String, default="General Bible")

    current_difficulty = Column(String, default="easy")
    questions_answered = Column(Integer, default=0)
    correct_answers = Column(Integer, default=0)
    wrong_answers = Column(Integer, default=0)

    current_streak = Column(Integer, default=0)
    best_streak = Column(Integer, default=0)
    total_xp_earned = Column(Integer, default=0)

    grace_used = Column(Boolean, default=False)
    mercy_used = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)