from datetime import datetime, timezone

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.provider import AppointmentCreate, AppointmentResponse


def _doc_to_response(doc: dict) -> AppointmentResponse:
    return AppointmentResponse(
        id=str(doc["_id"]),
        patient_id=doc["patient_id"],
        provider_id=doc["provider_id"],
        provider_name=doc.get("provider_name", ""),
        specialty=doc["specialty"],
        scheduled_date=doc["scheduled_date"],
        reason=doc.get("reason", ""),
        notes=doc.get("notes", ""),
        status=doc.get("status", "scheduled"),
        intake_form_url=doc.get("intake_form_url"),
        created_at=doc["created_at"],
    )


async def create_appointment(
    db: AsyncIOMotorDatabase,
    appointment: AppointmentCreate,
    provider_name: str = "",
) -> AppointmentResponse:
    doc = {
        **appointment.model_dump(),
        "provider_name": provider_name,
        "status": "scheduled",
        "intake_form_url": None,
        "created_at": datetime.now(timezone.utc),
    }
    result = await db.appointments.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _doc_to_response(doc)


async def get_appointment(db: AsyncIOMotorDatabase, appointment_id: str) -> AppointmentResponse | None:
    doc = await db.appointments.find_one({"_id": ObjectId(appointment_id)})
    return _doc_to_response(doc) if doc else None


async def list_appointments(
    db: AsyncIOMotorDatabase,
    patient_id: str,
    status: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[AppointmentResponse]:
    query: dict = {"patient_id": patient_id}
    if status:
        query["status"] = status
    cursor = (
        db.appointments.find(query)
        .sort("scheduled_date", 1)
        .skip(skip)
        .limit(limit)
    )
    return [_doc_to_response(doc) async for doc in cursor]


async def update_appointment_status(
    db: AsyncIOMotorDatabase, appointment_id: str, status: str
) -> AppointmentResponse | None:
    await db.appointments.update_one(
        {"_id": ObjectId(appointment_id)}, {"$set": {"status": status}}
    )
    return await get_appointment(db, appointment_id)


async def set_intake_form_url(
    db: AsyncIOMotorDatabase, appointment_id: str, url: str
) -> None:
    await db.appointments.update_one(
        {"_id": ObjectId(appointment_id)}, {"$set": {"intake_form_url": url}}
    )
