from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from datetime import datetime
from app.db.database import Base


class LeagueFixture(Base):
    __tablename__ = "league_fixtures"

    id = Column(Integer, primary_key=True, index=True)

    season_id = Column(Integer, ForeignKey("league_seasons.id"), nullable=False, index=True)
    matchday = Column(Integer, nullable=False, index=True)

    player_a_id = Column(Integer, ForeignKey("players.id"), nullable=False, index=True)
    player_b_id = Column(Integer, ForeignKey("players.id"), nullable=False, index=True)

    scheduled_for = Column(DateTime, nullable=False)
    deadline_at = Column(DateTime, nullable=False)

    question_count = Column(Integer, nullable=False)
    difficulty = Column(String, nullable=False)
    scope = Column(String, nullable=False, default="General Bible")

    table_refresh_due_at = Column(DateTime, nullable=False)
    result_processed = Column(Boolean, nullable=False, default=False)

    status = Column(String, nullable=False, default="scheduled")
    # scheduled | live | closed | processed | cancelled

    created_at = Column(DateTime, default=datetime.utcnow)