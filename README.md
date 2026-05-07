# Smart Healthcare Follow-up PWA

A Progressive Web App for healthcare organizations to manage patients, schedule follow-ups, deliver multi-channel notifications, and triage cases by severity. Built with React and installable on any device.

---

## What This Product Does

This application gives clinical teams a single, installable workspace for the full follow-up lifecycle:

- **Track patients** across their entire care history in one record.
- **Schedule follow-ups** automatically and assign them to the right doctor.
- **Reach patients** through SMS, email, or push notification — whichever channel fits.
- **Triage incoming cases** using a severity-based routing system.
- **Monitor outcomes** with built-in analytics on response rates, completion, and SLA performance.
- **Stay compliant** with healthcare data standards from day one.

The app installs to the user's device like a native application, works offline, and delivers push notifications when new tasks or alerts arrive.

---

## Key Features

### For Clinical Staff
- Unified patient dashboard with searchable records and visit history
- Drag-and-drop follow-up calendar with auto-assignment rules
- Triage inbox sorted by severity score
- Bulk messaging with templated content
- Real-time notifications when patients respond or escalations occur

### For Administrators
- Role-based access control: clinic, doctor, and patient views
- Outcome analytics and SLA dashboards
- Audit trail of every action (who did what, when)
- Consent management for patient communications

### For Patients
- Secure login with their own profile view
- Appointment reminders and follow-up notifications
- Two-way messaging with their care team
- Offline access to their care plan

---

## App Highlights

| Highlight | Description |
|-----------|-------------|
| **Installable** | Add to home screen on phone, tablet, or desktop |
| **Offline-ready** | Core views and data remain accessible without a network |
| **Push Notifications** | System-level alerts for new follow-ups and messages |
| **Responsive Design** | Single codebase adapts to any screen size |
| **Fast Load** | Code-splitting and pre-caching keep first-paint under one second |
| **Dark Mode** | Reduces eye strain during long shifts |

---

## Tech Stack

| Category | Technology |
|----------|-----------|
| Framework | React 18 |
| Language | TypeScript |
| Build Tool | Vite |
| Styling | Tailwind CSS |
| PWA Engine | Workbox via vite-plugin-pwa |
| Package Manager | Bun |
| Linter | ESLint |

---

## Project Structure

```
.
├── dist/                  # Production build output
├── public/                # Static assets, PWA manifest, icons
├── src/                   # Application source code
│   ├── components/        # Reusable UI components
│   ├── pages/             # Route-level pages
│   ├── services/          # Data fetching and business logic
│   ├── hooks/             # Custom React hooks
│   ├── store/             # Global state
│   ├── utils/             # Helper functions
│   ├── types/             # Shared type definitions
│   └── main.tsx           # Application entry point
├── index.html             # HTML entry
├── package.json
├── tailwind.config.js     # Tailwind theme tokens
├── tsconfig.json          # TypeScript configuration
├── vite.config.ts         # Vite + PWA plugin setup
└── eslint.config.js       # Linting rules
```

---

## Getting Started

### Prerequisites
- Bun 1.0 or newer (or Node.js 18+)

### Install

```bash
bun install
```

### Run the development server

```bash
bun run dev
```

The app will be available at `http://localhost:5173`.

### Build for production

```bash
bun run build
```

The optimized output is written to `dist/`.

### Preview the production build

```bash
bun run preview
```

### Lint the codebase

```bash
bun run lint
```

---

## Environment Variables

Create a `.env.local` file in the project root:

```env
VITE_API_BASE_URL=https://api.your-domain.com
VITE_AUTH_CLIENT_ID=your_client_id
VITE_ENABLE_PWA=true
```

Only variables prefixed with `VITE_` are bundled into the client. Never store secrets in environment variables — they will be exposed to end users.

---

## PWA Behavior

The first time a user visits the app, the Service Worker is registered and core assets are cached. After that:

- The user is prompted to install the app to their home screen or desktop.
- The app opens in standalone mode without browser chrome.
- Cached pages remain available when offline.
- Failed network requests are queued and replayed when the connection returns.
- Push notifications are delivered via the device's native notification system once the user grants permission.

The PWA manifest is located at `public/manifest.webmanifest`. App icons live in `public/icons/`.

---

## Browser Support

| Browser | Minimum Version |
|---------|-----------------|
| Chrome  | 90+ |
| Edge    | 90+ |
| Safari  | 14+ |
| Firefox | 88+ |

iOS Safari supports installation and offline access but has limited support for push notifications and background sync.

---

## Deployment

The build produces a fully static bundle. Deploy the contents of `dist/` to any static host or web server.

### Nginx example

```nginx
server {
    listen 443 ssl http2;
    server_name app.your-domain.com;

    root /var/www/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location = /sw.js {
        add_header Cache-Control "no-cache";
    }

    location /assets/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

---

## License

None 

---

**Healthcare Data Notice:** This application processes Protected Health Information. Operators are responsible for ensuring deployment complies with all applicable data protection laws in their jurisdiction.




# Followclaw - Startup Guide

After rebooting your computer, follow these steps to start the full system.
You need **3 terminal windows** running simultaneously.

## Terminal 1 - Backend (FastAPI)

```powershell
cd C:\Users\Zifan\DTE401\backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

You should see `[App] Ready - http://localhost:8000` once it boots.

API docs: http://localhost:8000/docs

## Terminal 2 - Frontend (React)

```powershell
cd C:\Users\Zifan\DTE401\frontend
npm run dev
```

You should see `Local: http://localhost:5173/`.

Open in browser: http://localhost:5173/

## Terminal 3 - Telegram Bot

```powershell
cd C:\Users\Zifan\DTE401\backend
.\venv\Scripts\Activate.ps1
python -m app.services.telegram_bot
```

You should see `Application started`.

## Login

- Email: admin@followclaw.demo
- Password: Admin1234

