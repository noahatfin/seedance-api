# Seedance API - Design Spec

> SaaS REST API wrapping ByteDance's Jimeng (jimeng.jianying.com) Seedance 2.0 / 2.0 Fast video generation via headless browser automation.

## 1. Overview

Jimeng does not provide a public API. This project automates the Jimeng web interface using Playwright + chromium-headless-shell, exposing a standard REST API. Users submit an image + prompt and receive a generated video URL.

### Scope

- **Models**: Seedance 2.0, Seedance 2.0 Fast
- **Reference modes**: Universal (全能参考), First & Last Frame (首尾帧), Smart Multi-Frame (智能多帧)
- **Parameters**: Aspect ratio (16:9, 9:16, 1:1), Duration (4s, 8s)
- **Input**: Reference images (URLs or base64) + text prompt
- **Output**: Jimeng's video URL (direct, no re-hosting)

### Non-Goals

- LLM-assisted page navigation (pure Playwright scripts)
- Re-hosting/storing generated videos
- Text-to-image or image-to-image features
- Reverse-engineering Jimeng's internal APIs

---

## 2. Architecture

```
Clients (REST API)
       │
       ▼
┌─────────────────────────────────┐
│       FastAPI Application       │
│  Auth │ Task API │ Webhook Dispatch │
│       │          │                  │
│       Account Pool Manager         │
└──────────────┬──────────────────┘
               │
┌──────────────▼──────────────────┐
│        Celery + Redis           │
│         Task Queue              │
│              │                  │
│     Browser Pool (Playwright)   │
│   ┌────┐ ┌────┐ ┌────┐        │
│   │Tab1│ │Tab2│ │TabN│        │
│   └────┘ └────┘ └────┘        │
└──────────────┬──────────────────┘
               │
               ▼
    jimeng.jianying.com
```

### Components

| Component | Role |
|-----------|------|
| **FastAPI** | API gateway: auth, task submission, status queries |
| **Redis** | Task queue, result cache, account state, API key store |
| **Celery Workers** | Consume tasks, drive Playwright automation |
| **Browser Pool** | Pre-launched Playwright tabs, each bound to a logged-in Jimeng account |
| **Account Pool Manager** | Manages Jimeng account cookies/sessions, health checks, rotation |
| **Webhook Dispatcher** | POST results to user-specified callback URLs |

### Why API and Worker are separate services

- API is lightweight, scales independently
- Worker runs browsers, needs dedicated memory
- Worker crash does not affect API availability

---

## 3. API Design

### Authentication

All requests require: `Authorization: Bearer <api_key>`

API keys are created via admin endpoints, bound to a user with quota.

Two auth modes for Jimeng accounts:
- **Account pool**: Service manages a pool of Jimeng accounts
- **User-provided token**: User supplies their own Jimeng cookie via the request

### Endpoints

#### 3.1 Submit Generation

```
POST /v1/generations

Request:
{
  "model": "seedance-2.0" | "seedance-2.0-fast",
  "mode": "universal" | "first_last_frame" | "smart_multi_frame",
  "prompt": "A cat dancing on a table",
  "aspect_ratio": "16:9" | "9:16" | "1:1",
  "duration": 4 | 8,
  "reference_images": [
    "https://example.com/photo.png",
    "data:image/png;base64,iVBOR..."
  ],
  "jimeng_cookie": "optional-user-provided-cookie",
  "webhook_url": "https://your-server.com/callback",
  "webhook_secret": "your-secret"
}

Response 202:
{
  "id": "gen_abc123",
  "status": "pending",
  "created_at": "2026-03-30T10:00:00Z",
  "estimated_wait_seconds": 120
}
```

#### 3.2 Query Generation Status

```
GET /v1/generations/{id}

Response 200:
{
  "id": "gen_abc123",
  "status": "pending" | "processing" | "completed" | "failed",
  "model": "seedance-2.0-fast",
  "mode": "universal",
  "prompt": "A cat dancing on a table",
  "created_at": "2026-03-30T10:00:00Z",
  "completed_at": "2026-03-30T10:02:30Z",
  "video_url": "https://jimeng.../video.mp4",
  "error": null
}
```

