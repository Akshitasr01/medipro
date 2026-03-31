from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ExtractedData(BaseModel):
    structured_fields: dict = Field(default_factory=dict)
    confidence_scores: dict = Field(default_factory=dict)


class DocumentCreate(BaseModel):
    patient_id: str
    type: Literal[
        "discharge_summary", "bill", "insurance_card", "lab_report", "prescription"
    ]
    file_name: str
    mime_type: str


class DocumentResponse(BaseModel):
    id: str
    patient_id: str
    type: str
    file_key: str
    file_name: str
    mime_type: str
    upload_timestamp: datetime
    ocr_status: Literal["pending", "processing", "completed", "failed"] = "pending"
    ocr_raw_text: str | None = None
    extracted_data: ExtractedData | None = None
    processing_errors: list[str] = Field(default_factory=list)
