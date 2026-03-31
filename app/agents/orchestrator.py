"""LangGraph orchestrator for the multi-agent care system.

Graph topology:
  START → intake → [clarification | router]
  router → fan-out to [med_safety, insurance, care_coordination, logistics]
  agents → aggregator → [router (if more needed) | recovery_audit]
  recovery_audit → persist_results → END
"""

import asyncio
import uuid
from datetime import datetime, timezone

import structlog
from langgraph.graph import END, StateGraph

from app.agents.care_coordination.agent import care_coordination_node
from app.agents.insurance.agent import insurance_node
from app.agents.intake.agent import intake_node
from app.agents.logistics.agent import logistics_node
from app.agents.med_safety.agent import med_safety_node
from app.agents.recovery_audit.agent import recovery_audit_node
from app.agents.router import (
    route_after_aggregator,
    route_after_intake,
    route_to_agents,
    router_node,
)
from app.agents.state import PatientCareState, create_initial_state
from app.db.connection import get_db
from app.db.repositories import patient_repo, progress_repo
from app.models.patient import FollowUpAppointment, Medication, PatientUpdate
from app.models.progress import AgentInvocation, ProgressCreate

logger = structlog.get_logger()


# --- Aggregator + Persist nodes ---


async def aggregator_node(state: PatientCareState) -> dict:
    """Merge results from parallel agents and decide if more routing is needed."""
    completed = state.get("completed_agents", [])
    errors = state.get("errors", [])

    logger.info(
        "Aggregator merging results",
        completed_agents=completed,
        errors=len(errors),
        escalation=state.get("escalation_required", False),
    )

    # Track agent completions in progress
    db = get_db()
    run_id = state["run_id"]
    for agent_name in completed:
        if agent_name == "intake":
            continue  # Already tracked
        agent_errors = [e for e in errors if e.get("agent") == agent_name]
        status = "error" if agent_errors else "success"
        error_msg = agent_errors[0].get("message") if agent_errors else None
        try:
            await progress_repo.update_agent_status(db, run_id, agent_name, status, error_msg)
        except Exception:
            pass  # Agent may not have been registered yet

    return {}


async def persist_results_node(state: PatientCareState) -> dict:
    """Persist final results to MongoDB."""
    db = get_db()
    run_id = state["run_id"]
    patient_id = state["patient_id"]

    # Update patient record with extracted data
    medical_info = state.get("extracted_medical_info")
    if medical_info:
        medications = []
        for med in medical_info.get("medications", []):
            medications.append(Medication(
                name=med.get("name", "Unknown"),
                dosage=med.get("dosage", ""),
                frequency=med.get("frequency", ""),
                prescribing_doctor=med.get("prescribing_doctor", ""),
            ))

        follow_ups = []
        for fu in medical_info.get("follow_up_appointments", []):
            follow_ups.append(FollowUpAppointment(
                specialty=fu.get("specialty", "General"),
            ))

        diagnosis_data = medical_info.get("diagnosis", {})
        diagnosis_list = []
        if diagnosis_data.get("primary"):
            diagnosis_list.append(diagnosis_data["primary"])
        diagnosis_list.extend(diagnosis_data.get("secondary", []))

        update = PatientUpdate(
            medications=medications if medications else None,
            follow_up_appointments=follow_ups if follow_ups else None,
            diagnosis=diagnosis_list if diagnosis_list else None,
        )
        await patient_repo.update_patient(db, patient_id, update)

    # Store recovery audit results
    recovery_checklist = state.get("recovery_checklist", [])
    state_snapshot = {
        "completed_agents": state.get("completed_agents", []),
        "drug_interactions": len(state.get("drug_interactions", [])),
        "medication_alerts": state.get("medication_alerts", []),
        "red_flags": state.get("red_flags", []),
        "escalation_required": state.get("escalation_required", False),
        "recovery_complete": state.get("recovery_complete", False),
        "bill_audit_results": state.get("bill_audit_results"),
        "coverage_issues": len(state.get("coverage_issues", [])),
        "appeal_drafts": len(state.get("appeal_drafts", [])),
        "provider_recommendations": len(state.get("provider_search_results", [])),
    }

    # Determine final status
    status = "completed"
    if state.get("intake_needs_clarification"):
        status = "awaiting_clarification"
    elif state.get("escalation_required"):
        status = "completed"  # Completed but with escalation alerts
    elif state.get("errors") and not state.get("completed_agents"):
        status = "failed"

    await progress_repo.update_run_status(db, run_id, status, state_snapshot)

    logger.info(
        "Results persisted",
        run_id=run_id,
        status=status,
        agents_completed=len(state.get("completed_agents", [])),
    )
    return {}


async def request_clarification_node(state: PatientCareState) -> dict:
    """Send clarification questions back to the patient."""
    logger.info(
        "Requesting clarification",
        patient_id=state["patient_id"],
        questions=state.get("clarification_questions", []),
    )
    # TODO: Integrate with WhatsApp in Phase 3
    return {}


# --- Build the graph ---


