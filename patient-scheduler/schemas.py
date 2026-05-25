from pydantic import BaseModel, field_validator
from datetime import datetime, timezone

class DoctorCreate(BaseModel):
    name: str
    specialization: str


class PatientCreate(BaseModel):
    name: str
    email: str


class SlotCreate(BaseModel):
    doctor_id: int
    start_time: datetime
    end_time: datetime

    @field_validator("start_time")
    @classmethod
    def start_time_not_past(cls, v):
        if v < datetime.now(timezone.utc):
            raise ValueError("Start time cannot be in the past")
        return v

    @field_validator("end_time")
    @classmethod
    def end_after_start(cls, v, info):
        start_time = info.data.get("start_time")
        if start_time and v <= start_time:
            raise ValueError("End time must be after start time")
        return v


class AppointmentCreate(BaseModel):
    doctor_id: int
    patient_id: int
    slot_id: int