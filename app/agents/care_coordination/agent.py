import json
from datetime import datetime, timezone

import structlog
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.care_coordination.prompts import (
    CARE_COORDINATION_SYSTEM_PROMPT,
    SYMPTOM_ANALYSIS_PROMPT,
)
from app.agents.state import PatientCareState
from app.db.connection import get_db
from app.db.repositories import alert_repo, checkin_repo, patient_repo
from app.models.alert import AlertCreate

logger = structlog.get_logger()


async def care_coordination_node(state: PatientCareState) -> dict:
    """Care Coordination Agent: daily check-ins, symptom tracking, red flag detection."""
    patient_id = state["patient_id"]
    logger.info("Care Coordination agent started", patient_id=patient_id)

    db = get_db()
    errors = []

    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        return {
            "errors": [*state.get("errors", []), {"agent": "care_coordination", "message": "Patient not found"}],
            "completed_agents": [*state.get("completed_agents", []), "care_coordination"],
        }

    # Get the patient's latest inbound message for analysis
    checkin_response = state.get("checkin_response")
    patient_response = ""

    if checkin_response:
        patient_response = checkin_response.get("message", "")
    elif state["trigger"] == "whatsapp_inbound":
        # Fetch the latest inbound check-in from DB
        latest = await checkin_repo.get_latest_checkin(db, patient_id, direction="inbound")
        if latest:
            patient_response = latest.content
        else:
            patient_response = "Patient initiated contact (no message body)"
    else:
        # For non-WhatsApp triggers (e.g., document_upload), skip symptom analysis
        logger.info("No check-in response to analyze", patient_id=patient_id)
        return {
            "symptom_assessment": None,
            "emotional_state": None,
            "red_flags": [],
            "escalation_required": False,
            "completed_agents": [*state.get("completed_agents", []), "care_coordination"],
        }

    # Get previous check-in context
    previous_checkin = "No previous check-in data available"
    previous = await checkin_repo.get_latest_checkin(db, patient_id, direction="inbound")
    if previous and previous.parsed_response:
        symptoms = previous.parsed_response.symptoms_reported
        previous_checkin = f"Symptoms: {', '.join(symptoms)}" if symptoms else "No concerns"

    # Build context
    diagnoses = ", ".join(patient.diagnosis) if patient.diagnosis else "Not specified"
    medications = ", ".join(m.name for m in patient.medications) if patient.medications else "None"
    days_since_discharge = 0
    if patient.discharge_date:
        delta = datetime.now(timezone.utc) - patient.discharge_date
        days_since_discharge = delta.days

    # Analyze via Claude
    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=4096)

    prompt = SYMPTOM_ANALYSIS_PROMPT.format(
        diagnoses=diagnoses,
        medications=medications,
        days_since_discharge=days_since_discharge,
        previous_checkin=previous_checkin,
        patient_response=patient_response,
    )

    try:
        response = await llm.ainvoke([
            SystemMessage(content=CARE_COORDINATION_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        analysis = json.loads(response.content)
    except json.JSONDecodeError:
        logger.warning("Failed to parse care coordination LLM response")
        analysis = {"red_flags_detected": [], "escalation_required": False}
    except Exception as e:
        logger.error("Care coordination LLM call failed", error=str(e))
        errors.append({"agent": "care_coordination", "message": str(e)})
        analysis = {"red_flags_detected": [], "escalation_required": False}

    # Process findings
    red_flags = [rf["flag"] for rf in analysis.get("red_flags_detected", [])]
    escalation_required = analysis.get("escalation_required", False)

    # Send follow-up reply to the patient if we have one
    follow_up_msg = analysis.get("follow_up_message")
    if follow_up_msg and patient.phone:
        try:
            from app.services.whatsapp import send_whatsapp_message
            await send_whatsapp_message(patient.phone, follow_up_msg)
        except Exception as e:
            logger.error("Failed to send follow-up WhatsApp", error=str(e))

    # Create alerts
    for alert_data in analysis.get("alerts_to_generate", []):
        try:
            await alert_repo.create_alert(
                db,
                AlertCreate(
                    patient_id=patient_id,
                    run_id=state["run_id"],
                    type="red_flag" if alert_data.get("severity") == "critical" else "appointment_reminder",
                    severity=alert_data.get("severity", "info"),
                    title=alert_data.get("title", "Care Coordination Alert"),
                    description=alert_data.get("description", ""),
                ),
            )
        except Exception as e:
            logger.error("Failed to create care alert", error=str(e))

    # Execute clinical escalation if red flags detected
    if escalation_required:
        try:
            from app.services.escalation import execute_clinical_escalation
            await execute_clinical_escalation(
                patient_id=patient_id,
                run_id=state["run_id"],
                red_flags=red_flags,
                symptoms=analysis.get("symptoms_reported"),
            )
        except Exception as e:
            logger.error("Clinical escalation failed", error=str(e))
            errors.append({"agent": "care_coordination", "message": f"Escalation failed: {e}"})

    # Update the check-in log with parsed response
    if state["trigger"] == "whatsapp_inbound":
        latest = await checkin_repo.get_latest_checkin(db, patient_id, direction="inbound")
        if latest:
            from app.models.checkin import ParsedResponse
            parsed = ParsedResponse(
                symptoms_reported=[s.get("symptom", "") for s in analysis.get("symptoms_reported", [])],
                pain_level=analysis.get("pain_level") if isinstance(analysis.get("pain_level"), int) else None,
                emotional_state=analysis.get("emotional_state"),
                medication_taken=analysis.get("medication_adherence", {}).get("taking_as_prescribed"),
                free_text=patient_response,
            )
            await checkin_repo.update_parsed_response(db, latest.id, parsed)

    logger.info(
        "Care Coordination agent completed",
        patient_id=patient_id,
        red_flags=len(red_flags),
        escalation=escalation_required,
    )

    return {
        "symptom_assessment": {
            "symptoms": analysis.get("symptoms_reported", []),
            "pain_level": analysis.get("pain_level"),
            "adherence": analysis.get("medication_adherence"),
        },
        "emotional_state": analysis.get("emotional_state"),
        "red_flags": red_flags,
        "escalation_required": escalation_required,
        "completed_agents": [*state.get("completed_agents", []), "care_coordination"],
        "errors": [*state.get("errors", []), *errors],
    }
