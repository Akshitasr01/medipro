from datetime import datetime, timezone

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.checkin import CheckinLogCreate, CheckinLogResponse, ParsedResponse


def _doc_to_response(doc: dict) -> CheckinLogResponse:
    return CheckinLogResponse(
        id=str(doc["_id"]),
        patient_id=doc["patient_id"],
        timestamp=doc["timestamp"],
        direction=doc["direction"],
        channel=doc.get("channel", "whatsapp"),
        message_sid=doc.get("message_sid", ""),
        content=doc.get("content", ""),
        parsed_response=doc.get("parsed_response"),
        triggered_run_id=doc.get("triggered_run_id"),
    )


async def create_checkin_log(
    db: AsyncIOMotorDatabase,
    log: CheckinLogCreate,
    message_sid: str = "",
    triggered_run_id: str | None = None,
) -> CheckinLogResponse:
    doc = {
        **log.model_dump(),
        "message_sid": message_sid or log.message_sid,
        "timestamp": datetime.now(timezone.utc),
        "parsed_response": None,
        "triggered_run_id": triggered_run_id,
    }
    result = await db.checkin_logs.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _doc_to_response(doc)


async def update_parsed_response(
    db: AsyncIOMotorDatabase,
    checkin_id: str,
    parsed: ParsedResponse,
    triggered_run_id: str | None = None,
) -> None:
    update: dict = {"parsed_response": parsed.model_dump()}
    if triggered_run_id:
        update["triggered_run_id"] = triggered_run_id
    await db.checkin_logs.update_one(
        {"_id": ObjectId(checkin_id)},
        {"$set": update},
    )


async def get_latest_checkin(
    db: AsyncIOMotorDatabase, patient_id: str, direction: str | None = None
) -> CheckinLogResponse | None:
    query: dict = {"patient_id": patient_id}
    if direction:
        query["direction"] = direction
    doc = await db.checkin_logs.find_one(query, sort=[("timestamp", -1)])
    return _doc_to_response(doc) if doc else None


async def list_checkins(
    db: AsyncIOMotorDatabase,
    patient_id: str,
    skip: int = 0,
    limit: int = 20,
) -> list[CheckinLogResponse]:
    cursor = (
        db.checkin_logs.find({"patient_id": patient_id})
        .sort("timestamp", -1)
        .skip(skip)
        .limit(limit)
    )
    return [_doc_to_response(doc) async for doc in cursor]
