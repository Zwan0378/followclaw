# FollowClaw Frontend

Web dashboard for FollowClaw, used by doctors and clinic admins. It shows live patient conversations with AI risk levels, manages patients and their Telegram onboarding, and handles staff accounts and invitations. It is installable as a Progressive Web App (PWA).

This service runs as `frontend` in the Docker Compose stack on the `main` branch and talks to the `backend` service over REST and WebSocket. See the [main README](https://github.com/Zwan0378/followclaw) for the full system.

---

## Tech Stack

| Area | Technology |
|---|---|
| UI | React 19, React Router 7 |
| Styling | Tailwind CSS 3 |
| Build | Vite 8, TypeScript, Bun (Docker build) |
| PWA | vite-plugin-pwa |
| Serving | Nginx (SPA fallback, PWA cache headers) |

---

## Pages

| Route | Page | Purpose |
|---|---|---|
| `/login` | Login | Sign in and choose the Doctor or Clinic Admin view |
| `/register` | Register | Create a staff account with an invitation code |
| `/forgot-password` | Forgot Password | Request a password reset |
| `/doctor-dashboard` | Doctor Dashboard | Live conversation list sorted by risk, conversation detail, acknowledge alerts, high-risk alert banner over WebSocket |
| `/patients` | Patient Database | Add patients, view details, copy or regenerate the Telegram onboarding link |
| `/admin-dashboard` | Admin Dashboard | Clinic summary and doctor overview |
| `/invitations` | Invitations | Create invitation codes that grant Doctor, Clinic Admin or both roles |
| `/doctors` | Doctors Directory | Searchable list of doctors |

`/system-settings` is a placeholder page.

---

## Project Structure

```
src/
├── main.tsx              # Entry point
├── App.tsx               # Routes
├── index.css             # Tailwind base styles
├── lib/api.js            # REST client, token storage, WebSocket connection
├── components/
│   └── Sidebar.jsx       # Shared navigation sidebar
└── pages/                # One file per page (see table above)
public/                   # Logo and PWA icons
vite.config.ts            # Vite and PWA manifest config
nginx.conf                # Production Nginx config
Dockerfile                # Bun build stage + Nginx runtime stage
```

---

## Configuration

| Variable | Description | Default |
|---|---|---|
| `VITE_API_BASE_URL` | Backend REST URL | `http://localhost:8000` |
| `VITE_WS_BASE_URL` | Backend WebSocket URL | `ws://localhost:8000` |
| `VITE_TELEGRAM_BOT_USERNAME` | Telegram bot username used in onboarding links | `YourBotName` |

These are build-time variables. In Docker they are passed as build args from the root `.env`. For local development, put them in a `.env` file in this folder.

---

## Running

### With Docker (recommended)

From the project root on `main`:

```bash
docker compose up --build frontend -d
```

Then open http://localhost:3000.

### Locally

Requires Node.js (or Bun) and a running backend.

```bash
npm install
npm run dev       # development server
npm run build     # type-check and production build
npm run lint      # ESLint
```

---

## Demo Account

| Field | Value |
|---|---|
| Email | `admin@followclaw.demo` |
| Password | `Admin1234` |

This account holds both roles, so you can pick either view on the login page.
