# Guardian Graph - Agentic AI Workflow

Multi-agent healthcare system for post-discharge patient care. Patients upload medical documents, and specialized AI agents coordinate care, check medication safety, audit insurance bills, and track recovery — all orchestrated via LangGraph.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, React Router, Axios |
| **Backend** | Python 3.12+, FastAPI, Pydantic |
| **AI** | LangChain + LangGraph, Anthropic Claude |
| **Database** | MongoDB (Motor async driver) |
| **Messaging** | Twilio WhatsApp API |
| **Scheduling** | APScheduler (MongoDB-backed) |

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

- **Node.js 20+** (for frontend)
- **Python 3.12+** (for backend)
- **MongoDB** (local or Docker)
- **Anthropic API key** (for Claude-powered agents)
- **Twilio account** (optional, for WhatsApp features)

## Quick Start

### 1. Clone and install

```bash
git clone <repo-url>
cd ML-DC
```

**Backend:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

**Frontend:**

```bash
cd frontend
nvm use 20        # or ensure Node.js 20+ is active
npm install    #npm run dev
cd ..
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
source .venv/bin/activate
python -m scripts.seed_db
```

This creates 8 sample healthcare providers and 1 test patient (Rahul Verma).

### 5. Start both servers

**Terminal 1 — Backend (port 8000):**

```bash
cd ML-DC
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 — Frontend (port 3000):**

```bash
cd ML-DC/frontend
nvm use 20
npm run dev
```

### 6. Open in browser

| URL | Description |
|-----|-------------|
| **http://localhost:3000** | Frontend dashboard |
| http://localhost:8000/docs | Swagger UI (API explorer) |
| http://localhost:8000/health | Health check |

Register an account at http://localhost:3000/register, then explore the dashboard.

## Frontend Pages

| Page | Route | Description |
|------|-------|-------------|
| **Login** | `/login` | JWT authentication with gradient card UI |
| **Register** | `/register` | Create account with name, email, password |
| **Dashboard** | `/` | Stat cards (patients, alerts, runs, providers), recent patients table, recent alerts |
| **Patients** | `/patients` | Searchable patient table with status badges, pagination |
| **Create Patient** | `/patients/new` | Multi-section form: basic info, medications, insurance, emergency contact |
| **Patient Detail** | `/patients/:id` | 6-card grid: overview, medications, follow-ups, alerts, agent runs, check-ins. Upload documents, trigger agents, schedule check-ins |
| **Alerts** | `/alerts` | Filter by patient/severity/status, acknowledge and resolve actions |
| **Providers** | `/providers` | Search by specialty, insurance, city, budget. Result cards with ratings and fees |
| **Agent Runs** | `/agents` | Orchestrator run history, expandable agent details, trigger new runs |

## Running Tests

```bash
source .venv/bin/activate

# All tests (35 tests)
python -m pytest tests/ -v

# Unit tests only
python -m pytest tests/unit/ -v

# Integration tests only
python -m pytest tests/integration/ -v
```

## API Endpoints (27 routes)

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

## Project Structure

```
ML-DC/
├── frontend/                       # React frontend
│   ├── src/
│   │   ├── main.tsx                # Entry point with AuthProvider
│   │   ├── App.tsx                 # Router with protected routes
│   │   ├── index.css               # Tailwind imports
│   │   ├── lib/
│   │   │   └── api.ts              # Axios client, JWT interceptors, all API functions
│   │   ├── context/
│   │   │   └── AuthContext.tsx      # Auth state, login/register/logout
│   │   ├── components/
│   │   │   └── Layout.tsx          # Sidebar + header dashboard layout
│   │   └── pages/
│   │       ├── LoginPage.tsx       # Login form
│   │       ├── RegisterPage.tsx    # Registration form
│   │       ├── DashboardPage.tsx   # Overview with stats + tables
│   │       ├── PatientsPage.tsx    # Patient list with search
│   │       ├── CreatePatientPage.tsx # Multi-section patient form
│   │       ├── PatientDetailPage.tsx # Patient dashboard (6 cards)
│   │       ├── AlertsPage.tsx      # Alert management
│   │       ├── ProvidersPage.tsx   # Provider search
│   │       └── AgentRunsPage.tsx   # Orchestrator run history
│   ├── package.json
│   └── vite.config.ts              # Vite + Tailwind + API proxy
│
├── app/                            # FastAPI backend
│   ├── main.py                     # App, lifespan, middleware
│   ├── config.py                   # Environment-based settings
│   ├── api/v1/                     # REST endpoints (8 modules)
│   ├── agents/                     # LangGraph multi-agent system
│   │   ├── state.py                # Shared PatientCareState
│   │   ├── orchestrator.py         # StateGraph (11 nodes)
│   │   ├── router.py               # LLM-based routing + parallel fan-out
│   │   ├── intake/                 # Document OCR + Claude extraction
│   │   ├── med_safety/             # Drug interactions (RxNav API)
│   │   ├── insurance/              # Bill audit + appeal generation
│   │   ├── care_coordination/      # WhatsApp check-ins + red flags
│   │   ├── logistics/              # Provider search + booking
│   │   └── recovery_audit/         # Recovery score + checklist
│   ├── services/                   # Business logic (8 modules)
│   ├── models/                     # Pydantic schemas
│   ├── db/                         # MongoDB connection + repositories
│   └── middleware/                 # Auth + request logging
│
├── tests/                          # 35 tests (24 unit + 11 integration)
├── scripts/
│   └── seed_db.py                  # Sample providers + patient
├── pyproject.toml                  # Python dependencies
├── Dockerfile                      # Multi-stage (dev + prod)
├── docker-compose.yml              # Dev: app + MongoDB
└── docker-compose.prod.yml         # Production with resource limits
```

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

## Stopping Services

```bash
# Stop frontend: Ctrl+C in Terminal 2

# Stop backend: Ctrl+C in Terminal 1

# Stop MongoDB
brew services stop mongodb/brew/mongodb-community
```
