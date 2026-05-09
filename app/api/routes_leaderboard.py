from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta

from app.db.database import get_db
from app.models.player import Player
from app.models.survival_run import SurvivalRun


router = APIRouter(prefix="/leaderboard", tags=["Leaderboard"])


@router.get("/global")
def global_leaderboard(
    limit: int = 50,
    db: Session = Depends(get_db)
):
    players = (
        db.query(Player)
        .order_by(Player.total_xp.desc())
        .limit(limit)
        .all()
    )

    leaderboard = []

    rank = 1
    for p in players:
        leaderboard.append({
            "rank": rank,
            "display_name": p.display_name,
            "country": p.country,
            "level": p.level,
            "rank_title": p.rank_title,
            "league": p.league,
            "total_xp": p.total_xp
        })
        rank += 1

    return {"leaderboard": leaderboard}


@router.get("/survival")
def survival_leaderboard(
    limit: int = 50,
    db: Session = Depends(get_db)
):
    runs = (
        db.query(
            SurvivalRun.player_id,
            func.max(SurvivalRun.best_streak).label("best_streak"),
            func.max(SurvivalRun.questions_answered).label("max_questions"),
        )
        .group_by(SurvivalRun.player_id)
        .order_by(func.max(SurvivalRun.questions_answered).desc())
        .limit(limit)
        .all()
    )

    leaderboard = []
    rank = 1

    for r in runs:
        player = db.query(Player).filter(Player.id == r.player_id).first()

        if not player:
            continue

        leaderboard.append({
            "rank": rank,
            "display_name": player.display_name,
            "country": player.country,
            "league": player.league,
            "best_streak": r.best_streak,
            "max_questions_survived": r.max_questions
        })

        rank += 1

    return {"leaderboard": leaderboard}


@router.get("/country/{country}")
def country_leaderboard(
    country: str,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    players = (
        db.query(Player)
        .filter(Player.country == country)
        .order_by(Player.total_xp.desc())
        .limit(limit)
        .all()
    )

    leaderboard = []

    rank = 1
    for p in players:
        leaderboard.append({
            "rank": rank,
            "display_name": p.display_name,
            "level": p.level,
            "rank_title": p.rank_title,
            "league": p.league,
            "total_xp": p.total_xp
        })
        rank += 1

    return {"country": country, "leaderboard": leaderboard}


@router.get("/weekly")
def weekly_leaderboard(
    limit: int = 50,
    db: Session = Depends(get_db)
):
    one_week_ago = datetime.utcnow() - timedelta(days=7)

    runs = (
        db.query(
            SurvivalRun.player_id,
            func.sum(SurvivalRun.total_xp_earned).label("weekly_xp")
        )
        .filter(SurvivalRun.created_at >= one_week_ago)
        .group_by(SurvivalRun.player_id)
        .order_by(func.sum(SurvivalRun.total_xp_earned).desc())
        .limit(limit)
        .all()
    )

    leaderboard = []
    rank = 1

    for r in runs:
        player = db.query(Player).filter(Player.id == r.player_id).first()

        if not player:
            continue

        leaderboard.append({
            "rank": rank,
            "display_name": player.display_name,
            "country": player.country,
            "league": player.league,
            "weekly_xp": r.weekly_xp
        })

        rank += 1

    return {"leaderboard": leaderboard}