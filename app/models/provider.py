from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ProviderAvailability(BaseModel):
    day_of_week: str  # "monday", "tuesday", etc.
    start_time: str   # "09:00"
    end_time: str     # "17:00"


class Provider(BaseModel):
    id: str = ""
    name: str
    specialty: str
    facility: str = ""
    phone: str = ""
    email: str = ""
    address: str = ""
    city: str = ""
    state: str = ""
    zip_code: str = ""
    latitude: float = 0.0
    longitude: float = 0.0
    insurance_networks: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=lambda: ["English"])
    accepting_new_patients: bool = True
    average_rating: float = 0.0
    consultation_fee: float = 0.0
    availability: list[ProviderAvailability] = Field(default_factory=list)


class ProviderSearchQuery(BaseModel):
    specialty: str
    insurance_network: str | None = None
    city: str | None = None
    max_fee: float | None = None
    accepting_new: bool = True
    limit: int = 10


class AppointmentCreate(BaseModel):
    patient_id: str
    provider_id: str
    specialty: str
    scheduled_date: datetime
    reason: str = ""
    notes: str = ""


class AppointmentResponse(BaseModel):
    id: str
    patient_id: str
    provider_id: str
    provider_name: str = ""
    specialty: str
    scheduled_date: datetime
    reason: str = ""
    notes: str = ""
    status: Literal["scheduled", "confirmed", "completed", "cancelled", "no_show"] = "scheduled"
    intake_form_url: str | None = None
    created_at: datetime
