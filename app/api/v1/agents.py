from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.repositories import progress_repo
from app.dependencies import get_database
from app.models.progress import ProgressResponse

router = APIRouter()


@router.get("/{patient_id}/runs", response_model=list[ProgressResponse])
async def list_runs(
    patient_id: str,
    skip: int = 0,
    limit: int = 20,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    return await progress_repo.list_runs(db, patient_id, skip=skip, limit=limit)


@router.get("/runs/{run_id}", response_model=ProgressResponse)
async def get_run(
    run_id: str, db: AsyncIOMotorDatabase = Depends(get_database)
):
    run = await progress_repo.get_progress_by_run_id(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.post("/{patient_id}/trigger")
async def trigger_orchestrator(
    patient_id: str,
    trigger: str = "manual",
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    from app.agents.orchestrator import run_orchestrator_background

    run_id = await run_orchestrator_background(
        db=db,
        patient_id=patient_id,
        trigger=trigger,
    )
    return {"run_id": run_id, "status": "started"}
