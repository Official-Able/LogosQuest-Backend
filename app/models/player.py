from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from app.db.database import Base


class Player(Base):
    __tablename__ = "players"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, nullable=False, index=True)
    username = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    display_name = Column(String, nullable=False)
    country = Column(String, nullable=False)

    total_xp = Column(Integer, nullable=False, default=0)
    level = Column(Integer, nullable=False, default=1)
    rank_title = Column(String, nullable=False, default="Seeker")
    league = Column(String, nullable=False, default="Bronze League")

    last_active_at = Column(DateTime, nullable=True)
    previous_league_finish = Column(Integer, nullable=True)
    missed_league_matches = Column(Integer, nullable=False, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)