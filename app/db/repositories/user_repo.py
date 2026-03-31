from datetime import datetime, timezone

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase


async def create_user(
    db: AsyncIOMotorDatabase,
    email: str,
    hashed_password: str,
    name: str,
    role: str = "patient",
    patient_id: str | None = None,
) -> dict:
    doc = {
        "email": email,
        "hashed_password": hashed_password,
        "name": name,
        "role": role,
        "patient_id": patient_id,
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
    }
    result = await db.users.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def get_user_by_email(db: AsyncIOMotorDatabase, email: str) -> dict | None:
    return await db.users.find_one({"email": email})


async def get_user_by_id(db: AsyncIOMotorDatabase, user_id: str) -> dict | None:
    return await db.users.find_one({"_id": ObjectId(user_id)})
