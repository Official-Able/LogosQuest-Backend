from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.services.ai_engine import generate_bible_question, generate_bible_questions_batch
from app.services.progression_engine import get_xp_for_attempt, get_level_from_xp
from app.services.rank_engine import get_rank_title, evaluate_badges
from app.services.league_engine import calculate_league
from app.db.database import get_db
from app.models.player import Player
from app.models.player_badge import PlayerBadge
from app.models.quiz_attempt import QuizAttempt
from app.models.quiz_session import QuizSession
from app.models.session_question import SessionQuestion
from app.api.routes_auth import get_current_player

router = APIRouter(prefix="/quiz", tags=["quiz"])


class GenerateQuestionRequest(BaseModel):
    difficulty: str = "easy"
    scope: str = "General Bible"


class SubmitAnswerRequest(BaseModel):
    difficulty: str
    scope: str
    question: str
    selected_answer: str
    correct_answer: str
    citation: str = ""


class StartSessionRequest(BaseModel):
    difficulty: str = "easy"
    scope: str = "General Bible"
    total_questions: int = 10


class SubmitSessionAnswerRequest(BaseModel):
    session_question_id: int
    selected_answer: str


@router.post("/generate")
def generate_question(payload: GenerateQuestionRequest, db: Session = Depends(get_db)):
    try:
        recent_rows = (
            db.query(QuizAttempt.question)
            .order_by(QuizAttempt.created_at.desc())
            .limit(10)
            .all()
        )
        recent_questions = [row[0] for row in recent_rows if row[0]]

        question = generate_bible_question(
            difficulty=payload.difficulty,
            scope=payload.scope,
            recent_questions=recent_questions
        )

        return {
            "status": "success",
            "data": question
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


@router.post("/submit")
def submit_answer(payload: SubmitAnswerRequest, db: Session = Depends(get_db)):
    is_correct = payload.selected_answer == payload.correct_answer
    xp_awarded = get_xp_for_attempt(payload.difficulty, is_correct)

    attempt = QuizAttempt(
        difficulty=payload.difficulty,
        scope=payload.scope,
        question=payload.question,
        selected_answer=payload.selected_answer,
        correct_answer=payload.correct_answer,
        is_correct=is_correct,
        xp_awarded=xp_awarded,
        citation=payload.citation
    )

    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    total_xp = db.query(func.coalesce(func.sum(QuizAttempt.xp_awarded), 0)).scalar() or 0
    level = get_level_from_xp(total_xp)

    return {
        "status": "success",
        "data": {
            "attempt_id": attempt.id,
            "is_correct": is_correct,
            "xp_awarded": xp_awarded,
            "total_xp": total_xp,
            "level": level
        }
    }


@router.get("/progress")
def get_progress(db: Session = Depends(get_db)):
    total_xp = db.query(func.coalesce(func.sum(QuizAttempt.xp_awarded), 0)).scalar() or 0
    total_attempts = db.query(func.count(QuizAttempt.id)).scalar() or 0
    total_correct = db.query(func.count(QuizAttempt.id)).filter(QuizAttempt.is_correct == True).scalar() or 0
    level = get_level_from_xp(total_xp)

    return {
        "status": "success",
        "data": {
            "total_xp": total_xp,
            "level": level,
            "total_attempts": total_attempts,
            "total_correct": total_correct
        }
    }


@router.post("/session/start")
def start_session(
    payload: StartSessionRequest,
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player)
):
    if not current_player:
        return {"status": "error", "message": "Unauthorized"}

    try:
        recent_rows = (
            db.query(QuizAttempt.question)
            .order_by(QuizAttempt.created_at.desc())
            .limit(10)
            .all()
        )
        recent_questions = [row[0] for row in recent_rows if row[0]]

        generated_questions = generate_bible_questions_batch(
            difficulty=payload.difficulty,
            scope=payload.scope,
            total_questions=payload.total_questions,
            recent_questions=recent_questions
        )

        session = QuizSession(
            player_id=current_player.id,
            mode="solo",
            difficulty=payload.difficulty,
            scope=payload.scope,
            total_questions=payload.total_questions,
            is_completed=False,
            session_xp_awarded=0
        )

        db.add(session)
        db.flush()

        for index, question_data in enumerate(generated_questions, start=1):
            options_map = {opt["key"]: opt["text"] for opt in question_data["options"]}

            session_question = SessionQuestion(
                session_id=session.id,
                question_order=index,
                question=question_data["question"],
                option_a=options_map.get("A", ""),
                option_b=options_map.get("B", ""),
                option_c=options_map.get("C", ""),
                option_d=options_map.get("D", ""),
                correct_answer=question_data["correct_answer"],
                explanation=question_data["explanation"],
                citation=question_data["citation"]
            )
            db.add(session_question)

        db.commit()
        db.refresh(session)

        stored_questions = (
            db.query(SessionQuestion)
            .filter(SessionQuestion.session_id == session.id)
            .order_by(SessionQuestion.question_order.asc())
            .all()
        )

        return {
            "status": "success",
            "data": {
                "session_id": session.id,
                "player_id": current_player.id,
                "mode": session.mode,
                "difficulty": session.difficulty,
                "scope": session.scope,
                "total_questions": session.total_questions,
                "questions": [
                    {
                        "id": q.id,
                        "question_order": q.question_order,
                        "question": q.question,
                        "options": [
                            {"key": "A", "text": q.option_a},
                            {"key": "B", "text": q.option_b},
                            {"key": "C", "text": q.option_c},
                            {"key": "D", "text": q.option_d}
                        ],
                        "correct_answer": q.correct_answer,
                        "explanation": q.explanation,
                        "citation": q.citation,
                        "selected_answer": q.selected_answer,
                        "is_correct": q.is_correct
                    }
                    for q in stored_questions
                ]
            }
        }

    except Exception as e:
        db.rollback()
        return {"status": "error", "message": str(e)}


