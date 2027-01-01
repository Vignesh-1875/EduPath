from fastapi import APIRouter, Depends, HTTPException, status

from app.agents.skill_gap_agent import analyze_skill_gaps
from app.core.dependencies import get_current_user
from app.database.mongodb import find_one, find_many, insert_one

router = APIRouter(prefix="/api/skills", tags=["skill gaps"])


@router.post("/analyze")
async def analyze(user: dict = Depends(get_current_user)):
    profile = await find_one("learner_profiles", {"user_id": user["id"]})
    if not profile:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Create a learner profile before analysis")
    result = analyze_skill_gaps(profile)
    result["user_id"] = user["id"]
    await insert_one("skill_gap_analyses", result)
    result.pop("_id", None)
    result.pop("user_id", None)
    return result


@router.get("/gaps")
async def get_gaps(user: dict = Depends(get_current_user)):
    analyses = await find_many("skill_gap_analyses", {"user_id": user["id"]}, sort="-created_at", limit=1)
    if not analyses:
        return {"items": []}
    analysis = analyses[0]
    analysis.pop("_id", None)
    analysis.pop("user_id", None)
    return analysis
