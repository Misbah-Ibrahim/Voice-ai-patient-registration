import pytest
from app.config import settings

def test_vapi_webhook_check_existing_patient(client):
    # 1. Seed patient
    client.post("/patients", json={
        "first_name": "Fiona",
        "last_name": "Gallagher",
        "date_of_birth": "08/08/1991",
        "sex": "Female",
        "phone_number": "3125550199",
        "address_line_1": "2119 S Hoyne Ave",
        "city": "Chicago",
        "state": "IL",
        "zip_code": "60608"
    })

    vapi_payload = {
        "message": {
            "type": "tool-calls",
            "toolCalls": [
                {
                    "id": "call_check_01",
                    "function": {
                        "name": "check_existing_patient",
                        "arguments": {"phone_number": "3125550199"}
                    }
                }
            ]
        }
    }

    response = client.post("/webhook/vapi", json=vapi_payload)
    assert response.status_code == 200
    res = response.json()
    result_data = res["results"][0]["result"]
    assert result_data["found"] is True
    assert result_data["first_name"] == "Fiona"

def test_vapi_webhook_unconfirmed_creation_rejected(client):
    """
    CRITICAL TEST: Proves that calling create_patient_record WITHOUT caller_confirmed=True
    fails and writes ZERO records to the database.
    """
    vapi_payload = {
        "message": {
            "type": "tool-calls",
            "toolCalls": [
                {
                    "id": "call_unconfirmed_01",
                    "function": {
                        "name": "create_patient_record",
                        "arguments": {
                            "first_name": "Unconfirmed",
                            "last_name": "User",
                            "date_of_birth": "01/01/1990",
                            "sex": "Male",
                            "phone_number": "4155550001",
                            "address_line_1": "100 Test St",
                            "city": "San Francisco",
                            "state": "CA",
                            "zip_code": "94105",
                            "caller_confirmed": False  # Unconfirmed!
                        }
                    }
                }
            ]
        }
    }

    response = client.post("/webhook/vapi", json=vapi_payload)
    assert response.status_code == 200
    res = response.json()
    result_data = res["results"][0]["result"]
    assert result_data["success"] is False
    assert "Explicit caller confirmation is required" in result_data["error"]

    # Verify database query confirms NO record was created
    db_check = client.get("/patients?phone_number=4155550001")
    assert db_check.status_code == 200
    assert len(db_check.json()["data"]) == 0

def test_vapi_webhook_confirmed_creation_success(client):
    """
    Proves that calling create_patient_record WITH caller_confirmed=True creates the patient in DB.
    """
    vapi_payload = {
        "message": {
            "type": "tool-calls",
            "toolCalls": [
                {
                    "id": "call_confirmed_01",
                    "function": {
                        "name": "create_patient_record",
                        "arguments": {
                            "first_name": "George",
                            "last_name": "Costanza",
                            "date_of_birth": "09/09/1986",
                            "sex": "Male",
                            "phone_number": "2125550177",
                            "address_line_1": "1344 Queens Blvd",
                            "city": "New York",
                            "state": "NY",
                            "zip_code": "11375",
                            "caller_confirmed": True  # Confirmed!
                        }
                    }
                }
            ]
        }
    }

    response = client.post("/webhook/vapi", json=vapi_payload)
    assert response.status_code == 200
    res = response.json()
    result_data = res["results"][0]["result"]
    assert result_data["success"] is True
    assert "patient_id" in result_data

    # Verify DB persistence via GET /patients
    get_res = client.get(f"/patients/{result_data['patient_id']}")
    assert get_res.status_code == 200
    assert get_res.json()["data"]["last_name"] == "Costanza"

def test_vapi_webhook_duplicate_creation_rejected(client):
    """
    Proves that repeated create_patient_record calls for an existing phone number are rejected.
    """
    # 1. Seed initial patient
    client.post("/patients", json={
        "first_name": "George",
        "last_name": "Costanza",
        "date_of_birth": "09/09/1986",
        "sex": "Male",
        "phone_number": "2125550177",
        "address_line_1": "1344 Queens Blvd",
        "city": "New York",
        "state": "NY",
        "zip_code": "11375"
    })

    # 2. Attempt creating patient with same phone number again
    vapi_payload = {
        "message": {
            "type": "tool-calls",
            "toolCalls": [
                {
                    "id": "call_dup_01",
                    "function": {
                        "name": "create_patient_record",
                        "arguments": {
                            "first_name": "George",
                            "last_name": "Costanza",
                            "date_of_birth": "09/09/1986",
                            "sex": "Male",
                            "phone_number": "2125550177",
                            "address_line_1": "1344 Queens Blvd",
                            "city": "New York",
                            "state": "NY",
                            "zip_code": "11375",
                            "caller_confirmed": True
                        }
                    }
                }
            ]
        }
    }

    response = client.post("/webhook/vapi", json=vapi_payload)
    assert response.status_code == 200
    res = response.json()
    result_data = res["results"][0]["result"]
    assert result_data["success"] is False
    assert "already exists" in result_data["error"]

