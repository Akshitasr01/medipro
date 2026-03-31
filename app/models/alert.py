from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class AlertRecipient(BaseModel):
    type: Literal["patient", "family", "physician"]
    contact: str
    notified_at: datetime | None = None


class AlertCreate(BaseModel):
    patient_id: str
    run_id: str | None = None
    type: Literal[
        "red_flag",
        "drug_interaction",
        "missed_medication",
        "billing_issue",
        "appointment_reminder",
    ]
    severity: Literal["critical", "warning", "info"]
    title: str
    description: str
    recipients: list[AlertRecipient] = Field(default_factory=list)


class AlertResponse(BaseModel):
    id: str
    patient_id: str
    run_id: str | None = None
    type: str
    severity: str
    title: str
    description: str
    recipients: list[AlertRecipient] = Field(default_factory=list)
    status: Literal["pending", "sent", "acknowledged", "resolved"] = "pending"
    created_at: datetime
    resolved_at: datetime | None = None
    resolved_by: str | None = None
