from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.repositories import patient_repo
from app.dependencies import get_database
from app.models.patient import PatientCreate, PatientResponse, PatientUpdate


class ScheduleCheckinRequest(BaseModel):
    hour: int = 9
    minute: int = 0

router = APIRouter()


@router.post("/", response_model=PatientResponse, status_code=201)
async def create_patient(
    patient: PatientCreate, db: AsyncIOMotorDatabase = Depends(get_database)
):
    return await patient_repo.create_patient(db, patient)


@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(
    patient_id: str, db: AsyncIOMotorDatabase = Depends(get_database)
):
    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.patch("/{patient_id}", response_model=PatientResponse)
async def update_patient(
    patient_id: str,
    update: PatientUpdate,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    patient = await patient_repo.update_patient(db, patient_id, update)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.get("/", response_model=list[PatientResponse])
async def list_patients(
    status: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    return await patient_repo.list_patients(db, status=status, skip=skip, limit=limit)


@router.get("/{patient_id}/dashboard")
async def get_patient_dashboard(
    patient_id: str, db: AsyncIOMotorDatabase = Depends(get_database)
):
    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    from app.db.repositories import alert_repo, document_repo, progress_repo

    documents = await document_repo.list_documents(db, patient_id)
    alerts = await alert_repo.list_alerts(db, patient_id, limit=10)
    runs = await progress_repo.list_runs(db, patient_id, limit=5)

    # Calculate recovery progress
    total_followups = len(patient.follow_up_appointments)
    completed_followups = sum(
        1 for f in patient.follow_up_appointments if f.status == "completed"
    )
    recovery_pct = (
        int(completed_followups / total_followups * 100) if total_followups > 0 else 0
    )

    # Get check-in history
    from app.db.repositories import checkin_repo

    recent_checkins = await checkin_repo.list_checkins(db, patient_id, limit=5)

    # Get scheduled jobs
    from app.services.scheduling import list_patient_jobs

    try:
        scheduled_jobs = await list_patient_jobs(patient_id)
    except RuntimeError:
        scheduled_jobs = []

    return {
        "patient": patient,
        "documents_count": len(documents),
        "recent_alerts": alerts,
        "recent_runs": runs,
        "recent_checkins": recent_checkins,
        "scheduled_jobs": scheduled_jobs,
        "recovery_progress_percent": recovery_pct,
        "active_medications": len(patient.medications),
    }


@router.post("/{patient_id}/schedule-checkin")
async def schedule_patient_checkin(
    patient_id: str,
    request: ScheduleCheckinRequest,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Schedule daily WhatsApp check-ins for a patient."""
    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    if not patient.phone:
        raise HTTPException(status_code=400, detail="Patient has no phone number")

    from app.services.scheduling import schedule_daily_checkin

    job_id = await schedule_daily_checkin(
        patient_id=patient_id,
        phone=patient.phone,
        hour=request.hour,
        minute=request.minute,
    )
    return {"job_id": job_id, "schedule": f"Daily at {request.hour:02d}:{request.minute:02d}"}


@router.delete("/{patient_id}/schedule-checkin")
async def cancel_patient_checkin(
    patient_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Cancel all scheduled jobs for a patient."""
    patient = await patient_repo.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    from app.services.scheduling import cancel_patient_jobs

    cancelled = await cancel_patient_jobs(patient_id)
    return {"cancelled": cancelled}


@router.get("/{patient_id}/checkins")
async def list_patient_checkins(
    patient_id: str,
    skip: int = 0,
    limit: int = 20,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """List check-in history for a patient."""
    from app.db.repositories import checkin_repo

    return await checkin_repo.list_checkins(db, patient_id, skip=skip, limit=limit)
