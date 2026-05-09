from datetime import datetime
from sqlalchemy.orm import Session

from app.models.league_season import LeagueSeason
from app.models.league_fixture import LeagueFixture
from app.models.league_match_result import LeagueMatchResult
from app.models.league_membership import LeagueMembership
from app.services.league_scheduler import recalculate_season_positions, update_membership_stats
from app.services.league_engine import get_points_for_score


def close_expired_fixtures(db: Session) -> list[int]:
    now = datetime.utcnow()

    fixtures = db.query(LeagueFixture).filter(
        LeagueFixture.deadline_at < now,
        LeagueFixture.status.in_(["scheduled", "live"])
    ).all()

    closed_fixture_ids = []

    for fixture in fixtures:
        fixture.status = "closed"
        closed_fixture_ids.append(fixture.id)

    db.commit()
    return closed_fixture_ids


def apply_missed_fixture_penalties(db: Session, season_id: int | None = None) -> list[int]:
    now = datetime.utcnow()

    query = db.query(LeagueFixture).filter(
        LeagueFixture.deadline_at < now,
        LeagueFixture.result_processed == False
    )

    if season_id is not None:
        query = query.filter(LeagueFixture.season_id == season_id)

    fixtures = query.all()
    processed = []

    for fixture in fixtures:
        for player_id in [fixture.player_a_id, fixture.player_b_id]:
            existing = db.query(LeagueMatchResult).filter(
                LeagueMatchResult.fixture_id == fixture.id,
                LeagueMatchResult.player_id == player_id
            ).first()

            if existing:
                continue

            missed_result = LeagueMatchResult(
                fixture_id=fixture.id,
                season_id=fixture.season_id,
                player_id=player_id,
                correct_answers=0,
                total_questions=fixture.question_count,
                points_awarded=0,
                result_label="loss",
                submitted=False,
                submitted_at=None,
                missed_deadline=True,
                officialized=True,
            )
            db.add(missed_result)

            membership = db.query(LeagueMembership).filter(
                LeagueMembership.season_id == fixture.season_id,
                LeagueMembership.player_id == player_id
            ).first()

            if membership:
                update_membership_stats(
                    membership=membership,
                    correct_answers=0,
                    total_questions=fixture.question_count,
                    points_awarded=0,
                    missed_deadline=True,
                )
                membership.missed_matches += 1

        fixture.result_processed = True
        fixture.status = "processed"
        processed.append(fixture.id)

    db.commit()
    return processed


def officialize_submitted_results(db: Session, season_id: int | None = None) -> int:
    query = db.query(LeagueMatchResult).filter(
        LeagueMatchResult.officialized == False
    )

    if season_id is not None:
        query = query.filter(LeagueMatchResult.season_id == season_id)

    results = query.all()
    count = 0

    for result in results:
        result.officialized = True
        count += 1

    db.commit()
    return count


def refresh_due_tables(db: Session) -> list[int]:
    now = datetime.utcnow()

    season_ids = set()

    fixtures = db.query(LeagueFixture).filter(
        LeagueFixture.table_refresh_due_at <= now
    ).all()

    for fixture in fixtures:
        season_ids.add(fixture.season_id)

    refreshed = []
    for season_id in season_ids:
        recalculate_season_positions(db, season_id)
        refreshed.append(season_id)

    return refreshed


def finalize_completed_seasons(db: Session) -> list[int]:
    now = datetime.utcnow()

    seasons = db.query(LeagueSeason).filter(
        LeagueSeason.status.in_(["upcoming", "active"])
    ).all()

    completed_ids = []

    for season in seasons:
        if season.starts_at <= now and season.status == "upcoming":
            season.status = "active"

        if season.ends_at <= now:
            season.status = "completed"
            season.table_locked = True
            completed_ids.append(season.id)

    db.commit()
    return completed_ids


def run_league_daily_refresh(db: Session) -> dict:
    closed_fixtures = close_expired_fixtures(db)
    penalized_fixtures = apply_missed_fixture_penalties(db)
    officialized_count = officialize_submitted_results(db)
    refreshed_seasons = refresh_due_tables(db)
    completed_seasons = finalize_completed_seasons(db)

    return {
        "closed_fixture_ids": closed_fixtures,
        "penalized_fixture_ids": penalized_fixtures,
        "officialized_results_count": officialized_count,
        "refreshed_season_ids": refreshed_seasons,
        "completed_season_ids": completed_seasons,
    }