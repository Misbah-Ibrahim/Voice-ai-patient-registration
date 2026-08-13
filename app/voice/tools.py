VAPI_TOOLS = [
    {
        "type": "function",
        "async": False,
        "function": {
            "name": "check_existing_patient",
            "description": "Check if a patient record already exists in the database by phone number.",
            "parameters": {
                "type": "object",
                "properties": {
                    "phone_number": {
                        "type": "string",
                        "description": "Caller's 10-digit U.S. phone number"
                    }
                },
                "required": ["phone_number"]
            }
        }
    },
    {
        "type": "function",
        "async": False,
        "function": {
            "name": "create_patient_record",
            "description": "Create and persist a new patient record to the database after explicit caller confirmation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "first_name": {"type": "string", "description": "First name (1-50 chars)"},
                    "last_name": {"type": "string", "description": "Last name (1-50 chars)"},
                    "date_of_birth": {"type": "string", "description": "Date of birth in MM/DD/YYYY format"},
                    "sex": {
                        "type": "string",
                        "enum": ["Male", "Female", "Other", "Decline to Answer"],
                        "description": "Sex"
                    },
                    "phone_number": {"type": "string", "description": "Valid U.S. 10-digit phone number"},
                    "address_line_1": {"type": "string", "description": "Street address"},
                    "city": {"type": "string", "description": "City name"},
                    "state": {"type": "string", "description": "2-letter U.S. state abbreviation (e.g. CA)"},
                    "zip_code": {"type": "string", "description": "5-digit or ZIP+4 U.S. format"},
                    "email": {"type": "string", "description": "Optional email address"},
                    "address_line_2": {"type": "string", "description": "Optional Apt/Suite/Unit"},
                    "insurance_provider": {"type": "string", "description": "Optional insurance company name"},
                    "insurance_member_id": {"type": "string", "description": "Optional insurance member ID"},
                    "preferred_language": {"type": "string", "description": "Optional preferred language (default English)"},
                    "emergency_contact_name": {"type": "string", "description": "Optional emergency contact name"},
                    "emergency_contact_phone": {"type": "string", "description": "Optional emergency contact phone"},
                    "caller_confirmed": {
                        "type": "boolean",
                        "description": "MUST be set to true ONLY AFTER the caller has verbally confirmed that all read-back information is correct."
                    }
                },
                "required": [
                    "first_name", "last_name", "date_of_birth", "sex",
                    "phone_number", "address_line_1", "city", "state", "zip_code",
                    "caller_confirmed"
                ]
            }
        }
    },
    {
        "type": "function",
        "async": False,
        "function": {
            "name": "update_patient_record",
            "description": "Update an existing patient record in the database after caller confirmation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_id": {"type": "string", "description": "Patient UUID"},
                    "first_name": {"type": "string"},
                    "last_name": {"type": "string"},
                    "date_of_birth": {"type": "string"},
                    "sex": {"type": "string", "enum": ["Male", "Female", "Other", "Decline to Answer"]},
                    "phone_number": {"type": "string"},
                    "address_line_1": {"type": "string"},
                    "city": {"type": "string"},
                    "state": {"type": "string"},
                    "zip_code": {"type": "string"},
                    "email": {"type": "string"},
                    "address_line_2": {"type": "string"},
                    "insurance_provider": {"type": "string"},
                    "insurance_member_id": {"type": "string"},
                    "preferred_language": {"type": "string"},
                    "emergency_contact_name": {"type": "string"},
                    "emergency_contact_phone": {"type": "string"},
                    "caller_confirmed": {
                        "type": "boolean",
                        "description": "MUST be set to true ONLY AFTER the caller has verbally confirmed the changes as correct."
                    }
                },
                "required": ["patient_id", "caller_confirmed"]
            }
        }
    }
]
