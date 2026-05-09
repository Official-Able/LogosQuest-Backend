from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.player import Player
from app.models.league_season import LeagueSeason
from app.models.league_membership import LeagueMembership
from app.models.league_fixture import LeagueFixture
from app.models.league_match_result import LeagueMatchResult
from app.models.league_question import LeagueQuestion
from app.models.league_player_answer import LeaguePlayerAnswer
from app.core.security import get_current_player
from app.services.question_cache_service import get_cached_question

from app.services.league_engine import get_points_for_score
from app.services.league_scheduler import (
    auto_fill_season_slots,
    ensure_upcoming_seasons,
    generate_fixtures_for_season,
    qualify_players_for_season,
    recalculate_season_positions,
    update_membership_stats,
)


from app.services.league_automation import (
    close_expired_fixtures,
    apply_missed_fixture_penalties,
    officialize_submitted_results,
    refresh_due_tables,
    finalize_completed_seasons,
    run_league_daily_refresh,
)

from app.services.league_promotion import process_season_promotions

router = APIRouter(prefix="/league", tags=["League"])


def _get_fixture_for_player(db: Session, fixture_id: int, player_id: int) -> LeagueFixture:
    fixture = db.query(LeagueFixture).filter(
        LeagueFixture.id == fixture_id
    ).first()

    if not fixture:
        raise HTTPException(status_code=404, detail="Fixture not found")

    if player_id not in [fixture.player_a_id, fixture.player_b_id]:
        raise HTTPException(status_code=403, detail="Not allowed for this fixture")

    return fixture


def _get_membership_for_player(db: Session, season_id: int, player_id: int) -> LeagueMembership:
    membership = db.query(LeagueMembership).filter(
        LeagueMembership.season_id == season_id,
        LeagueMembership.player_id == player_id
    ).first()

    if not membership:
        raise HTTPException(status_code=404, detail="League membership not found for player")

    return membership


def _ensure_fixture_questions(db: Session, fixture: LeagueFixture) -> list[LeagueQuestion]:
    existing = db.query(LeagueQuestion).filter(
        LeagueQuestion.fixture_id == fixture.id
    ).order_by(LeagueQuestion.order_index.asc()).all()

    if existing:
        return existing

    created = []
    for idx in range(1, fixture.question_count + 1):
        cached = get_cached_question(db, fixture.difficulty, fixture.scope)

        question = LeagueQuestion(
            fixture_id=fixture.id,
            season_id=fixture.season_id,
            question_text=cached.question_text,
            option_a=cached.option_a,
            option_b=cached.option_b,
            option_c=cached.option_c,
            option_d=cached.option_d,
            correct_answer=cached.correct_answer,
            explanation=cached.explanation,
            difficulty=fixture.difficulty,
            scope=fixture.scope,
            order_index=idx,
        )
        db.add(question)
        created.append(question)

    db.commit()

    return db.query(LeagueQuestion).filter(
        LeagueQuestion.fixture_id == fixture.id
    ).order_by(LeagueQuestion.order_index.asc()).all()


def _result_label_from_points(points: int) -> str:
    if points == 3:
        return "win"
    if points in [1, 2]:
        return "draw"
    return "loss"


@router.post("/setup/upcoming")
def setup_upcoming_seasons(
    db: Session = Depends(get_db),
):
    seasons = ensure_upcoming_seasons(db)
    return {
        "message": "Upcoming league seasons prepared",
        "seasons": [
            {
                "season_id": s.id,
                "league_name": s.league_name,
                "season_name": s.season_name,
                "status": s.status,
                "starts_at": s.starts_at,
                "ends_at": s.ends_at,
            }
            for s in seasons
        ]
    }


@router.post("/season/{season_id}/qualify")
def qualify_season_players(
    season_id: int,
    db: Session = Depends(get_db),
):
    rows = qualify_players_for_season(db, season_id)
    return {
        "season_id": season_id,
        "qualified_count": len(rows),
        "players": [
            {
                "player_id": r.player_id,
                "qualification_score": r.qualification_score,
            }
            for r in rows
        ]
    }


