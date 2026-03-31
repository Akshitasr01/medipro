"""Check-in and medication reminder job runners.

These functions are invoked by APScheduler. They generate personalized
messages via Claude and send them over WhatsApp.
"""

from datetime import datetime, timezone

import structlog
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.care_coordination.prompts import (
    CARE_COORDINATION_SYSTEM_PROMPT,
    CHECKIN_MESSAGE_PROMPT,
)
from app.db.connection import get_db
from app.db.repositories import checkin_repo, patient_repo
from app.models.checkin import CheckinLogCreate
from app.services.whatsapp import send_checkin_message, send_medication_reminder

logger = structlog.get_logger()


async def run_daily_checkin(patient_id: str, phone: str) -> None:
    """Execute a daily check-in for a patient.

    1. Fetches patient context and previous check-in history.
    2. Generates a personalized message via Claude.
    3. Sends via WhatsApp.
    4. Logs the outbound message.
    """
    db = get_db()

    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        logger.error("Check-in skipped: patient not found", patient_id=patient_id)
        return

    if patient.status != "active":
        logger.info("Check-in skipped: patient not active", patient_id=patient_id, status=patient.status)
        return

    # Get previous check-in for context
    previous = await checkin_repo.get_latest_checkin(db, patient_id, direction="inbound")
    previous_concerns = "No previous check-in data"
    if previous and previous.parsed_response:
        symptoms = previous.parsed_response.symptoms_reported
        previous_concerns = ", ".join(symptoms) if symptoms else "No concerns reported"

    # Build context
    diagnoses = ", ".join(patient.diagnosis) if patient.diagnosis else "General post-discharge"
    medications = ", ".join(m.name for m in patient.medications) if patient.medications else "None recorded"
    days_since_discharge = 0
    if patient.discharge_date:
        delta = datetime.now(timezone.utc) - patient.discharge_date
        days_since_discharge = delta.days

    # Generate personalized message via Claude
    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=512)

    prompt = CHECKIN_MESSAGE_PROMPT.format(
        patient_name=patient.name,
        diagnoses=diagnoses,
        days_since_discharge=days_since_discharge,
        medications=medications,
        previous_concerns=previous_concerns,
    )

    try:
        response = await llm.ainvoke([
            SystemMessage(content=CARE_COORDINATION_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        message_body = response.content.strip()
    except Exception as e:
        logger.error("Failed to generate check-in message", error=str(e))
        # Fallback to a generic message
        message_body = (
            f"Hi {patient.name}, this is your daily care check-in. "
            f"How are you feeling today? Any new symptoms or concerns? "
            f"Have you been taking your medications as prescribed?"
        )

    # Send via WhatsApp
    try:
        result = await send_checkin_message(phone, patient.name, message_body)
        message_sid = result.get("message_sid", "")
    except Exception as e:
        logger.error("Failed to send check-in WhatsApp", patient_id=patient_id, error=str(e))
        message_sid = ""

    # Log the outbound message
    await checkin_repo.create_checkin_log(
        db,
        CheckinLogCreate(
            patient_id=patient_id,
            direction="outbound",
            channel="whatsapp",
            message_sid=message_sid,
            content=message_body,
        ),
    )

    logger.info("Daily check-in sent", patient_id=patient_id, patient=patient.name)


async def run_medication_reminder(patient_id: str, phone: str, medication_name: str) -> None:
    """Send a medication reminder to a patient.

    Args:
        patient_id: The patient's database ID.
        phone: Patient phone in E.164 format.
        medication_name: Name of the medication to remind about.
    """
    db = get_db()

    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        logger.error("Med reminder skipped: patient not found", patient_id=patient_id)
        return

    if patient.status != "active":
        return

    try:
        result = await send_medication_reminder(phone, patient.name, [medication_name])
        message_sid = result.get("message_sid", "")
    except Exception as e:
        logger.error("Failed to send med reminder", patient_id=patient_id, error=str(e))
        message_sid = ""

    await checkin_repo.create_checkin_log(
        db,
        CheckinLogCreate(
            patient_id=patient_id,
            direction="outbound",
            channel="whatsapp",
            message_sid=message_sid,
            content=f"Medication reminder: {medication_name}",
        ),
    )

    logger.info("Medication reminder sent", patient_id=patient_id, medication=medication_name)
