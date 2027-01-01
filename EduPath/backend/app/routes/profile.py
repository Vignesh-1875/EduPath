from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.schemas.profile import ProfileInput
from app.services.profile_service import (
    create_profile as create_profile_record,
    get_profile,
    replace_profile as replace_profile_record,
)

router = APIRouter(prefix="/api/profile", tags=["learner profile"])


@router.post("", status_code=201)
async def create_profile(payload: ProfileInput, user: dict = Depends(get_current_user)):
    return await create_profile_record(user["id"], payload.model_dump())


@router.get("")
async def read_profile(user: dict = Depends(get_current_user)):
    return await get_profile(user["id"])


@router.put("")
async def update_profile(payload: ProfileInput, user: dict = Depends(get_current_user)):
    return await replace_profile_record(user["id"], payload.model_dump())
