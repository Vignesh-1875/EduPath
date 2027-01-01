from fastapi import HTTPException, status

from app.agents.graph import progress_graph
from app.agents.practice_agent import generate_practice
from app.database.mongodb import find_one, find_many, insert_one, update_one


async def generate_assessment(user_id: str, categories: list, question_count: int, roadmap_id: str = None) -> dict:
    if roadmap_id:
        roadmap = await find_one("learning_plans", {"_id": roadmap_id, "user_id": user_id})
        if not roadmap:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found")
    profile = await find_one("learner_profiles", {"user_id": user_id})
    if not categories:
        categories = (profile or {}).get("current_skills", [])[:3] or ["python"]
    questions = generate_practice(categories, question_count)
    record = await insert_one("assessments", {
        "user_id": user_id,
        "roadmap_id": roadmap_id,
        "questions": questions,
        "answers": {},
        "score_percent": None,
        "weak_concepts": [],
    })
    return _public_assessment(record)


def _public_assessment(record: dict) -> dict:
    questions = []
    for question in record.get("questions", []):
        questions.append({key: question.get(key) for key in (
            "id", "prompt", "question_type", "options", "skill_category", "difficulty", "evaluation_criteria"
        )})
    return {
        "id": record["_id"],
        "questions": questions,
        "score_percent": record.get("score_percent"),
        "weak_concepts": record.get("weak_concepts", []),
    }


def _answer_is_correct(answer: str, expected: str) -> bool:
    normalized_answer = " ".join(answer.casefold().split())
    normalized_expected = " ".join(expected.casefold().split())
    if normalized_answer == normalized_expected:
        return True
    answer_terms = {word.strip(".,!?;:()") for word in normalized_answer.split() if len(word) > 3}
    expected_terms = {word.strip(".,!?;:()") for word in normalized_expected.split() if len(word) > 3}
    return bool(expected_terms) and len(answer_terms & expected_terms) / len(expected_terms) >= 0.6


async def submit_assessment(user_id: str, assessment_id: str, answers: dict) -> dict:
    record = await find_one("assessments", {"_id": assessment_id, "user_id": user_id})
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found")
    if record.get("score_percent") is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Assessment has already been submitted")
    questions = record.get("questions", [])
    question_ids = {question["id"] for question in questions}
    if set(answers) - question_ids:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Answer contains an unknown question ID")
    weak = []
    correct = 0
    for question in questions:
        answer = answers.get(question["id"], "").strip()
        expected = question.get("expected_answer")
        is_correct = bool(answer) and bool(expected) and _answer_is_correct(answer, expected)
        if is_correct:
            correct += 1
        else:
            weak.append(question["skill_category"])
    score = round((correct / len(questions)) * 100, 2) if questions else 0
    await update_one("assessments", {"_id": assessment_id, "user_id": user_id}, {
        "answers": answers,
        "score_percent": score,
        "weak_concepts": list(dict.fromkeys(weak)),
    })
    assessment = dict(record)
    assessment.update({"score_percent": score, "weak_concepts": list(dict.fromkeys(weak))})
    roadmap = None
    if record.get("roadmap_id"):
        roadmap = await find_one("learning_plans", {
            "_id": record["roadmap_id"], "user_id": user_id,
        })
    else:
        roadmaps = await find_many("learning_plans", {"user_id": user_id, "status": "active"},
                                   sort="-created_at", limit=1)
        roadmap = roadmaps[0] if roadmaps else None
    if roadmap:
        profile = await find_one("learner_profiles", {"user_id": user_id}) or {}
        result = await progress_graph.ainvoke({
            "user_id": user_id,
            "assessment": assessment,
            "profile": profile,
            "roadmap": roadmap,
        })
        roadmap = result["updated_roadmap"]
    await insert_one("progress_records", {
        "user_id": user_id,
        "event_type": "assessment_submitted",
        "assessment_id": assessment_id,
        "score_percent": score,
        "weak_concepts": assessment["weak_concepts"],
        "adaptive_decision": ("remedial" if score < 50 else "practice" if score <= 80 else "advance"),
    })
    return {"assessment": _public_assessment(assessment), "updated_roadmap": roadmap}


async def assessment_history(user_id: str) -> list:
    records = await find_many("assessments", {"user_id": user_id}, sort="-created_at")
    return [_public_assessment(record) for record in records]
