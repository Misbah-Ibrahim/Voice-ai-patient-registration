from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.schemas.patient import ResponseEnvelope
from app.utils.logger import logger

router = APIRouter(tags=["Health"])

@router.get("/health", response_model=ResponseEnvelope[dict])
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        logger.error(f"Health check DB ping failed: {str(e)}")
        db_status = "disconnected"

    return ResponseEnvelope(
        data={
            "status": "UP",
            "database": db_status,
            "service": "Voice AI Patient Registration System"
        },
        error=None
    )
