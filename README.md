# Guardian Graph - Agentic AI Workflow

Multi-agent healthcare system for post-discharge patient care. Patients upload medical documents, and specialized AI agents coordinate care, check medication safety, audit insurance bills, and track recovery — all orchestrated via LangGraph.

## Tech Stack

- **Backend:** Python 3.12+ / FastAPI
- **AI:** LangChain + LangGraph, Anthropic Claude
- **Database:** MongoDB (Motor async driver)
- **Messaging:** Twilio WhatsApp API
- **Scheduling:** APScheduler (MongoDB-backed)

## Architecture

```
START → Intake Agent (OCR + Claude extraction)
     → LLM Router (decides which agents to invoke)
     → Parallel fan-out:
         ├── Med-Safety Agent (RxNav + drug interaction analysis)
         ├── Insurance Advocate Agent (bill audit + appeal generation)
         ├── Care Coordination Agent (WhatsApp check-ins + red flag detection)
         └── Logistics Agent (provider search + appointment booking)
     → Aggregator (merge results, re-route if needed)
     → Recovery Audit Agent (score 0-100, outstanding items)
     → Persist Results → END
```

## Prerequisites

- **Python 3.12+**
- **MongoDB** (local or Docker)
- **Anthropic API key** (for Claude-powered agents)
- **Twilio account** (optional, for WhatsApp features)

## Setup

### 1. Clone and install dependencies

```bash
git clone <repo-url>
cd ML-DC
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Install and start MongoDB (macOS)

```bash
brew tap mongodb/brew
brew install mongodb-community
brew services start mongodb/brew/mongodb-community
```

Verify it's running:

```bash
mongosh --eval "db.adminCommand('ping')"
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and set your keys:

```env
ANTHROPIC_API_KEY=sk-ant-your-key-here
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=ml_dc

# Optional: Twilio for WhatsApp
TWILIO_ACCOUNT_SID=your-sid
TWILIO_AUTH_TOKEN=your-token
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
```

### 4. Seed the database

```bash
python -m scripts.seed_db
```

This creates 8 sample healthcare providers and 1 test patient (Rahul Verma).

### 5. Start the server

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 6. Open in browser

| URL | Description |
|-----|-------------|
| http://localhost:8000/docs | Swagger UI (interactive API explorer) |
| http://localhost:8000/health | Health check |

## Running Tests

```bash
# All tests (35 tests)
python -m pytest tests/ -v

# Unit tests only
python -m pytest tests/unit/ -v

# Integration tests only
python -m pytest tests/integration/ -v
```

## API Endpoints

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register a new user |
| POST | `/api/v1/auth/login` | Login, get JWT tokens |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| GET | `/api/v1/auth/me` | Get current user profile |

### Patients
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/patients/` | Create patient |
| GET | `/api/v1/patients/` | List all patients |
| GET | `/api/v1/patients/{id}` | Get patient by ID |
| PATCH | `/api/v1/patients/{id}` | Update patient |
| GET | `/api/v1/patients/{id}/dashboard` | Aggregated dashboard |
| POST | `/api/v1/patients/{id}/schedule-checkin` | Schedule daily WhatsApp check-ins |
| DELETE | `/api/v1/patients/{id}/schedule-checkin` | Cancel scheduled check-ins |
| GET | `/api/v1/patients/{id}/checkins` | Check-in history |

### Documents
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/documents/{patient_id}/upload` | Upload PDF/images (triggers orchestrator) |
| GET | `/api/v1/documents/{patient_id}` | List documents |
| GET | `/api/v1/documents/{patient_id}/{doc_id}` | Get document with extracted data |

### Alerts
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/alerts/{patient_id}` | List alerts |
| PATCH | `/api/v1/alerts/{id}/acknowledge` | Acknowledge alert |
| PATCH | `/api/v1/alerts/{id}/resolve` | Resolve alert |

### Agents
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/agents/{patient_id}/runs` | List orchestrator runs |
| GET | `/api/v1/agents/runs/{run_id}` | Get run status |
| POST | `/api/v1/agents/{patient_id}/trigger` | Manually trigger orchestrator |

### Providers & Appointments
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/providers/search?specialty=Cardiology` | Search providers |
| GET | `/api/v1/appointments/{patient_id}` | List appointments |
| PATCH | `/api/v1/appointments/{patient_id}/{id}/cancel` | Cancel appointment |
| PATCH | `/api/v1/appointments/{patient_id}/{id}/complete` | Mark completed |

### Webhooks
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/webhooks/twilio/whatsapp` | Twilio WhatsApp inbound |

## Quick Test Commands

```bash
# List patients
curl http://localhost:8000/api/v1/patients/

# Search for cardiologists accepting Star Health insurance
curl "http://localhost:8000/api/v1/providers/search?specialty=Cardiology&insurance_network=Star+Health"

# Register a user
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@test.com","password":"demo123","name":"Demo User"}'

# Upload a discharge summary (replace PATIENT_ID)
curl -X POST "http://localhost:8000/api/v1/documents/PATIENT_ID/upload" \
  -F "files=@discharge.pdf" \
  -F "doc_type=discharge_summary"

# Get patient dashboard
curl http://localhost:8000/api/v1/patients/PATIENT_ID/dashboard
```

## Project Structure

```
app/
├── main.py                     # FastAPI app, lifespan, middleware
├── config.py                   # Environment-based settings
├── api/v1/                     # REST endpoints
│   ├── auth.py                 # JWT auth (register/login/refresh)
│   ├── patients.py             # Patient CRUD + dashboard + scheduling
│   ├── documents.py            # File upload → triggers orchestrator
│   ├── alerts.py               # Alert management
│   ├── agents.py               # Orchestrator run status
│   ├── providers.py            # Provider directory search
│   ├── appointments.py         # Appointment management
│   └── webhooks.py             # Twilio WhatsApp inbound
├── agents/                     # LangGraph multi-agent system
│   ├── state.py                # Shared PatientCareState
│   ├── orchestrator.py         # StateGraph (11 nodes)
│   ├── router.py               # LLM-based routing + parallel fan-out
│   ├── intake/                 # Document OCR + Claude extraction
│   ├── med_safety/             # Drug interactions (RxNav API)
│   ├── insurance/              # Bill audit + appeal generation
│   ├── care_coordination/      # WhatsApp check-ins + red flags
│   ├── logistics/              # Provider search + booking
│   └── recovery_audit/         # Recovery score + checklist
├── services/                   # Business logic
│   ├── auth.py                 # JWT + bcrypt
│   ├── ocr.py                  # PyMuPDF + Tesseract
│   ├── file_storage.py         # Local/S3 file storage
│   ├── whatsapp.py             # Twilio WhatsApp
│   ├── scheduling.py           # APScheduler (MongoDB-backed)
│   ├── checkin_runner.py       # Daily check-in job runner
│   ├── escalation.py           # Clinical escalation workflow
│   └── notifications.py        # Alert dispatch
├── models/                     # Pydantic schemas
├── db/                         # MongoDB connection + repositories
└── middleware/                 # Auth + request logging
tests/
├── unit/                       # 24 unit tests
└── integration/                # 11 API integration tests
```

## Stopping Services

```bash
# Stop the server
Ctrl+C

# Stop MongoDB
brew services stop mongodb/brew/mongodb-community
```
