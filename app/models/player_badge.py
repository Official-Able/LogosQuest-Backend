from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from app.db.database import Base


class PlayerBadge(Base):
    __tablename__ = "player_badges"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, nullable=False, index=True)
    badge_code = Column(String, nullable=False, index=True)
    badge_name = Column(String, nullable=False)
    badge_description = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)