import pytest
from datetime import datetime, timedelta

def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert data["error"] is None
    assert data["data"]["status"] == "UP"
    assert data["data"]["database"] == "connected"

def test_create_patient_success(client):
    payload = {
        "first_name": "John",
        "last_name": "Doe",
        "date_of_birth": "01/15/1985",
        "sex": "Male",
        "phone_number": "4155552671",
        "address_line_1": "100 Market St",
        "city": "San Francisco",
        "state": "CA",
        "zip_code": "94105",
        "email": "john.doe@example.com"
    }
    response = client.post("/patients", json=payload)
    assert response.status_code == 201
    res = response.json()
    assert res["error"] is None
    data = res["data"]
    assert "patient_id" in data
    assert len(data["patient_id"]) == 36  # UUID length
    assert data["first_name"] == "John"
    assert data["last_name"] == "Doe"
    assert data["phone_number"] == "4155552671"
    assert data["state"] == "CA"

def test_create_patient_invalid_dob_future(client):
    future_dob = (datetime.now() + timedelta(days=365)).strftime("%m/%d/%Y")
    payload = {
        "first_name": "Jane",
        "last_name": "Smith",
        "date_of_birth": future_dob,
        "sex": "Female",
        "phone_number": "4155552672",
        "address_line_1": "200 Pine St",
        "city": "San Francisco",
        "state": "CA",
        "zip_code": "94104"
    }
    response = client.post("/patients", json=payload)
    assert response.status_code == 422
    res = response.json()
    assert res["data"] is None
    assert res["error"]["code"] == 422
    assert "validation" in res["error"]["message"].lower()

def test_create_patient_invalid_phone(client):
    payload = {
        "first_name": "Invalid",
        "last_name": "Phone",
        "date_of_birth": "05/10/1990",
        "sex": "Male",
        "phone_number": "12345",  # Only 5 digits
        "address_line_1": "123 Main St",
        "city": "Austin",
        "state": "TX",
        "zip_code": "78701"
    }
    response = client.post("/patients", json=payload)
    assert response.status_code == 422

def test_create_patient_invalid_state(client):
    payload = {
        "first_name": "Invalid",
        "last_name": "State",
        "date_of_birth": "05/10/1990",
        "sex": "Male",
        "phone_number": "5125550199",
        "address_line_1": "123 Main St",
        "city": "Austin",
        "state": "ZZ",  # Invalid state abbreviation
        "zip_code": "78701"
    }
    response = client.post("/patients", json=payload)
    assert response.status_code == 422

def test_create_patient_invalid_zip(client):
    payload = {
        "first_name": "Invalid",
        "last_name": "Zip",
        "date_of_birth": "05/10/1990",
        "sex": "Male",
        "phone_number": "5125550199",
        "address_line_1": "123 Main St",
        "city": "Austin",
        "state": "TX",
        "zip_code": "ABCDE"  # Invalid ZIP format
    }
    response = client.post("/patients", json=payload)
    assert response.status_code == 422

def test_list_patients_and_filtering(client):
    # Create two patients
    client.post("/patients", json={
        "first_name": "Alice", "last_name": "Wonderland", "date_of_birth": "02/02/1992",
        "sex": "Female", "phone_number": "3105551111", "address_line_1": "1 Way",
        "city": "Malibu", "state": "CA", "zip_code": "90265"
    })
    client.post("/patients", json={
        "first_name": "Bob", "last_name": "Builder", "date_of_birth": "03/03/1988",
        "sex": "Male", "phone_number": "3105552222", "address_line_1": "2 Way",
        "city": "Malibu", "state": "CA", "zip_code": "90265"
    })

    # List all
    response = client.get("/patients")
    assert response.status_code == 200
    res = response.json()
    assert len(res["data"]) >= 2

    # Filter by last_name
    response = client.get("/patients?last_name=Wonderland")
    assert response.status_code == 200
    res = response.json()
    assert len(res["data"]) == 1
    assert res["data"][0]["first_name"] == "Alice"

    # Filter by phone_number
    response = client.get("/patients?phone_number=3105552222")
    assert response.status_code == 200
    res = response.json()
    assert len(res["data"]) == 1
    assert res["data"][0]["first_name"] == "Bob"

def test_get_patient_by_id(client):
    create_res = client.post("/patients", json={
        "first_name": "Charlie", "last_name": "Brown", "date_of_birth": "04/04/1994",
        "sex": "Male", "phone_number": "4155559999", "address_line_1": "Peanuts Rd",
        "city": "Santa Rosa", "state": "CA", "zip_code": "95401"
    }).json()
    
    patient_id = create_res["data"]["patient_id"]

    # Retrieve valid ID
    response = client.get(f"/patients/{patient_id}")
    assert response.status_code == 200
    res = response.json()
    assert res["data"]["patient_id"] == patient_id
    assert res["data"]["first_name"] == "Charlie"

    # Retrieve invalid ID
    response = client.get("/patients/nonexistent-uuid-1234")
    assert response.status_code == 404
    res = response.json()
    assert res["data"] is None
    assert res["error"]["code"] == 404

def test_update_patient_partial(client):
    create_res = client.post("/patients", json={
        "first_name": "Diana", "last_name": "Prince", "date_of_birth": "06/06/1980",
        "sex": "Female", "phone_number": "2025550188", "address_line_1": "Island Ave",
        "city": "Washington", "state": "DC", "zip_code": "20001"
    }).json()

    patient_id = create_res["data"]["patient_id"]

    # Partial update
    update_res = client.put(f"/patients/{patient_id}", json={
        "address_line_1": "777 Amazon Way",
        "city": "Themyscira"
    })
    assert update_res.status_code == 200
    res = update_res.json()
    assert res["data"]["address_line_1"] == "777 Amazon Way"
    assert res["data"]["city"] == "Themyscira"
    assert res["data"]["first_name"] == "Diana"  # Unchanged

def test_soft_delete_patient(client):
    create_res = client.post("/patients", json={
        "first_name": "Evan", "last_name": "Wright", "date_of_birth": "07/07/1987",
        "sex": "Male", "phone_number": "7025550177", "address_line_1": "Strip Blvd",
        "city": "Las Vegas", "state": "NV", "zip_code": "89101"
    }).json()

    patient_id = create_res["data"]["patient_id"]

    # Delete
    del_res = client.delete(f"/patients/{patient_id}")
    assert del_res.status_code == 200
    res = del_res.json()
    assert res["data"]["patient_id"] == patient_id
    assert "deleted_at" in res["data"]

    # GET /patients/{id} should return 404 after soft delete
    get_res = client.get(f"/patients/{patient_id}")
    assert get_res.status_code == 404

    # Standard list should exclude soft-deleted patient
    list_res = client.get("/patients?last_name=Wright")
    assert list_res.status_code == 200
    assert len(list_res.json()["data"]) == 0
