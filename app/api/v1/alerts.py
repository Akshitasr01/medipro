from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.repositories import alert_repo
from app.dependencies import get_database
from app.models.alert import AlertResponse

router = APIRouter()


@router.get("/{patient_id}", response_model=list[AlertResponse])
async def list_alerts(
    patient_id: str,
    severity: str | None = None,
    status: str | None = None,
    alert_type: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    return await alert_repo.list_alerts(
        db,
        patient_id,
        severity=severity,
        status=status,
        alert_type=alert_type,
        skip=skip,
        limit=limit,
    )


@router.patch("/{alert_id}/acknowledge", response_model=AlertResponse)
async def acknowledge_alert(
    alert_id: str, db: AsyncIOMotorDatabase = Depends(get_database)
):
    alert = await alert_repo.acknowledge_alert(db, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.patch("/{alert_id}/resolve", response_model=AlertResponse)
async def resolve_alert(
    alert_id: str,
    resolved_by: str = "system",
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    alert = await alert_repo.resolve_alert(db, alert_id, resolved_by=resolved_by)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert
