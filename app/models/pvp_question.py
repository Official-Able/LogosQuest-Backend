from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from datetime import datetime
from app.db.database import Base


class PvPQuestion(Base):
    __tablename__ = "pvp_questions"

    id = Column(Integer, primary_key=True, index=True)

    match_id = Column(Integer, ForeignKey("pvp_matches.id"), nullable=False)

    question_text = Column(Text, nullable=False)

    option_a = Column(String, nullable=False)
    option_b = Column(String, nullable=False)
    option_c = Column(String, nullable=False)
    option_d = Column(String, nullable=False)

    correct_answer = Column(String, nullable=False)
    explanation = Column(Text, nullable=True)

    difficulty = Column(String, nullable=False)
    scope = Column(String, nullable=False)
    order_index = Column(Integer, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)