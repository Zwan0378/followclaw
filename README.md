# FollowClaw Backend

Core API for FollowClaw. It handles staff authentication, patient records and onboarding, the conversation pipeline for inbound Telegram messages, risk tracking, and real-time updates to the doctor dashboard.

This service runs as `backend` in the Docker Compose stack on the `main` branch. AI replies and risk classification come from the `chatbot` service (MedGemma 4B), and Telegram messages go in and out through the `messaging` service. See the [main README](https://github.com/Zwan0378/followclaw) for the full system.

---

## Tech Stack

| Area | Technology |
|---|---|
| API | FastAPI, Uvicorn |
| Database | PostgreSQL 16 (pgvector image), SQLAlchemy 2.0 |
| Auth | JWT access and refresh tokens (python-jose), bcrypt password hashing (passlib) |
| Validation and config | Pydantic 2, pydantic-settings |
| Service calls | httpx (to `chatbot` and `messaging`) |
| Real-time | FastAPI WebSockets |

---

## Message Pipeline

```
messaging service ──► POST /messages/inbound/telegram
                          │
                          ├─ Find patient by telegram_chat_id
                          ├─ Get or create active conversation, store inbound message
                          ├─ POST /chat           → chatbot (reply + urgent flag)
                          ├─ POST /chat/classify  → chatbot (HIGH / MEDIUM / LOW / UNKNOWN)
                          ├─ Store reply, update conversation risk
                          ├─ POST /send/telegram  → messaging (reply to patient)
                          └─ Broadcast over /ws/doctor → doctor dashboards
```

---

## API Overview

Interactive docs are available at `http://localhost:8000/docs` when the service is running.

| Prefix | Purpose |
|---|---|
| `/auth` | Login, refresh, register with invitation code, forgot password, current user, user management |
| `/patients` | Create and list patients, patient summary, regenerate onboarding token, Telegram onboarding (internal) |
| `/conversations` | Conversation list and detail, dashboard summary, acknowledge alerts, simulate a patient message |
| `/messages/inbound/telegram` | Inbound messages from the messaging service (internal) |
| `/invitations` | Create and list invitation codes for new staff accounts |
| `/admin` | Clinic admin summary and doctors directory |
| `/ws/doctor` | WebSocket for live conversation and risk updates |

Internal endpoints are not protected by JWT. They rely on the Docker network and must not be exposed publicly.

---

## Project Structure

```
app/
├── main.py              # App factory, lifespan (DB check, table creation, demo user seed), routers
├── core/
│   ├── config.py        # Settings from environment variables
│   ├── database.py      # Engine, session, table creation
│   ├── security.py      # JWT and password hashing
│   ├── middleware.py    # JWT auth middleware and public paths
│   ├── deps.py          # FastAPI dependencies (DB session, current user, role checks)
│   ├── websocket.py     # WebSocket connection manager
│   ├── logging.py       # Logger setup
│   └── exceptions.py    # App errors and global handlers
├── doctor/              # Staff users, multi-role accounts (doctor / clinic admin), auth routes
├── patient/             # Patients, onboarding tokens, Telegram linking
├── message/             # Conversations, messages, inbound pipeline, WebSocket route
├── invitation/          # Invitation codes for staff registration
├── admin/               # Admin dashboard endpoints
└── services/
    ├── ai_service.py         # HTTP client for the chatbot service
    └── messaging_service.py  # HTTP client for the messaging service
validation/              # Risk classification validation harness (see validation/README.md)
```

Tables are created by SQLAlchemy on startup. PostgreSQL extensions are created by `init/01_schema.sql` on the `main` branch.

---

## Configuration

| Variable | Description |
|---|---|
| `APP_NAME` | Display name of the API |
| `APP_ENV` | `local` or `docker` |
| `SECRET_KEY` | JWT signing key, at least 32 characters |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime |
| `DATABASE_URL` | `postgresql+psycopg2://USER:PASSWORD@HOST:5432/DBNAME` |
| `ALLOWED_ORIGINS` | Comma-separated frontend origins for CORS |
| `CHATBOT_SERVICE_URL` | Chatbot service URL (`http://chatbot:8002` in Docker) |
| `MESSAGING_SERVICE_URL` | Messaging service URL (`http://messaging:8001` in Docker) |

In Docker, these are set by `docker-compose.yml` from the root `.env`. For a local run, copy `.env.example` to `.env` in this folder.

---

## Running

### With Docker (recommended)

From the project root on `main`:

```bash
docker compose up --build backend -d
docker logs followclaw_backend -f
```

### Locally

Requires Python 3.11 and a running PostgreSQL database. The chatbot and messaging services must also be running for AI replies and Telegram delivery.

```bash
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env            # then fill in the values
uvicorn app.main:app --reload --port 8000
```

---

## Demo Account

A demo user is created on startup if it does not exist:

| Field | Value |
|---|---|
| Email | `admin@followclaw.demo` |
| Password | `Admin1234` |
| Roles | Doctor + Clinic Admin |

Change or remove this account before any real deployment.
