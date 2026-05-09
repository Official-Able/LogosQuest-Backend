from sqlalchemy import Column, Integer, String, DateTime, Boolean
from datetime import datetime
from app.db.database import Base


class LeagueSeason(Base):
    __tablename__ = "league_seasons"

    id = Column(Integer, primary_key=True, index=True)

    league_name = Column(String, nullable=False, index=True)
    season_name = Column(String, nullable=False, unique=True)

    cadence = Column(String, nullable=False)  # monthly | quarterly
    difficulty = Column(String, nullable=False)
    question_count = Column(Integer, nullable=False)
    capacity = Column(Integer, nullable=False)
    total_matchdays = Column(Integer, nullable=False)

    starts_at = Column(DateTime, nullable=False)
    ends_at = Column(DateTime, nullable=False)

    registration_opens_at = Column(DateTime, nullable=True)
    registration_closes_at = Column(DateTime, nullable=True)

    fixtures_generated = Column(Boolean, nullable=False, default=False)
    table_locked = Column(Boolean, nullable=False, default=False)
    status = Column(String, nullable=False, default="upcoming")
    # upcoming | active | completed | cancelled

    created_at = Column(DateTime, default=datetime.utcnow)