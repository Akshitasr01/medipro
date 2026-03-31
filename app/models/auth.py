from typing import Literal

from pydantic import BaseModel


class UserRegister(BaseModel):
    email: str
    password: str
    name: str
    role: Literal["patient", "caregiver", "admin"] = "patient"
    patient_id: str | None = None


class UserLogin(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
