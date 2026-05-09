from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from app.db.database import Base


class QuestionCache(Base):
    __tablename__ = "question_cache"

    id = Column(Integer, primary_key=True, index=True)

    scope = Column(String, nullable=False)
    difficulty = Column(String, nullable=False)

    question_text = Column(Text, nullable=False)

    option_a = Column(String, nullable=False)
    option_b = Column(String, nullable=False)
    option_c = Column(String, nullable=False)
    option_d = Column(String, nullable=False)

    correct_answer = Column(String, nullable=False)

    explanation = Column(Text, nullable=True)
    citation = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())