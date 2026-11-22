# FollowClaw

> On-premise hospital patient follow-up platform powered by MedGemma 4B

FollowClaw automates post-discharge patient follow-up using a locally-run medical AI model. Patients receive follow-up questions via Telegram. Doctors get a real-time dashboard with risk classification, conversation history, and instant alerts — all running entirely within the hospital's own infrastructure.

---

## Architecture

```
Browser (Doctor Dashboard)
        │
        ▼
┌───────────────┐     HTTP     ┌───────────────────────┐
│   Frontend    │ ──────────── │      Backend          │
│  React PWA    │              │     FastAPI           │
│  Port 3000    │              │     Port 8000         │
└───────────────┘              └──────────┬────────────┘
                                          │
                          ┌───────────────┼───────────────┐
                          │               │               │
                          ▼               ▼               ▼
                   ┌──────────┐  ┌──────────────┐  ┌──────────┐
                   │PostgreSQL│  │   Chatbot    │  │Messaging │
                   │+pgvector │  │  MedGemma 4B │  │ Telegram │
                   │Port 5432 │  │  Port 8002   │  │Port 8001 │
                   └──────────┘  └──────────────┘  └──────────┘
                                          │
                                    NVIDIA GPU
                                   (RTX 4060+)

Telegram ──► Messaging Service ──► Backend ──► Chatbot ──► Messaging Service ──► Telegram
```

All services run in Docker containers on the hospital's own hardware. No patient data leaves the network. MedGemma runs entirely on-premise.

---

## Services

| Service | Technology | Port | Purpose |
|---|---|---|---|
| `frontend` | React 19 + Vite + Tailwind CSS PWA, built with Bun, served by Nginx | 3000 | Doctor and admin dashboard |
| `backend` | FastAPI + SQLAlchemy + PostgreSQL | 8000 | Core API, business logic, routing |
| `db` | PostgreSQL 16 + pgvector | 5432 | Persistent storage |
| `chatbot` | MedGemma 4B-it + FastAPI + bitsandbytes | 8002 | AI follow-up replies + risk classification |
| `messaging` | python-telegram-bot + FastAPI | 8001 | Telegram webhook receiver + outbound sender |

---

## Prerequisites

- Docker Desktop with WSL2 backend enabled
- NVIDIA GPU (RTX 4060 or better, 8GB+ VRAM)
- NVIDIA Container Toolkit installed in WSL2
- ngrok account (free tier) with a static domain
- HuggingFace account with access to `google/medgemma-4b-it`
- Telegram bot token from @BotFather

---

## Quick Start

### 1. Clone the repository and check out each service

`main` holds `docker-compose.yml`, `.env.example` and `init/`. Each service lives on its own branch, so check them out into the folders `docker-compose.yml` expects:

```bash
git clone https://github.com/Zwan0378/followclaw.git
cd followclaw
git worktree add backend   backend-dev
git worktree add frontend  frontend-dev
git worktree add chatbot   chatbot-service
git worktree add messaging messaging-service
```

### 2. Configure environment

Create `.env` in the project root from the template and fill in all values:

```bash
cp .env.example .env
```

