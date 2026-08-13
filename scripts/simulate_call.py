import sys
import os
import httpx
import json

# Add root directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.schemas.patient import sanitize_phone

API_BASE_URL = os.getenv("SERVER_BASE_URL", "http://localhost:8000")

def print_header(title):
    print("\n" + "=" * 60)
    print(f" {title}")
    print("=" * 60)

def simulate_interactive_call():
    print_header("VOICE AI AGENT INTAKE SIMULATOR (Apex Healthcare)")
    print("Welcome! This interactive simulator allows you to test the end-to-end voice intake,")
    print("validation, read-back confirmation, and database tool execution without Vapi/Twilio keys.\n")

    # Step 1: Greeting & Returning Patient Check
    caller_phone_raw = input("Enter Caller Phone Number [default: 3105550199]: ").strip() or "3105550199"
    clean_phone = sanitize_phone(caller_phone_raw)

    print(f"\n[AI Voice Agent]: Hello! Thank you for calling Apex Healthcare Patient Services.")
    print(f"[AI Voice Agent]: Checking record for phone {clean_phone}...")

    # Check for existing patient via webhook tool call
    check_payload = {
        "function": {
            "name": "check_existing_patient",
            "arguments": {"phone_number": clean_phone}
        }
    }

    try:
        response = httpx.post(f"{API_BASE_URL}/webhook/vapi", json=check_payload, timeout=5.0)
        res_data = response.json()
        print(f"[Webhook Response]: {json.dumps(res_data, indent=2)}")

        data = res_data.get("data", {}) or {}
        if data.get("found"):
            patient_name = f"{data.get('first_name')} {data.get('last_name')}"
            print(f"\n[AI Voice Agent]: It looks like we already have a record for {patient_name}!")
            update_choice = input("Would you like to update your existing record? (y/n) [n]: ").strip().lower()
            if update_choice == 'y':
                print(f"[AI Voice Agent]: Great! Let's update your record for ID {data.get('patient_id')}.")
                new_address = input("Enter new Street Address: ").strip()
                update_payload = {
                    "function": {
                        "name": "update_patient_record",
                        "arguments": {
                            "patient_id": data.get("patient_id"),
                            "address_line_1": new_address,
                            "caller_confirmed": True
                        }
                    }
                }
                up_res = httpx.post(f"{API_BASE_URL}/webhook/vapi", json=update_payload, timeout=5.0).json()
                print(f"\n[AI Voice Agent Outcome]: {up_res.get('data', {}).get('message')}")
                return
    except Exception as e:
        print(f"[Error connecting to backend API]: {e}")
        print("Please ensure FastAPI server is running (`uvicorn app.main:app --port 8000`).")
        return

    # Step 2: New Registration Intake Flow
    print("\n[AI Voice Agent]: Let's register a new patient! Please provide your demographic details:\n")

    first_name = input("First Name: ").strip() or "Alice"
    last_name = input("Last Name: ").strip() or "Johnson"
    date_of_birth = input("Date of Birth (MM/DD/YYYY): ").strip() or "08/24/1995"
    sex = input("Sex (Male/Female/Other/Decline to Answer) [Female]: ").strip() or "Female"
    phone_number = input(f"Phone Number [{clean_phone}]: ").strip() or clean_phone
    address_line_1 = input("Street Address: ").strip() or "789 Sunset Blvd"
    city = input("City: ").strip() or "Los Angeles"
    state = input("State Abbreviation (e.g. CA): ").strip() or "CA"
    zip_code = input("ZIP Code (e.g. 90028): ").strip() or "90028"

    # Step 3: Optional fields opt-in
    opt_in = input("\n[AI Voice Agent]: I can also collect insurance & emergency contact info. Would you like to provide any? (y/n) [n]: ").strip().lower()
    email = None
    insurance_provider = None

    if opt_in == 'y':
        email = input("Email: ").strip()
        insurance_provider = input("Insurance Provider: ").strip()

    # Step 4: Confirmation Read-Back (Mandatory Step)
    print_header("MANDATORY READ-BACK CONFIRMATION")
    print(f"[AI Voice Agent]: Before saving, please confirm if all these details are correct:")
    print(f"  - Name: {first_name} {last_name}")
    print(f"  - DOB: {date_of_birth}")
    print(f"  - Sex: {sex}")
    print(f"  - Phone: {phone_number}")
    print(f"  - Address: {address_line_1}, {city}, {state} {zip_code}")
    if email: print(f"  - Email: {email}")
    if insurance_provider: print(f"  - Insurance: {insurance_provider}")

    confirmed = input("\nIs this information correct? (yes/no): ").strip().lower()

    if confirmed not in ['yes', 'y']:
        print("\n[AI Voice Agent]: Registration cancelled or edit requested. (Agent will re-prompt for corrections).")
        return

    # Step 5: Execute Tool Call to FastAPI Backend
    print("\n[AI Voice Agent]: Confirmation received! Executing tool `create_patient_record` with caller_confirmed=True...")

    payload = {
        "function": {
            "name": "create_patient_record",
            "arguments": {
                "first_name": first_name,
                "last_name": last_name,
                "date_of_birth": date_of_birth,
                "sex": sex,
                "phone_number": phone_number,
                "address_line_1": address_line_1,
                "city": city,
                "state": state,
                "zip_code": zip_code,
                "email": email,
                "insurance_provider": insurance_provider,
                "caller_confirmed": True
            }
        }
    }

    try:
        response = httpx.post(f"{API_BASE_URL}/webhook/vapi", json=payload, timeout=5.0)
        res_data = response.json()
        print(f"\n[Backend Webhook Result]:")
        print(json.dumps(res_data, indent=2))

        result_data = res_data.get("data", {}) or {}
        if result_data.get("success"):
            print(f"\n[AI Voice Agent]: You're all set, {first_name}! Your patient registration is complete.")
            print(f"Patient ID assigned: {result_data.get('patient_id')}")
        else:
            print(f"\n[AI Voice Agent Error]: {result_data.get('error')}")
    except Exception as e:
        print(f"\n[Error executing webhook tool call]: {e}")

if __name__ == "__main__":
    simulate_interactive_call()
