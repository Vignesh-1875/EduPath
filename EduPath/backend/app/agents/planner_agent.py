from math import ceil
from typing import Dict, List, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from app.agents.skill_gap_agent import ROLE_SKILL_RUBRIC
from app.models.learning_plan import LearningTask, ResourceLink
from app.services.ai_service import generate_structured

TRUSTED_RESOURCES = {
    "python": [("Python Tutorial", "https://docs.python.org/3/tutorial/")],
    "sql": [("PostgreSQL Tutorial", "https://www.postgresql.org/docs/current/tutorial.html")],
    "rest api design": [("FastAPI Tutorial", "https://fastapi.tiangolo.com/tutorial/")],
    "database design": [("PostgreSQL Documentation", "https://www.postgresql.org/docs/current/")],
    "git": [("Pro Git Book", "https://git-scm.com/book/en/v2")],
    "testing": [("pytest Documentation", "https://docs.pytest.org/en/stable/")],
    "machine learning": [("scikit-learn User Guide", "https://scikit-learn.org/stable/user_guide.html")],
    "linear algebra": [("Khan Academy Linear Algebra", "https://www.khanacademy.org/math/linear-algebra")],
    "statistics": [("OpenIntro Statistics", "https://www.openintro.org/book/os/")],
    "data visualization": [("Matplotlib Tutorials", "https://matplotlib.org/stable/tutorials/")],
    "javascript": [("MDN JavaScript Guide", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide")],
    "react": [("React Learn", "https://react.dev/learn")],
    "html": [("MDN HTML", "https://developer.mozilla.org/en-US/docs/Web/HTML")],
    "css": [("MDN CSS", "https://developer.mozilla.org/en-US/docs/Web/CSS")],
    "accessibility": [("W3C WAI Tutorials", "https://www.w3.org/WAI/tutorials/")],
    "programming fundamentals": [("CS50x", "https://cs50.harvard.edu/x/")],
    "data structures": [("Open Data Structures", "https://opendatastructures.org/")],
    "algorithms": [("Open Data Structures", "https://opendatastructures.org/")],
    "model deployment": [("FastAPI Tutorial", "https://fastapi.tiangolo.com/tutorial/")],
}


class TaskDraft(BaseModel):
    title: str
    description: str
    skill_category: str
    difficulty: Literal["beginner", "intermediate", "advanced"]
    estimated_duration_hours: float = Field(gt=0, le=40)
    objective: str
    practice_exercise: str
    mini_project: Optional[str] = None


class PlannerDraft(BaseModel):
    tasks: List[TaskDraft]


def _fallback_drafts(profile: Dict, gaps: Dict) -> List[TaskDraft]:
    if not gaps.get("rubric_supported"):
        career = profile.get("target_career", "your target career")
        return [TaskDraft(
            title="Explore the " + career + " learning path",
            description="Research responsibilities for this career and validate which skills matter for your target roles before committing to a skills roadmap.",
            skill_category="career exploration",
            difficulty="beginner",
            estimated_duration_hours=2,
            objective="Identify role expectations from trustworthy sources rather than assume a universal skill list.",
            practice_exercise="Compare two role descriptions and record the recurring responsibilities and skills.",
            mini_project="Create a short career research brief and use it to refine your learning goals.",
        )]
    skills = gaps["recommended_learning_order"] or gaps["existing_skills"][:3] or ["programming fundamentals"]
    tasks = []
    for skill in skills:
        tasks.append(TaskDraft(
            title="Build foundations in " + skill,
            description="Study the core concepts, then explain the key ideas in your own words.",
            skill_category=skill,
            difficulty="beginner" if profile.get("experience_level", "").lower() in ("beginner", "novice") else "intermediate",
            estimated_duration_hours=4,
            objective="Demonstrate the core concepts of " + skill + " through a small, testable outcome.",
            practice_exercise="Complete a focused exercise using " + skill + " and record your reasoning.",
            mini_project="Create a small portfolio artifact that demonstrates " + skill + ".",
        ))
    return tasks


async def create_learning_plan(profile: Dict, gaps: Dict) -> Dict:
    required = ROLE_SKILL_RUBRIC.get(profile.get("target_career", "").casefold(), [])
    prompt = (
        "Create a practical study plan as JSON with shape {\"tasks\":[{\"title\":str,"
        "\"description\":str,\"skill_category\":str,\"difficulty\":\"beginner|intermediate|advanced\","
        "\"estimated_duration_hours\":number,\"objective\":str,\"practice_exercise\":str,"
        "\"mini_project\":str|null}]}. Only use these rubric skill categories: "
        + ", ".join(required) + ". Learner context: "
        + str({key: profile.get(key) for key in ("experience_level", "learning_goals", "study_hours_per_day", "preferred_learning_style")})
        + ". Missing skills: " + str(gaps["recommended_learning_order"])
        + ". Create one task per missing skill (or one consolidation task if none)."
    )
    generated = await generate_structured(prompt, PlannerDraft)
    if generated and gaps.get("rubric_supported"):
        allowed = {skill.casefold() for skill in required}
        drafts = [task for task in generated.tasks if task.skill_category.casefold() in allowed]
    else:
        drafts = []
    if not drafts:
        drafts = _fallback_drafts(profile, gaps)

    daily_hours = max(float(profile.get("study_hours_per_day", 1)), 0.25)
    tasks: List[dict] = []
    for index, draft in enumerate(drafts):
        category = draft.skill_category.casefold()
        resources = [ResourceLink(title=title, url=url).model_dump()
                     for title, url in TRUSTED_RESOURCES.get(category, [])]
        tasks.append(LearningTask(
            id=str(uuid4()),
            title=draft.title,
            description=draft.description,
            skill_category=draft.skill_category,
            difficulty=draft.difficulty,
            estimated_duration_hours=draft.estimated_duration_hours,
            resource_links=resources,
            week=max(1, (index // 5) + 1),
            day=(index % 5) + 1,
            objective=draft.objective,
            practice_exercise=draft.practice_exercise,
            mini_project=draft.mini_project,
        ).model_dump())
    weeks = max(1, ceil(sum(task["estimated_duration_hours"] for task in tasks) / (daily_hours * 5)))
    weekly = []
    for week in range(1, int(weeks) + 1):
        week_tasks = [task for task in tasks if task["week"] == week]
        weekly.append({
            "week": week,
            "focus": ", ".join(dict.fromkeys(task["skill_category"] for task in week_tasks)),
            "task_ids": [task["id"] for task in week_tasks],
        })
    return {
        "target_career": profile.get("target_career", ""),
        "estimated_completion_weeks": int(weeks),
        "weekly_roadmap": weekly,
        "tasks": tasks,
        "status": "active",
        "generation_note": (
            "LLM-assisted and validated." if generated else
            "Career exploration plan: no curated skill rubric exists for this role, so role requirements were not inferred."
            if not gaps.get("rubric_supported") else
            "Generated using the curated role rubric and personalized fallback because no LLM output was available."
        ),
    }
