from fastapi import HTTPException, status

from app.agents.graph import learning_graph
from app.database.mongodb import find_one, find_many, update_one, insert_one, now_utc


async def generate_roadmap(user_id: str) -> dict:
    profile = await find_one("learner_profiles", {"user_id": user_id})
    if not profile:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Create a learner profile before generating a roadmap")
    result = await learning_graph.ainvoke({"user_id": user_id, "profile": profile})
    return result["saved_plan"]


async def list_roadmaps(user_id: str) -> list:
    return await find_many("learning_plans", {"user_id": user_id}, sort="-created_at")


async def get_roadmap(user_id: str, roadmap_id: str) -> dict:
    roadmap = await find_one("learning_plans", {"_id": roadmap_id, "user_id": user_id})
    if roadmap is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found")
    return roadmap


async def complete_task(user_id: str, task_id: str, completed: bool, reflection: str = None) -> dict:
    plans = await find_many("learning_plans", {"user_id": user_id}, sort="-created_at", limit=100)
    for plan in plans:
        for task in plan.get("tasks", []):
            if task.get("id") != task_id:
                continue
            task["completion_status"] = "completed" if completed else "pending"
            task["completed_at"] = now_utc().isoformat() if completed else None
            if reflection:
                task["reflection"] = reflection
            await update_one("learning_plans", {"_id": plan["_id"], "user_id": user_id}, {
                "tasks": plan["tasks"],
            })
            await insert_one("progress_records", {
                "user_id": user_id,
                "event_type": "task_completed" if completed else "task_reopened",
                "roadmap_id": plan["_id"],
                "task_id": task_id,
                "completed": completed,
            })
            return plan
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
