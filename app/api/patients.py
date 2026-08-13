from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.crud.patient import (
    get_patient_by_id,
    list_patients,
    create_patient,
    update_patient,
    soft_delete_patient
)
from app.schemas.patient import (
    PatientCreate,
    PatientUpdate,
    PatientResponse,
    ResponseEnvelope
)
from app.utils.logger import logger

router = APIRouter(prefix="/patients", tags=["Patients"])

@router.get("", response_model=ResponseEnvelope[List[PatientResponse]])
def get_patients_endpoint(
    last_name: Optional[str] = Query(None, description="Filter by last name (case-insensitive substring)"),
    date_of_birth: Optional[str] = Query(None, description="Filter by date of birth (MM/DD/YYYY)"),
    phone_number: Optional[str] = Query(None, description="Filter by 10-digit U.S. phone number"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """
    List all active patients. Supports optional query filters: ?last_name=, ?date_of_birth=, ?phone_number=.
    """
    patients = list_patients(
        db,
        last_name=last_name,
        date_of_birth=date_of_birth,
        phone_number=phone_number,
        skip=skip,
        limit=limit
    )
    return ResponseEnvelope(data=patients, error=None)

@router.get("/{patient_id}", response_model=ResponseEnvelope[PatientResponse])
def get_patient_by_id_endpoint(
    patient_id: str,
    db: Session = Depends(get_db)
):
    """
    Retrieve a single patient record by patient_id (UUID).
    """
    patient = get_patient_by_id(db, patient_id=patient_id)
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient record with ID '{patient_id}' not found."
        )
    return ResponseEnvelope(data=patient, error=None)

@router.post("", response_model=ResponseEnvelope[PatientResponse], status_code=status.HTTP_201_CREATED)
def create_patient_endpoint(
    patient_in: PatientCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new patient record. Server-side validation enforced.
    """
    patient = create_patient(db, patient_in=patient_in)
    return ResponseEnvelope(data=patient, error=None)

@router.put("/{patient_id}", response_model=ResponseEnvelope[PatientResponse])
def update_patient_endpoint(
    patient_id: str,
    patient_in: PatientUpdate,
    db: Session = Depends(get_db)
):
    """
    Update an existing patient record. Partial updates allowed.
    """
    db_patient = get_patient_by_id(db, patient_id=patient_id)
    if not db_patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient record with ID '{patient_id}' not found."
        )
    updated = update_patient(db, db_patient=db_patient, patient_in=patient_in)
    return ResponseEnvelope(data=updated, error=None)

@router.delete("/{patient_id}", response_model=ResponseEnvelope[dict])
def delete_patient_endpoint(
    patient_id: str,
    db: Session = Depends(get_db)
):
    """
    Soft-delete a patient record (sets deleted_at timestamp).
    """
    deleted_patient = soft_delete_patient(db, patient_id=patient_id)
    if not deleted_patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient record with ID '{patient_id}' not found or already deleted."
        )
    return ResponseEnvelope(
        data={
            "patient_id": patient_id,
            "message": "Patient record soft-deleted successfully.",
            "deleted_at": deleted_patient.deleted_at.isoformat()
        },
        error=None
    )