@router.post("/season/{season_id}/fill-slots")
def fill_season_slots(
    season_id: int,
    db: Session = Depends(get_db),
):
    filled = auto_fill_season_slots(db, season_id)
    return {
        "season_id": season_id,
        "filled_slots": len(filled),
        "players": [
            {
                "player_id": row.player_id,
                "qualification_score": row.qualification_score,
                "confirmed": row.confirmed,
            }
            for row in filled
        ]
    }


@router.post("/season/{season_id}/generate-fixtures")
def generate_season_fixtures(
    season_id: int,
    db: Session = Depends(get_db),
):
    fixtures = generate_fixtures_for_season(db, season_id)
    return {
        "season_id": season_id,
        "fixture_count": len(fixtures),
    }


@router.get("/seasons")
def list_seasons(
    db: Session = Depends(get_db),
):
    seasons = db.query(LeagueSeason).order_by(
        LeagueSeason.starts_at.desc()
    ).all()

    return {
        "seasons": [
            {
                "season_id": s.id,
                "league_name": s.league_name,
                "season_name": s.season_name,
                "difficulty": s.difficulty,
                "question_count": s.question_count,
                "capacity": s.capacity,
                "status": s.status,
                "starts_at": s.starts_at,
                "ends_at": s.ends_at,
                "fixtures_generated": s.fixtures_generated,
            }
            for s in seasons
        ]
    }


@router.get("/season/{season_id}/table")
def get_league_table(
    season_id: int,
    db: Session = Depends(get_db),
):
    rows = db.query(LeagueMembership).filter(
        LeagueMembership.season_id == season_id,
        LeagueMembership.confirmed == True
    ).order_by(
        LeagueMembership.official_position.asc()
    ).all()

    result = []
    for row in rows:
        player = db.query(Player).filter(Player.id == row.player_id).first()
        if not player:
            continue

        result.append({
            "position": row.official_position,
            "player_id": player.id,
            "display_name": player.display_name,
            "username": player.username,
            "points": row.points,
            "played": row.played,
            "wins": row.wins,
            "draws": row.draws,
            "losses": row.losses,
            "total_correct_answers": row.total_correct_answers,
            "accuracy_pct": row.accuracy_pct,
            "missed_matches": row.missed_matches,
        })

    return {
        "season_id": season_id,
        "table": result
    }


@router.get("/season/{season_id}/calendar")
def get_league_calendar(
    season_id: int,
    db: Session = Depends(get_db),
):
    fixtures = db.query(LeagueFixture).filter(
        LeagueFixture.season_id == season_id
    ).order_by(
        LeagueFixture.matchday.asc(),
        LeagueFixture.scheduled_for.asc()
    ).all()

    calendar = []
    for fixture in fixtures:
        player_a = db.query(Player).filter(Player.id == fixture.player_a_id).first()
        player_b = db.query(Player).filter(Player.id == fixture.player_b_id).first()

        calendar.append({
            "fixture_id": fixture.id,
            "matchday": fixture.matchday,
            "player_a": player_a.username if player_a else None,
            "player_b": player_b.username if player_b else None,
            "scheduled_for": fixture.scheduled_for,
            "deadline_at": fixture.deadline_at,
            "difficulty": fixture.difficulty,
            "question_count": fixture.question_count,
            "status": fixture.status,
        })

    return {
        "season_id": season_id,
        "calendar": calendar
    }


@router.get("/my-fixtures")
def get_my_league_fixtures(
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player),
):
    fixtures = db.query(LeagueFixture).filter(
        (LeagueFixture.player_a_id == current_player.id) |
        (LeagueFixture.player_b_id == current_player.id)
    ).order_by(
        LeagueFixture.scheduled_for.desc()
    ).all()

    result = []
    for fixture in fixtures:
        season = db.query(LeagueSeason).filter(
            LeagueSeason.id == fixture.season_id
        ).first()

        opponent_id = fixture.player_b_id if fixture.player_a_id == current_player.id else fixture.player_a_id
        opponent = db.query(Player).filter(Player.id == opponent_id).first()

        result.append({
            "fixture_id": fixture.id,
            "season_id": fixture.season_id,
            "season_name": season.season_name if season else None,
            "league_name": season.league_name if season else None,
            "matchday": fixture.matchday,
            "opponent": opponent.username if opponent else None,
            "scheduled_for": fixture.scheduled_for,
            "deadline_at": fixture.deadline_at,
            "status": fixture.status,
            "question_count": fixture.question_count,
            "difficulty": fixture.difficulty,
        })

    return {"fixtures": result}


