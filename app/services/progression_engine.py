def get_xp_for_attempt(difficulty: str, is_correct: bool) -> int:
    if not is_correct:
        return 0

    difficulty = difficulty.lower().strip()

    if difficulty == "easy":
        return 10
    elif difficulty == "medium":
        return 20
    elif difficulty == "hard":
        return 40
    elif difficulty == "very_hard":
        return 60
    else:
        return 0


def get_total_xp_required_for_level(level: int) -> int:
    """
    Total cumulative XP required to reach a given level.

    Level 1 starts at 0 XP.
    Level progression becomes gradually harder as level increases.
    """

    if level <= 1:
        return 0

    total_xp = 0

    for lv in range(2, level + 1):
        xp_for_this_level = 50 + ((lv - 2) * 25)
        total_xp += xp_for_this_level

    return total_xp


def get_level_from_xp(total_xp: int) -> int:
    """
    Converts total XP into player level.

    Example curve:
    Level 1 -> 0 XP
    Level 2 -> 50 XP
    Level 3 -> 125 XP
    Level 4 -> 225 XP
    Level 5 -> 350 XP
    Level 6 -> 500 XP
    ...
    """

    if total_xp <= 0:
        return 1

    level = 1

    while True:
        next_level = level + 1
        required_xp = get_total_xp_required_for_level(next_level)

        if total_xp < required_xp:
            return level

        level = next_level


def get_level_progress(total_xp: int) -> dict:
    """
    Returns useful level progress data for UI.

    Example:
    {
        "level": 7,
        "current_level_xp_floor": 675,
        "next_level_xp_target": 875,
        "xp_into_current_level": 40,
        "xp_needed_for_next_level": 160
    }
    """

    level = get_level_from_xp(total_xp)
    current_floor = get_total_xp_required_for_level(level)
    next_target = get_total_xp_required_for_level(level + 1)

    return {
        "level": level,
        "current_level_xp_floor": current_floor,
        "next_level_xp_target": next_target,
        "xp_into_current_level": total_xp - current_floor,
        "xp_needed_for_next_level": next_target - total_xp,
    }