def build_graph() -> StateGraph:
    """Build the full LangGraph StateGraph for the orchestrator.

    Graph:
      START → intake
      intake → [request_clarification | router]
      router → [med_safety | insurance | care_coordination | logistics] (parallel via Send)
      each agent → aggregator
      aggregator → [router (re-route) | recovery_audit]
      recovery_audit → persist_results → END
      request_clarification → persist_results → END
    """
    graph = StateGraph(PatientCareState)

    # Add all nodes
    graph.add_node("intake", intake_node)
    graph.add_node("router", router_node)
    graph.add_node("request_clarification", request_clarification_node)
    graph.add_node("med_safety", med_safety_node)
    graph.add_node("insurance", insurance_node)
    graph.add_node("care_coordination", care_coordination_node)
    graph.add_node("logistics", logistics_node)
    graph.add_node("aggregator", aggregator_node)
    graph.add_node("recovery_audit", recovery_audit_node)
    graph.add_node("persist_results", persist_results_node)

    # Entry point
    graph.set_entry_point("intake")

    # After intake: clarify or route
    graph.add_conditional_edges(
        "intake",
        route_after_intake,
        {
            "request_clarification": "request_clarification",
            "router": "router",
        },
    )

    # Router fans out to agents in parallel
    graph.add_conditional_edges("router", route_to_agents)

    # All agents converge to aggregator
    graph.add_edge("med_safety", "aggregator")
    graph.add_edge("insurance", "aggregator")
    graph.add_edge("care_coordination", "aggregator")
    graph.add_edge("logistics", "aggregator")

    # Aggregator decides: re-route or finalize
    graph.add_conditional_edges(
        "aggregator",
        route_after_aggregator,
        {
            "router": "router",
            "recovery_audit": "recovery_audit",
        },
    )

    # Recovery audit → persist → END
    graph.add_edge("recovery_audit", "persist_results")
    graph.add_edge("request_clarification", "persist_results")
    graph.add_edge("persist_results", END)

    return graph


# Compile the graph once at module level
compiled_graph = build_graph().compile()


# --- Public API ---


async def run_orchestrator(
    patient_id: str,
    trigger: str,
    document_ids: list[str] | None = None,
) -> str:
    """Run the orchestrator graph for a patient. Returns the run_id."""
    db = get_db()
    run_id = str(uuid.uuid4())

    # Create progress record
    await progress_repo.create_progress(
        db,
        ProgressCreate(patient_id=patient_id, run_id=run_id, trigger=trigger),
    )

    # Track intake agent start
    await progress_repo.add_agent_invocation(
        db,
        run_id,
        AgentInvocation(agent="intake", started_at=datetime.now(timezone.utc)),
    )

    state = create_initial_state(
        patient_id=patient_id,
        run_id=run_id,
        trigger=trigger,
        document_ids=document_ids,
    )

    try:
        await compiled_graph.ainvoke(state)
        await progress_repo.update_agent_status(db, run_id, "intake", "success")
        logger.info("Orchestrator completed", run_id=run_id, patient_id=patient_id)
    except Exception as e:
        logger.error("Orchestrator failed", run_id=run_id, error=str(e))
        await progress_repo.update_run_status(db, run_id, "failed")
        await progress_repo.update_agent_status(db, run_id, "intake", "error", str(e))
        raise

    return run_id


async def run_orchestrator_background(
    db,
    patient_id: str,
    trigger: str,
    document_ids: list[str] | None = None,
) -> str:
    """Launch the orchestrator as a background task and return the run_id immediately."""
    run_id = str(uuid.uuid4())

    await progress_repo.create_progress(
        db,
        ProgressCreate(patient_id=patient_id, run_id=run_id, trigger=trigger),
    )

    asyncio.create_task(
        _run_orchestrator_task(patient_id, run_id, trigger, document_ids)
    )

    return run_id


async def _run_orchestrator_task(
    patient_id: str,
    run_id: str,
    trigger: str,
    document_ids: list[str] | None,
) -> None:
    """Background task that runs the full orchestrator graph."""
    db = get_db()

    # Register initial agent invocations
    await progress_repo.add_agent_invocation(
        db,
        run_id,
        AgentInvocation(agent="intake", started_at=datetime.now(timezone.utc)),
    )

    state = create_initial_state(
        patient_id=patient_id,
        run_id=run_id,
        trigger=trigger,
        document_ids=document_ids,
    )

    try:
        result = await compiled_graph.ainvoke(state)

        # Register all agent invocations that ran
        for agent_name in result.get("completed_agents", []):
            if agent_name != "intake":
                try:
                    await progress_repo.add_agent_invocation(
                        db,
                        run_id,
                        AgentInvocation(
                            agent=agent_name,
                            started_at=datetime.now(timezone.utc),
                            completed_at=datetime.now(timezone.utc),
                            status="success",
                        ),
                    )
                except Exception:
                    pass

        await progress_repo.update_agent_status(db, run_id, "intake", "success")
        logger.info("Background orchestrator completed", run_id=run_id)

    except Exception as e:
        logger.error("Background orchestrator failed", run_id=run_id, error=str(e))
        await progress_repo.update_run_status(db, run_id, "failed")
        await progress_repo.update_agent_status(db, run_id, "intake", "error", str(e))
