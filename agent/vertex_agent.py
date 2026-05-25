import time
from datetime import datetime, timedelta, timezone

import vertexai
from vertexai.preview.generative_models import GenerativeModel, Tool, Part
from google.api_core.exceptions import ResourceExhausted

PROJECT_ID = "project-c38ba8ba-0438-4e5b-811"
LOCATION = "us-central1"
vertexai.init(project=PROJECT_ID, location=LOCATION)

from system_prompt import SYSTEM_PROMPT
from tools.scheduling_tools import (
    get_slots_tool,
    book_appointment_tool,
    cancel_appointment_tool,
    get_available_slots,
    book_appointment,
    cancel_appointment
)

# -----------------------------
# TOOL REGISTRATION
# -----------------------------
tools = Tool(
    function_declarations=[
        get_slots_tool,
        book_appointment_tool,
        cancel_appointment_tool
    ]
)

# -----------------------------
# MODEL INITIALIZATION
# -----------------------------
model = GenerativeModel(
    model_name="gemini-2.5-pro",
    system_instruction=SYSTEM_PROMPT,
    tools=[tools]
)

# -----------------------------
# HELPER: RETRY (429 HANDLING)
# -----------------------------
def safe_send(chat, message, retries=3):
    for i in range(retries):
        try:
            return chat.send_message(message)
        except ResourceExhausted:
            wait = 2 ** i
            print(f"Rate limited. Retrying in {wait}s...")
            time.sleep(wait)

    raise Exception("Max retries exceeded")

# -----------------------------
# HELPER: RELATIVE DATE RESOLUTION
# -----------------------------
def resolve_relative_date(user_input: str):
    today = datetime.now(timezone.utc).date()
    text = user_input.lower()

    if "day after tomorrow" in text:
        return today + timedelta(days=2)
    elif "tomorrow" in text:
        return today + timedelta(days=1)
    elif "today" in text:
        return today

    return None

# -----------------------------
# TOOL EXECUTION MAPPING
# -----------------------------
def execute_tool(function_name, args):
    if function_name == "get_available_slots":
        return get_available_slots(**args)

    elif function_name == "book_appointment":
        return book_appointment(**args)

    elif function_name == "cancel_appointment":
        return cancel_appointment(**args)

    else:
        raise ValueError(f"Unknown tool: {function_name}")

# -----------------------------
# AGENT LOOP
# -----------------------------
def run_agent():
    chat = model.start_chat()

    # Simple conversational memory
    context = {}

    print("Scheduling Agent Ready. Type 'exit' to quit.\n")

    while True:
        user_input = input("You: ")

        if user_input.lower() == "exit":
            break

        response = safe_send(chat, user_input)

        while True:
            parts = response.candidates[0].content.parts

            function_call = None
            for part in parts:
                if hasattr(part, "function_call") and part.function_call:
                    function_call = part.function_call
                    break

            if not function_call:
                break

            function_name = function_call.name
            args = dict(function_call.args)

            # -----------------------------
            #  CONTEXT HANDLING
            # -----------------------------
            # Save doctor_id if present
            if "doctor_id" in args:
                context["doctor_id"] = args["doctor_id"]

            # Inject doctor_id from memory if missing (for required tools)
            if function_name in ["get_available_slots", "book_appointment"]:
                if "doctor_id" not in args and "doctor_id" in context:
                    args["doctor_id"] = context["doctor_id"]

            # -----------------------------
            #  DATE RESOLUTION
            # -----------------------------
            resolved_date = resolve_relative_date(user_input)

            if resolved_date:
                args["target_date"] = str(resolved_date)

            print(f"\n🔧 Calling tool: {function_name} with args: {args}")

            tool_result = execute_tool(function_name, args)

            response = safe_send(
                chat,
                Part.from_function_response(
                    name=function_name,
                    response={"content": tool_result}
                )
            )

        print("\nAgent:", response.text)


# -----------------------------
# ENTRY POINT
# -----------------------------
if __name__ == "__main__":
    run_agent()