@router.get("/fixture/{fixture_id}/questions")
def get_fixture_questions(
    fixture_id: int,
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player),
):
    fixture = _get_fixture_for_player(db, fixture_id, current_player.id)

    questions = _ensure_fixture_questions(db, fixture)

    if fixture.status == "scheduled":
        fixture.status = "live"
        db.commit()

    return {
        "fixture_id": fixture.id,
        "season_id": fixture.season_id,
        "matchday": fixture.matchday,
        "difficulty": fixture.difficulty,
        "question_count": fixture.question_count,
        "deadline_at": fixture.deadline_at,
        "questions": [
            {
                "question_id": q.id,
                "order_index": q.order_index,
                "question_text": q.question_text,
                "options": [
                    {"key": "A", "text": q.option_a},
                    {"key": "B", "text": q.option_b},
                    {"key": "C", "text": q.option_c},
                    {"key": "D", "text": q.option_d},
                ]
            }
            for q in questions
        ]
    }


@router.post("/fixture/{fixture_id}/answer")
def answer_fixture_question(
    fixture_id: int,
    question_id: int,
    answer: str,
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player),
):
    fixture = _get_fixture_for_player(db, fixture_id, current_player.id)

    if fixture.status not in ["scheduled", "live", "closed"]:
        raise HTTPException(status_code=400, detail="Fixture is not answerable")

    question = db.query(LeagueQuestion).filter(
        LeagueQuestion.id == question_id,
        LeagueQuestion.fixture_id == fixture.id
    ).first()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    existing = db.query(LeaguePlayerAnswer).filter(
        LeaguePlayerAnswer.fixture_id == fixture.id,
        LeaguePlayerAnswer.player_id == current_player.id,
        LeaguePlayerAnswer.question_id == question.id
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="Question already answered")

    answer = answer.upper().strip()
    if answer not in ["A", "B", "C", "D"]:
        raise HTTPException(status_code=400, detail="Answer must be A, B, C, or D")

    player_answer = LeaguePlayerAnswer(
        fixture_id=fixture.id,
        season_id=fixture.season_id,
        player_id=current_player.id,
        question_id=question.id,
        selected_answer=answer,
        is_correct=(answer == question.correct_answer.upper())
    )

    db.add(player_answer)

    if fixture.status == "scheduled":
        fixture.status = "live"

    db.commit()

    return {
        "fixture_id": fixture.id,
        "question_id": question.id,
        "selected_answer": answer,
        "submitted": True
    }


