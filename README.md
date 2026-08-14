# Voice AI Agent — Patient Registration System

A production-oriented, end-to-end **Voice AI Patient Registration System** built with **Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, SQLite, Uvicorn, Vapi, and Pytest**.

This solution enables patients to register conversationally over a dialable U.S. phone number or local interface. The Voice AI agent greets the caller, conversationally collects standard U.S. patient demographic information, handles spelling corrections and edge cases, performs server-validated input enforcement, reads back all collected details for explicit caller confirmation, and persists records to a persistent SQLite database via a RESTful web service.

---

## Live Demo & Submission Information

- **Repository URL**: `https://github.com/Misbah-Ibrahim/Voice-ai-patient-registration`
- **Dialable U.S. Phone Number**: `+1 (913) 229 9297`
- **Live API Base URL**: `https://voiceaipatient.duckdns.org`
- **Live Web Dashboard UI**: `https://voiceaipatient.duckdns.org/dashboard`
- **Interactive API Documentation (Swagger)**: `https://voiceaipatient.duckdns.org/docs`

---

## Technical Stack

- **Backend Framework**: Python 3.12 + FastAPI
- **Validation Engine**: Pydantic v2 (Strict server-side demographic validation)
- **Data Access & ORM**: SQLAlchemy 2.0 (Declarative ORM)
- **Database**: SQLite (`patient_registration.db` with persistent file storage, indexes, and soft deletion)
- **ASGI Server**: Uvicorn
- **Voice AI Platform**: Vapi.ai (Integrated with OpenAI GPT-4o LLM brain + Deepgram STT + ElevenLabs TTS)
- **Telephony Provider**: Twilio / Vapi SIP Telephony
- **Automated Testing**: Pytest + `httpx` (`TestClient`)
- **Deployment Target**: AWS EC2 (Ubuntu Linux + `systemd` daemon management)

---

## System Architecture

```
[ Caller / Evaluator ]
        │
        ├── (PSTN Call) ──> [ Twilio / Vapi Telephony ] ──> (Speech-to-Text: Deepgram)
        │                                                              │
        │                                                              v
        │                                                  [ Vapi AI Agent / GPT-4o ]
        │                                                              │
        │                                                              v (HTTPS Webhook Tool Call)
        └── (Browser / Curl) ──────────────────────────────────────────┼──> [ AWS EC2: Security Group Port 8000 ]
                                                                       │         │
                                                                       │         v
                                                                       │    [ systemd Daemon: Uvicorn ]
                                                                       │         │
                                                                       └───────> v
                                                                            [ FastAPI Web Application ]
                                                                                 ├── Pydantic Input Validator
                                                                                 ├── REST API Routers (/patients)
                                                                                 ├── Webhook Router (/webhook/vapi)
                                                                                 └── SQLAlchemy ORM Layer
                                                                                         │
                                                                                         v
                                                                            [ SQLite DB: patient_registration.db ]
```

---

## Key Features

1. **Natural Conversational Intake**: Non-scripted voice experience powered by OpenAI GPT-4o with human coordinator tone, spelling spell-backs, and flexible phrasing.
2. **Backend-Enforced Confirmation & Webhook Security**: Patient creation and record updates require explicit `caller_confirmed: True` parameter validation both in Pydantic schemas and the FastAPI backend webhook router. Any tool call without explicit caller confirmation is rejected with 0 database writes. Webhook requests support secret token authentication (`VAPI_SECRET_TOKEN`).
3. **Robust Input Validation**: Strict Pydantic schemas enforce name formats (1–50 chars), valid non-future date of birth (`MM/DD/YYYY`), 10-digit U.S. phone numbers, valid 2-letter state abbreviations, and 5-digit / ZIP+4 formats.
4. **Duplicate Detection (Bonus)**: Recognizes returning callers by phone number and offers to update existing records instead of creating duplicates.
5. **Full REST API Lifecycle**: Supports listing with query filters (`?last_name=`, `?date_of_birth=`, `?phone_number=`), single UUID lookup, creation, partial updates (`PUT`), and soft deletion (`DELETE`).
6. **Standardized API Response Envelopes**: All responses adhere strictly to `{ "data": ..., "error": ... }` with proper HTTP status codes (`200`, `201`, `400`, `404`, `422`, `500`).
7. **Offline CLI Simulator**: Interactive terminal simulation (`python scripts/simulate_call.py`) allowing evaluators to verify the complete voice-to-database workflow without external telephony credentials.
8. **Web Dashboard UI (Bonus)**: Responsive single-page web dashboard at `/dashboard` to view and search registered patient records in real time.
9. **AWS EC2 Production-Ready**: Complete `systemd` unit configuration, auto-restart on reboot, and health check monitoring endpoint (`GET /health`).

---

## Directory Structure

```
voice-ai-agent/
├── app/
│   ├── main.py                  # FastAPI application entry point, CORS, static mounts
│   ├── config.py                # Pydantic BaseSettings for .env management
│   ├── database.py              # SQLAlchemy engine, SessionLocal factory, Base class
│   ├── models/
│   │   └── patient.py           # SQLAlchemy Patient ORM model
│   ├── schemas/
│   │   └── patient.py           # Pydantic v2 schemas & validation rules
│   ├── crud/
│   │   └── patient.py           # Database CRUD service logic
│   ├── api/
│   │   ├── health.py            # GET /health health check route
│   │   ├── patients.py          # REST API endpoints (/patients)
│   │   └── vapi_webhook.py      # Vapi function calling webhook handler (/webhook/vapi)
│   ├── voice/
│   │   ├── prompts.py           # System prompts & conversational guidelines
│   │   └── tools.py             # Vapi function tool definitions (JSON schemas)
│   └── utils/
│       └── logger.py            # Structured logging utility
├── public/
│   └── index.html               # Web Dashboard UI for viewing patients
├── scripts/
│   ├── seed_db.py               # Database seed script (2 sample patient records)
│   └── simulate_call.py         # Interactive CLI voice call simulator
├── tests/
│   ├── conftest.py              # Pytest fixtures & isolated test database setup
│   ├── test_patients_api.py     # Integration tests for REST API endpoints
│   └── test_vapi_webhook.py     # Tests for Vapi tool call webhooks
├── systemd/
│   └── patient-agent.service    # Systemd service unit for AWS EC2 daemon deployment
├── .env.example                 # Environment variables template
├── .gitignore                   # Version control exclusions
├── requirements.txt             # Python dependencies
└── README.md                    # Project documentation
```

