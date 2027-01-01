from typing import Dict

from langgraph.graph import END, StateGraph

from app.agents.mentor_agent import mentor_reply
from app.agents.planner_agent import create_learning_plan
from app.agents.practice_agent import generate_practice
from app.agents.profile_agent import analyze_profile
from app.agents.progress_agent import analyze_progress, create_adaptive_tasks
from app.agents.skill_gap_agent import analyze_skill_gaps
from app.agents.state import LearningPlanState, ProgressState
from app.database.mongodb import find_one, find_many, insert_one, update_by_id


async def _profile_node(state: LearningPlanState) -> dict:
    return {"analyzed_profile": analyze_profile(state["profile"])}


async def _skill_gap_node(state: LearningPlanState) -> dict:
    analysis = analyze_skill_gaps(state["analyzed_profile"])
    analysis["user_id"] = state["user_id"]
    await insert_one("skill_gap_analyses", analysis)
    return {"skill_gaps": analysis}


async def _planner_node(state: LearningPlanState) -> dict:
    return {"plan": await create_learning_plan(state["analyzed_profile"], state["skill_gaps"])}


async def _practice_node(state: LearningPlanState) -> dict:
    categories = state["skill_gaps"].get("recommended_learning_order", [])
    return {"practice": generate_practice(categories, min(5, max(1, len(categories))))}


async def _save_plan_node(state: LearningPlanState) -> dict:
    plan = dict(state["plan"])
    plan["user_id"] = state["user_id"]
    plan["practice_pack"] = state.get("practice", [])
    saved = await insert_one("learning_plans", plan)
    return {"saved_plan": saved}


def build_learning_graph():
    graph = StateGraph(LearningPlanState)
    graph.add_node("profile_analyzer", _profile_node)
    graph.add_node("skill_gap_analyzer", _skill_gap_node)
    graph.add_node("learning_planner", _planner_node)
    graph.add_node("practice_generator", _practice_node)
    graph.add_node("save_learning_plan", _save_plan_node)
    graph.set_entry_point("profile_analyzer")
    graph.add_edge("profile_analyzer", "skill_gap_analyzer")
    graph.add_edge("skill_gap_analyzer", "learning_planner")
    graph.add_edge("learning_planner", "practice_generator")
    graph.add_edge("practice_generator", "save_learning_plan")
    graph.add_edge("save_learning_plan", END)
    return graph.compile()


def _progress_analysis_node(state: ProgressState) -> dict:
    analysis = analyze_progress(state["assessment"])
    return {"analysis": analysis, "decision": analysis["decision"]}


def _route_progress(state: ProgressState) -> str:
    return state["decision"]


async def _remedial_planner_node(state: ProgressState) -> dict:
    roadmap = dict(state["roadmap"])
    tasks = create_adaptive_tasks(state["analysis"], roadmap.get("tasks", []))
    roadmap.update({
        "tasks": tasks,
        "generation_note": "Updated with remedial practice based on assessment results.",
    })
    return {"updated_roadmap": roadmap}


async def _practice_planner_node(state: ProgressState) -> dict:
    roadmap = dict(state["roadmap"])
    roadmap.update({
        "tasks": create_adaptive_tasks(state["analysis"], roadmap.get("tasks", [])),
        "generation_note": "Additional practice recommended based on assessment results.",
    })
    return {"updated_roadmap": roadmap}


