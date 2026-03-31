import json

import structlog
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.insurance.prompts import BILL_AUDIT_PROMPT, INSURANCE_SYSTEM_PROMPT
from app.agents.insurance.tools import (
    check_insurance_coverage,
    compare_bill_to_discharge,
    generate_appeal_letter,
)
from app.agents.state import PatientCareState
from app.db.connection import get_db
from app.db.repositories import alert_repo, patient_repo
from app.models.alert import AlertCreate

logger = structlog.get_logger()


async def insurance_node(state: PatientCareState) -> dict:
    """Insurance Advocate Agent: audits bills, checks coverage, drafts appeals."""
    patient_id = state["patient_id"]
    logger.info("Insurance agent started", patient_id=patient_id)

    db = get_db()
    errors = []

    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        return {
            "errors": [*state.get("errors", []), {"agent": "insurance", "message": "Patient not found"}],
            "completed_agents": [*state.get("completed_agents", []), "insurance"],
        }

    billing_info = state.get("extracted_billing_info")
    medical_info = state.get("extracted_medical_info") or {}

    if not billing_info:
        logger.info("No billing info to audit", patient_id=patient_id)
        return {
            "bill_audit_results": None,
            "coverage_issues": [],
            "appeal_drafts": [],
            "completed_agents": [*state.get("completed_agents", []), "insurance"],
        }

    # Step 1: Cross-reference bill against discharge summary
    bill_flags = {}
    line_items = billing_info.get("line_items", [])
    documented_procedures = medical_info.get("procedures_performed", [])

    if line_items and documented_procedures:
        try:
            raw = await compare_bill_to_discharge.ainvoke({
                "bill_line_items": line_items,
                "documented_procedures": documented_procedures,
            })
            bill_flags = json.loads(raw)
        except Exception as e:
            logger.error("Bill comparison failed", error=str(e))
            errors.append({"agent": "insurance", "message": f"Bill comparison: {e}"})

    # Step 2: Check insurance coverage for medications
    coverage_results = {}
    medications = [m.name for m in patient.medications] if patient.medications else []
    if medications and patient.insurance:
        try:
            raw = await check_insurance_coverage.ainvoke({
                "patient_id": patient_id,
                "items_to_check": medications,
            })
            coverage_results = json.loads(raw)
        except Exception as e:
            logger.error("Coverage check failed", error=str(e))
            errors.append({"agent": "insurance", "message": f"Coverage check: {e}"})

    # Step 3: LLM-powered comprehensive audit
    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=4096)

    diagnoses = ", ".join(patient.diagnosis) if patient.diagnosis else "Not specified"
    procedures = ", ".join(documented_procedures) or "Not documented"
    billing_text = json.dumps(billing_info, indent=2)
    insurance_text = json.dumps(patient.insurance.model_dump(), indent=2) if patient.insurance else "Not available"

    # Add tool results to the prompt context
    extra_context = ""
    if bill_flags:
        extra_context += f"\n\n## Bill vs Discharge Comparison:\n{json.dumps(bill_flags, indent=2)}"
    if coverage_results:
        extra_context += f"\n\n## Coverage Check Results:\n{json.dumps(coverage_results, indent=2)}"

    prompt = BILL_AUDIT_PROMPT.format(
        patient_id=patient_id,
        diagnoses=diagnoses,
        procedures=procedures,
        billing_text=billing_text,
        insurance_text=insurance_text,
    ) + extra_context

    try:
        response = await llm.ainvoke([
            SystemMessage(content=INSURANCE_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        audit = json.loads(response.content)
    except json.JSONDecodeError:
        logger.warning("Failed to parse insurance LLM response")
        audit = {"audit_summary": {}, "line_item_issues": [], "coverage_issues": []}
    except Exception as e:
        logger.error("Insurance LLM call failed", error=str(e))
        errors.append({"agent": "insurance", "message": str(e)})
        audit = {"audit_summary": {}, "line_item_issues": [], "coverage_issues": []}

    # Step 4: Generate appeal letter if recommended
    appeal_drafts = []
    if audit.get("appeal_recommended"):
        denied_items = [
            {
                "item": issue.get("item", "Unknown"),
                "amount": issue.get("billed_amount", 0),
                "denial_reason": issue.get("issue_type", "disputed"),
            }
            for issue in audit.get("line_item_issues", [])
        ]
        if denied_items:
            try:
                raw = await generate_appeal_letter.ainvoke({
                    "patient_id": patient_id,
                    "denied_items": denied_items,
                    "reason_for_appeal": audit.get("appeal_summary", "Services were medically necessary"),
                })
                appeal = json.loads(raw)
                appeal_drafts.append(appeal)
            except Exception as e:
                logger.error("Appeal generation failed", error=str(e))

    # Create alerts
    for alert_data in audit.get("alerts_to_generate", []):
        try:
            await alert_repo.create_alert(
                db,
                AlertCreate(
                    patient_id=patient_id,
                    run_id=state["run_id"],
                    type="billing_issue",
                    severity=alert_data.get("severity", "warning"),
                    title=alert_data.get("title", "Billing Issue"),
                    description=alert_data.get("description", ""),
                ),
            )
        except Exception as e:
            logger.error("Failed to create billing alert", error=str(e))

    logger.info(
        "Insurance agent completed",
        patient_id=patient_id,
        issues=len(audit.get("line_item_issues", [])),
        coverage_issues=len(audit.get("coverage_issues", [])),
        appeals=len(appeal_drafts),
    )

    return {
        "bill_audit_results": audit.get("audit_summary"),
        "coverage_issues": audit.get("coverage_issues", []),
        "appeal_drafts": appeal_drafts,
        "completed_agents": [*state.get("completed_agents", []), "insurance"],
        "errors": [*state.get("errors", []), *errors],
    }
