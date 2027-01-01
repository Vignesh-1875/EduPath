from typing import Any, Dict, List, TypedDict


class LearningPlanState(TypedDict, total=False):
    user_id: str
    profile: Dict[str, Any]
    analyzed_profile: Dict[str, Any]
    skill_gaps: Dict[str, Any]
    plan: Dict[str, Any]
    practice: List[Dict[str, Any]]
    saved_plan: Dict[str, Any]


class ProgressState(TypedDict, total=False):
    user_id: str
    assessment: Dict[str, Any]
    profile: Dict[str, Any]
    roadmap: Dict[str, Any]
    decision: str
    analysis: Dict[str, Any]
    updated_roadmap: Dict[str, Any]
