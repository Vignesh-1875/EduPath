from fastapi import HTTPException, status

from app.database.mongodb import find_one, insert_one, update_one


async def create_profile(user_id: str, data: dict) -> dict:
    if await find_one("learner_profiles", {"user_id": user_id}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Learner profile already exists")
    return await save_profile(user_id, data)


async def replace_profile(user_id: str, data: dict) -> dict:
    if not await find_one("learner_profiles", {"user_id": user_id}):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learner profile not found")
    return await save_profile(user_id, data)


async def get_profile(user_id: str) -> dict:
    profile = await find_one("learner_profiles", {"user_id": user_id})
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learner profile not found")
    profile.pop("_id", None)
    return profile


async def save_profile(user_id: str, data: dict) -> dict:
    profile = dict(data)
    profile["user_id"] = user_id
    normalized_email = profile["email"].strip().lower()
    existing_user = await find_one("users", {"email": normalized_email})
    if existing_user and existing_user["_id"] != user_id:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already in use")
    await update_one("users", {"_id": user_id}, {
        "name": profile["name"].strip(),
        "email": normalized_email,
    })
    profile["email"] = normalized_email
    existing = await find_one("learner_profiles", {"user_id": user_id})
    if existing:
        await update_one("learner_profiles", {"user_id": user_id}, profile)
    else:
        await insert_one("learner_profiles", profile)
    return await get_profile(user_id)
