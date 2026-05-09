from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.models.player import Player
from app.models.survival_run import SurvivalRun
from app.models.league_season import LeagueSeason
from app.models.league_membership import LeagueMembership
from app.models.league_fixture import LeagueFixture
from app.models.league_match_result import LeagueMatchResult

from app.services.league_engine import (
    ALL_LEAGUES,
    build_season_name,
    calculate_qualification_score,
    get_deadline_for_matchday,
    get_league_cadence,
    get_league_capacity,
    get_league_config,
    get_league_difficulty,
    get_league_matchday_offsets,
    get_league_matchdays,
    get_league_question_count,
    get_next_month_start,
    get_next_quarter_start,
    is_player_eligible_for_league,
)


def create_next_season_for_league(db: Session, league_name: str) -> LeagueSeason:
    cadence = get_league_cadence(league_name)

    if cadence == "quarterly":
        starts_at = get_next_quarter_start()
        ends_at = starts_at + timedelta(days=89)
    else:
        starts_at = get_next_month_start()
        if starts_at.month == 12:
            next_month = datetime(starts_at.year + 1, 1, 1)
        else:
            if starts_at.month == 12:
                next_month = datetime(starts_at.year + 1, 1, 1)
            else:
                year = starts_at.year
                month = starts_at.month + 1
                if month == 13:
                    year += 1
                    month = 1
                next_month = datetime(year, month, 1)
        ends_at = next_month - timedelta(seconds=1)

    season_name = build_season_name(league_name, starts_at)

    existing = db.query(LeagueSeason).filter(
        LeagueSeason.season_name == season_name
    ).first()

    if existing:
        return existing

    season = LeagueSeason(
        league_name=league_name,
        season_name=season_name,
        cadence=cadence,
        difficulty=get_league_difficulty(league_name),
        question_count=get_league_question_count(league_name),
        capacity=get_league_capacity(league_name),
        total_matchdays=get_league_matchdays(league_name),
        starts_at=starts_at,
        ends_at=ends_at,
        registration_opens_at=starts_at - timedelta(days=3),
        registration_closes_at=starts_at - timedelta(days=1),
        status="upcoming",
    )

    db.add(season)
    db.commit()
    db.refresh(season)

    return season


def ensure_upcoming_seasons(db: Session) -> list[LeagueSeason]:
    seasons = []
    for league_name in ALL_LEAGUES:
        seasons.append(create_next_season_for_league(db, league_name))
    return seasons


def get_player_activity_score(db: Session, player_id: int) -> int:
    standard_sessions = 0
    try:
        from app.models.quiz_session import QuizSession
        standard_sessions = db.query(QuizSession).filter(
            QuizSession.player_id == player_id
        ).count()
    except Exception:
        standard_sessions = 0

    survival_runs = db.query(SurvivalRun).filter(
        SurvivalRun.player_id == player_id,
        SurvivalRun.status == "completed"
    ).count()

    pvp_matches = 0
    try:
        from app.models.pvp_match import PvPMatch
        pvp_matches = db.query(PvPMatch).filter(
            ((PvPMatch.challenger_id == player_id) | (PvPMatch.opponent_id == player_id)),
            PvPMatch.status == "completed"
        ).count()
    except Exception:
        pvp_matches = 0

    return (standard_sessions * 10) + (survival_runs * 15) + (pvp_matches * 20)


def get_player_survival_best_streak(db: Session, player_id: int) -> int:
    row = db.query(SurvivalRun).filter(
        SurvivalRun.player_id == player_id
    ).order_by(SurvivalRun.best_streak.desc()).first()

    if not row:
        return 0

    return row.best_streak or 0


def qualify_players_for_season(db: Session, season_id: int) -> list[LeagueMembership]:
    season = db.query(LeagueSeason).filter(LeagueSeason.id == season_id).first()

    if not season:
        raise ValueError("Season not found")

    players = db.query(Player).all()
    qualified_rows = []

    for player in players:
        if not is_player_eligible_for_league(
            season.league_name,
            player.total_xp,
            player.level
        ):
            continue

        survival_best_streak = get_player_survival_best_streak(db, player.id)
        activity_score = get_player_activity_score(db, player.id)

        qualification_score = calculate_qualification_score(
            total_xp=player.total_xp,
            level=player.level,
            survival_best_streak=survival_best_streak,
            activity_score=activity_score,
            prior_league_bonus=0,
        )

        existing = db.query(LeagueMembership).filter(
            LeagueMembership.season_id == season.id,
            LeagueMembership.player_id == player.id
        ).first()

        if existing:
            existing.qualification_score = qualification_score
            existing.qualified = True
            qualified_rows.append(existing)
            continue

        membership = LeagueMembership(
            season_id=season.id,
            player_id=player.id,
            qualified=True,
            confirmed=False,
            auto_filled=False,
            qualification_score=qualification_score,
        )
        db.add(membership)
        qualified_rows.append(membership)

    db.commit()

    rows = db.query(LeagueMembership).filter(
        LeagueMembership.season_id == season.id,
        LeagueMembership.qualified == True
    ).order_by(LeagueMembership.qualification_score.desc()).all()

    return rows


