DIFFICULTY_MAP = {
    "easy": {
        "key": "easy",
        "display_name": "Starter",
        "xp_multiplier": 1.0,
    },
    "medium": {
        "key": "medium",
        "display_name": "Explorer",
        "xp_multiplier": 1.25,
    },
    "hard": {
        "key": "hard",
        "display_name": "Scholar",
        "xp_multiplier": 1.6,
    },
    "very_hard": {
        "key": "very_hard",
        "display_name": "Oracle",
        "xp_multiplier": 2.1,
    },
}

DISPLAY_TO_KEY = {
    "starter": "easy",
    "explorer": "medium",
    "scholar": "hard",
    "oracle": "very_hard",
}

def normalize_difficulty(value: str) -> str:
    if not value:
        return "easy"

    lower = value.strip().lower()

    if lower in DIFFICULTY_MAP:
        return lower

    if lower in DISPLAY_TO_KEY:
        return DISPLAY_TO_KEY[lower]

    return "easy"


def get_difficulty_meta(value: str) -> dict:
    key = normalize_difficulty(value)
    return DIFFICULTY_MAP[key]