from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from datetime import datetime
from app.db.database import Base


class LeagueMatchResult(Base):
    __tablename__ = "league_match_results"

    id = Column(Integer, primary_key=True, index=True)

    fixture_id = Column(Integer, ForeignKey("league_fixtures.id"), nullable=False, index=True)
    season_id = Column(Integer, ForeignKey("league_seasons.id"), nullable=False, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False, index=True)

    correct_answers = Column(Integer, nullable=False, default=0)
    total_questions = Column(Integer, nullable=False)
    points_awarded = Column(Integer, nullable=False, default=0)

    result_label = Column(String, nullable=False, default="loss")
    submitted = Column(Boolean, nullable=False, default=False)
    submitted_at = Column(DateTime, nullable=True)

    missed_deadline = Column(Boolean, nullable=False, default=False)
    officialized = Column(Boolean, nullable=False, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)