from typing import Dict, List


def analyze_progress(assessment: Dict) -> Dict:
    score = float(assessment.get("score_percent") or 0)
    if score < 50:
        decision = "remedial"
    elif score <= 80:
        decision = "practice"
    else:
        decision = "advance"
    return {
        "decision": decision,
        "score_percent": score,
        "weak_concepts": assessment.get("weak_concepts", []),
    }


def create_adaptive_tasks(analysis: Dict, existing_tasks: List[dict]) -> List[dict]:
    from uuid import uuid4
    from datetime import datetime, timezone

    completed = [task for task in existing_tasks if task.get("completion_status") == "completed"]
    pending = [task for task in existing_tasks if task.get("completion_status") != "completed"]
    if analysis["decision"] == "advance":
        for task in pending:
            task["week"] = int(task.get("week", 1)) + 1
        return completed + pending
    if analysis["decision"] == "practice":
        return completed + pending

    remedial = []
    for index, concept in enumerate(analysis["weak_concepts"] or ["assessment fundamentals"]):
        remedial.append({
            "id": str(uuid4()),
            "title": "Review and practice " + concept,
            "description": "Revisit the concept, work through an example, and explain the result before continuing.",
            "skill_category": concept,
            "difficulty": "beginner",
            "estimated_duration_hours": 1.5,
            "resource_links": [],
            "completion_status": "pending",
            "week": 1,
            "day": index + 1,
            "objective": "Address the weak concept identified by assessment evidence.",
            "practice_exercise": "Solve one related exercise and compare your work against the evaluation criteria.",
            "mini_project": None,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    return completed + remedial + pending
