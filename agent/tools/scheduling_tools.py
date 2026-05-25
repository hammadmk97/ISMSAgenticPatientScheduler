import requests
from vertexai.preview.generative_models import FunctionDeclaration

BASE_URL = "http://127.0.0.1:8000"

# -----------------------------
# TOOL IMPLEMENTATIONS
# -----------------------------

def get_available_slots(doctor_id: int, target_date: str = None):
    params = {}

    if target_date:
        params["target_date"] = target_date

    response = requests.get(
        f"{BASE_URL}/slots/{doctor_id}",
        params=params
    )

    if response.status_code != 200:
        return {"error": response.text}

    return response.json()


def book_appointment(doctor_id: int, patient_id: int, slot_id: int):
    payload = {
        "doctor_id": doctor_id,
        "patient_id": patient_id,
        "slot_id": slot_id
    }

    response = requests.post(
        f"{BASE_URL}/appointments/",
        json=payload
    )

    if response.status_code != 200:
        return {"error": response.text}

    return response.json()


def cancel_appointment(appointment_id: int):
    response = requests.post(
        f"{BASE_URL}/appointments/{appointment_id}/cancel"
    )

    if response.status_code != 200:
        return {"error": response.text}

    return response.json()


# -----------------------------
# TOOL DECLARATIONS (LLM SIDE)
# -----------------------------

get_slots_tool = FunctionDeclaration(
    name="get_available_slots",
    description="Retrieve available appointment slots for a doctor. Optionally filter by date.",
    parameters={
        "type": "object",
        "properties": {
            "doctor_id": {
                "type": "integer",
                "description": "ID of the doctor"
            },
            "target_date": {
                "type": "string",
                "description": "Date in YYYY-MM-DD format to filter slots"
            }
        },
        "required": ["doctor_id"]
    }
)


book_appointment_tool = FunctionDeclaration(
    name="book_appointment",
    description="Books an appointment for a patient with a doctor at a given slot.",
    parameters={
        "type": "object",
        "properties": {
            "doctor_id": {"type": "integer"},
            "patient_id": {"type": "integer"},
            "slot_id": {"type": "integer"}
        },
        "required": ["doctor_id", "patient_id", "slot_id"]
    }
)


cancel_appointment_tool = FunctionDeclaration(
    name="cancel_appointment",
    description="Cancel an existing appointment.",
    parameters={
        "type": "object",
        "properties": {
            "appointment_id": {"type": "integer"}
        },
        "required": ["appointment_id"]
    }
)
