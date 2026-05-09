from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from datetime import datetime
from app.db.database import Base


class PvPAnswer(Base):
    __tablename__ = "pvp_answers"

    id = Column(Integer, primary_key=True, index=True)

    match_id = Column(Integer, ForeignKey("pvp_matches.id"), nullable=False)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("pvp_questions.id"), nullable=False)

    selected_answer = Column(String, nullable=False)
    is_correct = Column(Boolean, nullable=False)

    answered_at = Column(DateTime, default=datetime.utcnow)