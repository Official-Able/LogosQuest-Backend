from datetime import datetime


LEAGUE_CONFIG = {
    "Bronze League": {
        "difficulty": "easy",
        "question_count": 15,
        "capacity": 20,
        "cadence": "monthly",
        "matchdays": 10,
        "min_level": 1,
        "min_xp": 0,
    },
    "Silver League": {
        "difficulty": "medium",
        "question_count": 15,
        "capacity": 20,
        "cadence": "monthly",
        "matchdays": 10,
        "min_level": 2,
        "min_xp": 100,
    },
    "Gold League": {
        "difficulty": "medium",
        "question_count": 15,
        "capacity": 20,
        "cadence": "monthly",
        "matchdays": 10,
        "min_level": 3,
        "min_xp": 250,
    },
    "Sapphire League": {
        "difficulty": "medium",
        "question_count": 15,
        "capacity": 20,
        "cadence": "monthly",
        "matchdays": 10,
        "min_level": 4,
        "min_xp": 450,
    },
    "Emerald League": {
        "difficulty": "hard",
        "question_count": 15,
        "capacity": 20,
        "cadence": "monthly",
        "matchdays": 10,
        "min_level": 5,
        "min_xp": 700,
    },
    "Ruby League": {
        "difficulty": "hard",
        "question_count": 15,
        "capacity": 20,
        "cadence": "monthly",
        "matchdays": 10,
        "min_level": 6,
        "min_xp": 1100,
    },
    "Diamond League": {
        "difficulty": "hard",
        "question_count": 15,
        "capacity": 20,
        "cadence": "monthly",
        "matchdays": 10,
        "min_level": 7,
        "min_xp": 1600,
    },
    "Bible Champions League (BCL)": {
        "difficulty": "very_hard",
        "question_count": 20,
        "capacity": 16,
        "cadence": "quarterly",
        "matchdays": 14,
        "min_level": 10,
        "min_xp": 3000,
    },
}


STANDARD_LEAGUES = [
    "Bronze League",
    "Silver League",
    "Gold League",
    "Sapphire League",
    "Emerald League",
    "Ruby League",
    "Diamond League",
]

ALL_LEAGUES = STANDARD_LEAGUES + ["Bible Champions League (BCL)"]


def calculate_league(total_xp: int, level: int) -> str:
    score = total_xp + (level * 100)

    if score < 500:
        return "Bronze League"
    if score < 1500:
        return "Silver League"
    if score < 3500:
        return "Gold League"
    if score < 7000:
        return "Sapphire League"
    if score < 12000:
        return "Emerald League"
    if score < 18000:
        return "Ruby League"
    if score < 26000:
        return "Diamond League"

    return "Bible Champions League (BCL)"


def get_league_config(league_name: str) -> dict:
    if league_name not in LEAGUE_CONFIG:
        raise ValueError(f"Unknown league: {league_name}")
    return LEAGUE_CONFIG[league_name]


def get_league_question_count(league_name: str) -> int:
    return get_league_config(league_name)["question_count"]


def get_league_difficulty(league_name: str) -> str:
    return get_league_config(league_name)["difficulty"]


def get_league_capacity(league_name: str) -> int:
    return get_league_config(league_name)["capacity"]


def get_league_cadence(league_name: str) -> str:
    return get_league_config(league_name)["cadence"]


def get_league_matchdays(league_name: str) -> int:
    return get_league_config(league_name)["matchdays"]


def is_player_eligible_for_league(
    league_name: str,
    total_xp: int,
    level: int
) -> bool:
    config = get_league_config(league_name)
    return level >= config["min_level"] and total_xp >= config["min_xp"]


def calculate_qualification_score(
    total_xp: int,
    level: int,
    survival_best_streak: int = 0,
    activity_score: int = 0,
    prior_league_bonus: int = 0,
) -> int:
    return (
        total_xp
        + (level * 100)
        + (survival_best_streak * 10)
        + activity_score
        + prior_league_bonus
    )


def get_points_for_score(correct_answers: int, total_questions: int) -> int:
    if total_questions == 20:
        if correct_answers >= 17:
            return 3
        if correct_answers >= 13:
            return 2
        if correct_answers >= 8:
            return 1
        return 0

    if correct_answers >= 13:
        return 3
    if correct_answers >= 10:
        return 2
    if correct_answers >= 6:
        return 1
    return 0


def get_result_label_from_points(points: int) -> str:
    if points == 3:
        return "win"
    if points == 2:
        return "strong_draw"
    if points == 1:
        return "draw"
    return "loss"


def get_monthly_matchday_offsets() -> list[int]:
    return [2, 4, 6, 8, 10, 12, 14, 18, 22, 26]


def get_quarterly_matchday_offsets() -> list[int]:
    return [5, 12, 19, 26, 33, 40, 47, 54, 61, 68, 75, 82, 89, 96]


def get_league_matchday_offsets(league_name: str) -> list[int]:
    cadence = get_league_cadence(league_name)
    if cadence == "quarterly":
        return get_quarterly_matchday_offsets()
    return get_monthly_matchday_offsets()


def get_deadline_for_matchday(match_date: datetime) -> datetime:
    return match_date.replace(hour=23, minute=59, second=59, microsecond=0)


def get_next_month_start(reference: datetime | None = None) -> datetime:
    reference = reference or datetime.utcnow()

    if reference.month == 12:
        return datetime(reference.year + 1, 1, 1)

    return datetime(reference.year, reference.month + 1, 1)


def get_next_quarter_start(reference: datetime | None = None) -> datetime:
    reference = reference or datetime.utcnow()

    current_quarter = ((reference.month - 1) // 3) + 1
    next_quarter = current_quarter + 1

    if next_quarter == 5:
        return datetime(reference.year + 1, 1, 1)

    next_start_month = ((next_quarter - 1) * 3) + 1
    return datetime(reference.year, next_start_month, 1)


def build_season_name(league_name: str, season_start: datetime) -> str:
    if league_name == "Bible Champions League (BCL)":
        quarter = ((season_start.month - 1) // 3) + 1
        return f"{league_name} {season_start.year} Q{quarter}"

    return f"{league_name} {season_start.strftime('%B %Y')}"