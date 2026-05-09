from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from datetime import datetime
from app.db.database import Base


class LeaguePlayerAnswer(Base):
    __tablename__ = "league_player_answers"

    id = Column(Integer, primary_key=True, index=True)

    fixture_id = Column(Integer, ForeignKey("league_fixtures.id"), nullable=False, index=True)
    season_id = Column(Integer, ForeignKey("league_seasons.id"), nullable=False, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("league_questions.id"), nullable=False, index=True)

    selected_answer = Column(String, nullable=False)
    is_correct = Column(Boolean, nullable=False)

    answered_at = Column(DateTime, default=datetime.utcnow)