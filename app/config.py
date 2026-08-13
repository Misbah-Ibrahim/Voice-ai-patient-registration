from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Voice AI Patient Registration System"
    ENV: str = "development"
    PORT: int = 8000
    HOST: str = "0.0.0.0"
    LOG_LEVEL: str = "INFO"

    DATABASE_URL: str = "sqlite:///./patient_registration.db"

    VAPI_API_KEY: Optional[str] = ""
    VAPI_ASSISTANT_ID: Optional[str] = ""
    VAPI_PHONE_NUMBER_ID: Optional[str] = ""
    VAPI_SECRET_TOKEN: Optional[str] = ""
    OPENAI_API_KEY: Optional[str] = ""
    TWILIO_ACCOUNT_SID: Optional[str] = ""
    TWILIO_AUTH_TOKEN: Optional[str] = ""

    SERVER_BASE_URL: str = "http://localhost:8000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
