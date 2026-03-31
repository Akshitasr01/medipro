import uuid
from datetime import datetime, timezone

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.patient import PatientCreate, PatientResponse, PatientUpdate


def _doc_to_response(doc: dict) -> PatientResponse:
    return PatientResponse(
        id=str(doc["_id"]),
        external_id=doc["external_id"],
        name=doc["name"],
        phone=doc["phone"],
        email=doc.get("email", ""),
        date_of_birth=doc.get("date_of_birth"),
        emergency_contacts=doc.get("emergency_contacts", []),
        primary_physician=doc.get("primary_physician"),
        insurance=doc.get("insurance"),
        discharge_date=doc.get("discharge_date"),
        diagnosis=doc.get("diagnosis", []),
        medications=doc.get("medications", []),
        follow_up_appointments=doc.get("follow_up_appointments", []),
        status=doc.get("status", "active"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def create_patient(db: AsyncIOMotorDatabase, patient: PatientCreate) -> PatientResponse:
    now = datetime.now(timezone.utc)
    doc = {
        **patient.model_dump(),
        "external_id": str(uuid.uuid4()),
        "status": "active",
        "created_at": now,
        "updated_at": now,
    }
    result = await db.patients.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _doc_to_response(doc)


async def get_patient(db: AsyncIOMotorDatabase, patient_id: str) -> PatientResponse | None:
    doc = await db.patients.find_one({"_id": ObjectId(patient_id)})
    return _doc_to_response(doc) if doc else None


async def get_patient_by_phone(db: AsyncIOMotorDatabase, phone: str) -> PatientResponse | None:
    doc = await db.patients.find_one({"phone": phone})
    return _doc_to_response(doc) if doc else None


async def update_patient(
    db: AsyncIOMotorDatabase, patient_id: str, update: PatientUpdate
) -> PatientResponse | None:
    update_data = update.model_dump(exclude_none=True)
    if not update_data:
        return await get_patient(db, patient_id)
    update_data["updated_at"] = datetime.now(timezone.utc)
    await db.patients.update_one({"_id": ObjectId(patient_id)}, {"$set": update_data})
    return await get_patient(db, patient_id)


async def list_patients(
    db: AsyncIOMotorDatabase, status: str | None = None, skip: int = 0, limit: int = 50
) -> list[PatientResponse]:
    query = {}
    if status:
        query["status"] = status
    cursor = db.patients.find(query).sort("created_at", -1).skip(skip).limit(limit)
    return [_doc_to_response(doc) async for doc in cursor]
