from typing import Dict


def analyze_profile(profile: Dict) -> Dict:
    """Normalize learner inputs before they influence downstream agent nodes."""
    result = dict(profile)
    result["current_skills"] = list(dict.fromkeys(
        " ".join(skill.strip().split()) for skill in profile.get("current_skills", []) if skill.strip()
    ))
    result["learning_goals"] = list(dict.fromkeys(profile.get("learning_goals", [])))
    result["study_hours_per_day"] = float(profile.get("study_hours_per_day", 1))
    result["learning_context"] = {
        "experience_level": profile.get("experience_level", "beginner"),
        "preferred_learning_style": profile.get("preferred_learning_style", "hands-on"),
        "education_background": profile.get("education_background", ""),
    }
    return result
