"""Tools for the Logistics Execution Agent.

Provides provider search, appointment booking, and intake form pre-fill.
"""

import json
from datetime import datetime, timezone

import structlog
from langchain_core.tools import tool

from app.db.connection import get_db
from app.db.repositories import appointment_repo, provider_repo
from app.models.provider import AppointmentCreate, ProviderSearchQuery

logger = structlog.get_logger()


@tool
async def search_providers(
    specialty: str,
    insurance_network: str = "",
    city: str = "",
    max_fee: float = 0,
    limit: int = 5,
) -> str:
    """Search for healthcare providers by specialty, insurance, location, and budget.

    Args:
        specialty: Medical specialty needed (e.g., "Cardiology", "Orthopedics").
        insurance_network: Patient's insurance provider name for in-network filtering.
        city: City to search in.
        max_fee: Maximum consultation fee (0 = no limit).
        limit: Maximum number of results.

    Returns:
        JSON string with matching providers.
    """
    db = get_db()
    query = ProviderSearchQuery(
        specialty=specialty,
        insurance_network=insurance_network or None,
        city=city or None,
        max_fee=max_fee if max_fee > 0 else None,
        limit=limit,
    )
    providers = await provider_repo.search_providers(db, query)

    results = []
    for p in providers:
        results.append({
            "id": p.id,
            "name": p.name,
            "specialty": p.specialty,
            "facility": p.facility,
            "address": f"{p.address}, {p.city}, {p.state} {p.zip_code}",
            "phone": p.phone,
            "insurance_networks": p.insurance_networks,
            "consultation_fee": p.consultation_fee,
            "rating": p.average_rating,
            "accepting_new_patients": p.accepting_new_patients,
        })

    return json.dumps({"providers": results, "total": len(results)})


@tool
async def book_appointment(
    patient_id: str,
    provider_id: str,
    specialty: str,
    scheduled_date: str,
    reason: str = "",
) -> str:
    """Book an appointment with a healthcare provider.

    Args:
        patient_id: The patient's database ID.
        provider_id: The provider's database ID.
        specialty: The specialty for this appointment.
        scheduled_date: ISO format date string (e.g., "2026-04-15T10:00:00").
        reason: Reason for the appointment.

    Returns:
        JSON string with appointment confirmation details.
    """
    db = get_db()

    # Verify provider exists
    provider = await provider_repo.get_provider(db, provider_id)
    if not provider:
        return json.dumps({"error": f"Provider {provider_id} not found"})

    appointment = await appointment_repo.create_appointment(
        db,
        AppointmentCreate(
            patient_id=patient_id,
            provider_id=provider_id,
            specialty=specialty,
            scheduled_date=datetime.fromisoformat(scheduled_date),
            reason=reason,
        ),
        provider_name=provider.name,
    )

    logger.info(
        "Appointment booked",
        appointment_id=appointment.id,
        patient_id=patient_id,
        provider=provider.name,
    )

    return json.dumps({
        "appointment_id": appointment.id,
        "provider": provider.name,
        "facility": provider.facility,
        "address": f"{provider.address}, {provider.city}",
        "phone": provider.phone,
        "scheduled_date": scheduled_date,
        "status": "scheduled",
    })


@tool
async def prefill_intake_form(patient_id: str) -> str:
    """Generate a pre-filled intake form with the patient's existing data.

    Args:
        patient_id: The patient's database ID.

    Returns:
        JSON string with pre-filled form fields.
    """
    from app.db.repositories import patient_repo

    db = get_db()
    patient = await patient_repo.get_patient(db, patient_id)

    if not patient:
        return json.dumps({"error": "Patient not found"})

    form = {
        "patient_info": {
            "full_name": patient.name,
            "phone": patient.phone,
            "email": patient.email,
            "date_of_birth": str(patient.date_of_birth) if patient.date_of_birth else "",
        },
        "insurance_info": {},
        "medical_history": {
            "current_diagnoses": patient.diagnosis,
            "current_medications": [
                {
                    "name": m.name,
                    "dosage": m.dosage,
                    "frequency": m.frequency,
                }
                for m in patient.medications
            ],
        },
        "emergency_contact": {},
    }

    if patient.insurance:
        form["insurance_info"] = {
            "provider": patient.insurance.provider,
            "policy_number": patient.insurance.policy_number,
            "group_number": patient.insurance.group_number,
        }

    if patient.emergency_contacts:
        ec = patient.emergency_contacts[0]
        form["emergency_contact"] = {
            "name": ec.name,
            "phone": ec.phone,
            "relationship": ec.relationship,
        }

    return json.dumps(form)
