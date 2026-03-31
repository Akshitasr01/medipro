"""Tests for the LangGraph state and graph compilation."""

from app.agents.state import PatientCareState, create_initial_state


def test_create_initial_state():
    state = create_initial_state(
        patient_id="pat123",
        run_id="run456",
        trigger="document_upload",
        document_ids=["doc1", "doc2"],
    )

    assert state["patient_id"] == "pat123"
    assert state["run_id"] == "run456"
    assert state["trigger"] == "document_upload"
    assert state["document_ids"] == ["doc1", "doc2"]
    assert state["extracted_medical_info"] is None
    assert state["intake_needs_clarification"] is False
    assert state["completed_agents"] == []
    assert state["errors"] == []


def test_create_initial_state_defaults():
    state = create_initial_state(
        patient_id="pat123",
        run_id="run456",
        trigger="manual",
    )

    assert state["document_ids"] == []
    assert state["red_flags"] == []
    assert state["escalation_required"] is False
    assert state["recovery_complete"] is False


def test_graph_compiles():
    from app.agents.orchestrator import build_graph

    graph = build_graph().compile()
    nodes = list(graph.nodes.keys())

    assert "intake" in nodes
    assert "router" in nodes
    assert "med_safety" in nodes
    assert "insurance" in nodes
    assert "care_coordination" in nodes
    assert "logistics" in nodes
    assert "aggregator" in nodes
    assert "recovery_audit" in nodes
    assert "persist_results" in nodes


def test_router_rule_based_fallback():
    from app.agents.router import _rule_based_routing

    # Document upload with meds and billing
    state = create_initial_state("p1", "r1", "document_upload")
    state["extracted_medical_info"] = {"medications": [{"name": "Aspirin"}]}
    state["extracted_billing_info"] = {"line_items": []}

    agents = _rule_based_routing(state, [])
    assert "med_safety" in agents
    assert "insurance" in agents

    # WhatsApp inbound
    state2 = create_initial_state("p1", "r1", "whatsapp_inbound")
    agents2 = _rule_based_routing(state2, [])
    assert "care_coordination" in agents2

    # Already completed agents should be excluded
    agents3 = _rule_based_routing(state, ["med_safety", "insurance"])
    assert "med_safety" not in agents3
    assert "insurance" not in agents3
