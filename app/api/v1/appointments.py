from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.repositories import appointment_repo
from app.dependencies import get_database
from app.models.provider import AppointmentResponse

router = APIRouter()


@router.get("/{patient_id}", response_model=list[AppointmentResponse])
async def list_appointments(
    patient_id: str,
    status: str | None = None,
    skip: int = 0,
    limit: int = 20,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    return await appointment_repo.list_appointments(
        db, patient_id, status=status, skip=skip, limit=limit
    )


@router.get("/{patient_id}/{appointment_id}", response_model=AppointmentResponse)
async def get_appointment(
    patient_id: str,
    appointment_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    appt = await appointment_repo.get_appointment(db, appointment_id)
    if not appt or appt.patient_id != patient_id:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return appt


@router.patch("/{patient_id}/{appointment_id}/cancel", response_model=AppointmentResponse)
async def cancel_appointment(
    patient_id: str,
    appointment_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    appt = await appointment_repo.get_appointment(db, appointment_id)
    if not appt or appt.patient_id != patient_id:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return await appointment_repo.update_appointment_status(db, appointment_id, "cancelled")


@router.patch("/{patient_id}/{appointment_id}/complete", response_model=AppointmentResponse)
async def complete_appointment(
    patient_id: str,
    appointment_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    appt = await appointment_repo.get_appointment(db, appointment_id)
    if not appt or appt.patient_id != patient_id:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return await appointment_repo.update_appointment_status(db, appointment_id, "completed")
