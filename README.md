# Seedance API

Open-source REST API for [ByteDance Jimeng](https://jimeng.jianying.com) **Seedance 2.0 / 2.0 Fast** video generation. Wraps the Jimeng web interface via Playwright browser automation + internal API polling — no official API needed.

![License](https://img.shields.io/badge/license-MIT-blue) ![Python](https://img.shields.io/badge/python-3.12-blue) ![Tests](https://img.shields.io/badge/tests-74-green) ![Docker](https://img.shields.io/badge/docker-compose-blue) ![E2E](https://img.shields.io/badge/E2E-verified-brightgreen)

---

## Features

- 🎬 **Video generation via REST API** — submit image + prompt, get video URL back
- 🤖 **Five Seedance models** — 2.0, 2.0 Fast, 1.5 Pro, 1.0, 1.0 Fast
- 🖼️ **Three reference modes** — Universal (全能参考), First & Last Frame (首尾帧), Smart Multi-Frame (智能多帧)
- 📐 **Six aspect ratios** — 21:9, 16:9, 4:3, 1:1, 3:4, 9:16
- ⏱️ **Configurable duration** — 4 to 15 seconds
- 📹 **Multi-resolution output** — 360p, 480p, 720p, and origin quality video URLs
- 🔗 **Webhook callbacks** — HMAC-SHA256 signed payloads on completion or failure
- 🏊 **Account pool** — multiple Jimeng accounts with cookie rotation and health monitoring
- 🔑 **API key management** — create, list, and revoke keys for your users
- 🖥️ **Admin dashboard** — React + shadcn/ui, dark mode, real-time monitoring
- 🐳 **Single-command deployment** — `docker compose up` runs everything

### Supported Models

| Model | API value | Speed | Quality |
|-------|-----------|-------|---------|
| Seedance 2.0 Fast | `seedance-2.0-fast` | Fast | Good |
| Seedance 2.0 | `seedance-2.0` | Slow | Best |
| Seedance 1.5 Pro | `seedance-1.5-pro` | Medium | Good + audio |
| Seedance 1.0 | `seedance-1.0` | Slow | High |
| Seedance 1.0 Fast | `seedance-1.0-fast` | Fast | Good |

### API at a Glance

```bash
# Submit a video generation
curl -X POST http://localhost:8000/v1/generations \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "seedance-2.0-fast",
    "prompt": "A cat dancing on a table",
    "reference_images": ["https://example.com/cat.jpg"],
    "duration": 5
  }'

# Poll for result
curl http://localhost:8000/v1/generations/gen_abc123 \
  -H "Authorization: Bearer YOUR_API_KEY"
```

---

## Quick Start

**Step 1 — Copy and configure the environment file:**

```bash
cp .env.example .env
```

Edit `.env` and set at minimum:

```env
ADMIN_API_KEY=your-secure-admin-key
API_SECRET_KEY=your-secret-key
```

**Step 2 — Start all services:**

```bash
docker compose up
```

This starts four containers: `api` (FastAPI on port 8000), `worker` (Celery + Playwright), `beat` (Celery scheduler), and `redis`.

**Step 3 — Add a Jimeng account and create an API key:**

```bash
# Add a Jimeng account (see Cookie Setup Guide below)
curl -X POST http://localhost:8000/v1/admin/accounts \
  -H "Authorization: Bearer your-secure-admin-key" \
  -H "Content-Type: application/json" \
  -d '{"name": "Account 1", "cookies": "sessionid=abc123; passport_csrf_token=xyz789"}'

# Create a user API key
curl -X POST http://localhost:8000/v1/admin/api-keys \
  -H "Authorization: Bearer your-secure-admin-key" \
  -H "Content-Type: application/json" \
  -d '{"name": "My App"}'
```

The API is now available at `http://localhost:8000`. The admin dashboard is at `http://localhost:8000/dashboard`.

---

## Dashboard

The admin dashboard is served at `http://localhost:8000/dashboard` when the frontend is built (it is built automatically in the Docker image).

It provides:
- Live account pool status and credit balances
- Task queue overview (pending, processing, completed, failed counts)
- API key management (create and revoke)
- Account management (add, update cookies, remove)

Log in with your `ADMIN_API_KEY`.

---

<details>
<summary><h2>API Reference</h2></summary>

All endpoints (except admin) require a Bearer token in the `Authorization` header:

```
Authorization: Bearer YOUR_API_KEY
```

Admin endpoints require the `ADMIN_API_KEY` set in `.env`.

---

### POST /v1/generations

Submit a video generation task. Returns `202 Accepted` immediately; poll for status.

**Request body:**

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `prompt` | string | Yes | — | Text description (1–2000 chars) |
| `reference_images` | string[] | Yes | — | Image URLs or base64 data URIs (1–12 items) |
| `model` | string | No | `seedance-2.0-fast` | See model list below |
| `mode` | string | No | `universal` | `universal`, `first_last_frame`, `smart_multi_frame` |
| `aspect_ratio` | string | No | `16:9` | `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16` |
| `duration` | integer | No | `5` | Duration in seconds (4–15) |
| `webhook_url` | string | No | — | URL to receive completion callback |
| `webhook_secret` | string | No | — | Secret for HMAC-SHA256 webhook signing |
| `jimeng_cookie` | string | No | — | Override the account pool with a specific cookie |

**Available models:**

| API value | Display name |
|---|---|
| `seedance-2.0-fast` | Seedance 2.0 Fast |
| `seedance-2.0` | Seedance 2.0 |
| `seedance-1.5-pro` | Seedance 1.5 Pro |
| `seedance-1.0` | Seedance 1.0 |
| `seedance-1.0-fast` | Seedance 1.0 Fast |

**Example:**

```bash
curl -X POST http://localhost:8000/v1/generations \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "seedance-2.0-fast",
    "mode": "universal",
    "prompt": "A cat dancing on a table",
    "reference_images": ["https://example.com/cat.jpg"],
    "aspect_ratio": "16:9",
    "duration": 5,
    "webhook_url": "https://myapp.com/webhook"
  }'
```

**Response:**

```json
{
  "id": "gen_abc123",
  "status": "pending",
  "created_at": "2026-03-30T12:00:00Z",
  "estimated_wait_seconds": 120
}
```

---

### GET /v1/generations/{id}

Get the status and result of a generation task.

```bash
curl http://localhost:8000/v1/generations/gen_abc123 \
  -H "Authorization: Bearer YOUR_API_KEY"
```

**Response (completed):**

```json
{
  "id": "gen_abc123",
  "status": "completed",
  "model": "seedance-2.0-fast",
  "mode": "universal",
  "prompt": "A cat dancing on a table",
  "created_at": "2026-03-30T12:00:00Z",
  "completed_at": "2026-03-30T12:02:15Z",
  "video_url": "https://cdn.example.com/video_720p.mp4"
}
```

**Response (failed):**

```json
{
  "id": "gen_abc123",
  "status": "failed",
  "error": {
    "code": "content_moderated",
    "message": "Content review rejected the input. Change prompt or images and retry."
  }
}
```

**Status values:** `pending` → `processing` → `completed` or `failed`

---

### GET /v1/generations

List generation tasks for the authenticated API key.

```bash
curl "http://localhost:8000/v1/generations?limit=20&offset=0&status=completed" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

| Parameter | Default | Description |
|---|---|---|
| `limit` | `20` | Max results to return |
| `offset` | `0` | Pagination offset |
| `status` | — | Filter: `pending`, `processing`, `completed`, `failed` |

---

### Admin Endpoints

All require `Authorization: Bearer YOUR_ADMIN_KEY`.

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/v1/admin/accounts` | Add a Jimeng account (`{"name": "...", "cookies": "..."}`) |
| `GET` | `/v1/admin/accounts` | List all accounts |
| `DELETE` | `/v1/admin/accounts/{id}` | Remove an account |
| `POST` | `/v1/admin/accounts/{id}/cookies` | Update cookies (`{"cookies": "..."}`) |
| `GET` | `/v1/admin/accounts/{id}/health` | Check account health |
| `POST` | `/v1/admin/api-keys` | Create API key (`{"name": "..."}`) |
| `GET` | `/v1/admin/api-keys` | List all keys |
| `DELETE` | `/v1/admin/api-keys/{id}` | Revoke a key |
| `GET` | `/v1/admin/stats` | Dashboard statistics |
| `GET` | `/v1/admin/tasks` | List all tasks (across all keys) |

</details>

---

<details>
<summary><h2>Webhooks</h2></summary>

When `webhook_url` is provided on a generation request, the API will POST a signed JSON payload to that URL when the task completes.

**Payload:**

```json
{
  "event": "generation.completed",
  "data": { ... }
}
```

Events: `generation.completed`, `generation.failed`

**Signature verification:**

The request includes an `X-Webhook-Signature` header containing `sha256=<hex>`. Verify it:

```python
import hashlib, hmac

def verify_signature(body: str, secret: str, header: str) -> bool:
    expected = "sha256=" + hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header)
```

</details>

---

<details>
<summary><h2>Configuration</h2></summary>

All configuration is via environment variables (or a `.env` file):

| Variable | Default | Description |
|---|---|---|
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection URL |
| `API_SECRET_KEY` | `change-me-in-production` | Application secret key |
| `ADMIN_API_KEY` | `admin-secret-key` | Master key for admin endpoints and dashboard |
| `JIMENG_ACCOUNTS` | `[]` | JSON array of accounts to pre-load on startup |
| `BROWSER_POOL_SIZE` | `3` | Number of concurrent browser instances |
| `TASK_TIMEOUT` | `300` | Max seconds to wait for a generation |

**Minimal `.env` for production:**

```env
REDIS_URL=redis://redis:6379/0
API_SECRET_KEY=<random-32-char-string>
ADMIN_API_KEY=<random-32-char-string>
BROWSER_POOL_SIZE=3
TASK_TIMEOUT=300
```

</details>

---

<details>
<summary><h2>How It Works</h2></summary>

The hybrid approach keeps submission reliable through the browser while using fast internal API polling for results:

1. **Submission (browser)** — The Celery worker acquires an idle browser page from the pool. Playwright drives the Jimeng UI: selects the model, reference mode, uploads images, fills the prompt, sets aspect ratio and duration, then clicks submit. A JavaScript interceptor captures the internal task ID from the network response.

2. **Polling (internal API)** — Once the task ID is captured, the worker calls Jimeng's internal REST endpoints directly (using the session cookies), polling every 30 seconds. This avoids DOM watching and is resilient to UI redraws.

3. **Result delivery** — When the task completes, the best available video URL (preferred order: 720p → origin → 480p → 360p) is stored in Redis. If a webhook URL was provided, the signed payload is dispatched immediately.

4. **Account health** — A Celery beat schedule periodically checks each browser page for the login indicator. Accounts that are no longer authenticated are marked `unhealthy` and excluded from new task assignment.

```
Client → POST /v1/generations → Celery task queued
                                      ↓
                              BrowserPool.acquire()
                                      ↓
                         Playwright UI automation → task_id captured
                                      ↓
                         JimengAPIClient.poll_queue_info() (every 30s)
                                      ↓
                         JimengAPIClient.get_history() → parse video URLs
                                      ↓
                         TaskStore.update(status=completed, video_url=...)
                                      ↓
                         Webhook dispatched (if configured)
```

</details>

---

<details>
<summary><h2>Cookie Setup Guide</h2></summary>

Jimeng uses browser session cookies for authentication. Follow these steps to export them:

1. Open [jimeng.jianying.com](https://jimeng.jianying.com) in Chrome or Edge and log in.

2. Navigate to the video generation page: `https://jimeng.jianying.com/ai-tool/generate?workspace=0&type=video`

3. Open DevTools (`F12`) and go to the **Network** tab.

4. Click any request to `jimeng.jianying.com`, find the **Cookie** request header, and copy the full value.

5. Paste it as the `cookies` field when adding an account:

```bash
curl -X POST http://localhost:8000/v1/admin/accounts \
  -H "Authorization: Bearer YOUR_ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name": "My Account", "cookies": "sessionid=abc123; passport_csrf_token=xyz789; ..."}'
```

Or use the Dashboard: **Accounts → Add Account** (includes a step-by-step guide).

**Notes:**
- Cookies typically expire after 30 days. Use the Dashboard or API to refresh them.
- The health check runs every 30 minutes and marks expired accounts as `unhealthy`.
- Accounts with `low_credits` status will not be assigned new tasks.

</details>

---

<details>
<summary><h2>Deployment</h2></summary>

### Docker (recommended)

```bash
git clone https://github.com/noahatfin/seedance-api.git
cd seedance-api
cp .env.example .env
# Edit .env with your settings
docker compose up -d
```

| Service | Description |
|---|---|
| `api` | FastAPI HTTP server on port 8000 |
| `worker` | Celery worker with Playwright browser pool |
| `beat` | Celery beat scheduler (account health checks) |
| `redis` | Redis 7 (task queue + data store) |

### Railway

1. Create a new project on [Railway](https://railway.app) and add a Redis plugin.
2. Deploy the repo — Railway detects the `Dockerfile` automatically.
3. Create four services from the same repo. Override start commands for `worker` and `beat`:
   - `worker`: `supervisord -c supervisord.conf`
   - `beat`: `celery -A app.worker.celery_app beat --loglevel=info`
4. Set environment variables and `REDIS_URL` from the Railway Redis plugin.

### Scaling

Increase `BROWSER_POOL_SIZE` and add more Jimeng accounts. Each browser instance handles one video at a time. Multiple `worker` replicas can share the same Redis queue.

</details>

---

<details>
<summary><h2>Development Setup</h2></summary>

Requirements: Python 3.12, Node.js 20, Redis.

```bash
git clone https://github.com/noahatfin/seedance-api.git
cd seedance-api
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Install Playwright browser
playwright install chromium

# Build the frontend (optional, for admin dashboard)
cd web && npm ci && npm run build && cd ..

# Copy environment file
cp .env.example .env

# Start Redis
docker run -d -p 6379:6379 redis:7-alpine

# Run the API server
uvicorn app.main:create_app --factory --reload

# In a separate terminal, run the Celery worker
celery -A app.worker.celery_app worker --loglevel=info

# In a separate terminal, run the Celery beat scheduler
celery -A app.worker.celery_app beat --loglevel=info

# Run the test suite
pytest tests/ -v
```

</details>

---

## License

MIT — see [LICENSE](LICENSE) for details.
