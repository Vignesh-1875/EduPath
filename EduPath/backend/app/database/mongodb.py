import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient

from app.config import settings

client = None
database = None
_memory: Dict[str, List[dict]] = {}


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


async def connect_db() -> None:
    global client, database
    if not settings.mongodb_uri:
        if settings.app_env == "production":
            raise RuntimeError("MONGODB_URI is required in production")
        return
    client = AsyncIOMotorClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
    database = client[settings.mongodb_database]
    await client.admin.command("ping")
    for collection, keys in {
        "users": [("email", 1)],
        "learner_profiles": [("user_id", 1)],
        "learning_plans": [("user_id", 1), ("created_at", -1)],
        "skill_gap_analyses": [("user_id", 1), ("created_at", -1)],
        "assessments": [("user_id", 1), ("created_at", -1)],
        "progress_records": [("user_id", 1), ("created_at", -1)],
        "chat_history": [("user_id", 1), ("created_at", -1)],
    }.items():
        for key in keys:
            await database[collection].create_index([key])


async def close_db() -> None:
    global client, database
    if client:
        client.close()
    client, database = None, None


def _mongo_filter(query: dict) -> dict:
    converted = dict(query)
    for key in ("_id", "user_id", "roadmap_id", "assessment_id"):
        value = converted.get(key)
        if isinstance(value, str) and ObjectId.is_valid(value) and key == "_id":
            converted[key] = ObjectId(value)
    return converted


def _serialize(document: Optional[dict]) -> Optional[dict]:
    if document is None:
        return None
    result = dict(document)
    if "_id" in result:
        result["_id"] = str(result["_id"])
    return result


def _matches(document: dict, query: dict) -> bool:
    for key, expected in query.items():
        actual = document.get(key)
        if isinstance(expected, dict) and "$in" in expected:
            if actual not in expected["$in"]:
                return False
        elif actual != expected:
            return False
    return True


async def insert_one(collection: str, document: dict) -> dict:
    item = dict(document)
    item.setdefault("created_at", now_utc())
    item.setdefault("updated_at", now_utc())
    if database is not None:
        result = await database[collection].insert_one(item)
        item["_id"] = result.inserted_id
    else:
        item["_id"] = str(ObjectId())
        _memory.setdefault(collection, []).append(item)
    return _serialize(item)


async def find_one(collection: str, query: dict) -> Optional[dict]:
    if database is not None:
        return _serialize(await database[collection].find_one(_mongo_filter(query)))
    for item in _memory.get(collection, []):
        if _matches(item, query):
            return _serialize(item)
    return None


async def find_many(
    collection: str, query: Optional[dict] = None, sort: Optional[str] = None, limit: int = 100
) -> List[dict]:
    query = query or {}
    if database is not None:
        cursor = database[collection].find(_mongo_filter(query))
        if sort:
            direction = -1 if sort.startswith("-") else 1
            cursor = cursor.sort(sort.lstrip("-"), direction)
        documents = await cursor.to_list(length=limit)
        return [_serialize(item) for item in documents]
    items = [item for item in _memory.get(collection, []) if _matches(item, query)]
    if sort:
        key = sort.lstrip("-")
        items.sort(key=lambda item: item.get(key) or datetime.min.replace(tzinfo=timezone.utc),
                   reverse=sort.startswith("-"))
    return [_serialize(item) for item in items[:limit]]


async def update_one(collection: str, query: dict, updates: dict) -> bool:
    updates = dict(updates)
    updates["updated_at"] = now_utc()
    if database is not None:
        result = await database[collection].update_one(_mongo_filter(query), {"$set": updates})
        return result.matched_count > 0
    for item in _memory.get(collection, []):
        if _matches(item, query):
            item.update(updates)
            return True
    return False


async def update_by_id(collection: str, item_id: str, user_id: str, updates: dict) -> bool:
    return await update_one(collection, {"_id": item_id, "user_id": user_id}, updates)


async def count_documents(collection: str, query: Optional[dict] = None) -> int:
    query = query or {}
    if database is not None:
        return await database[collection].count_documents(_mongo_filter(query))
    return sum(1 for item in _memory.get(collection, []) if _matches(item, query))


def reset_memory_db() -> None:
    _memory.clear()


def database_mode() -> str:
    if database is not None:
        return "mongodb"
    if settings.app_env != "production":
        return "memory"
    return "disconnected"
