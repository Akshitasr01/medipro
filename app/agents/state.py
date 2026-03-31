from typing import Annotated, Literal, TypedDict

from langgraph.graph import add_messages


class PatientCareState(TypedDict):
    # Identity
    patient_id: str
    run_id: str
    trigger: Literal["document_upload", "scheduled_checkin", "whatsapp_inbound", "manual"]

    # Document intake
    document_ids: list[str]
    extracted_medical_info: dict | None
    extracted_billing_info: dict | None
    intake_needs_clarification: bool
    clarification_questions: list[str]

    # Care coordination
    checkin_response: dict | None
    symptom_assessment: dict | None
    emotional_state: str | None
    red_flags: list[str]
    escalation_required: bool

    # Logistics
    provider_search_results: list[dict]
    scheduled_appointments: list[dict]

    # Insurance
    bill_audit_results: dict | None
    coverage_issues: list[dict]
    appeal_drafts: list[dict]

    # Med safety
    drug_interactions: list[dict]
    adherence_status: dict | None
    medication_alerts: list[str]

    # Recovery audit
    recovery_checklist: list[dict]
    recovery_complete: bool

    # Orchestration
    completed_agents: list[str]
    next_agents: list[str]
    errors: list[dict]
    messages: Annotated[list, add_messages]


def create_initial_state(
    patient_id: str,
    run_id: str,
    trigger: str,
    document_ids: list[str] | None = None,
) -> PatientCareState:
    return PatientCareState(
        patient_id=patient_id,
        run_id=run_id,
        trigger=trigger,
        document_ids=document_ids or [],
        extracted_medical_info=None,
        extracted_billing_info=None,
        intake_needs_clarification=False,
        clarification_questions=[],
        checkin_response=None,
        symptom_assessment=None,
        emotional_state=None,
        red_flags=[],
        escalation_required=False,
        provider_search_results=[],
        scheduled_appointments=[],
        bill_audit_results=None,
        coverage_issues=[],
        appeal_drafts=[],
        drug_interactions=[],
        adherence_status=None,
        medication_alerts=[],
        recovery_checklist=[],
        recovery_complete=False,
        completed_agents=[],
        next_agents=[],
        errors=[],
        messages=[],
    )