See [Environment Variables](#environment-variables) below for all required values.

### 3. Start ngrok (keep this terminal open)

```bash
ngrok http --domain=<your-static-domain>.ngrok-free.app 8001
```

### 4. Register the Telegram webhook (once only)

```powershell
Invoke-RestMethod -Method Post `
  -Uri "https://api.telegram.org/bot<TOKEN>/setWebhook" `
  -ContentType "application/json" `
  -Body '{"url": "https://<your-static-domain>.ngrok-free.app/webhook/telegram"}'
```

### 5. Start the stack

```bash
docker compose up -d
```

### 6. Wait for MedGemma to load

```bash
docker logs followclaw_chatbot -f
# Wait for: INFO: Application startup complete.
# First run downloads ~8GB model weights (cached after that)
```

### 7. Open the dashboard

Navigate to **http://localhost:3000**

Default credentials:
```
Email:    admin@followclaw.demo
Password: Admin1234
```

---

## Environment Variables

Place this file at the project root as `.env`:

```env
# ── PostgreSQL ──────────────────────────────────────
DB_NAME=followclaw
DB_USER=your_db_user
DB_PASSWORD=your_db_password

# ── Backend ─────────────────────────────────────────
SECRET_KEY=your_secret_key_minimum_32_characters
ACCESS_TOKEN_EXPIRE_MINUTES=480
ALLOWED_ORIGINS=http://localhost:3000

# ── Microservice URLs (Docker internal — do not change) ──
CHATBOT_SERVICE_URL=http://chatbot:8002
MESSAGING_SERVICE_URL=http://messaging:8001

# ── Frontend ────────────────────────────────────────
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_BASE_URL=ws://localhost:8000
VITE_TELEGRAM_BOT_USERNAME=your_bot_username

# ── Telegram ────────────────────────────────────────
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_WEBHOOK_URL=https://your-static-domain.ngrok-free.app/webhook/telegram

# ── MedGemma ────────────────────────────────────────
HF_TOKEN=hf_your_huggingface_read_token
MEDGEMMA_MODEL_NAME=google/medgemma-4b-it
```

---

## Project Structure

```
followclaw/                     # branch: main
├── docker-compose.yml          # Orchestrates all 5 services
├── .env.example                # Template for .env (the real .env is never committed)
├── init/
│   └── 01_schema.sql           # PostgreSQL extensions (uuid-ossp, pgcrypto, pgvector, pg_trgm)
│                               # Tables are created by SQLAlchemy on startup
├── MVP FIGMA UI/               # Figma mockups of every screen
├── UI design/                  # Logo
├── backend/                    # FastAPI backend (branch: backend-dev)
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py             # App factory, lifespan, router registration
│       ├── core/
│       │   ├── config.py       # Pydantic settings
│       │   ├── database.py     # SQLAlchemy engine, session, create_all
│       │   ├── middleware.py   # JWT auth middleware, public paths
│       │   ├── security.py     # Password hashing, JWT encode/decode
│       │   ├── deps.py         # FastAPI dependency injection
│       │   └── websocket.py    # WebSocket connection manager
│       ├── doctor/             # Auth, user management
│       ├── patient/            # Patient registration, Telegram onboarding tokens
│       ├── message/            # Conversation pipeline, inbound webhook, WS
│       ├── invitation/         # Invite code system for new doctor registration
│       ├── admin/              # Admin dashboard summary endpoints
│       └── services/
│           ├── ai_service.py       # HTTP client → chatbot microservice
│           └── messaging_service.py # HTTP client → messaging microservice
│
├── frontend/                   # React PWA (branch: frontend-dev)
│   ├── Dockerfile              # Bun build → Nginx serve
│   ├── nginx.conf              # SPA fallback + PWA headers
│   └── src/
│       ├── lib/api.js          # All API calls, token management, WebSocket
│       ├── components/
│       │   └── Sidebar.jsx
│       └── pages/
│           ├── Login.jsx
│           ├── Register.jsx
│           ├── ForgotPassword.jsx
│           ├── DoctorDashboard.jsx
│           ├── AdminDashboard.jsx
│           ├── PatientDatabase.jsx  # Add patient, Telegram onboarding link, risk display
│           ├── DoctorsDirectory.jsx
│           └── Invitations.jsx
│
├── chatbot/                    # MedGemma microservice (branch: chatbot-service)
│   ├── Dockerfile              # python:3.11-slim + PyTorch CUDA 12.1
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       ├── core/
│       │   ├── config.py
│       │   └── model.py        # 4-bit quantized MedGemma loader (bitsandbytes NF4)
│       └── routes/
│           └── chat.py         # POST /chat (reply) + POST /chat/classify (risk)
│
└── messaging/                  # Telegram microservice (branch: messaging-service)
    ├── Dockerfile
    ├── requirements.txt
    └── app/
        ├── main.py
        ├── core/config.py
        └── routes/
            ├── telegram.py     # Webhook receiver, patient onboarding (/start <token>)
            └── outbound.py     # POST /send/telegram — send messages to patients
```

---

## Patient Onboarding Flow

```
1. Doctor registers patient in dashboard
        │
        ▼
2. System generates onboarding token (72hr expiry)
        │
        ▼
3. Doctor copies link: https://t.me/<bot>?start=<token>
        │
        ▼
4. Patient opens link on phone → Telegram opens
        │
        ▼
5. Telegram sends /start <token> to bot
        │
        ▼
6. Messaging service → POST /patients/onboard/telegram on backend
        │
        ▼
7. Backend links patient's telegram_chat_id to their record
        │
        ▼
8. Patient sees: "You're all set! Your follow-up bot is now connected."
```

---

## Message Pipeline Flow

```
Patient sends Telegram message
        │
        ▼
Messaging service receives webhook
        │
        ▼
POST /messages/inbound/telegram → Backend
        │
        ├── Look up patient by telegram_chat_id
        ├── Get or create active conversation
        ├── Store inbound message
        ├── Build patient context (diagnosis, doctor notes, history summary)
        │
        ├── POST /chat → Chatbot (MedGemma reply generation)
        │       └── Returns: reply text + flagged (urgent symptom detected?)
        │
        ├── Store outbound message
        │
        ├── POST /chat/classify → Chatbot (risk classification)
        │       └── Returns: HIGH / MEDIUM / LOW / UNKNOWN + reason
        │       └── Skipped if flagged=True → forced HIGH
        │
        ├── Update conversation risk level
        ├── POST /send/telegram → Messaging service → Telegram
        └── Broadcast WebSocket event → Doctor dashboard
```

---

## Risk Levels

| Level | Colour | Meaning | Example triggers |
|---|---|---|---|
| HIGH | 🔴 Red | Urgent — immediate doctor action required | Chest pain, can't breathe, stroke symptoms |
| MEDIUM | 🟡 Yellow | Concerning — same-day review recommended | Severe pain, high fever, worsening symptoms |
| LOW | 🟢 Green | Stable — normal recovery | Mild discomfort, routine check-in |
| UNKNOWN | ⚪ Grey | Insufficient information | First message, greeting only |

---

## AI Model

**MedGemma 4B Instruction-Tuned** (`google/medgemma-4b-it`)

- Developed by Google for medical AI applications
- Runs locally via HuggingFace Transformers
- Loaded in **4-bit NF4 quantization** (bitsandbytes) — fits in 8GB VRAM
- Uses **greedy decoding** for stable, deterministic outputs
- Gated model — requires HuggingFace account approval and read token
- Weights cached in Docker volume `followclaw_model_cache` after first download

---

## Data Persistence

| Volume | Contains | Survives restart? |
|---|---|---|
| `followclaw_db_data` | All patient, conversation, and user data | ✅ Yes |
| `followclaw_model_cache` | MedGemma 4B weights (~8GB) | ✅ Yes |

To wipe everything and start fresh:
```bash
docker compose down -v
docker compose up -d
```

> ⚠️ `-v` deletes all volumes including model weights. MedGemma will re-download on next startup.

---

## Demo Credentials

| Field | Value |
|---|---|
| URL | http://localhost:3000 |
| Email | admin@followclaw.demo |
| Password | Admin1234 |
| Roles | Doctor + Clinic Admin |

---

## Useful Commands

```bash
# Start everything
docker compose up -d

# Watch backend logs
docker logs followclaw_backend -f

# Watch chatbot (model loading)
docker logs followclaw_chatbot -f

# Watch all logs
docker compose logs -f

# Rebuild a single service
docker compose up --build backend -d
docker compose up --build chatbot -d

# Check all containers
docker ps

# Stop without wiping data
docker compose down

# Wipe everything including data
docker compose down -v
```

---

## Security Notes

- JWT tokens expire after `ACCESS_TOKEN_EXPIRE_MINUTES` (default 480 for demo)
- Internal service-to-service endpoints (`/messages/inbound/telegram`, `/patients/onboard/telegram`) are secured by Docker network isolation — not exposed to the public internet
- The `.env` file must never be committed to version control
- Telegram bot token and HuggingFace token should be rotated if ever exposed
- For production deployment, replace the Nginx configuration with TLS termination

---

## Branch Structure

| Branch | Local folder | Purpose |
|---|---|---|
| `main` | project root | `docker-compose.yml`, `.env.example`, `init/`, UI mockups |
| `backend-dev` | `backend/` | FastAPI backend |
| `frontend-dev` | `frontend/` | React PWA frontend |
| `chatbot-service` | `chatbot/` | MedGemma inference microservice |
| `messaging-service` | `messaging/` | Telegram messaging microservice |

The service folders are Git worktrees of their branches (see [Quick Start](#1-clone-the-repository-and-check-out-each-service)). `.env` lives in the project root and is **never committed**.