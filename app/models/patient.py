import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Index
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

def utc_now():
    return datetime.now(timezone.utc)

class Patient(Base):
    __tablename__ = "patients"

    patient_id = Column(String(36), primary_key=True, default=generate_uuid, index=True)

    # Required demographic fields
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False, index=True)
    date_of_birth = Column(String(10), nullable=False, index=True)  # MM/DD/YYYY format
    sex = Column(String(20), nullable=False)                         # Male, Female, Other, Decline to Answer
    phone_number = Column(String(15), nullable=False, index=True)    # 10-digit U.S. phone format
    address_line_1 = Column(String(255), nullable=False)
    city = Column(String(100), nullable=False)
    state = Column(String(2), nullable=False)                        # 2-letter state code
    zip_code = Column(String(10), nullable=False)                    # 5-digit or ZIP+4

    # Optional demographic fields
    email = Column(String(255), nullable=True)
    address_line_2 = Column(String(255), nullable=True)
    insurance_provider = Column(String(100), nullable=True)
    insurance_member_id = Column(String(50), nullable=True)
    preferred_language = Column(String(50), nullable=True, default="English")
    emergency_contact_name = Column(String(100), nullable=True)
    emergency_contact_phone = Column(String(15), nullable=True)

    # System auto-generated fields
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)
    deleted_at = Column(DateTime(timezone=True), nullable=True, default=None, index=True)

    __table_args__ = (
        Index("idx_patient_search", "last_name", "date_of_birth"),
        Index("idx_patient_phone", "phone_number"),
    )
