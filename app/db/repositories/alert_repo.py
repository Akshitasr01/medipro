from datetime import datetime, timezone

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.alert import AlertCreate, AlertResponse


def _doc_to_response(doc: dict) -> AlertResponse:
    return AlertResponse(
        id=str(doc["_id"]),
        patient_id=doc["patient_id"],
        run_id=doc.get("run_id"),
        type=doc["type"],
        severity=doc["severity"],
        title=doc["title"],
        description=doc["description"],
        recipients=doc.get("recipients", []),
        status=doc.get("status", "pending"),
        created_at=doc["created_at"],
        resolved_at=doc.get("resolved_at"),
        resolved_by=doc.get("resolved_by"),
    )


async def create_alert(db: AsyncIOMotorDatabase, alert: AlertCreate) -> AlertResponse:
    doc = {
        **alert.model_dump(),
        "status": "pending",
        "created_at": datetime.now(timezone.utc),
        "resolved_at": None,
        "resolved_by": None,
    }
    result = await db.alerts.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _doc_to_response(doc)


async def list_alerts(
    db: AsyncIOMotorDatabase,
    patient_id: str,
    severity: str | None = None,
    status: str | None = None,
    alert_type: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[AlertResponse]:
    query: dict = {"patient_id": patient_id}
    if severity:
        query["severity"] = severity
    if status:
        query["status"] = status
    if alert_type:
        query["type"] = alert_type
    cursor = db.alerts.find(query).sort("created_at", -1).skip(skip).limit(limit)
    return [_doc_to_response(doc) async for doc in cursor]


async def acknowledge_alert(db: AsyncIOMotorDatabase, alert_id: str) -> AlertResponse | None:
    await db.alerts.update_one(
        {"_id": ObjectId(alert_id)}, {"$set": {"status": "acknowledged"}}
    )
    doc = await db.alerts.find_one({"_id": ObjectId(alert_id)})
    return _doc_to_response(doc) if doc else None


async def resolve_alert(
    db: AsyncIOMotorDatabase, alert_id: str, resolved_by: str = "system"
) -> AlertResponse | None:
    await db.alerts.update_one(
        {"_id": ObjectId(alert_id)},
        {
            "$set": {
                "status": "resolved",
                "resolved_at": datetime.now(timezone.utc),
                "resolved_by": resolved_by,
            }
        },
    )
    doc = await db.alerts.find_one({"_id": ObjectId(alert_id)})
    return _doc_to_response(doc) if doc else None
