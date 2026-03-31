from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class EmergencyContact(BaseModel):
    name: str
    phone: str
    relationship: str


class Physician(BaseModel):
    name: str
    phone: str = ""
    facility: str = ""


class InsuranceInfo(BaseModel):
    provider: str = ""
    policy_number: str = ""
    group_number: str = ""
    coverage_details: dict = Field(default_factory=dict)


class Medication(BaseModel):
    name: str
    dosage: str = ""
    frequency: str = ""
    start_date: datetime | None = None
    end_date: datetime | None = None
    prescribing_doctor: str = ""


class FollowUpAppointment(BaseModel):
    specialty: str
    due_by: datetime | None = None
    scheduled_date: datetime | None = None
    provider: str | None = None
    status: Literal["pending", "scheduled", "completed", "missed"] = "pending"


class PatientCreate(BaseModel):
    name: str
    phone: str
    email: str = ""
    date_of_birth: datetime | None = None
    emergency_contacts: list[EmergencyContact] = Field(default_factory=list)
    primary_physician: Physician | None = None
    insurance: InsuranceInfo | None = None
    discharge_date: datetime | None = None
    diagnosis: list[str] = Field(default_factory=list)
    medications: list[Medication] = Field(default_factory=list)
    follow_up_appointments: list[FollowUpAppointment] = Field(default_factory=list)


class PatientUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    date_of_birth: datetime | None = None
    emergency_contacts: list[EmergencyContact] | None = None
    primary_physician: Physician | None = None
    insurance: InsuranceInfo | None = None
    discharge_date: datetime | None = None
    diagnosis: list[str] | None = None
    medications: list[Medication] | None = None
    follow_up_appointments: list[FollowUpAppointment] | None = None
    status: Literal["active", "recovered", "escalated"] | None = None


class PatientResponse(BaseModel):
    id: str
    external_id: str
    name: str
    phone: str
    email: str = ""
    date_of_birth: datetime | None = None
    emergency_contacts: list[EmergencyContact] = Field(default_factory=list)
    primary_physician: Physician | None = None
    insurance: InsuranceInfo | None = None
    discharge_date: datetime | None = None
    diagnosis: list[str] = Field(default_factory=list)
    medications: list[Medication] = Field(default_factory=list)
    follow_up_appointments: list[FollowUpAppointment] = Field(default_factory=list)
    status: str = "active"
    created_at: datetime
    updated_at: datetime
