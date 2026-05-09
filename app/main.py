from fastapi import FastAPI

from app.api.routes_health import router as health_router
from app.api.routes_auth import router as auth_router
from app.api.routes_quiz import router as quiz_router
from app.api.routes_survival import router as survival_router
from app.api.routes_leaderboard import router as leaderboard_router
from app.api.routes_pvp import router as pvp_router
from app.api.routes_league import router as league_router

from app.db.database import Base, engine

from app.models.player import Player
from app.models.player_badge import PlayerBadge
from app.models.quiz_attempt import QuizAttempt
from app.models.quiz_session import QuizSession
from app.models.session_question import SessionQuestion
from app.models.survival_run import SurvivalRun
from app.models.survival_question import SurvivalQuestion
from app.models.question_cache import QuestionCache
from app.models.pvp_match import PvPMatch
from app.models.pvp_question import PvPQuestion
from app.models.pvp_answer import PvPAnswer
from app.models.league_season import LeagueSeason
from app.models.league_membership import LeagueMembership
from app.models.league_fixture import LeagueFixture
from app.models.league_match_result import LeagueMatchResult
from app.models.league_question import LeagueQuestion
from app.models.league_player_answer import LeaguePlayerAnswer

Base.metadata.create_all(bind=engine)

app = FastAPI(title="LogosQuest API")

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(quiz_router)
app.include_router(survival_router)
app.include_router(leaderboard_router)
app.include_router(pvp_router)
app.include_router(league_router)


@app.get("/")
def root():
    return {"message": "LogosQuest API running"}