"""Twilio webhook endpoints for inbound WhatsApp messages."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Form, Request
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.repositories import checkin_repo, patient_repo
from app.dependencies import get_database
from app.models.checkin import CheckinLogCreate, ParsedResponse
from app.services.whatsapp import validate_twilio_signature

router = APIRouter()


@router.post("/twilio/whatsapp")
async def twilio_whatsapp_webhook(
    request: Request,
    From: str = Form(...),
    Body: str = Form(...),
    MessageSid: str = Form(""),
    ProfileName: str = Form(""),
    NumMedia: str = Form("0"),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Handle inbound WhatsApp messages from Twilio.

    Flow:
    1. Validate Twilio signature
    2. Look up patient by phone number
    3. Log the inbound message
    4. Trigger orchestrator with whatsapp_inbound trigger
    5. Return TwiML-compatible response
    """
    # Validate Twilio signature
    signature = request.headers.get("X-Twilio-Signature", "")
    url = str(request.url)
    form_data = await request.form()
    params = {k: v for k, v in form_data.items()}

    if not validate_twilio_signature(url, params, signature):
        return {"status": "invalid_signature"}

    # Normalize phone number (Twilio sends "whatsapp:+1234567890")
    phone = From.replace("whatsapp:", "")

    # Look up patient
    patient = await patient_repo.get_patient_by_phone(db, phone)
    if not patient:
        return {"status": "unknown_patient", "phone": phone}

    # Log the inbound message
    log = await checkin_repo.create_checkin_log(
        db,
        CheckinLogCreate(
            patient_id=patient.id,
            direction="inbound",
            channel="whatsapp",
            message_sid=MessageSid,
            content=Body,
        ),
    )

    # Trigger orchestrator with WhatsApp inbound context
    from app.agents.orchestrator import run_orchestrator_background

    run_id = await run_orchestrator_background(
        db=db,
        patient_id=patient.id,
        trigger="whatsapp_inbound",
    )

    # Update checkin log with the triggered run
    await checkin_repo.update_parsed_response(
        db, log.id, ParsedResponse(free_text=Body), triggered_run_id=run_id,
    )

    return {"status": "received", "run_id": run_id}
