from fastapi import HTTPException, status

from app.core.security import create_access_token, hash_password, verify_password
from app.database.mongodb import find_one, insert_one


async def register_user(name: str, email: str, password: str) -> dict:
    normalized_email = email.strip().lower()
    existing = await find_one("users", {"email": normalized_email})
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")
    user = await insert_one("users", {
        "name": name.strip(),
        "email": normalized_email,
        "hashed_password": hash_password(password),
    })
    return _token_payload(user)


async def authenticate_user(email: str, password: str) -> dict:
    user = await find_one("users", {"email": email.strip().lower()})
    if not user or not verify_password(password, user.get("hashed_password", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return _token_payload(user)


def _token_payload(user: dict) -> dict:
    return {
        "access_token": create_access_token(user["_id"]),
        "token_type": "bearer",
        "user": {"id": user["_id"], "name": user["name"], "email": user["email"]},
    }
