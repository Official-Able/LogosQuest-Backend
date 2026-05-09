from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from datetime import datetime
from app.db.database import Base


class PvPMatch(Base):
    __tablename__ = "pvp_matches"

    id = Column(Integer, primary_key=True, index=True)

    challenger_id = Column(Integer, ForeignKey("players.id"), nullable=False)
    opponent_id = Column(Integer, ForeignKey("players.id"), nullable=False)

    status = Column(String, nullable=False, default="pending")
    # pending | accepted | declined | active | completed | cancelled

    difficulty = Column(String, nullable=False, default="easy")
    scope = Column(String, nullable=False, default="General Bible")
    total_questions = Column(Integer, nullable=False, default=10)

    challenger_score = Column(Integer, nullable=False, default=0)
    opponent_score = Column(Integer, nullable=False, default=0)

    challenger_completed = Column(Boolean, nullable=False, default=False)
    opponent_completed = Column(Boolean, nullable=False, default=False)

    winner_id = Column(Integer, ForeignKey("players.id"), nullable=True)
    result = Column(String, nullable=True)
    # challenger_win | opponent_win | draw

    challenger_started_at = Column(DateTime, nullable=True)
    opponent_started_at = Column(DateTime, nullable=True)

    challenger_finished_at = Column(DateTime, nullable=True)
    opponent_finished_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)