import os
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.database import init_db
from app.api import health_router, patients_router, webhook_router
from app.schemas.patient import ResponseEnvelope
from app.utils.logger import logger

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up Voice AI Patient Registration System...")
    init_db()
    yield
    logger.info("Shutting down Voice AI Patient Registration System...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Voice AI Agent - Patient Registration System REST API & Voice Webhook",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    servers=[
        {"url": "/", "description": "Default Relative Server (Production / HTTPS)"},
        {"url": "https://voiceaipatient.duckdns.org", "description": "Production HTTPS Server"},
        {"url": "http://localhost:8000", "description": "Local Development Server"}
    ]
)

# Enable CORS for web dashboard access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom Exception Handlers for PDF Envelope Standard { "data": null, "error": ... }
@app.exception_handler(StarletteHTTPException)
async def custom_http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "data": None,
            "error": {
                "code": exc.status_code,
                "message": exc.detail
            }
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    error_details = []
    for err in errors:
        field = " -> ".join([str(loc) for loc in err.get("loc", [])])
        error_details.append({
            "field": field,
            "message": err.get("msg")
        })
    
    logger.warning(f"Request validation failed on {request.url.path}: {error_details}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "data": None,
            "error": {
                "code": 422,
                "message": "Input validation failed. Please correct invalid fields.",
                "details": error_details
            }
        }
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled server exception on {request.url.path}: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "data": None,
            "error": {
                "code": 500,
                "message": "Internal server error occurred.",
                "details": str(exc)
            }
        }
    )

# Register API Routers
app.include_router(health_router)
app.include_router(patients_router)
app.include_router(webhook_router)

# Mount Public Dashboard UI
public_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "public")
if os.path.exists(public_dir):
    app.mount("/dashboard", StaticFiles(directory=public_dir, html=True), name="public")

