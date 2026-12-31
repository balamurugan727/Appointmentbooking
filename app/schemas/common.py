from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import Literal

Role = Literal["customer", "provider", "admin"]
class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    phone: str = ""
    role: Literal["customer", "provider"] = "customer"

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    status: Literal["active", "inactive"] | None = None

class ServiceIn(BaseModel):
    service_name: str = Field(min_length=2)
    description: str = ""
    duration: int = Field(gt=0)
    price: float = Field(ge=0)
    status: Literal["active", "inactive"] = "active"

class ProviderIn(BaseModel):
    name: str
    service_ids: list[str] = []

class AvailabilityIn(BaseModel):
    available_date: str
    start_time: str
    end_time: str
    status: Literal["available", "unavailable"] = "available"

class AppointmentIn(BaseModel):
    provider_id: str
    service_id: str
    appointment_date: str
    start_time: str
    end_time: str

class StatusIn(BaseModel):
    status: Literal["pending", "confirmed", "rejected", "cancelled", "completed"]
    reason: str = ""

def public_doc(doc):
    if not doc: return None
    doc["id"] = str(doc.pop("_id"))
    return doc
