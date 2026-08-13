import sys
import os
from datetime import datetime, timezone

# Add root directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SessionLocal, init_db
from app.crud.patient import create_patient, list_patients
from app.schemas.patient import PatientCreate
from app.utils.logger import logger

def seed_database():
    logger.info("Starting database seeding...")
    init_db()
    
    db = SessionLocal()
    try:
        existing = list_patients(db)
        if len(existing) >= 2:
            logger.info(f"Database already has {len(existing)} patients. Skipping seed.")
            return

        seed_patients = [
            PatientCreate(
                first_name="Jane",
                last_name="Doe",
                date_of_birth="05/15/1990",
                sex="Female",
                phone_number="3105550199",
                address_line_1="123 Ocean Avenue",
                address_line_2="Apt 4B",
                city="Santa Monica",
                state="CA",
                zip_code="90401",
                email="jane.doe@example.com",
                insurance_provider="Blue Cross Blue Shield",
                insurance_member_id="BC123456789",
                preferred_language="English",
                emergency_contact_name="John Doe",
                emergency_contact_phone="3105550198"
            ),
            PatientCreate(
                first_name="Robert",
                last_name="Smith",
                date_of_birth="11/22/1982",
                sex="Male",
                phone_number="2125550144",
                address_line_1="456 Park Avenue",
                city="New York",
                state="NY",
                zip_code="10022",
                email="rsmith@example.com",
                preferred_language="English"
            )
        ]

        for patient_in in seed_patients:
            created = create_patient(db, patient_in)
            logger.info(f"Seeded patient: {created.first_name} {created.last_name} ({created.patient_id})")

        logger.info("Database seeding completed successfully.")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
