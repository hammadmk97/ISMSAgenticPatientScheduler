from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
import models, schemas, crud
from database import engine, SessionLocal, Base
from typing import Optional


Base.metadata.create_all(bind=engine)

app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/doctors/")
def create_doctor(doctor: schemas.DoctorCreate, db: Session = Depends(get_db)):
    return crud.create_doctor(db, doctor)


@app.post("/patients/")
def create_patient(patient: schemas.PatientCreate, db: Session = Depends(get_db)):
    return crud.create_patient(db, patient)


@app.post("/slots/")
def create_slot(slot: schemas.SlotCreate, db: Session = Depends(get_db)):
    result, error = crud.create_slot(db, slot)

    if error == "DOCTOR_NOT_FOUND":
        raise HTTPException(status_code=404, detail="Doctor not found")

    if error == "OVERLAP":
        raise HTTPException(
            status_code=400,
            detail="Slot overlaps with an existing slot for this doctor"
        )

    return result


@app.get("/slots/{doctor_id}")
def get_slots(
    doctor_id: int,
    target_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return crud.get_available_slots(db, doctor_id, target_date)


@app.post("/appointments/")
def book_appointment(appointment: schemas.AppointmentCreate, db: Session = Depends(get_db)):
    result, error = crud.book_appointment(db, appointment)

    if error == "SLOT_NOT_FOUND":
        raise HTTPException(status_code=400, detail="Slot unavailable")

    if error == "PATIENT_NOT_FOUND":
        raise HTTPException(status_code=400, detail="Patient not found")

    if error == "DOCTOR_NOT_FOUND":
        raise HTTPException(status_code=400, detail="Doctor not found")

    if error == "DOCTOR_SLOT_MISMATCH":
        raise HTTPException(
            status_code=400,
            detail="Slot does not belong to the given doctor"
        )

    if error == "PAST_SLOT":
        raise HTTPException(status_code=400, detail="Cannot book past slots")

    return result


@app.post("/appointments/{appointment_id}/cancel")
def cancel_appointment(appointment_id: int, db: Session = Depends(get_db)):
    result = crud.cancel_appointment(db, appointment_id)
    if not result:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return result