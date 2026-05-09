import random
from sqlalchemy.orm import Session

from app.models.question_cache import QuestionCache
from app.services.ai_engine import generate_bible_questions_batch


CACHE_GENERATION_SIZE = 5


def get_cached_question(db: Session, difficulty: str, scope: str):

    question = db.query(QuestionCache).filter(
        QuestionCache.difficulty == difficulty,
        QuestionCache.scope == scope
    ).order_by(QuestionCache.id).first()

    if question:
        return question

    # Cache empty → generate batch
    ai_questions = generate_bible_questions_batch(
        difficulty=difficulty,
        scope=scope,
        total_questions=CACHE_GENERATION_SIZE
    )

    created = []

    for q in ai_questions:

        opts = {o["key"]: o["text"] for o in q["options"]}

        new_q = QuestionCache(
            scope=scope,
            difficulty=difficulty,
            question_text=q["question"],
            option_a=opts["A"],
            option_b=opts["B"],
            option_c=opts["C"],
            option_d=opts["D"],
            correct_answer=q["correct_answer"],
            explanation=q.get("explanation"),
            citation=q.get("citation")
        )

        db.add(new_q)
        created.append(new_q)

    db.commit()

    return random.choice(created)