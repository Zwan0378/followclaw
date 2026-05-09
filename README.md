# Followclaw Backend

FastAPI service for AI-assisted post-discharge patient triage via Telegram. Patients chat with a Telegram bot; Claude generates empathetic replies and classifies clinical risk; doctors see real-time alerts on a web dashboard.

---

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| API framework | **FastAPI** | Async, auto-generates OpenAPI/Swagger, native WebSocket support |
| Database | **PostgreSQL 16/17** | Native ENUM and ARRAY types power the multi-role user model |
| ORM | **SQLAlchemy 2.0** (sync) | Mature, well-documented, simpler than async for the MVP scale |
| Auth | **JWT (python-jose)** + **bcrypt** | Stateless access/refresh tokens, industry-standard hashing |
| AI | **Anthropic Claude** (`claude-sonnet-4-5 or Chatgpt`) | Used twice per inbound message: one call for the patient reply, one for risk classification |
| Messaging | **python-telegram-bot 22** | Long-poll bot, no public ngrok required for dev |
| Real-time | **WebSockets** (FastAPI native) | Push high-risk alerts and new messages to the doctor dashboard with no polling |
| Validation | **Pydantic 2** | Request/response schemas, strict typing |
| Server | **Uvicorn** | ASGI runner with auto-reload for dev |

### Architecture

```
Patient (Telegram or ...)
   |
Telegram bot process (long-poll)
   |
Triage pipeline  (app/message/services.py)
   ├─ Find/create Patient (by telegram_chat_id)
   ├─ Find/create active Conversation
   ├─ Save inbound Message
   ├─ Claude call #1 → patient reply
   ├─ Save outbound Message
   ├─ Claude call #2 → risk classification (low/medium/high/unknown)
   ├─ Update Conversation.current_risk
   └─ WebSocket broadcast → all connected doctor dashboards
```

The bot and the FastAPI server run as **two separate processes** sharing the same Postgres database, so messages, risk assessments, and WS broadcasts flow through correctly without coupling the polling loop to FastAPI's event loop.

### Project structure (feature-module layout)

```
app/
├── main.py              # FastAPI factory, lifespan, mounts feature routers
├── core/                # Cross-cutting infrastructure
│   ├── config.py        # Pydantic settings (reads .env)
│   ├── database.py      # Engine, session, Base, create_all_tables()
│   ├── security.py      # JWT issue/decode + bcrypt password hashing
│   ├── deps.py          # FastAPI deps: DbSession, AnyUser, AdminUser, DoctorUser
│   ├── middleware.py    # AuthMiddleware (JWT guard, skips OPTIONS + public paths)
│   ├── websocket.py     # ConnectionManager singleton for live broadcasts
│   ├── logging.py       # Centralised logger config
│   └── exceptions.py    # AppError + global handlers
│
├── services/            # Reusable, cross-cutting services
│   ├── ai_service.py    # Anthropic client, prompts, JSON parsing
│   └── db_service.py    # (placeholder for future shared DB helpers)
│
├── doctor/              # Staff users + auth
│   ├── models.py        # User model (multi-role: roles is a Postgres ARRAY)
│   ├── schemas.py       # Login, refresh, user CRUD schemas
│   ├── services.py      # login(), refresh_tokens(), create_user(), seed_admin_user()
│   └── routes.py        # /auth/login, /auth/refresh, /auth/me, /auth/users
│
├── patient/             # Patient (Telegram chat user) feature module
│   ├── models.py        # Patient (telegram_chat_id, full_name, phone)
│   ├── schemas.py       # PatientOut
│   ├── services.py      # placeholder
│   └── routes.py        # /patients/* (placeholder)
│
├── message/             # Conversation + message + bot
│   ├── models.py        # Conversation, Message, MessageLog + RiskLevel/Status enums
│   ├── schemas.py       # ConversationListItem, ConversationDetail, DashboardSummary, WS payloads
│   ├── services.py      # handle_inbound_message() — the triage pipeline
│   ├── routes.py        # /conversations/* + /ws/doctor
│   └── telegram_bot.py  # Bot polling entry point (run as a separate process)
│
└── tests/               # placeholder
```

---

## Prerequisites

Install in this order. Allow ~30 minutes total.

### 1. PostgreSQL 16 or 17