@router.post("/fixture/{fixture_id}/finalize")
def finalize_league_fixture(
    fixture_id: int,
    db: Session = Depends(get_db),
    current_player: Player = Depends(get_current_player),
):
    fixture = _get_fixture_for_player(db, fixture_id, current_player.id)

    questions = db.query(LeagueQuestion).filter(
        LeagueQuestion.fixture_id == fixture.id
    ).all()

    if len(questions) == 0:
        raise HTTPException(status_code=400, detail="Fixture questions have not been generated")

    answers = db.query(LeaguePlayerAnswer).filter(
        LeaguePlayerAnswer.fixture_id == fixture.id,
        LeaguePlayerAnswer.player_id == current_player.id
    ).all()

    if len(answers) < fixture.question_count:
        raise HTTPException(status_code=400, detail="You must answer all questions before finalizing")

    existing_result = db.query(LeagueMatchResult).filter(
        LeagueMatchResult.fixture_id == fixture.id,
        LeagueMatchResult.player_id == current_player.id
    ).first()

    if existing_result and existing_result.submitted:
        raise HTTPException(status_code=400, detail="You already finalized this fixture")

    correct_answers = sum(1 for a in answers if a.is_correct)
    now = datetime.utcnow()
    missed_deadline = now > fixture.deadline_at
    awarded_points = 0 if missed_deadline else get_points_for_score(correct_answers, fixture.question_count)

    if existing_result:
        existing_result.correct_answers = correct_answers
        existing_result.total_questions = fixture.question_count
        existing_result.points_awarded = awarded_points
        existing_result.result_label = _result_label_from_points(awarded_points)
        existing_result.submitted = True
        existing_result.submitted_at = now
        existing_result.missed_deadline = missed_deadline
        existing_result.officialized = False
    else:
        result = LeagueMatchResult(
            fixture_id=fixture.id,
            season_id=fixture.season_id,
            player_id=current_player.id,
            correct_answers=correct_answers,
            total_questions=fixture.question_count,
            points_awarded=awarded_points,
            result_label=_result_label_from_points(awarded_points),
            submitted=True,
            submitted_at=now,
            missed_deadline=missed_deadline,
            officialized=False,
        )
        db.add(result)

    membership = _get_membership_for_player(db, fixture.season_id, current_player.id)

    update_membership_stats(
        membership=membership,
        correct_answers=correct_answers,
        total_questions=fixture.question_count,
        points_awarded=awarded_points,
        missed_deadline=missed_deadline,
    )

    fixture.status = "closed"
    db.commit()

    recalculate_season_positions(db, fixture.season_id)

    return {
        "fixture_id": fixture.id,
        "season_id": fixture.season_id,
        "correct_answers": correct_answers,
        "question_count": fixture.question_count,
        "points_awarded": awarded_points,
        "missed_deadline": missed_deadline,
        "message": "League fixture finalized. Official table refreshes after deadline window."
    }


@router.post("/season/{season_id}/refresh-table")
def refresh_league_table(
    season_id: int,
    db: Session = Depends(get_db),
):
    season = db.query(LeagueSeason).filter(
        LeagueSeason.id == season_id
    ).first()

    if not season:
        raise HTTPException(status_code=404, detail="Season not found")

    recalculate_season_positions(db, season.id)

    return {
        "season_id": season.id,
        "message": "League table refreshed"
    }

@router.post("/automation/close-expired")
def close_expired_league_fixtures(
    db: Session = Depends(get_db),
):
    fixture_ids = close_expired_fixtures(db)
    return {
        "message": "Expired fixtures closed",
        "fixture_ids": fixture_ids
    }


@router.post("/automation/apply-missed")
def apply_missed_league_penalties(
    season_id: int | None = None,
    db: Session = Depends(get_db),
):
    fixture_ids = apply_missed_fixture_penalties(db, season_id=season_id)
    return {
        "message": "Missed fixture penalties applied",
        "fixture_ids": fixture_ids
    }


@router.post("/automation/officialize")
def officialize_league_results(
    season_id: int | None = None,
    db: Session = Depends(get_db),
):
    count = officialize_submitted_results(db, season_id=season_id)
    return {
        "message": "League results officialized",
        "officialized_count": count
    }


@router.post("/automation/refresh-due")
def refresh_due_league_tables(
    db: Session = Depends(get_db),
):
    season_ids = refresh_due_tables(db)
    return {
        "message": "Due tables refreshed",
        "season_ids": season_ids
    }


@router.post("/automation/finalize-seasons")
def finalize_league_seasons(
    db: Session = Depends(get_db),
):
    season_ids = finalize_completed_seasons(db)
    return {
        "message": "Completed seasons finalized",
        "season_ids": season_ids
    }


@router.post("/automation/daily-refresh")
def league_daily_refresh(
    db: Session = Depends(get_db),
):
    result = run_league_daily_refresh(db)
    return {
        "message": "League daily refresh completed",
        "result": result
    }

@router.post("/season/{season_id}/promotion")
def run_league_promotion(
    season_id: int,
    db: Session = Depends(get_db),
):
    result = process_season_promotions(db, season_id)

    return {
        "message": "Promotion and relegation processed",
        "result": result
    }