---

## Local Setup Instructions

### 1. Prerequisites
- Python 3.12 or Python 3.11+ installed.
- Git.

### 2. Installation Steps
```bash
# Clone the repository
git clone <YOUR_REPOSITORY_URL> voice-ai-agent
cd voice-ai-agent

# Create virtual environment
python3.12 -m venv venv

# Activate virtual environment
# On Linux/macOS:
source venv/bin/activate
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1

# Install required dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Copy environment variables file
cp .env.example .env

# Seed initial database records
python scripts/seed_db.py
```

### 3. Running the Server Locally
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
- Interactive API Documentation (Swagger): `http://localhost:8000/docs`
- Web Dashboard UI: `http://localhost:8000/dashboard`
- Health Check Endpoint: `http://localhost:8000/health`

---

## Offline Interactive Simulator Guide

To evaluate the complete voice intake workflow, demographic validations, read-back confirmation, and database tool execution **without needing paid external Vapi/Twilio credentials**:

1. Ensure the FastAPI server is running (`uvicorn app.main:app --port 8000`).
2. Open a new terminal window and run:
```bash
python scripts/simulate_call.py
```
3. Follow the interactive prompts to simulate caller responses, view agent questions, test confirmation read-backs, and inspect returned database patient records.

---

## Running Automated Tests

The project includes a comprehensive Pytest integration test suite covering health checks, demographic validation rules, query filtering, partial updates, soft deletes, response envelopes, and Vapi webhooks.

Run the test suite:
```bash
pytest -v
```

---

## REST API Specification

All REST API responses return a standardized JSON envelope:
- Success: `{ "data": <RESULT>, "error": null }`
- Error: `{ "data": null, "error": { "code": <STATUS_CODE>, "message": "<MESSAGE>", "details": ... } }`

| Method | Endpoint | Description | Status Code |
|---|---|---|---|
| `GET` | `/health` | Health check endpoint returning server & database status | `200 OK` |
| `GET` | `/patients` | List patients. Optional query params: `?last_name=`, `?date_of_birth=`, `?phone_number=` | `200 OK` |
| `GET` | `/patients/{id}` | Retrieve single patient by `patient_id` (UUID) | `200 OK` / `404` |
| `POST` | `/patients` | Create a new patient record with full server-side validation | `201 Created` / `422` |
| `PUT` | `/patients/{id}` | Update an existing patient record (partial updates allowed) | `200 OK` / `404` / `422` |
| `DELETE` | `/patients/{id}` | Soft-delete a patient record (sets `deleted_at` timestamp) | `200 OK` / `404` |

---

## Voice AI & Vapi Webhook Configuration

### 1. Live Vapi Assistant Setup
1. Create an account at [Vapi.ai](https://vapi.ai).
2. Create a new Assistant and configure:
   - **Model**: OpenAI `gpt-4o`
   - **System Prompt**: Copy content from `app/voice/prompts.py`
   - **Server URL (Webhook)**: `http://<YOUR-EC2-PUBLIC-IP>:8000/webhook/vapi` (or `https://<NGROK_ID>.ngrok-free.app/webhook/vapi` for local testing)
3. Add Functions/Tools from `app/voice/tools.py`:
   - `check_existing_patient`
   - `create_patient_record`
   - `update_patient_record`
4. Attach a dialable U.S. Phone Number via Vapi dashboard or Twilio integration.

---

## AWS EC2 Production Deployment Guide

### Target Instance Details
- **OS**: Ubuntu 22.04 LTS or 24.04 LTS (x86_64)
- **Security Group Inbound Rules**:
  - `SSH` (Port 22): Admin IP
  - `Custom TCP` (Port 8000): `0.0.0.0/0`

### Server Setup & Deployment Script
```bash
# Connect to EC2 instance
ssh -i your-key.pem ubuntu@<YOUR-EC2-PUBLIC-IP>

# Update Ubuntu packages & install Python 3.12 + git
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3.12 python3.12-venv python3-pip git build-essential

# Clone repository
git clone <YOUR_REPOSITORY_URL> voice-ai-agent
cd voice-ai-agent

# Setup virtual environment & dependencies
python3.12 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Configure environment & seed database
cp .env.example .env
# Edit .env if adding Vapi/Twilio credentials: nano .env
python scripts/seed_db.py

# Install and start systemd daemon service
sudo cp systemd/patient-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable patient-agent
sudo systemctl start patient-agent

# Verify process status
sudo systemctl status patient-agent
curl http://localhost:8000/health
```

---

## Trade-offs & Design Decisions

1. **SQLite Database Choice**: Selected for zero-dependency local file persistence on AWS EC2. SQLite provides persistent storage that survives server restarts without external database infrastructure management.
2. **Pydantic v2 Strict Validation**: Enforces exact data hygiene server-side, preventing malformed demographic data from persisting even if an LLM function tool sends partial formats.
3. **Soft Deletion Strategy**: Records soft-delete timestamps (`deleted_at`) rather than hard deleting data, preserving audit compliance and patient history.
