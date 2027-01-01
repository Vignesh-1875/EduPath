from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.schemas.assessment import AssessmentGenerateRequest, AssessmentSubmitRequest
from app.services.assessment_service import assessment_history, generate_assessment, submit_assessment

router = APIRouter(prefix="/api/assessment", tags=["assessment"])


@router.post("/generate", status_code=201)
async def generate(payload: AssessmentGenerateRequest, user: dict = Depends(get_current_user)):
    return await generate_assessment(
        user["id"], payload.skill_categories, payload.question_count, payload.roadmap_id
    )


@router.post("/submit")
async def submit(payload: AssessmentSubmitRequest, user: dict = Depends(get_current_user)):
    return await submit_assessment(user["id"], payload.assessment_id, payload.answers)


@router.get("/history")
async def history(user: dict = Depends(get_current_user)):
    return {"items": await assessment_history(user["id"])}
