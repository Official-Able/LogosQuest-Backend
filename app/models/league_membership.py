from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, Float
from datetime import datetime
from app.db.database import Base


class LeagueMembership(Base):
    __tablename__ = "league_memberships"

    id = Column(Integer, primary_key=True, index=True)

    season_id = Column(Integer, ForeignKey("league_seasons.id"), nullable=False, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False, index=True)

    qualified = Column(Boolean, nullable=False, default=False)
    confirmed = Column(Boolean, nullable=False, default=False)
    auto_filled = Column(Boolean, nullable=False, default=False)

    qualification_score = Column(Integer, nullable=False, default=0)

    played = Column(Integer, nullable=False, default=0)
    wins = Column(Integer, nullable=False, default=0)
    draws = Column(Integer, nullable=False, default=0)
    losses = Column(Integer, nullable=False, default=0)

    points = Column(Integer, nullable=False, default=0)

    total_correct_answers = Column(Integer, nullable=False, default=0)
    total_questions_seen = Column(Integer, nullable=False, default=0)
    accuracy_pct = Column(Float, nullable=False, default=0.0)

    missed_matches = Column(Integer, nullable=False, default=0)
    provisional_position = Column(Integer, nullable=True)
    official_position = Column(Integer, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)