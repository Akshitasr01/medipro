from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class AgentInvocation(BaseModel):
    agent: str
    started_at: datetime
    completed_at: datetime | None = None
    status: Literal["running", "success", "error"] = "running"
    error_message: str | None = None


class RecoveryChecklistItem(BaseModel):
    item: str
    due_date: datetime | None = None
    completed: bool = False
    completed_date: datetime | None = None


class ProgressCreate(BaseModel):
    patient_id: str
    run_id: str
    trigger: Literal[
        "document_upload", "scheduled_checkin", "whatsapp_inbound", "manual"
    ]


class ProgressResponse(BaseModel):
    id: str
    patient_id: str
    run_id: str
    trigger: str
    status: Literal["running", "completed", "failed", "awaiting_clarification"] = "running"
    state_snapshot: dict = Field(default_factory=dict)
    agents_invoked: list[AgentInvocation] = Field(default_factory=list)
    recovery_checklist: list[RecoveryChecklistItem] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