#### 3.3 List Generations

```
GET /v1/generations?limit=20&offset=0&status=completed
```

#### 3.4 Webhook Callback

```
POST {webhook_url}
Headers:
  X-Webhook-Signature: sha256=<HMAC(webhook_secret, body)>

Body:
{
  "event": "generation.completed" | "generation.failed",
  "data": { ...same as GET /v1/generations/{id}... }
}
```

#### 3.5 Admin: Account Management

```
POST   /v1/admin/accounts              # Add Jimeng account (provide cookies)
GET    /v1/admin/accounts              # List accounts with status
DELETE /v1/admin/accounts/{id}         # Remove account
GET    /v1/admin/accounts/{id}/health  # Check account health
POST   /v1/admin/accounts/{id}/cookies # Update account cookies
```

#### 3.6 Admin: API Key Management

```
POST   /v1/admin/api-keys             # Create API key
GET    /v1/admin/api-keys             # List keys
DELETE /v1/admin/api-keys/{id}        # Revoke key
```

### Error Codes

| Code | Meaning |
|------|---------|
| `content_moderated` | Jimeng content review rejected the input. No retry. User must change prompt or images. |
| `account_unavailable` | No healthy Jimeng account available |
| `generation_timeout` | Video generation exceeded 5-minute timeout |
| `page_error` | Jimeng page error (e.g., site down, layout changed) |
| `invalid_input` | Bad request parameters |

---

## 4. Browser Pool & Task Execution

### Pool Initialization

1. Launch 1 Playwright Browser instance (chromium-headless-shell) with optimization flags
2. For each Jimeng account, create a BrowserContext (isolated cookies)
3. Load saved storageState (cookies/session) into each context
4. Navigate to Jimeng generation page, wait until ready
5. Mark as `idle`, add to pool

### Task Execution Flow

```
1. Acquire idle BrowserContext from pool
   └─ No idle context → task waits in Redis queue

2. Download user's reference_images to temp files

3. Playwright automation on Jimeng page:
   a. Select model (Seedance 2.0 / 2.0 Fast)
   b. Select reference mode (universal / first_last_frame / smart_multi_frame)
   c. Upload reference images (setInputFiles)
   d. Fill prompt text
   e. Set aspect ratio and duration
   f. Click generate button

4. Poll for result:
   a. Check page state every 5 seconds
   b. Detect "generating" → "completed" transition
   c. Detect "content_moderated" error → fail immediately, no retry
   d. Timeout: 5 minutes
   e. Extract video URL

5. Cleanup & release:
   a. Clear input area, reset to ready state
   b. Delete temp files
   c. Mark BrowserContext as idle, return to pool
   d. If page is broken → destroy context, rebuild

6. Update task status in Redis + trigger webhook
```

### Account Cookie Refresh

- Each account stores full storageState (cookies + localStorage)
- Health check every 30 minutes: visit Jimeng, verify still logged in
- Unhealthy accounts are removed from rotation, admin is alerted
- Admins update cookies via `POST /v1/admin/accounts/{id}/cookies`
- Credit check before each task: if credits < threshold, mark as `low_credits` and alert

### Error Handling

| Scenario | Action |
|----------|--------|
| Page load timeout | Retry once, then fail + try different account |
| Element not found (site redesign) | Fail + alert admin |
| Account banned/logged out | Mark unhealthy + switch account |
| Credits insufficient | Fail + alert + switch account |
| Content moderated | Fail with `content_moderated`, no retry |
| Generation timeout (5min) | Fail with `generation_timeout` |
| Browser crash | Destroy context + rebuild + retry task |

---

## 5. Project Structure

