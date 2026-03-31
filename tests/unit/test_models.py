"""Tests for Pydantic models."""

from datetime import datetime, timezone

from app.models.alert import AlertCreate, AlertResponse
from app.models.checkin import CheckinLogCreate, ParsedResponse
from app.models.patient import (
    EmergencyContact,
    InsuranceInfo,
    Medication,
    PatientCreate,
    PatientUpdate,
)
from app.models.provider import AppointmentCreate, Provider, ProviderSearchQuery


def test_patient_create():
    patient = PatientCreate(
        name="Test Patient",
        phone="+911234567890",
        email="test@example.com",
        diagnosis=["Diabetes"],
        medications=[
            Medication(name="Metformin", dosage="500mg", frequency="Twice daily"),
        ],
    )
    assert patient.name == "Test Patient"
    assert len(patient.medications) == 1
    assert patient.medications[0].name == "Metformin"


def test_patient_update_partial():
    update = PatientUpdate(name="Updated Name")
    data = update.model_dump(exclude_none=True)
    assert data == {"name": "Updated Name"}


def test_alert_create():
    alert = AlertCreate(
        patient_id="abc123",
        type="drug_interaction",
        severity="critical",
        title="Warfarin + Aspirin Interaction",
        description="Increased bleeding risk",
    )
    assert alert.severity == "critical"
    assert alert.type == "drug_interaction"


def test_parsed_response():
    parsed = ParsedResponse(
        symptoms_reported=["headache", "nausea"],
        pain_level=6,
        emotional_state="anxious",
        medication_taken=True,
        free_text="I have a headache and feel nauseous",
    )
    assert len(parsed.symptoms_reported) == 2
    assert parsed.pain_level == 6


def test_provider_search_query():
    query = ProviderSearchQuery(
        specialty="Cardiology",
        insurance_network="Star Health",
        max_fee=2000,
    )
    assert query.specialty == "Cardiology"
    assert query.accepting_new is True  # default


def test_appointment_create():
    appt = AppointmentCreate(
        patient_id="pat123",
        provider_id="prov456",
        specialty="Cardiology",
        scheduled_date=datetime(2026, 4, 15, 10, 0, tzinfo=timezone.utc),
        reason="Follow-up after MI",
    )
    assert appt.specialty == "Cardiology"


def test_checkin_log_create():
    log = CheckinLogCreate(
        patient_id="pat123",
        direction="inbound",
        channel="whatsapp",
        content="I feel fine today",
    )
    assert log.direction == "inbound"
