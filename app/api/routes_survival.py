from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from app.db.database import get_db
from app.models.player import Player
from app.models.survival_run import SurvivalRun
from app.models.survival_question import SurvivalQuestion
from app.core.security import get_current_player
from app.services.question_cache_service import get_cached_question
from app.services.progression_engine import get_level_from_xp
from app.services.rank_engine import get_rank_title
from app.services.league_engine import calculate_league


router = APIRouter(prefix="/survival", tags=["Survival"])


def get_survival_difficulty(questions_answered: int) -> str:
    next_q = questions_answered + 1

    if next_q <= 5:
        return "easy"
    if next_q <= 10:
        return "medium"
    if next_q <= 20:
        return "hard"

    return "very_hard"


BASE_XP = {
    "easy": 10,
    "medium": 15,
    "hard": 25,
    "very_hard": 40,
}


def calculate_survival_xp(difficulty: str, streak: int) -> int:
    base = BASE_XP.get(difficulty, 10)
    streak_bonus = min(streak * 2, 20)
    return base + streak_bonus


@router.post("/start")
def start_survival(
    scope: str = "General Bible",
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player),
):
    run = SurvivalRun(
        player_id=current_player.id,
        scope=scope,
        current_difficulty="easy",
    )

    db.add(run)
    db.commit()
    db.refresh(run)

    return {
        "run_id": run.id,
        "status": run.status,
        "difficulty": "easy",
        "grace_used": False,
        "mercy_used": False,
    }


@router.get("/{run_id}/question")
def get_survival_question(
    run_id: int,
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player),
):
    run = db.query(SurvivalRun).filter(
        SurvivalRun.id == run_id,
        SurvivalRun.player_id == current_player.id
    ).first()

    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    if run.status != "active":
        raise HTTPException(status_code=400, detail="Run completed")

    difficulty = get_survival_difficulty(run.questions_answered)
    run.current_difficulty = difficulty

    cached = get_cached_question(db, difficulty, run.scope)

    question = SurvivalQuestion(
        survival_run_id=run.id,
        question_text=cached.question_text,
        option_a=cached.option_a,
        option_b=cached.option_b,
        option_c=cached.option_c,
        option_d=cached.option_d,
        correct_answer=cached.correct_answer,
        explanation=cached.explanation,
        difficulty=difficulty,
        scope=run.scope,
    )

    db.add(question)
    db.commit()
    db.refresh(question)

    return {
        "question_id": question.id,
        "question_text": question.question_text,
        "options": [
            {"key": "A", "text": question.option_a},
            {"key": "B", "text": question.option_b},
            {"key": "C", "text": question.option_c},
            {"key": "D", "text": question.option_d},
        ],
        "difficulty": difficulty,
    }


@router.post("/{run_id}/answer")
def answer_question(
    run_id: int,
    question_id: int,
    answer: str,
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player),
):
    run = db.query(SurvivalRun).filter(
        SurvivalRun.id == run_id,
        SurvivalRun.player_id == current_player.id
    ).first()

    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    if run.status != "active":
        raise HTTPException(status_code=400, detail="Run completed")

    question = db.query(SurvivalQuestion).filter(
        SurvivalQuestion.id == question_id,
        SurvivalQuestion.survival_run_id == run.id
    ).first()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    if question.is_answered:
        raise HTTPException(status_code=400, detail="Question already answered")

    answer = answer.upper().strip()
    correct = answer == question.correct_answer.upper()

    question.selected_answer = answer
    question.is_answered = True
    question.is_correct = correct

    if correct:
        run.questions_answered += 1
        run.correct_answers += 1
        run.current_streak += 1

        if run.current_streak > run.best_streak:
            run.best_streak = run.current_streak

        xp = calculate_survival_xp(question.difficulty, run.current_streak)
        run.total_xp_earned += xp
    else:
        run.current_streak = 0

        if not run.grace_used:
            run.grace_used = True
        else:
            run.wrong_answers += 1

    if run.wrong_answers >= 3:
        run.status = "completed"
        run.completed_at = datetime.utcnow()

    db.commit()

    return {
        "correct": correct,
        "correct_answer": question.correct_answer,
        "run_status": run.status,
        "current_streak": run.current_streak,
        "best_streak": run.best_streak,
        "total_xp_earned": run.total_xp_earned,
        "wrong_answers": run.wrong_answers,
    }


@router.post("/{run_id}/finalize")
def finalize_run(
    run_id: int,
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player),
):
    run = db.query(SurvivalRun).filter(
        SurvivalRun.id == run_id,
        SurvivalRun.player_id == current_player.id
    ).first()

    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    if run.status != "completed":
        run.status = "completed"
        run.completed_at = datetime.utcnow()

    current_player.total_xp += run.total_xp_earned
    current_player.level = get_level_from_xp(current_player.total_xp)

    total_sessions = db.query(SurvivalRun).filter(
        SurvivalRun.player_id == current_player.id,
        SurvivalRun.status == "completed"
    ).count()

    current_player.rank_title = get_rank_title(
        level=current_player.level,
        total_xp=current_player.total_xp,
        total_sessions=total_sessions
    )

    current_player.league = calculate_league(
        total_xp=current_player.total_xp,
        level=current_player.level
    )

    db.commit()
    db.refresh(current_player)

    return {
        "run_id": run.id,
        "questions_answered": run.questions_answered,
        "correct_answers": run.correct_answers,
        "best_streak": run.best_streak,
        "xp_earned": run.total_xp_earned,
        "player_total_xp": current_player.total_xp,
        "level": current_player.level,
        "rank_title": current_player.rank_title,
        "league": current_player.league,
    }