# Followclaw

AI-assisted post-discharge patient follow-up. Patients chat with a Telegram bot; Claude generates empathetic replies and classifies clinical risk; doctors see real-time alerts on a web dashboard.

Built for FIT5239 Deep Tech Entrepreneurship — Monash, Semester 1 2026.

---

## How it works

```
Patient (Telegram)
   │
Telegram bot  ───►  Triage pipeline
                     ├─ Claude → empathetic reply
                     ├─ Claude → risk score (low / medium / high / unknown)
                     ├─ Save to Postgres
                     └─ Push to doctor dashboard via WebSocket
                                     │
                          Doctor sees live alert
```

Two processes share one database: a **FastAPI server** (REST + WebSocket) and a **Telegram bot** (long-poll). The dashboard updates in real time, no polling.

---

## Tech stack

**Backend** · Python · FastAPI · PostgreSQL · SQLAlchemy · Anthropic Claude · python-telegram-bot · WebSockets · JWT
**Frontend** · React · TypeScript · Vite · Tailwind · PWA

---


---

## Run locally (after setup)

You need **three terminals** running at once.

### Terminal 1 — Backend API

```powershell
cd backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

Wait for `[App] Ready - http://localhost:8000`. Swagger UI: http://localhost:8000/docs

### Terminal 2 — Telegram bot

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m app.message.telegram_bot
```

Wait for `Application started`.

### Terminal 3 — Frontend

```powershell
cd frontend
npm run dev
```

Open http://localhost:5173/

---

## Demo credentials

Auto-seeded on first backend start. The same account holds both `clinic_admin` and `doctor` roles, so you can switch between dashboards from the login screen without changing accounts.

- **Email**: `admin@followclaw.demo`
- **Password**: `Admin1234`

---

## First-time setup

Never set this project up before? Follow `backend/README.md` first (Postgres, Python, `.env`), then `frontend/README.md` (Node, `npm install`). Total time ≈ 30–45 min.

---

**Healthcare data notice:** processes simulated patient data only. Production deployment requires compliance with applicable jurisdictional data-protection regulations (e.g. Australian Privacy Act, GDPR).