def test_vapi_webhook_duplicate_identity_rejected(client):
    """
    Proves that creating a patient with identical name and DOB but different phone is rejected.
    """
    # 1. Seed initial patient
    client.post("/patients", json={
        "first_name": "Elaine",
        "last_name": "Benes",
        "date_of_birth": "12/12/1987",
        "sex": "Female",
        "phone_number": "2125553344",
        "address_line_1": "78 West End Ave",
        "city": "New York",
        "state": "NY",
        "zip_code": "10023"
    })

    # 2. Attempt creation with same name & DOB but different phone number
    vapi_payload = {
        "message": {
            "type": "tool-calls",
            "toolCalls": [
                {
                    "id": "call_dup_ident_01",
                    "function": {
                        "name": "create_patient_record",
                        "arguments": {
                            "first_name": "Elaine",
                            "last_name": "Benes",
                            "date_of_birth": "12/12/1987",
                            "sex": "Female",
                            "phone_number": "2125559999",  # Different phone
                            "address_line_1": "78 West End Ave",
                            "city": "New York",
                            "state": "NY",
                            "zip_code": "10023",
                            "caller_confirmed": True
                        }
                    }
                }
            ]
        }
    }

    response = client.post("/webhook/vapi", json=vapi_payload)
    assert response.status_code == 200
    res = response.json()
    result_data = res["results"][0]["result"]
    assert result_data["success"] is False
    assert "already exists" in result_data["error"]

def test_vapi_webhook_unconfirmed_update_rejected(client):
    """
    Proves that update_patient_record WITHOUT caller_confirmed=True is rejected.
    """
    # 1. Create patient
    create_res = client.post("/patients", json={
        "first_name": "Jerry",
        "last_name": "Seinfeld",
        "date_of_birth": "07/05/1984",
        "sex": "Male",
        "phone_number": "2125559988",
        "address_line_1": "129 W 81st St",
        "city": "New York",
        "state": "NY",
        "zip_code": "10024"
    }).json()

    patient_id = create_res["data"]["patient_id"]

    # 2. Try unconfirmed update
    update_payload = {
        "function": {
            "name": "update_patient_record",
            "arguments": {
                "patient_id": patient_id,
                "address_line_1": "999 Fake St",
                "caller_confirmed": False
            }
        }
    }

    response = client.post("/webhook/vapi", json=update_payload)
    assert response.status_code == 200
    res = response.json()
    result_data = res["results"][0]["result"]
    assert result_data["success"] is False
    assert "Explicit caller confirmation is required" in result_data["error"]

    # Verify DB record was NOT modified
    db_check = client.get(f"/patients/{patient_id}")
    assert db_check.json()["data"]["address_line_1"] == "129 W 81st St"

def test_vapi_webhook_authentication_security(client):
    """
    Proves Vapi webhook authentication token verification.
    """
    # 1. Seed test patient in this session
    client.post("/patients", json={
        "first_name": "Kramer",
        "last_name": "Cosmo",
        "date_of_birth": "03/03/1980",
        "sex": "Male",
        "phone_number": "2125557766",
        "address_line_1": "129 W 81st St",
        "city": "New York",
        "state": "NY",
        "zip_code": "10024"
    })

    # Temporarily set secret token in settings
    original_secret = settings.VAPI_SECRET_TOKEN
    settings.VAPI_SECRET_TOKEN = "super_secret_vapi_key_123"

    try:
        payload = {
            "function": {
                "name": "check_existing_patient",
                "arguments": {"phone_number": "2125557766"}
            }
        }

        # 1. Request without header -> 401 Unauthorized
        res1 = client.post("/webhook/vapi", json=payload)
        assert res1.status_code == 401
        assert "Unauthorized" in res1.json()["error"]["message"]

        # 2. Request with invalid token -> 401 Unauthorized
        res2 = client.post("/webhook/vapi", json=payload, headers={"x-vapi-secret": "wrong_token"})
        assert res2.status_code == 401

        # 3. Request with valid x-vapi-secret token -> 200 OK
        res3 = client.post("/webhook/vapi", json=payload, headers={"x-vapi-secret": "super_secret_vapi_key_123"})
        assert res3.status_code == 200
        assert res3.json()["results"][0]["result"]["found"] is True

        # 4. Request with Bearer prefix & surrounding quotes in Authorization header -> 200 OK
        res4 = client.post("/webhook/vapi", json=payload, headers={"Authorization": 'Bearer "super_secret_vapi_key_123"'})
        assert res4.status_code == 200
        assert res4.json()["results"][0]["result"]["found"] is True

        # 5. Request with X-Vapi-Secret & surrounding whitespace/quotes -> 200 OK
        res5 = client.post("/webhook/vapi", json=payload, headers={"X-Vapi-Secret": "  'super_secret_vapi_key_123'  "})
        assert res5.status_code == 200
        assert res5.json()["results"][0]["result"]["found"] is True

    finally:
        settings.VAPI_SECRET_TOKEN = original_secret

    # 6. Verify Development Fallback (when VAPI_SECRET_TOKEN is unset/empty)
    settings.VAPI_SECRET_TOKEN = ""
    res_dev = client.post("/webhook/vapi", json={"function": {"name": "check_existing_patient", "arguments": {"phone_number": "2125557766"}}})
    assert res_dev.status_code == 200
    assert res_dev.json()["results"][0]["result"]["found"] is True
