from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ParsedResponse(BaseModel):
    symptoms_reported: list[str] = Field(default_factory=list)
    pain_level: int | None = None
    emotional_state: str | None = None
    medication_taken: bool | None = None
    free_text: str = ""


class CheckinLogCreate(BaseModel):
    patient_id: str
    direction: Literal["outbound", "inbound"]
    channel: str = "whatsapp"
    message_sid: str = ""
    content: str = ""


class CheckinLogResponse(BaseModel):
    id: str
    patient_id: str
    timestamp: datetime
    direction: str
    channel: str
    message_sid: str = ""
    content: str = ""
    parsed_response: ParsedResponse | None = None
    triggered_run_id: str | None = None
