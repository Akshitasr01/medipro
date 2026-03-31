from datetime import datetime, timezone

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.document import DocumentResponse


def _doc_to_response(doc: dict) -> DocumentResponse:
    return DocumentResponse(
        id=str(doc["_id"]),
        patient_id=doc["patient_id"],
        type=doc["type"],
        file_key=doc["file_key"],
        file_name=doc["file_name"],
        mime_type=doc["mime_type"],
        upload_timestamp=doc["upload_timestamp"],
        ocr_status=doc.get("ocr_status", "pending"),
        ocr_raw_text=doc.get("ocr_raw_text"),
        extracted_data=doc.get("extracted_data"),
        processing_errors=doc.get("processing_errors", []),
    )


async def create_document(
    db: AsyncIOMotorDatabase,
    patient_id: str,
    doc_type: str,
    file_key: str,
    file_name: str,
    mime_type: str,
) -> DocumentResponse:
    doc = {
        "patient_id": patient_id,
        "type": doc_type,
        "file_key": file_key,
        "file_name": file_name,
        "mime_type": mime_type,
        "upload_timestamp": datetime.now(timezone.utc),
        "ocr_status": "pending",
        "ocr_raw_text": None,
        "extracted_data": None,
        "processing_errors": [],
    }
    result = await db.documents.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _doc_to_response(doc)


async def get_document(db: AsyncIOMotorDatabase, doc_id: str) -> DocumentResponse | None:
    doc = await db.documents.find_one({"_id": ObjectId(doc_id)})
    return _doc_to_response(doc) if doc else None


async def list_documents(
    db: AsyncIOMotorDatabase, patient_id: str, doc_type: str | None = None
) -> list[DocumentResponse]:
    query: dict = {"patient_id": patient_id}
    if doc_type:
        query["type"] = doc_type
    cursor = db.documents.find(query).sort("upload_timestamp", -1)
    return [_doc_to_response(doc) async for doc in cursor]


async def update_document_ocr(
    db: AsyncIOMotorDatabase,
    doc_id: str,
    ocr_status: str,
    ocr_raw_text: str | None = None,
    extracted_data: dict | None = None,
    errors: list[str] | None = None,
) -> None:
    update: dict = {"ocr_status": ocr_status}
    if ocr_raw_text is not None:
        update["ocr_raw_text"] = ocr_raw_text
    if extracted_data is not None:
        update["extracted_data"] = extracted_data
    if errors is not None:
        update["processing_errors"] = errors
    await db.documents.update_one({"_id": ObjectId(doc_id)}, {"$set": update})
