import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.repositories import document_repo
from app.dependencies import get_database
from app.models.document import DocumentResponse
from app.services.file_storage import get_file_storage

router = APIRouter()

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/heic",
}


@router.post("/{patient_id}/upload", response_model=list[DocumentResponse], status_code=201)
async def upload_documents(
    patient_id: str,
    files: list[UploadFile],
    doc_type: str = "discharge_summary",
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    storage = get_file_storage()
    created_docs = []

    for file in files:
        if file.content_type not in ALLOWED_MIME_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file.content_type}. Allowed: {ALLOWED_MIME_TYPES}",
            )

        # Store file
        file_key = f"patients/{patient_id}/documents/{uuid.uuid4()}/{file.filename}"
        content = await file.read()
        await storage.upload(file_key, content)

        # Create document record
        doc = await document_repo.create_document(
            db,
            patient_id=patient_id,
            doc_type=doc_type,
            file_key=file_key,
            file_name=file.filename or "unnamed",
            mime_type=file.content_type or "application/octet-stream",
        )
        created_docs.append(doc)

    # Trigger orchestrator in background
    from app.agents.orchestrator import run_orchestrator_background

    for doc in created_docs:
        await run_orchestrator_background(
            db=db,
            patient_id=patient_id,
            trigger="document_upload",
            document_ids=[doc.id],
        )

    return created_docs


@router.get("/{patient_id}", response_model=list[DocumentResponse])
async def list_documents(
    patient_id: str,
    doc_type: str | None = None,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    return await document_repo.list_documents(db, patient_id, doc_type=doc_type)


@router.get("/{patient_id}/{doc_id}", response_model=DocumentResponse)
async def get_document(
    patient_id: str,
    doc_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    doc = await document_repo.get_document(db, doc_id)
    if not doc or doc.patient_id != patient_id:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc
