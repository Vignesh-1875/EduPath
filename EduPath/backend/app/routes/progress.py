from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.database.mongodb import find_many, count_documents

router = APIRouter(prefix="/api/progress", tags=["progress"])


@router.get("/dashboard")
async def dashboard(user: dict = Depends(get_current_user)):
    tasks = []
    plans = await find_many("learning_plans", {"user_id": user["id"]}, sort="-created_at")
    for plan in plans:
        tasks.extend(plan.get("tasks", []))
    assessments = await find_many("assessments", {"user_id": user["id"]}, sort="-created_at")
    scored = [item["score_percent"] for item in assessments if item.get("score_percent") is not None]
    completed = sum(task.get("completion_status") == "completed" for task in tasks)
    pending = sum(task.get("completion_status") != "completed" for task in tasks)
    records = await find_many("progress_records", {"user_id": user["id"]}, sort="-created_at")
    completed_dates = {
        str(task.get("completed_at", ""))[:10]
        for task in tasks if task.get("completion_status") == "completed" and task.get("completed_at")
    }
    return {
        "completed_tasks": completed,
        "pending_tasks": pending,
        "assessment_count": len(scored),
        "average_assessment_score": round(sum(scored) / len(scored), 2) if scored else None,
        "learning_days": len(completed_dates),
        "recent_activity": records[:10],
    }


@router.get("/history")
async def history(user: dict = Depends(get_current_user)):
    return {"items": await find_many("progress_records", {"user_id": user["id"]}, sort="-created_at")}
