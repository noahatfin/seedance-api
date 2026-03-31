# Seedance API Dashboard - Design Spec

> Minimal admin dashboard for the open-source Seedance API, served as a React SPA from the same FastAPI process.

## 1. Overview

Add a web-based admin dashboard so self-hosted users can manage accounts, monitor tasks, and create API keys without using curl. The frontend builds to static files and is served by FastAPI — no separate web server needed.

### Goals

- Single `docker compose up` to run everything (API + Dashboard + Worker + Redis)
- Admin key authentication (reuse existing `ADMIN_API_KEY`)
- Monitor: task queue, account health, credit balances
- Manage: Jimeng accounts (add/remove/update cookies), API keys (create/revoke)

### Non-Goals

- User registration/login system
- Per-user dashboards or multi-tenant isolation
- Billing or payment integration
- Mobile-optimized layout

---

## 2. Architecture

```
Single Docker Image
├── FastAPI
│   ├── /api/v1/generations/*    (existing API)
│   ├── /api/v1/admin/*          (existing admin + new /stats)
│   └── /*                       (serve React SPA from web/dist/)
├── Celery Worker + Browser Pool
└── Redis
```

Frontend source lives in `web/`, builds to `web/dist/`. FastAPI serves `web/dist/` as static files with a catch-all route for SPA client-side routing.

---

## 3. Dashboard Pages

### 3.1 Login (`/login`)

- Single input: "Admin API Key"
- On submit: test the key with `GET /api/v1/admin/accounts`
  - 200 → store key in localStorage, redirect to `/dashboard`
  - 401 → show error message
- No sessions, no JWT — just the raw admin key in localStorage
- Logout = clear localStorage + redirect to `/login`

### 3.2 Overview (`/dashboard`)

Stat cards:
- **Accounts**: total / healthy / unhealthy / low_credits
- **Credits**: total across all accounts
- **Tasks**: pending / processing / completed / failed

Data source: `GET /api/v1/admin/stats` (new endpoint)

Auto-refresh every 30 seconds.

### 3.3 Tasks (`/tasks`)

Table columns: ID, Prompt (truncated to ~60 chars), Model, Mode, Status (badge), Duration, Created, Video URL (link if completed)

- Status badges: pending (gray), processing (blue), completed (green), failed (red)
- Filter dropdown by status
- Auto-refresh every 10 seconds
- Click row to expand full details (prompt, error message, video preview)

Data source: `GET /api/v1/admin/tasks?limit=50` (new endpoint — lists ALL tasks across all API keys, unlike `GET /api/v1/generations` which is scoped to a single key)

### 3.4 Accounts (`/accounts`)

Table columns: Name, Status (badge), Credits, Last Health Check

Actions:
- **Add Account**: dialog with name + cookies textarea
- **Delete Account**: confirmation dialog
- **Update Cookies**: dialog with cookies textarea
- **Health Check**: button to trigger health check (calls existing endpoint)

Status badges: healthy (green), unhealthy (red), low_credits (yellow)

Data source: `GET /api/v1/admin/accounts` (existing)

### 3.5 API Keys (`/api-keys`)

Table columns: Name, Key (masked as `sk_****...last4`), Created Date

Actions:
- **Create Key**: dialog with name input, shows full key once (copy button)
- **Revoke Key**: confirmation dialog

Data source: `GET /api/v1/admin/api-keys` (existing)

---

## 4. New Backend Endpoint

### `GET /api/v1/admin/stats`

Returns aggregated statistics for the overview page.

```json
{
  "accounts": {
    "total": 5,
    "healthy": 3,
    "unhealthy": 1,
    "low_credits": 1
  },
  "credits": {
    "total": 1500
  },
  "tasks": {
    "pending": 2,
    "processing": 1,
    "completed": 47,
    "failed": 3
  }
}
```

Implementation: iterate accounts for status counts + sum credits; iterate recent tasks for status counts. Acceptable to be O(N) since self-hosted scale is small.

### `GET /api/v1/admin/tasks?limit=50&offset=0&status=<optional>`

Lists ALL tasks across all API keys (admin-only). Same response format as `GET /api/v1/generations` but not scoped to a single key.

Implementation: scan all `tasks_by_key:*` lists in Redis, aggregate and sort by created_at descending.

---

## 5. Static File Serving

In `app/main.py`:

```python
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# After all API routes are registered:
app.mount("/assets", StaticFiles(directory="web/dist/assets"), name="static")

@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    # Serve index.html for all non-API, non-asset routes (SPA catch-all)
    return FileResponse("web/dist/index.html")
```

API routes (`/api/v1/*`) take priority over the catch-all because they are registered first.

---

## 6. Frontend Structure

```
web/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── tailwind.config.ts
├── postcss.config.js
├── components.json           # shadcn config
├── index.html
├── src/
│   ├── main.tsx              # React entry
│   ├── App.tsx               # Router setup
│   ├── lib/
│   │   ├── api.ts            # Fetch wrapper: base URL + auth header from localStorage
│   │   └── utils.ts          # cn() for tailwind-merge
│   ├── hooks/
│   │   ├── use-auth.ts       # Auth context: login, logout, isAuthenticated
│   │   └── use-polling.ts    # Auto-refresh hook with interval
│   ├── components/
│   │   ├── ui/               # shadcn components (Button, Card, Table, Dialog, Badge, Input)
│   │   ├── StatusBadge.tsx   # Colored badge for task/account status
│   │   └── StatCard.tsx      # Metric card for overview page
│   ├── pages/
│   │   ├── Login.tsx
│   │   ├── Dashboard.tsx
│   │   ├── Tasks.tsx
│   │   ├── Accounts.tsx
│   │   └── ApiKeys.tsx
│   └── layouts/
│       └── AppLayout.tsx     # Sidebar nav + header + outlet
```

### Tech Stack

| Component | Choice |
|-----------|--------|
| Framework | React 18 + TypeScript |
| Build | Vite |
| UI | shadcn/ui + Tailwind CSS |
| Routing | React Router v7 |
| HTTP | Native fetch with auth wrapper |
| Theme | Dark mode default, zinc/neutral tokens |
| Icons | Lucide React |

No state management library — React hooks + context sufficient for this scope.

---

## 7. Dockerfile (Multi-stage)

```dockerfile
# Stage 1: Build frontend
FROM node:20-slim AS frontend
WORKDIR /web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# Stage 2: Python runtime
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
    libxkbcommon0 libxcomposite1 libxdamage1 libxrandr2 libgbm1 \
    libpango-1.0-0 libasound2 libxshmfence1 \
    fonts-wqy-zenhei fonts-noto-cjk \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install --with-deps chromium

COPY --from=frontend /web/dist /app/web/dist
COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 8. Auth Flow

```
User opens browser → /login
  ↓
Enter admin API key → test with GET /api/v1/admin/accounts
  ↓ 200
Store key in localStorage → redirect to /dashboard
  ↓
All subsequent requests include: Authorization: Bearer <key>
  ↓
Logout → clear localStorage → redirect to /login

Protected routes check localStorage on mount:
  - No key → redirect to /login
  - Key present → render page (if API returns 401, clear key and redirect)
```

---

## 9. Design Tokens

- Dark mode default
- Background: zinc-950
- Cards: zinc-900 with zinc-800 border
- Accent: blue-500 for primary actions
- Status colors: green-500 (healthy/completed), red-500 (unhealthy/failed), yellow-500 (low_credits), blue-500 (processing), zinc-500 (pending)
- Font: system font stack (Geist not required for self-hosted)
- Monospace: for API keys, task IDs, JSON
