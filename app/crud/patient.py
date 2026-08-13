from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, and_
from app.models.patient import Patient
from app.schemas.patient import PatientCreate, PatientUpdate, sanitize_phone
from app.utils.logger import logger

def utc_now():
    return datetime.now(timezone.utc)

def get_patient_by_id(db: Session, patient_id: str, include_deleted: bool = False) -> Optional[Patient]:
    query = select(Patient).where(Patient.patient_id == patient_id)
    if not include_deleted:
        query = query.where(Patient.deleted_at.is_(None))
    return db.execute(query).scalar_one_or_none()

def list_patients(
    db: Session,
    last_name: Optional[str] = None,
    date_of_birth: Optional[str] = None,
    phone_number: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    include_deleted: bool = False
) -> List[Patient]:
    conditions = []
    if not include_deleted:
        conditions.append(Patient.deleted_at.is_(None))
    
    if last_name:
        conditions.append(Patient.last_name.ilike(f"%{last_name.strip()}%"))
    if date_of_birth:
        conditions.append(Patient.date_of_birth == date_of_birth.strip())
    if phone_number:
        clean_phone = sanitize_phone(phone_number)
        conditions.append(Patient.phone_number == clean_phone)

    query = select(Patient).where(and_(*conditions)).order_by(Patient.created_at.desc()).offset(skip).limit(limit)
    return list(db.execute(query).scalars().all())

def find_patient_by_phone(db: Session, phone_number: str) -> Optional[Patient]:
    clean_phone = sanitize_phone(phone_number)
    query = select(Patient).where(
        and_(
            Patient.phone_number == clean_phone,
            Patient.deleted_at.is_(None)
        )
    )
    return db.execute(query).scalar_one_or_none()

def find_patient_by_identity(db: Session, first_name: str, last_name: str, date_of_birth: str) -> Optional[Patient]:
    query = select(Patient).where(
        and_(
            Patient.first_name.ilike(first_name.strip()),
            Patient.last_name.ilike(last_name.strip()),
            Patient.date_of_birth == date_of_birth.strip(),
            Patient.deleted_at.is_(None)
        )
    )
    return db.execute(query).scalar_one_or_none()

def create_patient(db: Session, patient_in: PatientCreate) -> Patient:
    patient_data = patient_in.model_dump()
    db_patient = Patient(**patient_data)
    db.add(db_patient)
    db.commit()
    db.refresh(db_patient)
    logger.info(f"Successfully created patient record: {db_patient.patient_id} for {db_patient.first_name} {db_patient.last_name}")
    return db_patient

def update_patient(db: Session, db_patient: Patient, patient_in: PatientUpdate) -> Patient:
    update_data = patient_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(db_patient, field, value)
    
    db_patient.updated_at = utc_now()
    db.commit()
    db.refresh(db_patient)
    logger.info(f"Successfully updated patient record: {db_patient.patient_id}")
    return db_patient

def soft_delete_patient(db: Session, patient_id: str) -> Optional[Patient]:
    db_patient = get_patient_by_id(db, patient_id, include_deleted=False)
    if not db_patient:
        return None
    
    db_patient.deleted_at = utc_now()
    db.commit()
    db.refresh(db_patient)
    logger.info(f"Successfully soft-deleted patient record: {patient_id}")
    return db_patient