def auto_fill_season_slots(db: Session, season_id: int) -> list[LeagueMembership]:
    season = db.query(LeagueSeason).filter(LeagueSeason.id == season_id).first()

    if not season:
        raise ValueError("Season not found")

    memberships = db.query(LeagueMembership).filter(
        LeagueMembership.season_id == season.id,
        LeagueMembership.qualified == True
    ).order_by(LeagueMembership.qualification_score.desc()).all()

    filled = []
    for index, membership in enumerate(memberships):
        if index >= season.capacity:
            break

        membership.confirmed = True
        membership.auto_filled = True
        filled.append(membership)

    db.commit()
    return filled


def generate_fixtures_for_season(db: Session, season_id: int) -> list[LeagueFixture]:
    season = db.query(LeagueSeason).filter(LeagueSeason.id == season_id).first()

    if not season:
        raise ValueError("Season not found")

    if season.fixtures_generated:
        return db.query(LeagueFixture).filter(
            LeagueFixture.season_id == season.id
        ).all()

    memberships = db.query(LeagueMembership).filter(
        LeagueMembership.season_id == season.id,
        LeagueMembership.confirmed == True
    ).order_by(LeagueMembership.qualification_score.desc()).all()

    player_ids = [m.player_id for m in memberships]

    if len(player_ids) < 2:
        raise ValueError("Not enough confirmed players to generate fixtures")

    offsets = get_league_matchday_offsets(season.league_name)
    max_matchdays = min(len(offsets), season.total_matchdays)

    fixtures = []

    # simple rotating pairings for MVP
    for matchday in range(1, max_matchdays + 1):
        scheduled_for = season.starts_at + timedelta(days=offsets[matchday - 1])
        deadline_at = get_deadline_for_matchday(scheduled_for)
        refresh_at = deadline_at + timedelta(seconds=1)

        rotated = player_ids[matchday - 1:] + player_ids[:matchday - 1]

        pairs = []
        for i in range(0, len(rotated) - 1, 2):
            pairs.append((rotated[i], rotated[i + 1]))

        for player_a_id, player_b_id in pairs:
            fixture = LeagueFixture(
                season_id=season.id,
                matchday=matchday,
                player_a_id=player_a_id,
                player_b_id=player_b_id,
                scheduled_for=scheduled_for,
                deadline_at=deadline_at,
                question_count=season.question_count,
                difficulty=season.difficulty,
                scope="General Bible",
                table_refresh_due_at=refresh_at,
                status="scheduled",
            )
            db.add(fixture)
            fixtures.append(fixture)

    season.fixtures_generated = True
    db.commit()

    return fixtures


def update_membership_stats(
    membership: LeagueMembership,
    correct_answers: int,
    total_questions: int,
    points_awarded: int,
    missed_deadline: bool = False,
):
    membership.played += 1
    membership.points += points_awarded
    membership.total_correct_answers += correct_answers
    membership.total_questions_seen += total_questions

    if membership.total_questions_seen > 0:
        membership.accuracy_pct = round(
            (membership.total_correct_answers / membership.total_questions_seen) * 100.0,
            2
        )

    if points_awarded == 3:
        membership.wins += 1
    elif points_awarded in [1, 2]:
        membership.draws += 1
    else:
        membership.losses += 1

    if missed_deadline:
        membership.missed_matches += 1


def recalculate_season_positions(db: Session, season_id: int):
    memberships = db.query(LeagueMembership).filter(
        LeagueMembership.season_id == season_id,
        LeagueMembership.confirmed == True
    ).all()

    sorted_rows = sorted(
        memberships,
        key=lambda m: (
            -(m.points or 0),
            -(m.total_correct_answers or 0),
            -(m.accuracy_pct or 0.0),
            (m.missed_matches or 0),
        )
    )

    for idx, row in enumerate(sorted_rows, start=1):
        row.provisional_position = idx
        row.official_position = idx

    db.commit()