@router.get("/session/{session_id}")
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player)
):
    if not current_player:
        return {"status": "error", "message": "Unauthorized"}

    session = (
        db.query(QuizSession)
        .filter(QuizSession.id == session_id, QuizSession.player_id == current_player.id)
        .first()
    )

    if not session:
        return {"status": "error", "message": "Session not found"}

    stored_questions = (
        db.query(SessionQuestion)
        .filter(SessionQuestion.session_id == session.id)
        .order_by(SessionQuestion.question_order.asc())
        .all()
    )

    return {
        "status": "success",
        "data": {
            "session_id": session.id,
            "player_id": session.player_id,
            "mode": session.mode,
            "difficulty": session.difficulty,
            "scope": session.scope,
            "total_questions": session.total_questions,
            "is_completed": session.is_completed,
            "session_xp_awarded": session.session_xp_awarded,
            "questions": [
                {
                    "id": q.id,
                    "question_order": q.question_order,
                    "question": q.question,
                    "options": [
                        {"key": "A", "text": q.option_a},
                        {"key": "B", "text": q.option_b},
                        {"key": "C", "text": q.option_c},
                        {"key": "D", "text": q.option_d}
                    ],
                    "correct_answer": q.correct_answer,
                    "explanation": q.explanation,
                    "citation": q.citation,
                    "selected_answer": q.selected_answer,
                    "is_correct": q.is_correct
                }
                for q in stored_questions
            ]
        }
    }


@router.post("/session/answer")
def submit_session_answer(
    payload: SubmitSessionAnswerRequest,
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player)
):
    if not current_player:
        return {"status": "error", "message": "Unauthorized"}

    question = (
        db.query(SessionQuestion)
        .filter(SessionQuestion.id == payload.session_question_id)
        .first()
    )

    if not question:
        return {"status": "error", "message": "Session question not found"}

    session = (
        db.query(QuizSession)
        .filter(QuizSession.id == question.session_id, QuizSession.player_id == current_player.id)
        .first()
    )

    if not session:
        return {"status": "error", "message": "Unauthorized session access"}

    if session.is_completed:
        return {"status": "error", "message": "Session already completed"}

    is_correct = payload.selected_answer == question.correct_answer

    question.selected_answer = payload.selected_answer
    question.is_correct = is_correct
    db.commit()
    db.refresh(question)

    return {
        "status": "success",
        "data": {
            "session_question_id": question.id,
            "selected_answer": question.selected_answer,
            "is_correct": question.is_correct,
            "correct_answer": question.correct_answer,
            "explanation": question.explanation,
            "citation": question.citation
        }
    }


