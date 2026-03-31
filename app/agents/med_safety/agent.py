import json

import structlog
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.med_safety.prompts import MED_SAFETY_ANALYSIS_PROMPT, MED_SAFETY_SYSTEM_PROMPT
from app.agents.med_safety.tools import resolve_drug_identifiers
from app.agents.state import PatientCareState
from app.db.connection import get_db
from app.db.repositories import alert_repo, patient_repo
from app.models.alert import AlertCreate

logger = structlog.get_logger()


async def med_safety_node(state: PatientCareState) -> dict:
    """Med-Safety Agent: checks drug interactions, contraindications, and adherence."""
    patient_id = state["patient_id"]
    logger.info("Med-Safety agent started", patient_id=patient_id)

    db = get_db()
    errors = []

    # Get patient data
    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        return {
            "errors": [*state.get("errors", []), {"agent": "med_safety", "message": "Patient not found"}],
            "completed_agents": [*state.get("completed_agents", []), "med_safety"],
        }

    # Gather medication list from patient record + extracted data
    medications = []
    for med in patient.medications:
        medications.append({"name": med.name, "dosage": med.dosage, "frequency": med.frequency})

    # Also check extracted medical info from intake
    medical_info = state.get("extracted_medical_info") or {}
    for med in medical_info.get("medications", []):
        if not any(m["name"].lower() == med.get("name", "").lower() for m in medications):
            medications.append({
                "name": med.get("name", ""),
                "dosage": med.get("dosage", ""),
                "frequency": med.get("frequency", ""),
            })

    if not medications:
        logger.info("No medications to check", patient_id=patient_id)
        return {
            "drug_interactions": [],
            "medication_alerts": [],
            "completed_agents": [*state.get("completed_agents", []), "med_safety"],
        }

    # Step 1: Resolve drug identifiers and get class info via RxNav API
    drug_names = [m["name"] for m in medications if m["name"]]
    interaction_results = {}
    try:
        interaction_results = await resolve_drug_identifiers.ainvoke({"drug_names": drug_names})
    except Exception as e:
        logger.error("Drug resolution failed", error=str(e))
        errors.append({"agent": "med_safety", "message": f"RxNav API error: {e}"})

    # Step 2: Use Claude to analyze the full medication regimen
    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=4096)

    medications_text = "\n".join(
        f"  - {m['name']} {m['dosage']} {m['frequency']}" for m in medications
    )
    diagnoses = ", ".join(patient.diagnosis) if patient.diagnosis else "Not specified"

    prompt = MED_SAFETY_ANALYSIS_PROMPT.format(
        patient_id=patient_id,
        diagnoses=diagnoses,
        medications_text=medications_text,
        interaction_results=json.dumps(interaction_results, indent=2),
    )

    try:
        response = await llm.ainvoke([
            SystemMessage(content=MED_SAFETY_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])

        analysis = json.loads(response.content)
    except json.JSONDecodeError:
        logger.warning("Failed to parse med-safety LLM response as JSON")
        analysis = {"drug_interactions": [], "alerts_to_generate": []}
    except Exception as e:
        logger.error("Med-safety LLM call failed", error=str(e))
        errors.append({"agent": "med_safety", "message": str(e)})
        analysis = {"drug_interactions": [], "alerts_to_generate": []}

    # Step 3: Create alerts for findings
    drug_interactions = analysis.get("drug_interactions", [])
    medication_alerts = []

    for alert_data in analysis.get("alerts_to_generate", []):
        try:
            alert = await alert_repo.create_alert(
                db,
                AlertCreate(
                    patient_id=patient_id,
                    run_id=state["run_id"],
                    type="drug_interaction",
                    severity=alert_data.get("severity", "warning"),
                    title=alert_data.get("title", "Medication Safety Alert"),
                    description=alert_data.get("description", ""),
                ),
            )
            medication_alerts.append(alert.title)
            logger.info("Med-safety alert created", alert_id=alert.id, title=alert.title)
        except Exception as e:
            logger.error("Failed to create alert", error=str(e))

    # Create critical alerts for serious interactions found by RxNav
    for interaction in interaction_results.get("interactions", []):
        if interaction.get("severity") in ("high", "High", "HIGH"):
            try:
                drugs = interaction.get("drugs", [])
                alert = await alert_repo.create_alert(
                    db,
                    AlertCreate(
                        patient_id=patient_id,
                        run_id=state["run_id"],
                        type="drug_interaction",
                        severity="critical",
                        title=f"Drug Interaction: {' + '.join(drugs)}",
                        description=interaction.get("description", "Potentially dangerous interaction detected"),
                    ),
                )
                medication_alerts.append(alert.title)
            except Exception as e:
                logger.error("Failed to create RxNav alert", error=str(e))

    logger.info(
        "Med-Safety agent completed",
        patient_id=patient_id,
        interactions=len(drug_interactions),
        alerts=len(medication_alerts),
    )

    return {
        "drug_interactions": drug_interactions,
        "adherence_status": {
            "recommendations": analysis.get("adherence_recommendations", []),
            "overall_risk": analysis.get("overall_risk_level", "LOW"),
        },
        "medication_alerts": medication_alerts,
        "completed_agents": [*state.get("completed_agents", []), "med_safety"],
        "errors": [*state.get("errors", []), *errors],
    }
