from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.auth_service import authenticate_user, register_user

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.post("/register", status_code=201)
async def register(payload: RegisterRequest):
    return await register_user(payload.name, str(payload.email), payload.password)


@router.post("/login")
async def login(payload: LoginRequest):
    return await authenticate_user(str(payload.email), payload.password)


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return user
