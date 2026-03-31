from datetime import datetime, timezone

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.progress import AgentInvocation, ProgressCreate, ProgressResponse


def _doc_to_response(doc: dict) -> ProgressResponse:
    return ProgressResponse(
        id=str(doc["_id"]),
        patient_id=doc["patient_id"],
        run_id=doc["run_id"],
        trigger=doc["trigger"],
        status=doc.get("status", "running"),
        state_snapshot=doc.get("state_snapshot", {}),
        agents_invoked=doc.get("agents_invoked", []),
        recovery_checklist=doc.get("recovery_checklist", []),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


async def create_progress(
    db: AsyncIOMotorDatabase, progress: ProgressCreate
) -> ProgressResponse:
    now = datetime.now(timezone.utc)
    doc = {
        **progress.model_dump(),
        "status": "running",
        "state_snapshot": {},
        "agents_invoked": [],
        "recovery_checklist": [],
        "created_at": now,
        "updated_at": now,
    }
    result = await db.progress.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _doc_to_response(doc)


async def get_progress_by_run_id(
    db: AsyncIOMotorDatabase, run_id: str
) -> ProgressResponse | None:
    doc = await db.progress.find_one({"run_id": run_id})
    return _doc_to_response(doc) if doc else None


async def list_runs(
    db: AsyncIOMotorDatabase, patient_id: str, skip: int = 0, limit: int = 20
) -> list[ProgressResponse]:
    cursor = (
        db.progress.find({"patient_id": patient_id})
        .sort("created_at", -1)
        .skip(skip)
        .limit(limit)
    )
    return [_doc_to_response(doc) async for doc in cursor]


async def add_agent_invocation(
    db: AsyncIOMotorDatabase, run_id: str, invocation: AgentInvocation
) -> None:
    await db.progress.update_one(
        {"run_id": run_id},
        {
            "$push": {"agents_invoked": invocation.model_dump()},
            "$set": {"updated_at": datetime.now(timezone.utc)},
        },
    )


async def update_agent_status(
    db: AsyncIOMotorDatabase,
    run_id: str,
    agent_name: str,
    status: str,
    error_message: str | None = None,
) -> None:
    update: dict = {
        "agents_invoked.$[elem].status": status,
        "agents_invoked.$[elem].completed_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    if error_message:
        update["agents_invoked.$[elem].error_message"] = error_message
    await db.progress.update_one(
        {"run_id": run_id},
        {"$set": update},
        array_filters=[{"elem.agent": agent_name}],
    )


async def update_run_status(
    db: AsyncIOMotorDatabase, run_id: str, status: str, state_snapshot: dict | None = None
) -> None:
    update: dict = {"status": status, "updated_at": datetime.now(timezone.utc)}
    if state_snapshot is not None:
        update["state_snapshot"] = state_snapshot
    await db.progress.update_one({"run_id": run_id}, {"$set": update})