@router.get("/session/{session_id}/summary")
def get_session_summary(
    session_id: int,
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player)
):
    if not current_player:
        return {"status": "error", "message": "Unauthorized"}

    session = (
        db.query(QuizSession)
        .filter(QuizSession.id == session_id, QuizSession.player_id == current_player.id)
        .first()
    )

    if not session:
        return {"status": "error", "message": "Session not found"}

    questions = (
        db.query(SessionQuestion)
        .filter(SessionQuestion.session_id == session_id)
        .order_by(SessionQuestion.question_order.asc())
        .all()
    )

    answered_questions = [q for q in questions if q.selected_answer is not None]
    correct_questions = [q for q in answered_questions if q.is_correct is True]

    total_answered = len(answered_questions)
    total_correct = len(correct_questions)

    total_xp = 0
    for _ in correct_questions:
        total_xp += get_xp_for_attempt(session.difficulty, True)

    return {
        "status": "success",
        "data": {
            "session_id": session.id,
            "player_id": session.player_id,
            "mode": session.mode,
            "difficulty": session.difficulty,
            "scope": session.scope,
            "total_questions": session.total_questions,
            "answered_questions": total_answered,
            "correct_answers": total_correct,
            "wrong_answers": total_answered - total_correct,
            "session_xp": total_xp,
            "is_completed": session.is_completed
        }
    }


@router.post("/session/{session_id}/finalize")
def finalize_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player)
):
    if not current_player:
        return {"status": "error", "message": "Unauthorized"}

    session = (
        db.query(QuizSession)
        .filter(QuizSession.id == session_id, QuizSession.player_id == current_player.id)
        .first()
    )

    if not session:
        return {"status": "error", "message": "Session not found"}

    if session.is_completed:
        return {
            "status": "success",
            "data": {
                "session_id": session.id,
                "player_id": current_player.id,
                "session_xp_awarded": session.session_xp_awarded,
                "player_total_xp": current_player.total_xp,
                "player_level": current_player.level,
                "rank_title": current_player.rank_title,
                "league": current_player.league
            }
        }

    questions = (
        db.query(SessionQuestion)
        .filter(SessionQuestion.session_id == session.id)
        .all()
    )

    correct_questions = [q for q in questions if q.is_correct is True]
    session_xp = 0
    for _ in correct_questions:
        session_xp += get_xp_for_attempt(session.difficulty, True)

    current_player.total_xp += session_xp
    current_player.level = get_level_from_xp(current_player.total_xp)

    total_sessions = (
        db.query(func.count(QuizSession.id))
        .filter(
            QuizSession.player_id == current_player.id,
            QuizSession.is_completed == True
        )
        .scalar() or 0
    ) + 1

    total_correct_answers = (
        db.query(func.count(SessionQuestion.id))
        .join(QuizSession, QuizSession.id == SessionQuestion.session_id)
        .filter(
            QuizSession.player_id == current_player.id,
            SessionQuestion.is_correct == True
        )
        .scalar() or 0
    )

    current_player.rank_title = get_rank_title(
        level=current_player.level,
        total_xp=current_player.total_xp,
        total_sessions=total_sessions
    )

    current_player.league = calculate_league(
        total_xp=current_player.total_xp,
        level=current_player.level
    )

    session.session_xp_awarded = session_xp
    session.is_completed = True

    earned_badges = evaluate_badges(
        total_sessions=total_sessions,
        total_correct_answers=total_correct_answers,
        total_xp=current_player.total_xp
    )

    existing_codes = {
        row.badge_code
        for row in db.query(PlayerBadge).filter(PlayerBadge.player_id == current_player.id).all()
    }

    new_badges = []
    for badge in earned_badges:
        if badge["code"] not in existing_codes:
            badge_row = PlayerBadge(
                player_id=current_player.id,
                badge_code=badge["code"],
                badge_name=badge["name"],
                badge_description=badge["description"]
            )
            db.add(badge_row)
            new_badges.append({
                "code": badge["code"],
                "name": badge["name"],
                "description": badge["description"]
            })

    db.commit()
    db.refresh(current_player)
    db.refresh(session)

    return {
        "status": "success",
        "data": {
            "session_id": session.id,
            "player_id": current_player.id,
            "session_xp_awarded": session.session_xp_awarded,
            "player_total_xp": current_player.total_xp,
            "player_level": current_player.level,
            "rank_title": current_player.rank_title,
            "league": current_player.league,
            "new_badges": new_badges
        }
    }