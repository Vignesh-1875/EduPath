from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.agents.graph import contextual_mentor
from app.core.dependencies import get_current_user
from app.database.mongodb import find_many, insert_one
from app.schemas.chat import ChatRequest

router = APIRouter(prefix="/api", tags=["AI mentor"])


@router.post("/chat")
async def chat(payload: ChatRequest, user: dict = Depends(get_current_user)):
    answer = await contextual_mentor(payload.message, user["id"])
    created_at = datetime.now(timezone.utc).isoformat()
    await insert_one("chat_history", {
        "user_id": user["id"], "message": payload.message, "answer": answer,
    })
    return {"answer": answer, "created_at": created_at}


@router.get("/chat/history")
async def chat_history(user: dict = Depends(get_current_user)):
    records = await find_many("chat_history", {"user_id": user["id"]}, sort="created_at", limit=100)
    for record in records:
        record.pop("_id", None)
        record.pop("user_id", None)
    return {"items": records}
