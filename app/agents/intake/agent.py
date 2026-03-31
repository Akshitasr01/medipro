import json

import structlog
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.intake.prompts import (
    BILLING_EXTRACTION_PROMPT,
    INTAKE_SYSTEM_PROMPT,
    MEDICAL_EXTRACTION_PROMPT,
)
from app.agents.state import PatientCareState
from app.db.connection import get_db
from app.db.repositories import document_repo
from app.services.file_storage import get_file_storage
from app.services.ocr import extract_text

logger = structlog.get_logger()


async def intake_node(state: PatientCareState) -> dict:
    """Intake Agent: processes uploaded documents, extracts medical and billing info."""
    logger.info("Intake agent started", patient_id=state["patient_id"], docs=state["document_ids"])

    db = get_db()
    storage = get_file_storage()
    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=4096)

    extracted_medical = {}
    extracted_billing = {}
    all_clarifications = []
    errors = []

    for doc_id in state["document_ids"]:
        try:
            # Get document record
            doc = await document_repo.get_document(db, doc_id)
            if not doc:
                errors.append({"agent": "intake", "message": f"Document {doc_id} not found"})
                continue

            # Update OCR status
            await document_repo.update_document_ocr(db, doc_id, "processing")

            # Extract text from document
            file_content = await storage.download(doc.file_key)
            raw_text = await extract_text(file_content, doc.mime_type)

            if not raw_text.strip():
                await document_repo.update_document_ocr(
                    db, doc_id, "failed", errors=["No text could be extracted"]
                )
                errors.append({"agent": "intake", "message": f"No text extracted from {doc_id}"})
                continue

            # Use Claude to extract structured data
            if doc.type in ("discharge_summary", "lab_report", "prescription"):
                prompt = MEDICAL_EXTRACTION_PROMPT.format(
                    doc_type=doc.type, document_text=raw_text
                )
                response = await llm.ainvoke([
                    SystemMessage(content=INTAKE_SYSTEM_PROMPT),
                    HumanMessage(content=prompt),
                ])
                try:
                    parsed = json.loads(response.content)
                    extracted_medical = _merge_medical_data(extracted_medical, parsed)
                    clarifications = parsed.get("clarification_needed", [])
                    all_clarifications.extend(clarifications)
                except json.JSONDecodeError:
                    logger.warning("Failed to parse LLM response as JSON", doc_id=doc_id)
                    extracted_medical["raw_response"] = response.content

            elif doc.type == "bill":
                prompt = BILLING_EXTRACTION_PROMPT.format(document_text=raw_text)
                response = await llm.ainvoke([
                    SystemMessage(content=INTAKE_SYSTEM_PROMPT),
                    HumanMessage(content=prompt),
                ])
                try:
                    parsed = json.loads(response.content)
                    extracted_billing = _merge_billing_data(extracted_billing, parsed)
                    clarifications = parsed.get("clarification_needed", [])
                    all_clarifications.extend(clarifications)
                except json.JSONDecodeError:
                    logger.warning("Failed to parse billing response", doc_id=doc_id)
                    extracted_billing["raw_response"] = response.content

            # Save extracted data to document record
            await document_repo.update_document_ocr(
                db,
                doc_id,
                "completed",
                ocr_raw_text=raw_text,
                extracted_data={
                    "structured_fields": extracted_medical or extracted_billing,
                    "confidence_scores": {},
                },
            )

        except Exception as e:
            logger.error("Intake processing failed", doc_id=doc_id, error=str(e))
            await document_repo.update_document_ocr(db, doc_id, "failed", errors=[str(e)])
            errors.append({"agent": "intake", "message": str(e)})

    needs_clarification = len(all_clarifications) > 0

    logger.info(
        "Intake agent completed",
        patient_id=state["patient_id"],
        needs_clarification=needs_clarification,
        clarifications=len(all_clarifications),
    )

    return {
        "extracted_medical_info": extracted_medical or None,
        "extracted_billing_info": extracted_billing or None,
        "intake_needs_clarification": needs_clarification,
        "clarification_questions": all_clarifications,
        "completed_agents": [*state.get("completed_agents", []), "intake"],
        "errors": [*state.get("errors", []), *errors],
    }


def _merge_medical_data(existing: dict, new: dict) -> dict:
    """Merge new medical extraction into existing data."""
    if not existing:
        return new

    # Merge medications lists
    existing_meds = existing.get("medications", [])
    new_meds = new.get("medications", [])
    existing["medications"] = existing_meds + new_meds

    # Merge follow-ups
    existing_followups = existing.get("follow_up_appointments", [])
    new_followups = new.get("follow_up_appointments", [])
    existing["follow_up_appointments"] = existing_followups + new_followups

    # Merge diagnosis
    if new.get("diagnosis"):
        if not existing.get("diagnosis"):
            existing["diagnosis"] = new["diagnosis"]
        else:
            existing_secondary = existing["diagnosis"].get("secondary", [])
            new_secondary = new["diagnosis"].get("secondary", [])
            existing["diagnosis"]["secondary"] = list(set(existing_secondary + new_secondary))

    return existing


def _merge_billing_data(existing: dict, new: dict) -> dict:
    """Merge new billing extraction into existing data."""
    if not existing:
        return new

    existing_items = existing.get("line_items", [])
    new_items = new.get("line_items", [])
    existing["line_items"] = existing_items + new_items

    return existing
