import re
from enum import Enum
from datetime import datetime
from typing import Optional, Generic, TypeVar, Any
from pydantic import BaseModel, Field, field_validator, ConfigDict

# Valid U.S. 2-letter state abbreviations
US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
    "DC", "PR", "VI", "GU", "MP", "AS"
}

class SexEnum(str, Enum):
    MALE = "Male"
    FEMALE = "Female"
    OTHER = "Other"
    DECLINE = "Decline to Answer"

def sanitize_phone(phone_raw: str) -> str:
    """Extracts 10 digits from phone string, stripping country codes and punctuation."""
    digits = re.sub(r"\D", "", phone_raw)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    return digits

class PatientBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=50, description="First name (1-50 chars, alphabetic, hyphens, apostrophes)")
    last_name: str = Field(..., min_length=1, max_length=50, description="Last name (1-50 chars, alphabetic, hyphens, apostrophes)")
    date_of_birth: str = Field(..., description="Date of birth in MM/DD/YYYY format, valid and not in future")
    sex: SexEnum = Field(..., description="Sex: Male, Female, Other, Decline to Answer")
    phone_number: str = Field(..., description="Valid U.S. 10-digit phone number")
    address_line_1: str = Field(..., min_length=1, max_length=255, description="Street address")
    city: str = Field(..., min_length=1, max_length=100, description="City name")
    state: str = Field(..., min_length=2, max_length=2, description="2-letter U.S. state abbreviation")
    zip_code: str = Field(..., description="5-digit or ZIP+4 U.S. format")

    email: Optional[str] = Field(None, description="Optional email address")
    address_line_2: Optional[str] = Field(None, max_length=255, description="Optional Apt/Suite/Unit")
    insurance_provider: Optional[str] = Field(None, max_length=100, description="Optional insurance company name")
    insurance_member_id: Optional[str] = Field(None, max_length=50, description="Optional member ID")
    preferred_language: Optional[str] = Field("English", max_length=50, description="Preferred language")
    emergency_contact_name: Optional[str] = Field(None, max_length=100, description="Optional emergency contact name")
    emergency_contact_phone: Optional[str] = Field(None, description="Optional emergency contact phone number")

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def validate_names(cls, v: str) -> str:
        if not v or not isinstance(v, str):
            raise ValueError("Name must be a non-empty string")
        cleaned = v.strip()
        if not re.match(r"^[A-Za-z\s'-]{1,50}$", cleaned):
            raise ValueError("Name must contain only alphabetic characters, spaces, hyphens, or apostrophes (1-50 chars)")
        return cleaned

    @field_validator("date_of_birth", mode="before")
    @classmethod
    def validate_dob(cls, v: str) -> str:
        if not v or not isinstance(v, str):
            raise ValueError("Date of birth is required and must be a string formatted as MM/DD/YYYY")
        v = v.strip()
        try:
            dob_dt = datetime.strptime(v, "%m/%d/%Y")
        except ValueError:
            raise ValueError("Date of birth must be a valid date in MM/DD/YYYY format")
        
        if dob_dt > datetime.now():
            raise ValueError("Date of birth cannot be in the future")
        return v

    @field_validator("phone_number", mode="before")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        if not v:
            raise ValueError("Phone number is required")
        digits = sanitize_phone(str(v))
        if len(digits) != 10:
            raise ValueError("Phone number must be a valid U.S. 10-digit phone number")
        return digits

    @field_validator("emergency_contact_phone", mode="before")
    @classmethod
    def validate_emergency_phone(cls, v: Optional[str]) -> Optional[str]:
        if not v:
            return None
        digits = sanitize_phone(str(v))
        if len(digits) != 10:
            raise ValueError("Emergency contact phone number must be a valid U.S. 10-digit phone number")
        return digits

    @field_validator("state", mode="before")
    @classmethod
    def validate_state(cls, v: str) -> str:
        if not v or not isinstance(v, str):
            raise ValueError("State is required")
        upper_state = v.strip().upper()
        if upper_state not in US_STATES:
            raise ValueError(f"State must be a valid 2-letter U.S. state abbreviation (e.g. CA, NY, TX). Received: {v}")
        return upper_state

    @field_validator("zip_code", mode="before")
    @classmethod
    def validate_zip(cls, v: str) -> str:
        if not v or not isinstance(v, str):
            raise ValueError("ZIP code is required")
        cleaned = v.strip()
        if not re.match(r"^\d{5}(-\d{4})?$", cleaned):
            raise ValueError("ZIP code must be in 5-digit (e.g. 90210) or ZIP+4 (e.g. 90210-1234) U.S. format")
        return cleaned

    @field_validator("email", mode="before")
    @classmethod
    def validate_email_format(cls, v: Optional[str]) -> Optional[str]:
        if not v:
            return None
        cleaned = v.strip()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cleaned):
            raise ValueError("Email must be in a valid email format (e.g. jane.doe@example.com)")
        return cleaned

class PatientCreate(PatientBase):
    pass

class PatientCreateWebhook(PatientCreate):
    caller_confirmed: bool = Field(..., description="MUST be true ONLY AFTER the caller has explicitly confirmed all read-back details as correct.")

    @field_validator("caller_confirmed", mode="after")
    @classmethod
    def validate_confirmation(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Explicit caller confirmation is required before patient registration can be saved. Read back all details to the caller and obtain explicit confirmation.")
        return v

class PatientUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    sex: Optional[SexEnum] = None
    phone_number: Optional[str] = None
    address_line_1: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    email: Optional[str] = None
    address_line_2: Optional[str] = None
    insurance_provider: Optional[str] = None
    insurance_member_id: Optional[str] = None
    preferred_language: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def validate_opt_names(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return PatientBase.validate_names(v)

    @field_validator("date_of_birth", mode="before")
    @classmethod
    def validate_opt_dob(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return PatientBase.validate_dob(v)

    @field_validator("phone_number", mode="before")
    @classmethod
    def validate_opt_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return PatientBase.validate_phone(v)

    @field_validator("state", mode="before")
    @classmethod
    def validate_opt_state(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return PatientBase.validate_state(v)

    @field_validator("zip_code", mode="before")
    @classmethod
    def validate_opt_zip(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return PatientBase.validate_zip(v)

    @field_validator("email", mode="before")
    @classmethod
    def validate_opt_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return PatientBase.validate_email_format(v)

class PatientUpdateWebhook(PatientUpdate):
    patient_id: str = Field(..., description="Target patient UUID")
    caller_confirmed: bool = Field(..., description="MUST be true ONLY AFTER the caller has explicitly confirmed the changes.")

    @field_validator("caller_confirmed", mode="after")
    @classmethod
    def validate_update_confirmation(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Explicit caller confirmation is required before patient record updates can be saved.")
        return v

class PatientResponse(PatientBase):
    patient_id: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

# Standardized API Response Envelopes
T = TypeVar("T")

class ResponseEnvelope(BaseModel, Generic[T]):
    data: Optional[T] = None
    error: Optional[Any] = None
