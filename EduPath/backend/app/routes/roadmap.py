from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.schemas.roadmap import TaskCompletionRequest
from app.services.roadmap_service import complete_task, generate_roadmap, get_roadmap, list_roadmaps
from app.utils.helpers import public_document

router = APIRouter(prefix="/api/roadmap", tags=["learning roadmap"])


@router.post("/generate", status_code=201)
async def create_roadmap(user: dict = Depends(get_current_user)):
    return public_document(await generate_roadmap(user["id"]))


@router.get("")
async def get_roadmaps(user: dict = Depends(get_current_user)):
    return {"items": [public_document(item) for item in await list_roadmaps(user["id"])]}


@router.get("/{roadmap_id}")
async def read_roadmap(roadmap_id: str, user: dict = Depends(get_current_user)):
    return public_document(await get_roadmap(user["id"], roadmap_id))


@router.put("/task/{task_id}/complete")
async def mark_task_complete(
    task_id: str,
    payload: TaskCompletionRequest,
    user: dict = Depends(get_current_user),
):
    return public_document(await complete_task(user["id"], task_id, payload.completed, payload.reflection))
