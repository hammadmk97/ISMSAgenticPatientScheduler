from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone
import models


def create_doctor(db: Session, doctor):
    db_doctor = models.Doctor(**doctor.dict())
    db.add(db_doctor)
    db.commit()
    db.refresh(db_doctor)
    return db_doctor


def create_patient(db: Session, patient):
    db_patient = models.Patient(**patient.dict())
    db.add(db_patient)
    db.commit()
    db.refresh(db_patient)
    return db_patient


def create_slot(db: Session, slot):
    # Check doctor exists
    doctor = db.query(models.Doctor).filter(
        models.Doctor.id == slot.doctor_id
    ).first()

    if not doctor:
        return None, "DOCTOR_NOT_FOUND"

    # Prevent overlapping slots
    overlapping_slot = db.query(models.AvailabilitySlot)\
        .filter(
            models.AvailabilitySlot.doctor_id == slot.doctor_id,
            models.AvailabilitySlot.start_time < slot.end_time,
            models.AvailabilitySlot.end_time > slot.start_time
        ).first()

    if overlapping_slot:
        return None, "OVERLAP"

    db_slot = models.AvailabilitySlot(**slot.dict())
    db.add(db_slot)
    db.commit()
    db.refresh(db_slot)

    return db_slot, None



def get_available_slots(db: Session, doctor_id: int, target_date: str = None):
    query = db.query(models.AvailabilitySlot).filter(
        models.AvailabilitySlot.doctor_id == doctor_id,
        models.AvailabilitySlot.is_booked == False
    )

    # IMPORTANT: filter at DB level (not Python)
    if target_date:
        target_date = datetime.fromisoformat(target_date).date()

        query = query.filter(
            func.date(models.AvailabilitySlot.start_time) == target_date
        )

    return query.all()


def book_appointment(db: Session, appointment):
    # Validate patient
    patient = db.query(models.Patient)\
        .filter(models.Patient.id == appointment.patient_id)\
        .first()

    if not patient:
        return None, "PATIENT_NOT_FOUND"

    # Validate doctor
    doctor = db.query(models.Doctor)\
        .filter(models.Doctor.id == appointment.doctor_id)\
        .first()

    if not doctor:
        return None, "DOCTOR_NOT_FOUND"

    # Validate slot
    slot = db.query(models.AvailabilitySlot)\
        .filter(
            models.AvailabilitySlot.id == appointment.slot_id,
            models.AvailabilitySlot.is_booked == False
        ).first()

    if not slot:
        return None, "SLOT_NOT_FOUND"

    # Ensure slot belongs to doctor
    if slot.doctor_id != appointment.doctor_id:
        return None, "DOCTOR_SLOT_MISMATCH"

    # Prevent booking past slots
    slot_time = slot.start_time

    if slot_time.tzinfo is None:
        slot_time = slot_time.replace(tzinfo=timezone.utc)

    if slot_time < datetime.now(timezone.utc):
        return None, "PAST_SLOT"

    # Book slot
    slot.is_booked = True

    db_appointment = models.Appointment(**appointment.dict())
    db.add(db_appointment)
    db.commit()
    db.refresh(db_appointment)

    return db_appointment, None


def cancel_appointment(db: Session, appointment_id: int):
    appointment = db.query(models.Appointment)\
        .filter(models.Appointment.id == appointment_id)\
        .first()

    if not appointment:
        return None

    slot = db.query(models.AvailabilitySlot)\
        .filter(models.AvailabilitySlot.id == appointment.slot_id)\
        .first()

    slot.is_booked = False
    appointment.status = "CANCELLED"

    db.commit()
    return appointment
