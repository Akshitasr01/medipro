import json
from datetime import datetime, timezone

import structlog
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.recovery_audit.prompts import RECOVERY_AUDIT_PROMPT, RECOVERY_AUDIT_SYSTEM_PROMPT
from app.agents.state import PatientCareState
from app.db.connection import get_db
from app.db.repositories import patient_repo

logger = structlog.get_logger()


async def recovery_audit_node(state: PatientCareState) -> dict:
    """Recovery Audit Agent: evaluates overall recovery progress."""
    patient_id = state["patient_id"]
    logger.info("Recovery Audit agent started", patient_id=patient_id)

    db = get_db()

    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        return {
            "recovery_checklist": [],
            "recovery_complete": False,
            "completed_agents": [*state.get("completed_agents", []), "recovery_audit"],
        }

    # Build context from all agent results
    diagnoses = ", ".join(patient.diagnosis) if patient.diagnosis else "Not specified"
    medications = ", ".join(m.name for m in patient.medications) if patient.medications else "None"

    days_since_discharge = 0
    if patient.discharge_date:
        delta = datetime.now(timezone.utc) - patient.discharge_date
        days_since_discharge = delta.days

    follow_ups_text = "\n".join(
        f"  - {f.specialty}: {f.status}" + (f" (Due: {f.due_by})" if f.due_by else "")
        for f in patient.follow_up_appointments
    ) or "No follow-ups recorded"

    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=4096)

    prompt = RECOVERY_AUDIT_PROMPT.format(
        patient_id=patient_id,
        diagnoses=diagnoses,
        days_since_discharge=days_since_discharge,
        follow_ups_text=follow_ups_text,
        medications=medications,
        interactions_count=len(state.get("drug_interactions", [])),
        med_alerts=", ".join(state.get("medication_alerts", [])) or "None",
        red_flags=", ".join(state.get("red_flags", [])) or "None",
        escalation=state.get("escalation_required", False),
        emotional_state=state.get("emotional_state", "Not assessed"),
        billing_issues=json.dumps(state.get("bill_audit_results")) if state.get("bill_audit_results") else "None",
        coverage_issues=len(state.get("coverage_issues", [])),
        appeals_count=len(state.get("appeal_drafts", [])),
        agent_errors=json.dumps(state.get("errors", [])) if state.get("errors") else "None",
    )

    try:
        response = await llm.ainvoke([
            SystemMessage(content=RECOVERY_AUDIT_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        audit = json.loads(response.content)
    except json.JSONDecodeError:
        logger.warning("Failed to parse recovery audit LLM response")
        audit = {"recovery_score": 0, "checklist": [], "status": "at_risk"}
    except Exception as e:
        logger.error("Recovery audit LLM call failed", error=str(e))
        audit = {"recovery_score": 0, "checklist": [], "status": "at_risk"}

    recovery_complete = audit.get("status") == "completed"
    recovery_score = audit.get("recovery_score", 0)

    logger.info(
        "Recovery Audit completed",
        patient_id=patient_id,
        score=recovery_score,
        status=audit.get("status"),
        outstanding=len(audit.get("outstanding_items", [])),
    )

    return {
        "recovery_checklist": audit.get("checklist", []),
        "recovery_complete": recovery_complete,
        "completed_agents": [*state.get("completed_agents", []), "recovery_audit"],
    }
