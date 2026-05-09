from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from app.db.database import Base

class SurvivalQuestion(Base):
    __tablename__ = "survival_questions"

    id = Column(Integer, primary_key=True, index=True)
    survival_run_id = Column(Integer, ForeignKey("survival_runs.id"), nullable=False)

    question_text = Column(Text, nullable=False)
    option_a = Column(String, nullable=False)
    option_b = Column(String, nullable=False)
    option_c = Column(String, nullable=False)
    option_d = Column(String, nullable=False)
    correct_answer = Column(String, nullable=False)
    explanation = Column(Text, nullable=True)

    difficulty = Column(String, nullable=False)
    scope = Column(String, default="General Bible")

    is_answered = Column(Boolean, default=False)
    selected_answer = Column(String, nullable=True)
    is_correct = Column(Boolean, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())