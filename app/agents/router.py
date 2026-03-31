"""Conditional edge logic and LLM-based routing for the orchestrator graph."""

import json

import structlog
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.types import Send

from app.agents.state import PatientCareState

logger = structlog.get_logger()

ROUTER_SYSTEM_PROMPT = """You are the autonomous orchestrator for a post-discharge patient care system.
Your job is to decide which specialized agents should process this patient's data.

## Available Agents:
1. **med_safety** — Check drug interactions, contraindications, adherence monitoring.
   Trigger when: Patient has prescribed medications.
2. **insurance** — Audit bills, check coverage, identify overcharges, draft appeals.
   Trigger when: Billing/insurance documents have been processed.
3. **care_coordination** — Daily check-ins, symptom tracking, red flag detection.
   Trigger when: Trigger is a WhatsApp inbound message or scheduled check-in.
4. **logistics** — Find providers, schedule appointments based on follow-up needs.
   Trigger when: Patient has pending follow-up appointments, or escalation requires urgent care.

## Decision Rules:
- Select ALL agents that are relevant — they run in parallel.
- If no agents are needed, return an empty list.
- Never select an agent that has already completed (check completed_agents).
- For document_upload triggers: typically med_safety + insurance (if billing exists) + logistics (if follow-ups exist).
- For whatsapp_inbound triggers: typically care_coordination, possibly logistics if escalation.
- For scheduled_checkin triggers: care_coordination.

Return ONLY a JSON array of agent names, e.g.: ["med_safety", "insurance"]
"""

ROUTER_PROMPT = """Decide which agents to invoke for this patient state.

Trigger: {trigger}
Completed agents: {completed_agents}
Has medical info: {has_medical}
Has medications: {has_medications}
Has billing info: {has_billing}
Has pending follow-ups: {has_follow_ups}
Has check-in response: {has_checkin}
Escalation required: {escalation}
Red flags: {red_flags}

Return ONLY a JSON array of agent names to invoke next.
"""

AGENT_NODE_MAP = {
    "med_safety": "med_safety",
    "insurance": "insurance",
    "care_coordination": "care_coordination",
    "logistics": "logistics",
}


def route_after_intake(state: PatientCareState) -> str:
    """Decide next step after intake agent completes."""
    if state.get("intake_needs_clarification"):
        logger.info("Intake needs clarification, requesting from patient")
        return "request_clarification"
    return "router"


async def router_node(state: PatientCareState) -> dict:
    """LLM-based router that decides which agents to invoke."""
    completed = state.get("completed_agents", [])
    medical_info = state.get("extracted_medical_info") or {}
    billing_info = state.get("extracted_billing_info")

    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=256)

    prompt = ROUTER_PROMPT.format(
        trigger=state["trigger"],
        completed_agents=completed,
        has_medical=bool(medical_info),
        has_medications=bool(medical_info.get("medications")),
        has_billing=bool(billing_info),
        has_follow_ups=bool(medical_info.get("follow_up_appointments")),
        has_checkin=bool(state.get("checkin_response")),
        escalation=state.get("escalation_required", False),
        red_flags=state.get("red_flags", []),
    )

    try:
        response = await llm.ainvoke([
            SystemMessage(content=ROUTER_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        # Parse the JSON array from the response
        content = response.content.strip()
        # Handle markdown code blocks
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        next_agents = json.loads(content)

        # Filter out already completed agents and validate names
        next_agents = [
            a for a in next_agents
            if a in AGENT_NODE_MAP and a not in completed
        ]
    except Exception as e:
        logger.warning("LLM routing failed, falling back to rule-based", error=str(e))
        next_agents = _rule_based_routing(state, completed)

    logger.info("Router decided", next_agents=next_agents)
    return {"next_agents": next_agents}


def _rule_based_routing(state: PatientCareState, completed: list[str]) -> list[str]:
    """Fallback rule-based routing if LLM fails."""
    agents = []
    medical_info = state.get("extracted_medical_info") or {}

    if medical_info.get("medications") and "med_safety" not in completed:
        agents.append("med_safety")

    if state.get("extracted_billing_info") and "insurance" not in completed:
        agents.append("insurance")

    if state["trigger"] in ("whatsapp_inbound", "scheduled_checkin") and "care_coordination" not in completed:
        agents.append("care_coordination")

    if medical_info.get("follow_up_appointments") and "logistics" not in completed:
        agents.append("logistics")

    if state.get("escalation_required") and "logistics" not in completed:
        agents.append("logistics")

    return agents


def route_to_agents(state: PatientCareState) -> list[Send]:
    """Fan out to selected agents in parallel using LangGraph Send()."""
    next_agents = state.get("next_agents", [])

    if not next_agents:
        return [Send("recovery_audit", state)]

    sends = []
    for agent_name in next_agents:
        if agent_name in AGENT_NODE_MAP:
            sends.append(Send(AGENT_NODE_MAP[agent_name], state))

    return sends if sends else [Send("recovery_audit", state)]


def route_after_aggregator(state: PatientCareState) -> str:
    """Decide whether to do another routing pass or finalize."""
    completed = set(state.get("completed_agents", []))
    next_agents = set(state.get("next_agents", []))

    # If escalation was detected during this pass, we may need logistics
    if state.get("escalation_required") and "logistics" not in completed:
        return "router"

    # All requested agents completed — proceed to recovery audit
    return "recovery_audit"
