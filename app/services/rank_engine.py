def get_rank_title(level: int, total_xp: int, total_sessions: int) -> str:
    ranks = [
        "Seeker",
        "Listener",
        "Disciple",
        "Follower",
        "Learner",
        "Pathfinder",
        "Pilgrim",
        "Messenger",
        "Witness",
        "Believer",
        "Student of the Word",
        "Scripture Reader",
        "Scroll Keeper",
        "Verse Guardian",
        "Covenant Reader",
        "Theologian",
        "Interpreter",
        "Scripture Analyst",
        "Wisdom Bearer",
        "Faith Scholar",
        "Scripture Scholar",
        "Knowledge Steward",
        "Word Defender",
        "Wisdom Scholar",
        "Faith Architect",
        "Oracle Initiate",
        "Wisdom Oracle",
        "Scripture Oracle",
        "Covenant Oracle",
        "Divine Oracle",
        "Scribe of Truth",
        "Keeper of the Covenant",
        "Pillar of Wisdom",
        "Defender of the Word",
        "Herald of Truth",
        "Elder of Knowledge",
        "Shepherd of Wisdom",
        "Apostle of Insight",
        "Guardian of Scripture",
        "Faith Commander",
        "High Scholar",
        "Grand Scribe",
        "Supreme Oracle",
        "Covenant Master",
        "Scripture Sovereign",
        "Throne Bearer",
        "Crowned Oracle",
        "Divine Scholar",
        "Logos Master",
        "Logos Champion"
    ]

    progression_score = level + (total_xp // 100) + (total_sessions // 5)

    index = max(0, min(len(ranks) - 1, progression_score - 1))
    return ranks[index]


def evaluate_badges(total_sessions: int, total_correct_answers: int, total_xp: int) -> list[dict]:
    badges = []

    if total_sessions >= 1:
        badges.append({
            "code": "first_steps",
            "name": "First Steps",
            "description": "Completed your first LogosQuest session."
        })

    if total_sessions >= 5:
        badges.append({
            "code": "steady_student",
            "name": "Steady Student",
            "description": "Completed 5 sessions."
        })

    if total_sessions >= 10:
        badges.append({
            "code": "faithful_learner",
            "name": "Faithful Learner",
            "description": "Completed 10 sessions."
        })

    if total_correct_answers >= 25:
        badges.append({
            "code": "truth_seeker",
            "name": "Truth Seeker",
            "description": "Answered 25 questions correctly."
        })

    if total_correct_answers >= 100:
        badges.append({
            "code": "word_keeper",
            "name": "Word Keeper",
            "description": "Answered 100 questions correctly."
        })

    if total_xp >= 100:
        badges.append({
            "code": "xp_100",
            "name": "Centurion",
            "description": "Reached 100 XP."
        })

    if total_xp >= 500:
        badges.append({
            "code": "xp_500",
            "name": "Covenant Climber",
            "description": "Reached 500 XP."
        })

    return badges