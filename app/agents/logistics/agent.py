import json

import structlog
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.logistics.prompts import LOGISTICS_SYSTEM_PROMPT, PROVIDER_SEARCH_PROMPT
from app.agents.logistics.tools import book_appointment, prefill_intake_form, search_providers
from app.agents.state import PatientCareState
from app.db.connection import get_db
from app.db.repositories import alert_repo, patient_repo
from app.models.alert import AlertCreate

logger = structlog.get_logger()


async def logistics_node(state: PatientCareState) -> dict:
    """Logistics Execution Agent: finds providers, schedules appointments."""
    patient_id = state["patient_id"]
    logger.info("Logistics agent started", patient_id=patient_id)

    db = get_db()
    errors = []

    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        return {
            "errors": [*state.get("errors", []), {"agent": "logistics", "message": "Patient not found"}],
            "completed_agents": [*state.get("completed_agents", []), "logistics"],
        }

    # Check for follow-up appointments to schedule
    pending_follow_ups = [
        f for f in patient.follow_up_appointments if f.status == "pending"
    ]

    if not pending_follow_ups and not state.get("escalation_required"):
        logger.info("No pending follow-ups to schedule", patient_id=patient_id)
        return {
            "provider_search_results": [],
            "scheduled_appointments": state.get("scheduled_appointments", []),
            "completed_agents": [*state.get("completed_agents", []), "logistics"],
        }

    # Step 1: Search for providers for each needed specialty
    insurance_network = ""
    if patient.insurance:
        insurance_network = patient.insurance.provider

    all_results = []
    for follow_up in pending_follow_ups:
        try:
            raw = await search_providers.ainvoke({
                "specialty": follow_up.specialty,
                "insurance_network": insurance_network,
                "city": "",
                "max_fee": 0,
                "limit": 5,
            })
            result = json.loads(raw)
            providers = result.get("providers", [])
            all_results.append({
                "specialty": follow_up.specialty,
                "providers_found": len(providers),
                "providers": providers,
            })
        except Exception as e:
            logger.error("Provider search failed", specialty=follow_up.specialty, error=str(e))
            errors.append({"agent": "logistics", "message": f"Search failed for {follow_up.specialty}: {e}"})

    # Step 2: If escalation is required, search for urgent care
    if state.get("escalation_required"):
        try:
            raw = await search_providers.ainvoke({
                "specialty": "Urgent Care",
                "insurance_network": insurance_network,
                "city": "",
                "max_fee": 0,
                "limit": 3,
            })
            result = json.loads(raw)
            all_results.append({
                "specialty": "Urgent Care (Escalation)",
                "providers_found": result.get("total", 0),
                "providers": result.get("providers", []),
            })
        except Exception as e:
            logger.error("Urgent care search failed", error=str(e))

    # Step 3: Use LLM to prioritize and recommend
    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=4096)

    follow_ups_text = "\n".join(
        f"  - {f.specialty} (Due: {f.due_by or 'Not specified'}, Status: {f.status})"
        for f in pending_follow_ups
    )

    urgency_context = "Routine follow-up scheduling"
    if state.get("escalation_required"):
        urgency_context = f"URGENT: Clinical escalation. Red flags: {', '.join(state.get('red_flags', []))}"

    prompt = PROVIDER_SEARCH_PROMPT.format(
        patient_id=patient_id,
        location=f"Patient area",
        insurance=insurance_network or "Not specified",
        follow_ups_text=follow_ups_text,
        urgency_context=urgency_context,
    )

    # Append actual search results to the prompt
    prompt += f"\n\n## Provider Search Results:\n{json.dumps(all_results, indent=2)}"

    try:
        response = await llm.ainvoke([
            SystemMessage(content=LOGISTICS_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        recommendations = json.loads(response.content)
    except json.JSONDecodeError:
        logger.warning("Failed to parse logistics LLM response")
        recommendations = {"provider_recommendations": [], "scheduling_priorities": []}
    except Exception as e:
        logger.error("Logistics LLM call failed", error=str(e))
        errors.append({"agent": "logistics", "message": str(e)})
        recommendations = {"provider_recommendations": [], "scheduling_priorities": []}

    # Step 4: Pre-fill intake form
    try:
        form_json = await prefill_intake_form.ainvoke({"patient_id": patient_id})
        intake_form = json.loads(form_json)
    except Exception as e:
        logger.error("Intake form pre-fill failed", error=str(e))
        intake_form = None

    # Create alerts for scheduling recommendations
    for alert_data in recommendations.get("alerts_to_generate", []):
        try:
            await alert_repo.create_alert(
                db,
                AlertCreate(
                    patient_id=patient_id,
                    run_id=state["run_id"],
                    type="appointment_reminder",
                    severity=alert_data.get("severity", "info"),
                    title=alert_data.get("title", "Scheduling Alert"),
                    description=alert_data.get("description", ""),
                ),
            )
        except Exception as e:
            logger.error("Failed to create logistics alert", error=str(e))

    logger.info(
        "Logistics agent completed",
        patient_id=patient_id,
        specialties_searched=len(all_results),
        recommendations=len(recommendations.get("provider_recommendations", [])),
    )

    return {
        "provider_search_results": all_results,
        "scheduled_appointments": state.get("scheduled_appointments", []),
        "completed_agents": [*state.get("completed_agents", []), "logistics"],
        "errors": [*state.get("errors", []), *errors],
    }
