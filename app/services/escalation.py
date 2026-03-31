"""Clinical escalation service.

Handles urgent clinical escalations when red flags are detected:
1. Generates a clinical summary for the physician
2. Sends urgent WhatsApp alert to the physician
3. Notifies family members
4. Creates high-priority alerts in the system
5. Triggers logistics agent for urgent appointment scheduling
"""

import structlog
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from app.db.connection import get_db
from app.db.repositories import alert_repo, patient_repo
from app.models.alert import AlertCreate, AlertRecipient
from app.services.whatsapp import send_escalation_alert, send_family_alert

logger = structlog.get_logger()

ESCALATION_SUMMARY_PROMPT = """Generate a concise clinical summary for a physician about an urgent patient escalation.

## Patient Information:
- **Name:** {patient_name}
- **Diagnoses:** {diagnoses}
- **Current Medications:** {medications}
- **Days since discharge:** {days_since_discharge}

## Red Flags Detected:
{red_flags}

## Recent Symptoms:
{symptoms}

Write a brief, clinical-style summary (under 200 words) suitable for a physician.
Include:
1. Patient identification and context
2. Red flags detected with clinical significance
3. Relevant medication context
4. Recommended immediate actions

Return ONLY the summary text.
"""


async def execute_clinical_escalation(
    patient_id: str,
    run_id: str,
    red_flags: list[str],
    symptoms: list[dict] | None = None,
) -> dict:
    """Execute a full clinical escalation workflow.

    Returns:
        Dict with escalation details (alerts created, notifications sent).
    """
    db = get_db()

    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        logger.error("Escalation failed: patient not found", patient_id=patient_id)
        return {"status": "error", "message": "Patient not found"}

    # Step 1: Generate clinical summary
    summary = await _generate_clinical_summary(patient, red_flags, symptoms)

    # Step 2: Create critical alert with all recipients
    recipients = []

    # Add physician
    if patient.primary_physician:
        recipients.append(AlertRecipient(
            type="physician",
            contact=patient.primary_physician.phone,
        ))

    # Add family emergency contacts
    for contact in patient.emergency_contacts:
        recipients.append(AlertRecipient(
            type="family",
            contact=contact.phone,
        ))

    # Add patient themselves
    recipients.append(AlertRecipient(type="patient", contact=patient.phone))

    alert = await alert_repo.create_alert(
        db,
        AlertCreate(
            patient_id=patient_id,
            run_id=run_id,
            type="red_flag",
            severity="critical",
            title="CLINICAL ESCALATION",
            description=summary,
            recipients=recipients,
        ),
    )

    # Step 3: Send notifications
    notifications_sent = []

    # Notify physician via WhatsApp
    if patient.primary_physician and patient.primary_physician.phone:
        try:
            await send_escalation_alert(
                to_phone=patient.primary_physician.phone,
                patient_name=patient.name,
                red_flags=red_flags,
                summary=summary,
            )
            notifications_sent.append({"type": "physician", "status": "sent"})
        except Exception as e:
            logger.error("Failed to notify physician", error=str(e))
            notifications_sent.append({"type": "physician", "status": "failed", "error": str(e)})

    # Notify family members
    for contact in patient.emergency_contacts:
        try:
            await send_family_alert(
                to_phone=contact.phone,
                patient_name=patient.name,
                alert_title="Urgent Health Alert",
                alert_description=(
                    f"Red flags have been detected for {patient.name}. "
                    f"The care team has been notified. "
                    f"Please check in with {patient.name} and contact their doctor if needed."
                ),
            )
            notifications_sent.append({"type": "family", "contact": contact.name, "status": "sent"})
        except Exception as e:
            logger.error("Failed to notify family", contact=contact.name, error=str(e))
            notifications_sent.append({"type": "family", "contact": contact.name, "status": "failed"})

    logger.warning(
        "Clinical escalation executed",
        patient_id=patient_id,
        red_flags=red_flags,
        notifications=len(notifications_sent),
    )

    return {
        "status": "escalated",
        "alert_id": alert.id,
        "summary": summary,
        "notifications_sent": notifications_sent,
        "red_flags": red_flags,
    }


async def _generate_clinical_summary(patient, red_flags: list[str], symptoms: list[dict] | None) -> str:
    """Generate a clinical summary using Claude."""
    from datetime import datetime, timezone

    diagnoses = ", ".join(patient.diagnosis) if patient.diagnosis else "Not specified"
    medications = ", ".join(
        f"{m.name} {m.dosage} {m.frequency}".strip() for m in patient.medications
    ) if patient.medications else "None recorded"

    days_since_discharge = 0
    if patient.discharge_date:
        delta = datetime.now(timezone.utc) - patient.discharge_date
        days_since_discharge = delta.days

    flags_text = "\n".join(f"  - {f}" for f in red_flags)
    symptoms_text = "None reported"
    if symptoms:
        symptoms_text = "\n".join(
            f"  - {s.get('symptom', 'Unknown')}: {s.get('severity', 'unknown')} severity"
            for s in symptoms
        )

    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=512)

    try:
        response = await llm.ainvoke([
            SystemMessage(content="You are a clinical documentation specialist."),
            HumanMessage(content=ESCALATION_SUMMARY_PROMPT.format(
                patient_name=patient.name,
                diagnoses=diagnoses,
                medications=medications,
                days_since_discharge=days_since_discharge,
                red_flags=flags_text,
                symptoms=symptoms_text,
            )),
        ])
        return response.content.strip()
    except Exception as e:
        logger.error("Failed to generate clinical summary", error=str(e))
        # Fallback summary
        return (
            f"URGENT: Patient {patient.name} (discharged {days_since_discharge} days ago, "
            f"diagnosed with {diagnoses}) has triggered clinical escalation. "
            f"Red flags: {', '.join(red_flags)}. Immediate physician review required."
        )
