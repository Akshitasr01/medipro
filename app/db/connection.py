from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


async def connect_db() -> None:
    global _client, _db
    _client = AsyncIOMotorClient(settings.mongodb_url)
    _db = _client[settings.mongodb_db_name]

    # Create indexes
    await _db.patients.create_index("external_id", unique=True)
    await _db.patients.create_index("phone", unique=True)
    await _db.patients.create_index([("status", 1), ("discharge_date", -1)])
    await _db.documents.create_index([("patient_id", 1), ("type", 1)])
    await _db.documents.create_index("ocr_status")
    await _db.progress.create_index([("patient_id", 1), ("created_at", -1)])
    await _db.progress.create_index("run_id", unique=True)
    await _db.alerts.create_index([("patient_id", 1), ("status", 1)])
    await _db.alerts.create_index([("severity", 1), ("status", 1)])
    await _db.users.create_index("email", unique=True)
    await _db.checkin_logs.create_index([("patient_id", 1), ("timestamp", -1)])
    await _db.providers.create_index([("specialty", 1)])
    await _db.providers.create_index([("insurance_networks", 1)])
    await _db.appointments.create_index([("patient_id", 1), ("scheduled_date", 1)])


async def close_db() -> None:
    global _client, _db
    if _client:
        _client.close()
    _client = None
    _db = None


def get_db() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("Database not connected. Call connect_db() first.")
    return _db
