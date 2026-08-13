from app.api.health import router as health_router
from app.api.patients import router as patients_router
from app.api.vapi_webhook import router as webhook_router

__all__ = ["health_router", "patients_router", "webhook_router"]
