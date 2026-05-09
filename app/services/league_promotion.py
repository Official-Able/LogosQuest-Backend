from sqlalchemy.orm import Session
from app.models.league_membership import LeagueMembership
from app.models.league_season import LeagueSeason
from app.models.player import Player

LEAGUE_ORDER = [
    "Bronze League",
    "Silver League",
    "Gold League",
    "Sapphire League",
    "Emerald League",
    "Ruby League",
    "Diamond League",
    "Bible Champions League (BCL)"
]


PROMOTION_COUNT = 3
RELEGATION_COUNT = 3


def get_next_league(current_league: str):
    idx = LEAGUE_ORDER.index(current_league)
    if idx == len(LEAGUE_ORDER) - 1:
        return None
    return LEAGUE_ORDER[idx + 1]


def get_previous_league(current_league: str):
    idx = LEAGUE_ORDER.index(current_league)
    if idx == 0:
        return None
    return LEAGUE_ORDER[idx - 1]


def process_season_promotions(db: Session, season_id: int):

    season = db.query(LeagueSeason).filter(
        LeagueSeason.id == season_id
    ).first()

    if not season:
        raise ValueError("Season not found")

    memberships = db.query(LeagueMembership).filter(
        LeagueMembership.season_id == season_id,
        LeagueMembership.confirmed == True
    ).order_by(
        LeagueMembership.official_position.asc()
    ).all()

    league = season.league_name

    promoted = []
    relegated = []
    stayed = []

    total_players = len(memberships)

    for idx, row in enumerate(memberships):

        player = db.query(Player).filter(
            Player.id == row.player_id
        ).first()

        if not player:
            continue

        position = idx + 1

        if league == "Bible Champions League (BCL)":

            if position <= 4:
                stayed.append(player.id)
                continue

            if position >= total_players - 5:
                new_league = "Diamond League"
                player.league = new_league
                relegated.append(player.id)
                continue

            stayed.append(player.id)
            continue

        if position <= PROMOTION_COUNT:
            next_league = get_next_league(league)

            if next_league:
                player.league = next_league
                promoted.append(player.id)
            continue

        if position > total_players - RELEGATION_COUNT:
            previous_league = get_previous_league(league)

            if previous_league:
                player.league = previous_league
                relegated.append(player.id)
            continue

        stayed.append(player.id)

    db.commit()

    return {
        "season_id": season_id,
        "league": league,
        "promoted_players": promoted,
        "relegated_players": relegated,
        "stayed_players": stayed
    }