async def _next_level_planner_node(state: ProgressState) -> dict:
    from uuid import uuid4

    roadmap = dict(state["roadmap"])
    tasks = create_adaptive_tasks(state["analysis"], roadmap.get("tasks", []))
    active_advanced = {
        task.get("skill_category")
        for task in tasks
        if task.get("difficulty") == "advanced" and task.get("completion_status") != "completed"
    }
    categories = list(dict.fromkeys(
        task.get("skill_category")
        for task in tasks
        if task.get("completion_status") == "completed" and task.get("skill_category")
    ))
    if not categories:
        categories = list(dict.fromkeys(
            question.get("skill_category")
            for question in state.get("assessment", {}).get("questions", [])
            if question.get("skill_category")
        ))
    categories = categories or ["next learning level"]
    next_week = max([int(task.get("week", 1)) for task in tasks] or [1]) + 1
    for index, category in enumerate(categories):
        if category in active_advanced:
            continue
        tasks.append({
            "id": str(uuid4()),
            "title": "Advanced practice: " + category,
            "description": "Apply the established skill to a more demanding real-world problem.",
            "skill_category": category,
            "difficulty": "advanced",
            "estimated_duration_hours": 3,
            "resource_links": [],
            "completion_status": "pending",
            "week": next_week,
            "day": (index % 5) + 1,
            "objective": "Demonstrate independent application at the next level.",
            "practice_exercise": "Complete a challenge and document the design decisions.",
            "mini_project": "Extend a previous project with production-quality validation and tests.",
        })
    roadmap.update({
        "tasks": tasks,
        "estimated_completion_weeks": max(roadmap.get("estimated_completion_weeks", 1), 1),
        "generation_note": "Advanced learning level unlocked after a score above 80%.",
    })
    return {"updated_roadmap": roadmap}


async def _save_updated_roadmap_node(state: ProgressState) -> dict:
    updated = dict(state["updated_roadmap"])
    user_id = state["user_id"]
    roadmap_id = str(updated.pop("_id"))
    await update_by_id("learning_plans", roadmap_id, user_id, updated)
    updated["_id"] = roadmap_id
    return {"updated_roadmap": updated}


def build_progress_graph():
    graph = StateGraph(ProgressState)
    graph.add_node("progress_analyzer", _progress_analysis_node)
    graph.add_node("remedial_planner", _remedial_planner_node)
    graph.add_node("practice_recommender", _practice_planner_node)
    graph.add_node("next_level_planner", _next_level_planner_node)
    graph.add_node("save_updated_roadmap", _save_updated_roadmap_node)
    graph.set_entry_point("progress_analyzer")
    graph.add_conditional_edges(
        "progress_analyzer",
        _route_progress,
        {
            "remedial": "remedial_planner",
            "practice": "practice_recommender",
            "advance": "next_level_planner",
        },
    )
    for node in ("remedial_planner", "practice_recommender", "next_level_planner"):
        graph.add_edge(node, "save_updated_roadmap")
    graph.add_edge("save_updated_roadmap", END)
    return graph.compile()


learning_graph = build_learning_graph()
progress_graph = build_progress_graph()


async def contextual_mentor(message: str, user_id: str) -> str:
    profile = await find_one("learner_profiles", {"user_id": user_id})
    roadmaps = await find_many("learning_plans", {"user_id": user_id, "status": "active"}, sort="-created_at", limit=1)
    roadmap = roadmaps[0] if roadmaps else None
    gaps = await find_one("skill_gap_analyses", {"user_id": user_id})
    assessments = await find_many("assessments", {"user_id": user_id}, sort="-created_at", limit=3)
    tasks = (roadmap or {}).get("tasks", [])
    context: Dict = {
        "profile": {key: (profile or {}).get(key) for key in
                    ("target_career", "current_skills", "experience_level", "learning_goals")},
        "skill_gaps": (gaps or {}).get("missing_skills", []),
        "completed_tasks": sum(task.get("completion_status") == "completed" for task in tasks),
        "pending_tasks": sum(task.get("completion_status") != "completed" for task in tasks),
        "recent_assessments": [
            {"score_percent": item.get("score_percent"), "weak_concepts": item.get("weak_concepts", [])}
            for item in assessments
        ],
    }
    history = await find_many("chat_history", {"user_id": user_id}, sort="-created_at", limit=6)
    return await mentor_reply(message, context, list(reversed(history)))