- Download: https://www.postgresql.org/download/windows/
- Installer defaults are fine. Set the `postgres` superuser password to `postgres` for simplicity (write it down anyway).
- After install, add `C:\Program Files\PostgreSQL\<version>\bin` to your **User PATH**, then open a fresh PowerShell.
- Verify:

```powershell
psql --version
```

### 2. Python 3.12 or 3.13

- Download: https://www.python.org/downloads/
- ⚠️ **Check "Add python.exe to PATH"** on the first installer screen — without this nothing else works.
- Verify in a new PowerShell:

```powershell
py --version
```

- If `python --version` is silent and `where.exe python` returns a path under `Microsoft\WindowsApps`, you have the Microsoft Store stub. Use `py` instead of `python` everywhere.

### 3. Git

- https://git-scm.com/download/win — defaults are fine.

---

## Get credentials

### Telegram bot token

Either ask teammate for the existing token, or create your own:

1. Open Telegram, search `@BotFather`
2. Send `/newbot`
3. Pick a display name and a username ending in `bot`
4. BotFather replies with a token like `1234567890:ABCdef...xyz`

Only **one process** at a time should poll with the same token, so coordinate with team if sharing.

### AI API key

**AI api key (`sk-ant-api03-...`).** The bot still runs without one — it falls back to a polite "AI is in maintenance mode" reply, so you can test the rest of the pipeline.

---

## First-time setup

```powershell
# 1. Create the database
psql -U postgres
# In psql:
#   CREATE DATABASE followclaw;
#   \q

# 2. Pull the repo (if not already)
cd C:\path\to\where-you-want-it
git clone <gitlab-url>
cd DTE401\backend
git checkout backend-dev

# 3. Create a virtualenv and install dependencies
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirement.txt
```

If `Activate.ps1` is blocked, run this once and retry:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

If `psycopg2-binary` or `pydantic-core` fails to compile (common on Python 3.13 without Visual C++ Build Tools), install newer prebuilt versions:

```powershell
pip install --upgrade "pydantic>=2.9" "pydantic-settings>=2.5" "psycopg2-binary>=2.9.10"
pip install -r requirement.txt
```

If you hit `ValueError: password cannot be longer than 72 bytes` on startup:

```powershell
pip install "bcrypt<4.1"
```

If you hit `ImportError: email-validator is not installed`:

```powershell
pip install "pydantic[email]"
```

### Configure `.env`

```powershell
Copy-Item .env.example .env
notepad .env
```

Fill in the values:

```env
APP_NAME=Followclaw
APP_ENV=local
SECRET_KEY=any-long-random-string-this-is-only-for-local-dev

DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/followclaw

ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173

ANTHROPIC_API_KEY=sk-ant-api03-...

ANTHROPIC_MODEL_REPLY=claude-sonnet-4-5
ANTHROPIC_MODEL_RISK=claude-sonnet-4-5

TELEGRAM_BOT_TOKEN=1234567890:ABC...
```

⚠️ Never commit `.env`. It's in `.gitignore`.

---

## Daily startup

You need **two terminals** for the backend (the frontend runs in a third — see `../frontend/README.md`).

### Terminal 1 — FastAPI server

```powershell
cd backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

You should see:

```
[DB] Connected to PostgreSQL ✓
[DB] Tables created ✓
[Seed] Demo user created → admin@followclaw.demo / Admin1234 (admin + doctor)
[App] Ready - http://localhost:8000
```

API docs: http://localhost:8000/docs

### Terminal 2 — Telegram bot

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m app.message.telegram_bot
```

You should see `Application started`. Send your bot a message on Telegram to test.

---

## Demo credentials

Auto-seeded on first startup in local env. **One user holds both roles** so the demo can switch between admin and doctor views from the login screen without changing accounts:

- **Email**: `admin@followclaw.demo`
- **Password**: `Admin1234`
- **Roles**: `clinic_admin` + `doctor`

The `roles` column is a Postgres ARRAY of `user_role` enum values, so a single user can hold any combination of roles. New invitations issued from the admin dashboard let you generate codes that grant doctor only, admin only, or both at once.

---


## Notes

- The bot only receives messages while running. If the laptop sleeps, messages queue on Telegram's servers and arrive when the bot comes back online.
- Only **one bot process** at a time can poll with the same token — split tokens or coordinate when sharing.
- The PostgreSQL service auto-starts on boot, so you don't need to start it manually.
- Local env auto-creates tables on startup; production would use Alembic migrations (folder reserved, not yet wired up).