```
seedance-api/
├── Dockerfile
├── docker-compose.yml          # Local development
├── supervisord.conf            # Worker process management
├── requirements.txt
├── .env.example
│
├── app/
│   ├── main.py                 # FastAPI entrypoint
│   ├── config.py               # Environment variables & settings
│   │
│   ├── api/
│   │   ├── router.py           # Route registration
│   │   ├── generations.py      # POST/GET /v1/generations
│   │   ├── admin.py            # Account & API key management
│   │   └── webhooks.py         # Webhook signing & dispatch
│   │
│   ├── auth/
│   │   └── api_key.py          # API key verification middleware
│   │
│   ├── models/
│   │   ├── generation.py       # Task data model (Pydantic)
│   │   ├── account.py          # Jimeng account model
│   │   └── api_key.py          # API key model
│   │
│   ├── browser/
│   │   ├── pool.py             # Browser pool (init/acquire/release/destroy)
│   │   ├── jimeng.py           # Jimeng page automation
│   │   └── selectors.py        # Page element selectors (centralized)
│   │
│   ├── worker/
│   │   ├── celery_app.py       # Celery instance config
│   │   ├── tasks.py            # Task definitions (generate_video, check_health)
│   │   └── beat_schedule.py    # Scheduled tasks (heartbeat, cookie refresh)
│   │
│   └── storage/
│       ├── redis_client.py     # Redis connection
│       ├── task_store.py       # Task CRUD
│       ├── account_store.py    # Account CRUD
│       └── api_key_store.py    # API key CRUD
│
└── tests/
    ├── test_api.py
    ├── test_browser.py
    └── test_worker.py
```

### Key Design Decisions

**Centralized selectors**: All Jimeng page selectors live in `selectors.py`. When Jimeng redesigns their UI, only this file needs updating.

**No traditional database**: Redis handles everything (tasks, accounts, API keys) for simplicity. Can add Postgres later if data volume requires it.

**Supervisord in worker**: Manages Celery worker + browser pool lifecycle in a single container.

---

## 6. Tech Stack

| Component | Choice |
|-----------|--------|
| Language | Python 3.12 |
| Web framework | FastAPI (async) |
| Browser automation | Playwright (chromium-headless-shell, `--only-shell`) |
| Task queue | Celery + Redis |
| Data store | Redis |
| Process manager | Supervisord (worker service) |
| Container | Docker |
| Deployment | Railway (4 services: api, worker, redis, beat) |

---

## 7. Deployment

### Railway Services

| Service | Role | Resources |
|---------|------|-----------|
| `api` | FastAPI, public HTTPS | 256MB, 0.5 vCPU |
| `worker` | Celery + Playwright browser pool | 1.5-2GB, 1-2 vCPU |
| `redis` | Task queue + data store | 256MB, 0.25 vCPU |
| `beat` | Celery Beat (scheduled health checks) | 128MB, 0.25 vCPU |
| **Total** | | **~2.5-3GB, ~2-3 vCPU** |

### Docker Image

```dockerfile
FROM python:3.12-slim

RUN apt-get update && apt-get install -y \
    libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
    libxkbcommon0 libxcomposite1 libxdamage1 libxrandr2 libgbm1 \
    libpango-1.0-0 libasound2 libxshmfence1 \
    fonts-wqy-zenhei fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*

RUN pip install playwright && playwright install --with-deps chromium

COPY . /app
WORKDIR /app
RUN pip install -r requirements.txt

CMD ["supervisord", "-c", "supervisord.conf"]
```

### Environment Variables

```env
REDIS_URL=redis://default:xxx@redis.railway.internal:6379
API_SECRET_KEY=xxx
ADMIN_API_KEY=xxx
JIMENG_ACCOUNTS=[]
BROWSER_POOL_SIZE=3
TASK_TIMEOUT=300
```

### Chromium Optimization Flags

```python
browser = await playwright.chromium.launch(args=[
    '--disable-dev-shm-usage',
    '--disable-gpu',
    '--disable-extensions',
    '--disable-background-networking',
    '--disable-default-apps',
    '--no-first-run',
    '--disable-translate',
    '--disable-sync',
    '--metrics-recording-only',
    '--no-sandbox',
    '--single-process',
    '--js-flags=--max-old-space-size=512',
    '--window-size=1280,720',
])
```

With these flags, each browser tab uses ~150-250MB, supporting 3-5 concurrent tabs in 2GB.
