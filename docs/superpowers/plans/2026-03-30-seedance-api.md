# Seedance API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a SaaS REST API that wraps ByteDance Jimeng's Seedance 2.0 / 2.0 Fast video generation via Playwright browser automation.

**Architecture:** FastAPI serves the REST API. Celery workers consume tasks from a Redis queue and drive Playwright browser instances to automate Jimeng's web interface. A browser pool pre-launches tabs bound to logged-in Jimeng accounts. Webhook dispatcher notifies users on completion.

**Tech Stack:** Python 3.12, FastAPI, Playwright (chromium-headless-shell), Celery, Redis, Docker, Railway

---

## File Map

```
seedance-api/
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── supervisord.conf
├── .env.example
├── .gitignore
├── pytest.ini
│
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app factory
│   ├── config.py                   # Settings via pydantic-settings
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── generation.py           # GenerationRequest, GenerationResponse, GenerationStatus
│   │   ├── account.py              # JimengAccount, AccountHealth
│   │   └── api_key.py              # ApiKey, ApiKeyCreate
│   │
│   ├── auth/
│   │   ├── __init__.py
│   │   └── api_key.py              # verify_api_key dependency
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── redis_client.py         # get_redis, Redis lifecycle
│   │   ├── task_store.py           # TaskStore: create, get, list, update
│   │   ├── account_store.py        # AccountStore: add, list, remove, update_cookies, health
│   │   └── api_key_store.py        # ApiKeyStore: create, verify, list, revoke
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── router.py               # Include all sub-routers
│   │   ├── generations.py          # POST /v1/generations, GET /v1/generations/{id}, GET /v1/generations
│   │   ├── admin.py                # /v1/admin/accounts/*, /v1/admin/api-keys/*
│   │   └── webhooks.py             # sign_payload, dispatch_webhook
│   │
│   ├── browser/
│   │   ├── __init__.py
│   │   ├── selectors.py            # SELECTORS dict — all Jimeng CSS/text selectors
│   │   ├── pool.py                 # BrowserPool: init, acquire, release, destroy, health_check
│   │   └── jimeng.py               # generate_video(page, params) — full page automation
│   │
│   └── worker/
│       ├── __init__.py
│       ├── celery_app.py           # Celery instance
│       ├── tasks.py                # generate_video_task, check_account_health_task
│       └── beat_schedule.py        # Periodic schedule for health checks
│
└── tests/
    ├── __init__.py
    ├── conftest.py                 # Shared fixtures: fake_redis, test_client, etc.
    ├── test_models.py
    ├── test_auth.py
    ├── test_task_store.py
    ├── test_account_store.py
    ├── test_api_key_store.py
    ├── test_generations_api.py
    ├── test_admin_api.py
    ├── test_webhooks.py
    ├── test_browser_pool.py
    └── test_jimeng.py
```

---

### Task 1: Project Scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `pytest.ini`
- Create: `app/__init__.py`
- Create: `app/config.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Create requirements.txt**

```txt
fastapi==0.115.6
uvicorn[standard]==0.34.0
pydantic==2.10.4
pydantic-settings==2.7.1
redis[hiredis]==5.2.1
celery[redis]==5.4.0
playwright==1.49.1
httpx==0.28.1
python-multipart==0.0.20

# Dev
pytest==8.3.4
pytest-asyncio==0.25.0
fakeredis==2.26.2
```

- [ ] **Step 2: Create .env.example**

```env
REDIS_URL=redis://localhost:6379/0
API_SECRET_KEY=change-me-in-production
ADMIN_API_KEY=admin-secret-key
JIMENG_ACCOUNTS=[]
BROWSER_POOL_SIZE=3
TASK_TIMEOUT=300
```

- [ ] **Step 3: Create .gitignore**

```
__pycache__/
*.pyc
.env
.env.local
*.egg-info/
dist/
build/
.pytest_cache/
.venv/
venv/
*.tmp
```

- [ ] **Step 4: Create pytest.ini**

```ini
[pytest]
asyncio_mode = auto
testpaths = tests
python_files = test_*.py
python_functions = test_*
```

- [ ] **Step 5: Create app/config.py**

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    redis_url: str = "redis://localhost:6379/0"
    api_secret_key: str = "change-me-in-production"
    admin_api_key: str = "admin-secret-key"
    jimeng_accounts: str = "[]"
    browser_pool_size: int = 3
    task_timeout: int = 300

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
```

- [ ] **Step 6: Create app/__init__.py and tests/__init__.py**

Both files are empty.

- [ ] **Step 7: Create tests/conftest.py**

```python
import pytest
from fakeredis import FakeAsyncRedis


@pytest.fixture
def fake_redis():
    return FakeAsyncRedis(decode_responses=True)
```

- [ ] **Step 8: Install dependencies and verify**

Run: `cd /Users/yingwei/seedance-api && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
Expected: All packages install without errors.

Run: `pytest --collect-only`
Expected: "no tests ran" (no test files with tests yet), no import errors.

- [ ] **Step 9: Commit**

```bash
git init
git add requirements.txt .env.example .gitignore pytest.ini app/__init__.py app/config.py tests/__init__.py tests/conftest.py
git commit -m "feat: project scaffolding with config and test setup"
```

---

### Task 2: Pydantic Models

**Files:**
- Create: `app/models/__init__.py`
- Create: `app/models/generation.py`
- Create: `app/models/account.py`
- Create: `app/models/api_key.py`
- Create: `tests/test_models.py`

- [ ] **Step 1: Write tests for models**

```python
# tests/test_models.py
import pytest
from app.models.generation import (
    GenerationRequest,
    GenerationResponse,
    GenerationStatus,
)
from app.models.account import JimengAccount, AccountStatus
from app.models.api_key import ApiKey, ApiKeyCreate


class TestGenerationRequest:
    def test_valid_request(self):
        req = GenerationRequest(
            model="seedance-2.0-fast",
            mode="universal",
            prompt="A cat dancing",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/photo.png"],
        )
        assert req.model == "seedance-2.0-fast"
        assert req.duration == 4

    def test_default_values(self):
        req = GenerationRequest(
            model="seedance-2.0",
            mode="universal",
            prompt="A dog running",
            reference_images=["https://example.com/img.png"],
        )
        assert req.aspect_ratio == "16:9"
        assert req.duration == 4
        assert req.webhook_url is None
        assert req.jimeng_cookie is None

    def test_invalid_model(self):
        with pytest.raises(ValueError):
            GenerationRequest(
                model="invalid-model",
                mode="universal",
                prompt="test",
                reference_images=["https://example.com/img.png"],
            )

    def test_invalid_mode(self):
        with pytest.raises(ValueError):
            GenerationRequest(
                model="seedance-2.0",
                mode="invalid-mode",
                prompt="test",
                reference_images=["https://example.com/img.png"],
            )


class TestGenerationResponse:
    def test_pending_response(self):
        resp = GenerationResponse(
            id="gen_abc123",
            status=GenerationStatus.PENDING,
            model="seedance-2.0",
            mode="universal",
            prompt="test",
            created_at="2026-03-30T10:00:00Z",
        )
        assert resp.video_url is None
        assert resp.error is None

    def test_completed_response(self):
        resp = GenerationResponse(
            id="gen_abc123",
            status=GenerationStatus.COMPLETED,
            model="seedance-2.0",
            mode="universal",
            prompt="test",
            created_at="2026-03-30T10:00:00Z",
            completed_at="2026-03-30T10:02:00Z",
            video_url="https://jimeng.example.com/video.mp4",
        )
        assert resp.video_url is not None


class TestJimengAccount:
    def test_create_account(self):
        acc = JimengAccount(
            id="acc_1",
            name="Account 1",
            cookies="session=abc123",
            status=AccountStatus.HEALTHY,
        )
        assert acc.status == AccountStatus.HEALTHY


class TestApiKey:
    def test_create_api_key_request(self):
        req = ApiKeyCreate(name="Test Key")
        assert req.name == "Test Key"

    def test_api_key_model(self):
        key = ApiKey(id="key_1", name="Test", key="sk_test_abc123")
        assert key.key.startswith("sk_test_")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_models.py -v`
Expected: FAIL with ModuleNotFoundError for `app.models.generation`

- [ ] **Step 3: Create app/models/__init__.py**

Empty file.

- [ ] **Step 4: Create app/models/generation.py**

```python
from __future__ import annotations

import enum
from typing import Optional

from pydantic import BaseModel, Field


class GenerationStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class GenerationError(BaseModel):
    code: str
    message: str


class GenerationRequest(BaseModel):
    model: str = Field(..., pattern=r"^seedance-2\.0(-fast)?$")
    mode: str = Field(..., pattern=r"^(universal|first_last_frame|smart_multi_frame)$")
    prompt: str = Field(..., min_length=1, max_length=2000)
    aspect_ratio: str = Field(default="16:9", pattern=r"^(16:9|9:16|1:1)$")
    duration: int = Field(default=4, ge=4, le=8)
    reference_images: list[str] = Field(..., min_length=1, max_length=12)
    jimeng_cookie: Optional[str] = None
    webhook_url: Optional[str] = None
    webhook_secret: Optional[str] = None


class GenerationResponse(BaseModel):
    id: str
    status: GenerationStatus
    model: str
    mode: str
    prompt: str
    created_at: str
    completed_at: Optional[str] = None
    video_url: Optional[str] = None
    error: Optional[GenerationError] = None
    estimated_wait_seconds: Optional[int] = None
```

- [ ] **Step 5: Create app/models/account.py**

```python
from __future__ import annotations

import enum
from typing import Optional

from pydantic import BaseModel, Field


class AccountStatus(str, enum.Enum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    LOW_CREDITS = "low_credits"


class JimengAccount(BaseModel):
    id: str
    name: str
    cookies: str
    status: AccountStatus = AccountStatus.HEALTHY
    credits_remaining: Optional[int] = None
    last_health_check: Optional[str] = None


class AccountCreate(BaseModel):
    name: str = Field(..., min_length=1)
    cookies: str = Field(..., min_length=1)


class AccountCookieUpdate(BaseModel):
    cookies: str = Field(..., min_length=1)
```

- [ ] **Step 6: Create app/models/api_key.py**

```python
from __future__ import annotations

from pydantic import BaseModel, Field


class ApiKeyCreate(BaseModel):
    name: str = Field(..., min_length=1)


class ApiKey(BaseModel):
    id: str
    name: str
    key: str
    created_at: str | None = None
```

- [ ] **Step 7: Run tests to verify they pass**

Run: `pytest tests/test_models.py -v`
Expected: All tests PASS.

- [ ] **Step 8: Commit**

```bash
git add app/models/ tests/test_models.py
git commit -m "feat: add Pydantic models for generations, accounts, and API keys"
```

---

### Task 3: Redis Client

**Files:**
- Create: `app/storage/__init__.py`
- Create: `app/storage/redis_client.py`

- [ ] **Step 1: Create app/storage/__init__.py**

Empty file.

- [ ] **Step 2: Create app/storage/redis_client.py**

```python
from redis.asyncio import Redis

from app.config import settings

_redis: Redis | None = None


async def get_redis() -> Redis:
    global _redis
    if _redis is None:
        _redis = Redis.from_url(settings.redis_url, decode_responses=True)
    return _redis


async def close_redis() -> None:
    global _redis
    if _redis is not None:
        await _redis.close()
        _redis = None
```

- [ ] **Step 3: Commit**

```bash
git add app/storage/__init__.py app/storage/redis_client.py
git commit -m "feat: add Redis client with lifecycle management"
```

---

### Task 4: Task Store

**Files:**
- Create: `app/storage/task_store.py`
- Create: `tests/test_task_store.py`

- [ ] **Step 1: Write tests for TaskStore**

```python
# tests/test_task_store.py
import pytest
from fakeredis import FakeAsyncRedis

from app.storage.task_store import TaskStore
from app.models.generation import GenerationStatus


@pytest.fixture
def store(fake_redis):
    return TaskStore(fake_redis)


class TestTaskStore:
    async def test_create_and_get(self, store):
        task_id = await store.create(
            model="seedance-2.0-fast",
            mode="universal",
            prompt="A cat dancing",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        assert task_id.startswith("gen_")

        task = await store.get(task_id)
        assert task is not None
        assert task["status"] == "pending"
        assert task["model"] == "seedance-2.0-fast"
        assert task["prompt"] == "A cat dancing"

    async def test_get_nonexistent(self, store):
        task = await store.get("gen_nonexistent")
        assert task is None

    async def test_update_status(self, store):
        task_id = await store.create(
            model="seedance-2.0",
            mode="universal",
            prompt="test",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await store.update(task_id, status="completed", video_url="https://jimeng.example.com/v.mp4")

        task = await store.get(task_id)
        assert task["status"] == "completed"
        assert task["video_url"] == "https://jimeng.example.com/v.mp4"

    async def test_update_failed_with_error(self, store):
        task_id = await store.create(
            model="seedance-2.0",
            mode="universal",
            prompt="test",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await store.update(
            task_id,
            status="failed",
            error_code="content_moderated",
            error_message="Content review rejected the input",
        )

        task = await store.get(task_id)
        assert task["status"] == "failed"
        assert task["error_code"] == "content_moderated"

    async def test_list_tasks(self, store):
        for i in range(3):
            await store.create(
                model="seedance-2.0",
                mode="universal",
                prompt=f"test {i}",
                aspect_ratio="16:9",
                duration=4,
                reference_images=["https://example.com/img.png"],
                api_key_id="key_1",
            )

        tasks = await store.list(api_key_id="key_1", limit=10, offset=0)
        assert len(tasks) == 3

    async def test_list_tasks_with_status_filter(self, store):
        tid1 = await store.create(
            model="seedance-2.0",
            mode="universal",
            prompt="test 1",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await store.create(
            model="seedance-2.0",
            mode="universal",
            prompt="test 2",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await store.update(tid1, status="completed", video_url="https://example.com/v.mp4")

        tasks = await store.list(api_key_id="key_1", limit=10, offset=0, status="completed")
        assert len(tasks) == 1
        assert tasks[0]["status"] == "completed"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_task_store.py -v`
Expected: FAIL with ModuleNotFoundError for `app.storage.task_store`

- [ ] **Step 3: Create app/storage/task_store.py**

```python
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from redis.asyncio import Redis


class TaskStore:
    def __init__(self, redis: Redis):
        self._r = redis

    def _gen_id(self) -> str:
        return f"gen_{uuid.uuid4().hex[:12]}"

    async def create(
        self,
        model: str,
        mode: str,
        prompt: str,
        aspect_ratio: str,
        duration: int,
        reference_images: list[str],
        api_key_id: str,
        jimeng_cookie: str | None = None,
        webhook_url: str | None = None,
        webhook_secret: str | None = None,
    ) -> str:
        task_id = self._gen_id()
        now = datetime.now(timezone.utc).isoformat()
        data = {
            "id": task_id,
            "status": "pending",
            "model": model,
            "mode": mode,
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "duration": duration,
            "reference_images": json.dumps(reference_images),
            "api_key_id": api_key_id,
            "jimeng_cookie": jimeng_cookie or "",
            "webhook_url": webhook_url or "",
            "webhook_secret": webhook_secret or "",
            "created_at": now,
            "completed_at": "",
            "video_url": "",
            "error_code": "",
            "error_message": "",
        }
        await self._r.hset(f"task:{task_id}", mapping=data)
        await self._r.lpush(f"tasks_by_key:{api_key_id}", task_id)
        return task_id

    async def get(self, task_id: str) -> dict | None:
        data = await self._r.hgetall(f"task:{task_id}")
        if not data:
            return None
        data["reference_images"] = json.loads(data["reference_images"])
        data["duration"] = int(data["duration"])
        return data

    async def update(self, task_id: str, **fields: str) -> None:
        if "status" in fields and fields["status"] in ("completed", "failed"):
            fields["completed_at"] = datetime.now(timezone.utc).isoformat()
        await self._r.hset(f"task:{task_id}", mapping=fields)

    async def list(
        self,
        api_key_id: str,
        limit: int = 20,
        offset: int = 0,
        status: str | None = None,
    ) -> list[dict]:
        task_ids = await self._r.lrange(f"tasks_by_key:{api_key_id}", 0, -1)
        tasks = []
        for tid in task_ids:
            task = await self.get(tid)
            if task is None:
                continue
            if status and task["status"] != status:
                continue
            tasks.append(task)
        return tasks[offset : offset + limit]
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_task_store.py -v`
Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add app/storage/task_store.py tests/test_task_store.py
git commit -m "feat: add TaskStore with Redis-backed CRUD and listing"
```

---

### Task 5: Account Store

**Files:**
- Create: `app/storage/account_store.py`
- Create: `tests/test_account_store.py`

- [ ] **Step 1: Write tests for AccountStore**

```python
# tests/test_account_store.py
import pytest
from fakeredis import FakeAsyncRedis

from app.storage.account_store import AccountStore


@pytest.fixture
def store(fake_redis):
    return AccountStore(fake_redis)


class TestAccountStore:
    async def test_add_and_get(self, store):
        acc_id = await store.add(name="Account 1", cookies="session=abc")
        assert acc_id.startswith("acc_")

        acc = await store.get(acc_id)
        assert acc is not None
        assert acc["name"] == "Account 1"
        assert acc["status"] == "healthy"

    async def test_list_accounts(self, store):
        await store.add(name="Acc 1", cookies="c1")
        await store.add(name="Acc 2", cookies="c2")

        accounts = await store.list()
        assert len(accounts) == 2

    async def test_remove(self, store):
        acc_id = await store.add(name="Acc 1", cookies="c1")
        await store.remove(acc_id)

        acc = await store.get(acc_id)
        assert acc is None

    async def test_update_cookies(self, store):
        acc_id = await store.add(name="Acc 1", cookies="old_cookie")
        await store.update_cookies(acc_id, "new_cookie")

        acc = await store.get(acc_id)
        assert acc["cookies"] == "new_cookie"

    async def test_update_status(self, store):
        acc_id = await store.add(name="Acc 1", cookies="c1")
        await store.update_status(acc_id, "unhealthy")

        acc = await store.get(acc_id)
        assert acc["status"] == "unhealthy"

    async def test_get_healthy_account(self, store):
        acc1 = await store.add(name="Acc 1", cookies="c1")
        await store.update_status(acc1, "unhealthy")
        acc2 = await store.add(name="Acc 2", cookies="c2")

        healthy = await store.get_healthy()
        assert healthy is not None
        assert healthy["id"] == acc2

    async def test_get_healthy_none_available(self, store):
        acc1 = await store.add(name="Acc 1", cookies="c1")
        await store.update_status(acc1, "unhealthy")

        healthy = await store.get_healthy()
        assert healthy is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_account_store.py -v`
Expected: FAIL with ModuleNotFoundError

- [ ] **Step 3: Create app/storage/account_store.py**

```python
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from redis.asyncio import Redis


class AccountStore:
    def __init__(self, redis: Redis):
        self._r = redis

    async def add(self, name: str, cookies: str) -> str:
        acc_id = f"acc_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc).isoformat()
        data = {
            "id": acc_id,
            "name": name,
            "cookies": cookies,
            "status": "healthy",
            "credits_remaining": "",
            "last_health_check": now,
        }
        await self._r.hset(f"account:{acc_id}", mapping=data)
        await self._r.sadd("accounts", acc_id)
        return acc_id

    async def get(self, acc_id: str) -> dict | None:
        data = await self._r.hgetall(f"account:{acc_id}")
        if not data:
            return None
        return data

    async def list(self) -> list[dict]:
        acc_ids = await self._r.smembers("accounts")
        accounts = []
        for aid in acc_ids:
            acc = await self.get(aid)
            if acc:
                accounts.append(acc)
        return accounts

    async def remove(self, acc_id: str) -> None:
        await self._r.delete(f"account:{acc_id}")
        await self._r.srem("accounts", acc_id)

    async def update_cookies(self, acc_id: str, cookies: str) -> None:
        await self._r.hset(f"account:{acc_id}", "cookies", cookies)

    async def update_status(self, acc_id: str, status: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        await self._r.hset(f"account:{acc_id}", mapping={"status": status, "last_health_check": now})

    async def get_healthy(self) -> dict | None:
        acc_ids = await self._r.smembers("accounts")
        for aid in acc_ids:
            acc = await self.get(aid)
            if acc and acc["status"] == "healthy":
                return acc
        return None
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_account_store.py -v`
Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add app/storage/account_store.py tests/test_account_store.py
git commit -m "feat: add AccountStore with health tracking and rotation"
```

---

### Task 6: API Key Store

**Files:**
- Create: `app/storage/api_key_store.py`
- Create: `tests/test_api_key_store.py`

- [ ] **Step 1: Write tests for ApiKeyStore**

```python
# tests/test_api_key_store.py
import pytest
from fakeredis import FakeAsyncRedis

from app.storage.api_key_store import ApiKeyStore


@pytest.fixture
def store(fake_redis):
    return ApiKeyStore(fake_redis)


class TestApiKeyStore:
    async def test_create_and_verify(self, store):
        key_data = await store.create(name="Test Key")
        assert key_data["key"].startswith("sk_")
        assert key_data["name"] == "Test Key"

        verified = await store.verify(key_data["key"])
        assert verified is not None
        assert verified["name"] == "Test Key"

    async def test_verify_invalid_key(self, store):
        verified = await store.verify("sk_invalid_key")
        assert verified is None

    async def test_list_keys(self, store):
        await store.create(name="Key 1")
        await store.create(name="Key 2")

        keys = await store.list()
        assert len(keys) == 2

    async def test_revoke(self, store):
        key_data = await store.create(name="Key 1")
        await store.revoke(key_data["id"])

        verified = await store.verify(key_data["key"])
        assert verified is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_api_key_store.py -v`
Expected: FAIL with ModuleNotFoundError

- [ ] **Step 3: Create app/storage/api_key_store.py**

```python
from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timezone

from redis.asyncio import Redis


class ApiKeyStore:
    def __init__(self, redis: Redis):
        self._r = redis

    async def create(self, name: str) -> dict:
        key_id = f"key_{uuid.uuid4().hex[:12]}"
        raw_key = f"sk_{secrets.token_hex(24)}"
        now = datetime.now(timezone.utc).isoformat()
        data = {
            "id": key_id,
            "name": name,
            "key": raw_key,
            "created_at": now,
        }
        await self._r.hset(f"apikey:{key_id}", mapping=data)
        await self._r.set(f"apikey_lookup:{raw_key}", key_id)
        await self._r.sadd("apikeys", key_id)
        return data

    async def verify(self, raw_key: str) -> dict | None:
        key_id = await self._r.get(f"apikey_lookup:{raw_key}")
        if not key_id:
            return None
        data = await self._r.hgetall(f"apikey:{key_id}")
        if not data:
            return None
        return data

    async def list(self) -> list[dict]:
        key_ids = await self._r.smembers("apikeys")
        keys = []
        for kid in key_ids:
            data = await self._r.hgetall(f"apikey:{kid}")
            if data:
                keys.append(data)
        return keys

    async def revoke(self, key_id: str) -> None:
        data = await self._r.hgetall(f"apikey:{key_id}")
        if data and "key" in data:
            await self._r.delete(f"apikey_lookup:{data['key']}")
        await self._r.delete(f"apikey:{key_id}")
        await self._r.srem("apikeys", key_id)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_api_key_store.py -v`
Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add app/storage/api_key_store.py tests/test_api_key_store.py
git commit -m "feat: add ApiKeyStore with create, verify, list, and revoke"
```

---

### Task 7: Auth Middleware

**Files:**
- Create: `app/auth/__init__.py`
- Create: `app/auth/api_key.py`
- Create: `tests/test_auth.py`

- [ ] **Step 1: Write tests for auth dependency**

```python
# tests/test_auth.py
import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from fakeredis import FakeAsyncRedis

from app.auth.api_key import create_api_key_dependency
from app.storage.api_key_store import ApiKeyStore
from app.config import settings


@pytest.fixture
def app_with_auth(fake_redis):
    app = FastAPI()
    store = ApiKeyStore(fake_redis)
    verify = create_api_key_dependency(store)

    @app.get("/protected")
    async def protected(key_data: dict = Depends(verify)):
        return {"key_id": key_data["id"]}

    return app, store


class TestApiKeyAuth:
    async def test_valid_key(self, app_with_auth):
        app, store = app_with_auth
        key_data = await store.create(name="Test")

        client = TestClient(app)
        resp = client.get("/protected", headers={"Authorization": f"Bearer {key_data['key']}"})
        assert resp.status_code == 200
        assert resp.json()["key_id"] == key_data["id"]

    def test_missing_header(self, app_with_auth):
        app, _ = app_with_auth
        client = TestClient(app)
        resp = client.get("/protected")
        assert resp.status_code == 401

    def test_invalid_key(self, app_with_auth):
        app, _ = app_with_auth
        client = TestClient(app)
        resp = client.get("/protected", headers={"Authorization": "Bearer sk_invalid"})
        assert resp.status_code == 401

    def test_admin_key(self, app_with_auth):
        app, _ = app_with_auth
        client = TestClient(app)
        resp = client.get("/protected", headers={"Authorization": f"Bearer {settings.admin_api_key}"})
        assert resp.status_code == 200
        assert resp.json()["key_id"] == "admin"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_auth.py -v`
Expected: FAIL with ModuleNotFoundError

- [ ] **Step 3: Create app/auth/__init__.py**

Empty file.

- [ ] **Step 4: Create app/auth/api_key.py**

```python
from __future__ import annotations

from fastapi import HTTPException, Request

from app.config import settings
from app.storage.api_key_store import ApiKeyStore


def create_api_key_dependency(store: ApiKeyStore):
    async def verify_api_key(request: Request) -> dict:
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")

        token = auth_header.removeprefix("Bearer ").strip()

        if token == settings.admin_api_key:
            return {"id": "admin", "name": "admin", "key": token}

        key_data = await store.verify(token)
        if key_data is None:
            raise HTTPException(status_code=401, detail="Invalid API key")

        return key_data

    return verify_api_key
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest tests/test_auth.py -v`
Expected: All tests PASS.

- [ ] **Step 6: Commit**

```bash
git add app/auth/ tests/test_auth.py
git commit -m "feat: add API key auth middleware with admin key support"
```

---

### Task 8: Webhook Dispatcher

**Files:**
- Create: `app/api/__init__.py`
- Create: `app/api/webhooks.py`
- Create: `tests/test_webhooks.py`

- [ ] **Step 1: Write tests for webhook signing and dispatch**

```python
# tests/test_webhooks.py
import hashlib
import hmac
import json
from unittest.mock import AsyncMock, patch

import pytest

from app.api.webhooks import sign_payload, dispatch_webhook


class TestSignPayload:
    def test_sign_payload(self):
        body = json.dumps({"event": "generation.completed"})
        secret = "my-secret"
        signature = sign_payload(body, secret)
        expected = "sha256=" + hmac.new(
            secret.encode(), body.encode(), hashlib.sha256
        ).hexdigest()
        assert signature == expected


class TestDispatchWebhook:
    async def test_dispatch_sends_post(self):
        with patch("app.api.webhooks.httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client.post = AsyncMock()
            mock_client_cls.return_value = mock_client

            await dispatch_webhook(
                url="https://example.com/hook",
                secret="my-secret",
                event="generation.completed",
                data={"id": "gen_123", "status": "completed"},
            )

            mock_client.post.assert_called_once()
            call_kwargs = mock_client.post.call_args
            assert call_kwargs[0][0] == "https://example.com/hook"
            assert "X-Webhook-Signature" in call_kwargs[1]["headers"]

    async def test_dispatch_skips_when_no_url(self):
        with patch("app.api.webhooks.httpx.AsyncClient") as mock_client_cls:
            await dispatch_webhook(
                url="",
                secret="",
                event="generation.completed",
                data={"id": "gen_123"},
            )
            mock_client_cls.assert_not_called()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_webhooks.py -v`
Expected: FAIL with ModuleNotFoundError

- [ ] **Step 3: Create app/api/__init__.py**

Empty file.

- [ ] **Step 4: Create app/api/webhooks.py**

```python
from __future__ import annotations

import hashlib
import hmac
import json
import logging

import httpx

logger = logging.getLogger(__name__)


def sign_payload(body: str, secret: str) -> str:
    signature = hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
    return f"sha256={signature}"


async def dispatch_webhook(
    url: str,
    secret: str,
    event: str,
    data: dict,
) -> None:
    if not url:
        return

    payload = json.dumps({"event": event, "data": data})
    headers = {"Content-Type": "application/json"}

    if secret:
        headers["X-Webhook-Signature"] = sign_payload(payload, secret)

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, content=payload, headers=headers, timeout=10.0)
            logger.info("Webhook dispatched to %s: status=%d", url, resp.status_code)
    except Exception:
        logger.exception("Failed to dispatch webhook to %s", url)
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest tests/test_webhooks.py -v`
Expected: All tests PASS.

- [ ] **Step 6: Commit**

```bash
git add app/api/__init__.py app/api/webhooks.py tests/test_webhooks.py
git commit -m "feat: add webhook dispatcher with HMAC signing"
```

---

### Task 9: Generations API

**Files:**
- Create: `app/api/generations.py`
- Create: `app/api/router.py`
- Create: `app/main.py`
- Create: `tests/test_generations_api.py`

- [ ] **Step 1: Write tests for generations endpoints**

```python
# tests/test_generations_api.py
import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from fakeredis import FakeAsyncRedis

from app.main import create_app
from app.storage.api_key_store import ApiKeyStore
from app.storage.task_store import TaskStore
from app.storage.account_store import AccountStore


@pytest.fixture
async def setup(fake_redis):
    app = create_app(redis=fake_redis)
    key_store = ApiKeyStore(fake_redis)
    key_data = await key_store.create(name="Test Key")

    # Add a healthy account for task submission
    acc_store = AccountStore(fake_redis)
    await acc_store.add(name="Test Account", cookies="session=test")

    return {
        "app": app,
        "client": TestClient(app),
        "api_key": key_data["key"],
        "redis": fake_redis,
    }


class TestSubmitGeneration:
    async def test_submit_success(self, setup):
        s = await setup
        with patch("app.api.generations.submit_generation_task") as mock_submit:
            mock_submit.delay = lambda *a, **kw: None
            resp = s["client"].post(
                "/v1/generations",
                json={
                    "model": "seedance-2.0-fast",
                    "mode": "universal",
                    "prompt": "A cat dancing",
                    "reference_images": ["https://example.com/img.png"],
                },
                headers={"Authorization": f"Bearer {s['api_key']}"},
            )
        assert resp.status_code == 202
        data = resp.json()
        assert data["status"] == "pending"
        assert data["id"].startswith("gen_")

    async def test_submit_missing_auth(self, setup):
        s = await setup
        resp = s["client"].post(
            "/v1/generations",
            json={
                "model": "seedance-2.0-fast",
                "mode": "universal",
                "prompt": "test",
                "reference_images": ["https://example.com/img.png"],
            },
        )
        assert resp.status_code == 401

    async def test_submit_invalid_model(self, setup):
        s = await setup
        resp = s["client"].post(
            "/v1/generations",
            json={
                "model": "invalid",
                "mode": "universal",
                "prompt": "test",
                "reference_images": ["https://example.com/img.png"],
            },
            headers={"Authorization": f"Bearer {s['api_key']}"},
        )
        assert resp.status_code == 422


class TestGetGeneration:
    async def test_get_existing(self, setup):
        s = await setup
        task_store = TaskStore(s["redis"])
        task_id = await task_store.create(
            model="seedance-2.0",
            mode="universal",
            prompt="test",
            aspect_ratio="16:9",
            duration=4,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )

        resp = s["client"].get(
            f"/v1/generations/{task_id}",
            headers={"Authorization": f"Bearer {s['api_key']}"},
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == task_id

    async def test_get_nonexistent(self, setup):
        s = await setup
        resp = s["client"].get(
            "/v1/generations/gen_nonexistent",
            headers={"Authorization": f"Bearer {s['api_key']}"},
        )
        assert resp.status_code == 404


class TestListGenerations:
    async def test_list_empty(self, setup):
        s = await setup
        resp = s["client"].get(
            "/v1/generations",
            headers={"Authorization": f"Bearer {s['api_key']}"},
        )
        assert resp.status_code == 200
        assert resp.json() == []
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_generations_api.py -v`
Expected: FAIL with ModuleNotFoundError

- [ ] **Step 3: Create app/api/generations.py**

```python
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.models.generation import GenerationRequest, GenerationResponse, GenerationStatus

router = APIRouter(prefix="/v1/generations", tags=["generations"])

# These will be injected by create_app
_task_store = None
_account_store = None
_verify_api_key = None

# Lazy import to avoid circular dependency with celery
submit_generation_task = None


def init(task_store, account_store, verify_api_key):
    global _task_store, _account_store, _verify_api_key, submit_generation_task
    _task_store = task_store
    _account_store = account_store
    _verify_api_key = verify_api_key

    from app.worker.tasks import generate_video_task
    submit_generation_task = generate_video_task


@router.post("", status_code=202)
async def create_generation(req: GenerationRequest, key_data: dict = Depends(lambda: _verify_api_key)):
    jimeng_cookie = req.jimeng_cookie
    if not jimeng_cookie:
        account = await _account_store.get_healthy()
        if account is None:
            raise HTTPException(status_code=503, detail="No healthy Jimeng account available")

    task_id = await _task_store.create(
        model=req.model,
        mode=req.mode,
        prompt=req.prompt,
        aspect_ratio=req.aspect_ratio,
        duration=req.duration,
        reference_images=req.reference_images,
        api_key_id=key_data["id"],
        jimeng_cookie=jimeng_cookie,
        webhook_url=req.webhook_url,
        webhook_secret=req.webhook_secret,
    )

    submit_generation_task.delay(task_id)

    return {
        "id": task_id,
        "status": "pending",
        "created_at": (await _task_store.get(task_id))["created_at"],
        "estimated_wait_seconds": 120,
    }


@router.get("/{task_id}")
async def get_generation(task_id: str, key_data: dict = Depends(lambda: _verify_api_key)):
    task = await _task_store.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Generation not found")

    result = {
        "id": task["id"],
        "status": task["status"],
        "model": task["model"],
        "mode": task["mode"],
        "prompt": task["prompt"],
        "created_at": task["created_at"],
    }
    if task["completed_at"]:
        result["completed_at"] = task["completed_at"]
    if task["video_url"]:
        result["video_url"] = task["video_url"]
    if task["error_code"]:
        result["error"] = {"code": task["error_code"], "message": task["error_message"]}

    return result


@router.get("")
async def list_generations(
    limit: int = 20,
    offset: int = 0,
    status: str | None = None,
    key_data: dict = Depends(lambda: _verify_api_key),
):
    tasks = await _task_store.list(
        api_key_id=key_data["id"],
        limit=limit,
        offset=offset,
        status=status,
    )
    return tasks
```

- [ ] **Step 4: Create app/api/router.py**

```python
from fastapi import APIRouter

from app.api import generations

router = APIRouter()
router.include_router(generations.router)
```

- [ ] **Step 5: Create app/main.py**

```python
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from redis.asyncio import Redis

from app.config import settings
from app.storage.redis_client import get_redis, close_redis
from app.storage.task_store import TaskStore
from app.storage.account_store import AccountStore
from app.storage.api_key_store import ApiKeyStore
from app.auth.api_key import create_api_key_dependency
from app.api import generations


def create_app(redis: Redis | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        if redis is None:
            await close_redis()

    app = FastAPI(title="Seedance API", version="0.1.0", lifespan=lifespan)

    r = redis  # Use injected redis (for testing) or lazy singleton

    async def _get_redis():
        nonlocal r
        if r is None:
            r = await get_redis()
        return r

    task_store = None
    account_store = None
    api_key_store = None

    async def _ensure_stores():
        nonlocal task_store, account_store, api_key_store
        if task_store is None:
            redis_conn = await _get_redis()
            task_store = TaskStore(redis_conn)
            account_store = AccountStore(redis_conn)
            api_key_store = ApiKeyStore(redis_conn)
        return task_store, account_store, api_key_store

    async def verify_api_key(request):
        ts, acs, aks = await _ensure_stores()
        dep = create_api_key_dependency(aks)
        return await dep(request)

    # Wire up generations router dependencies
    # We need to defer init because celery tasks may not be importable in test
    generations._task_store = property(lambda self: task_store)
    generations._verify_api_key = verify_api_key

    from app.api.router import router
    app.include_router(router)

    @app.on_event("startup")
    async def startup():
        await _ensure_stores()
        generations._task_store = task_store
        generations._account_store = account_store

    return app
```

> Note: This `create_app` factory pattern allows injecting a fake Redis for tests. The wiring is intentionally simple for the initial version — no DI framework needed.

- [ ] **Step 6: Run tests to verify they pass**

Run: `pytest tests/test_generations_api.py -v`
Expected: All tests PASS (may need minor fixes to wiring — fix any import or dependency injection issues).

- [ ] **Step 7: Commit**

```bash
git add app/api/generations.py app/api/router.py app/main.py tests/test_generations_api.py
git commit -m "feat: add generations API endpoints with submit, get, and list"
```

---

### Task 10: Admin API

**Files:**
- Create: `app/api/admin.py`
- Modify: `app/api/router.py`
- Create: `tests/test_admin_api.py`

- [ ] **Step 1: Write tests for admin endpoints**

```python
# tests/test_admin_api.py
import pytest
from fastapi.testclient import TestClient
from fakeredis import FakeAsyncRedis

from app.main import create_app
from app.config import settings


@pytest.fixture
async def setup(fake_redis):
    app = create_app(redis=fake_redis)
    return {
        "client": TestClient(app),
        "admin_key": settings.admin_api_key,
        "redis": fake_redis,
    }


class TestAccountAdmin:
    async def test_add_account(self, setup):
        s = await setup
        resp = s["client"].post(
            "/v1/admin/accounts",
            json={"name": "Account 1", "cookies": "session=abc"},
            headers={"Authorization": f"Bearer {s['admin_key']}"},
        )
        assert resp.status_code == 201
        assert resp.json()["id"].startswith("acc_")

    async def test_list_accounts(self, setup):
        s = await setup
        headers = {"Authorization": f"Bearer {s['admin_key']}"}
        s["client"].post("/v1/admin/accounts", json={"name": "A1", "cookies": "c1"}, headers=headers)
        s["client"].post("/v1/admin/accounts", json={"name": "A2", "cookies": "c2"}, headers=headers)

        resp = s["client"].get("/v1/admin/accounts", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    async def test_delete_account(self, setup):
        s = await setup
        headers = {"Authorization": f"Bearer {s['admin_key']}"}
        create_resp = s["client"].post(
            "/v1/admin/accounts", json={"name": "A1", "cookies": "c1"}, headers=headers
        )
        acc_id = create_resp.json()["id"]

        resp = s["client"].delete(f"/v1/admin/accounts/{acc_id}", headers=headers)
        assert resp.status_code == 204

    async def test_update_cookies(self, setup):
        s = await setup
        headers = {"Authorization": f"Bearer {s['admin_key']}"}
        create_resp = s["client"].post(
            "/v1/admin/accounts", json={"name": "A1", "cookies": "old"}, headers=headers
        )
        acc_id = create_resp.json()["id"]

        resp = s["client"].post(
            f"/v1/admin/accounts/{acc_id}/cookies",
            json={"cookies": "new_cookie"},
            headers=headers,
        )
        assert resp.status_code == 200


class TestApiKeyAdmin:
    async def test_create_api_key(self, setup):
        s = await setup
        resp = s["client"].post(
            "/v1/admin/api-keys",
            json={"name": "User Key"},
            headers={"Authorization": f"Bearer {s['admin_key']}"},
        )
        assert resp.status_code == 201
        assert resp.json()["key"].startswith("sk_")

    async def test_list_api_keys(self, setup):
        s = await setup
        headers = {"Authorization": f"Bearer {s['admin_key']}"}
        s["client"].post("/v1/admin/api-keys", json={"name": "K1"}, headers=headers)

        resp = s["client"].get("/v1/admin/api-keys", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    async def test_revoke_api_key(self, setup):
        s = await setup
        headers = {"Authorization": f"Bearer {s['admin_key']}"}
        create_resp = s["client"].post("/v1/admin/api-keys", json={"name": "K1"}, headers=headers)
        key_id = create_resp.json()["id"]

        resp = s["client"].delete(f"/v1/admin/api-keys/{key_id}", headers=headers)
        assert resp.status_code == 204

    async def test_non_admin_rejected(self, setup):
        s = await setup
        resp = s["client"].get(
            "/v1/admin/accounts",
            headers={"Authorization": "Bearer sk_not_admin"},
        )
        assert resp.status_code == 401
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_admin_api.py -v`
Expected: FAIL

- [ ] **Step 3: Create app/api/admin.py**

```python
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response

from app.models.account import AccountCreate, AccountCookieUpdate
from app.models.api_key import ApiKeyCreate
from app.config import settings

router = APIRouter(prefix="/v1/admin", tags=["admin"])

_account_store = None
_api_key_store = None
_verify_api_key = None


def init(account_store, api_key_store, verify_api_key):
    global _account_store, _api_key_store, _verify_api_key
    _account_store = account_store
    _api_key_store = api_key_store
    _verify_api_key = verify_api_key


async def _require_admin(key_data: dict):
    if key_data.get("id") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")


# --- Accounts ---

@router.post("/accounts", status_code=201)
async def add_account(req: AccountCreate, key_data: dict = Depends(lambda: _verify_api_key)):
    await _require_admin(key_data)
    acc_id = await _account_store.add(name=req.name, cookies=req.cookies)
    acc = await _account_store.get(acc_id)
    return acc


@router.get("/accounts")
async def list_accounts(key_data: dict = Depends(lambda: _verify_api_key)):
    await _require_admin(key_data)
    return await _account_store.list()


@router.delete("/accounts/{acc_id}", status_code=204)
async def delete_account(acc_id: str, key_data: dict = Depends(lambda: _verify_api_key)):
    await _require_admin(key_data)
    await _account_store.remove(acc_id)
    return Response(status_code=204)


@router.get("/accounts/{acc_id}/health")
async def get_account_health(acc_id: str, key_data: dict = Depends(lambda: _verify_api_key)):
    await _require_admin(key_data)
    acc = await _account_store.get(acc_id)
    if acc is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"id": acc["id"], "status": acc["status"], "last_health_check": acc["last_health_check"]}


@router.post("/accounts/{acc_id}/cookies")
async def update_account_cookies(
    acc_id: str, req: AccountCookieUpdate, key_data: dict = Depends(lambda: _verify_api_key)
):
    await _require_admin(key_data)
    acc = await _account_store.get(acc_id)
    if acc is None:
        raise HTTPException(status_code=404, detail="Account not found")
    await _account_store.update_cookies(acc_id, req.cookies)
    return {"id": acc_id, "status": "cookies_updated"}


# --- API Keys ---

@router.post("/api-keys", status_code=201)
async def create_api_key(req: ApiKeyCreate, key_data: dict = Depends(lambda: _verify_api_key)):
    await _require_admin(key_data)
    return await _api_key_store.create(name=req.name)


@router.get("/api-keys")
async def list_api_keys(key_data: dict = Depends(lambda: _verify_api_key)):
    await _require_admin(key_data)
    return await _api_key_store.list()


@router.delete("/api-keys/{key_id}", status_code=204)
async def revoke_api_key(key_id: str, key_data: dict = Depends(lambda: _verify_api_key)):
    await _require_admin(key_data)
    await _api_key_store.revoke(key_id)
    return Response(status_code=204)
```

- [ ] **Step 4: Update app/api/router.py to include admin router**

```python
from fastapi import APIRouter

from app.api import generations, admin

router = APIRouter()
router.include_router(generations.router)
router.include_router(admin.router)
```

- [ ] **Step 5: Update app/main.py startup to wire admin routes**

Add to the `startup` event in `create_app`:

```python
    @app.on_event("startup")
    async def startup():
        await _ensure_stores()
        generations._task_store = task_store
        generations._account_store = account_store
        generations._verify_api_key = verify_api_key
        admin._account_store = account_store
        admin._api_key_store = api_key_store
        admin._verify_api_key = verify_api_key
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `pytest tests/test_admin_api.py -v`
Expected: All tests PASS.

- [ ] **Step 7: Commit**

```bash
git add app/api/admin.py app/api/router.py app/main.py tests/test_admin_api.py
git commit -m "feat: add admin API for account and API key management"
```

---

### Task 11: Browser Selectors

**Files:**
- Create: `app/browser/__init__.py`
- Create: `app/browser/selectors.py`

- [ ] **Step 1: Create app/browser/__init__.py**

Empty file.

- [ ] **Step 2: Create app/browser/selectors.py**

```python
# Centralized Jimeng page selectors.
# When Jimeng redesigns their UI, update selectors here only.

JIMENG_URL = "https://jimeng.jianying.com/ai-tool/generate?workspace=0"

SELECTORS = {
    # Model selection
    "model_button": "button:has-text('Seedance')",
    "model_option_2_0": "text=Seedance 2.0 >>nth=0",
    "model_option_2_0_fast": "text=Seedance 2.0 Fast",

    # Generation type
    "generation_type_dropdown": "text=视频生成",

    # Reference mode selection
    "mode_dropdown": "button:has-text('全能参考'), button:has-text('首尾帧'), button:has-text('智能多帧')",
    "mode_universal": "text=全能参考",
    "mode_first_last_frame": "text=首尾帧",
    "mode_smart_multi_frame": "text=智能多帧",

    # Reference image upload
    "upload_area": "div:has-text('参考内容') >> input[type='file']",
    "upload_area_fallback": "input[type='file']",

    # Prompt input
    "prompt_input": "textarea",

    # Aspect ratio
    "aspect_ratio_button": "button:has-text('16:9'), button:has-text('9:16'), button:has-text('1:1')",
    "aspect_16_9": "text=16:9",
    "aspect_9_16": "text=9:16",
    "aspect_1_1": "text=1:1",

    # Duration
    "duration_button": "button:has-text('4s'), button:has-text('8s')",
    "duration_4s": "text=4s",
    "duration_8s": "text=8s",

    # Generate button
    "generate_button": "button[class*='submit'], button:has-text('生成')",

    # Result detection
    "generating_indicator": "text=生成中, text=排队中",
    "video_result": "video source, video[src]",
    "download_button": "button:has-text('下载')",

    # Error detection
    "moderation_error": "text=审核未通过, text=内容违规, text=不符合",
    "error_toast": "[class*='toast'][class*='error'], [class*='notice'][class*='error']",

    # Login state
    "login_indicator": "[class*='avatar'], [class*='user-info']",
    "login_required": "text=登录, text=请先登录",
}

MODE_SELECTOR_MAP = {
    "universal": "mode_universal",
    "first_last_frame": "mode_first_last_frame",
    "smart_multi_frame": "mode_smart_multi_frame",
}

ASPECT_SELECTOR_MAP = {
    "16:9": "aspect_16_9",
    "9:16": "aspect_9_16",
    "1:1": "aspect_1_1",
}

DURATION_SELECTOR_MAP = {
    4: "duration_4s",
    8: "duration_8s",
}
```

- [ ] **Step 3: Commit**

```bash
git add app/browser/
git commit -m "feat: add centralized Jimeng page selectors"
```

---

### Task 12: Browser Pool

**Files:**
- Create: `app/browser/pool.py`
- Create: `tests/test_browser_pool.py`

- [ ] **Step 1: Write tests for BrowserPool**

```python
# tests/test_browser_pool.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.browser.pool import BrowserPool


@pytest.fixture
def mock_playwright():
    pw = AsyncMock()
    browser = AsyncMock()
    context = AsyncMock()
    page = AsyncMock()

    pw.chromium.launch = AsyncMock(return_value=browser)
    browser.new_context = AsyncMock(return_value=context)
    context.new_page = AsyncMock(return_value=page)
    page.goto = AsyncMock()
    page.wait_for_selector = AsyncMock()

    return pw, browser, context, page


class TestBrowserPool:
    async def test_init_creates_contexts(self, mock_playwright):
        pw, browser, context, page = mock_playwright
        accounts = [
            {"id": "acc_1", "cookies": "session=abc", "name": "Acc 1"},
            {"id": "acc_2", "cookies": "session=def", "name": "Acc 2"},
        ]

        pool = BrowserPool(playwright_browser=browser)
        await pool.init(accounts)

        assert browser.new_context.call_count == 2
        assert pool.size == 2

    async def test_acquire_and_release(self, mock_playwright):
        pw, browser, context, page = mock_playwright
        accounts = [{"id": "acc_1", "cookies": "session=abc", "name": "Acc 1"}]

        pool = BrowserPool(playwright_browser=browser)
        await pool.init(accounts)

        entry = await pool.acquire()
        assert entry is not None
        assert pool.available == 0

        await pool.release(entry["id"])
        assert pool.available == 1

    async def test_acquire_none_available(self, mock_playwright):
        pw, browser, context, page = mock_playwright
        pool = BrowserPool(playwright_browser=browser)
        await pool.init([])

        entry = await pool.acquire()
        assert entry is None

    async def test_destroy_and_rebuild(self, mock_playwright):
        pw, browser, context, page = mock_playwright
        accounts = [{"id": "acc_1", "cookies": "session=abc", "name": "Acc 1"}]

        pool = BrowserPool(playwright_browser=browser)
        await pool.init(accounts)

        entry = await pool.acquire()
        await pool.destroy(entry["id"])
        assert pool.size == 0

        await pool.rebuild(accounts[0])
        assert pool.size == 1
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_browser_pool.py -v`
Expected: FAIL with ModuleNotFoundError

- [ ] **Step 3: Create app/browser/pool.py**

```python
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from app.browser.selectors import JIMENG_URL

logger = logging.getLogger(__name__)

CHROMIUM_ARGS = [
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--disable-extensions",
    "--disable-background-networking",
    "--disable-default-apps",
    "--no-first-run",
    "--disable-translate",
    "--disable-sync",
    "--metrics-recording-only",
    "--no-sandbox",
    "--single-process",
    "--js-flags=--max-old-space-size=512",
    "--window-size=1280,720",
]


class BrowserPool:
    def __init__(self, playwright_browser):
        self._browser = playwright_browser
        self._entries: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    @property
    def size(self) -> int:
        return len(self._entries)

    @property
    def available(self) -> int:
        return sum(1 for e in self._entries.values() if e["status"] == "idle")

    async def init(self, accounts: list[dict]) -> None:
        for account in accounts:
            await self._create_entry(account)

    async def _create_entry(self, account: dict) -> None:
        cookies = self._parse_cookies(account["cookies"])
        context = await self._browser.new_context()
        if cookies:
            await context.add_cookies(cookies)
        page = await context.new_page()
        try:
            await page.goto(JIMENG_URL, wait_until="domcontentloaded", timeout=30000)
        except Exception:
            logger.warning("Failed to load Jimeng page for account %s", account["id"])

        self._entries[account["id"]] = {
            "id": account["id"],
            "account": account,
            "context": context,
            "page": page,
            "status": "idle",
        }
        logger.info("Browser context created for account %s", account["id"])

    def _parse_cookies(self, cookie_str: str) -> list[dict]:
        cookies = []
        for pair in cookie_str.split(";"):
            pair = pair.strip()
            if "=" not in pair:
                continue
            name, value = pair.split("=", 1)
            cookies.append({
                "name": name.strip(),
                "value": value.strip(),
                "domain": ".jianying.com",
                "path": "/",
            })
        return cookies

    async def acquire(self) -> dict | None:
        async with self._lock:
            for entry in self._entries.values():
                if entry["status"] == "idle":
                    entry["status"] = "busy"
                    return entry
            return None

    async def release(self, entry_id: str) -> None:
        async with self._lock:
            if entry_id in self._entries:
                self._entries[entry_id]["status"] = "idle"

    async def destroy(self, entry_id: str) -> None:
        async with self._lock:
            entry = self._entries.pop(entry_id, None)
            if entry:
                try:
                    await entry["context"].close()
                except Exception:
                    logger.exception("Error closing context for %s", entry_id)

    async def rebuild(self, account: dict) -> None:
        await self._create_entry(account)

    async def close_all(self) -> None:
        for entry_id in list(self._entries.keys()):
            await self.destroy(entry_id)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_browser_pool.py -v`
Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add app/browser/pool.py tests/test_browser_pool.py
git commit -m "feat: add BrowserPool with acquire/release/destroy lifecycle"
```

---

### Task 13: Jimeng Page Automation

**Files:**
- Create: `app/browser/jimeng.py`
- Create: `tests/test_jimeng.py`

- [ ] **Step 1: Write tests for Jimeng automation**

```python
# tests/test_jimeng.py
import pytest
from unittest.mock import AsyncMock, PropertyMock, patch

from app.browser.jimeng import JimengAutomation


@pytest.fixture
def mock_page():
    page = AsyncMock()
    page.locator = lambda sel: AsyncMock(
        click=AsyncMock(),
        fill=AsyncMock(),
        set_input_files=AsyncMock(),
        is_visible=AsyncMock(return_value=False),
        wait_for=AsyncMock(),
    )
    page.wait_for_selector = AsyncMock()
    page.wait_for_timeout = AsyncMock()
    return page


class TestJimengAutomation:
    def test_init(self, mock_page):
        auto = JimengAutomation(mock_page)
        assert auto._page is mock_page

    async def test_select_model(self, mock_page):
        auto = JimengAutomation(mock_page)
        # Should not raise
        await auto.select_model("seedance-2.0-fast")

    async def test_select_mode(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.select_mode("universal")

    async def test_fill_prompt(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.fill_prompt("A cat dancing on a table")

    async def test_set_aspect_ratio(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.set_aspect_ratio("16:9")

    async def test_set_duration(self, mock_page):
        auto = JimengAutomation(mock_page)
        await auto.set_duration(4)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_jimeng.py -v`
Expected: FAIL with ModuleNotFoundError

- [ ] **Step 3: Create app/browser/jimeng.py**

```python
from __future__ import annotations

import logging
import tempfile
from pathlib import Path

import httpx

from app.browser.selectors import (
    SELECTORS,
    MODE_SELECTOR_MAP,
    ASPECT_SELECTOR_MAP,
    DURATION_SELECTOR_MAP,
    JIMENG_URL,
)

logger = logging.getLogger(__name__)


class JimengAutomation:
    def __init__(self, page):
        self._page = page

    async def select_model(self, model: str) -> None:
        await self._page.locator(SELECTORS["model_button"]).click()
        await self._page.wait_for_timeout(500)
        if model == "seedance-2.0":
            await self._page.locator(SELECTORS["model_option_2_0"]).click()
        else:
            await self._page.locator(SELECTORS["model_option_2_0_fast"]).click()
        await self._page.wait_for_timeout(500)

    async def select_mode(self, mode: str) -> None:
        selector_key = MODE_SELECTOR_MAP[mode]
        await self._page.locator(SELECTORS["mode_dropdown"]).click()
        await self._page.wait_for_timeout(500)
        await self._page.locator(SELECTORS[selector_key]).click()
        await self._page.wait_for_timeout(500)

    async def upload_reference_images(self, image_sources: list[str]) -> None:
        file_paths = []
        tmp_files = []

        for src in image_sources:
            if src.startswith("data:"):
                import base64
                header, data = src.split(",", 1)
                ext = "png" if "png" in header else "jpg"
                tmp = tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False)
                tmp.write(base64.b64decode(data))
                tmp.close()
                file_paths.append(tmp.name)
                tmp_files.append(tmp.name)
            else:
                async with httpx.AsyncClient() as client:
                    resp = await client.get(src, timeout=30.0)
                    resp.raise_for_status()
                    ext = "png" if "png" in src else "jpg"
                    tmp = tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False)
                    tmp.write(resp.content)
                    tmp.close()
                    file_paths.append(tmp.name)
                    tmp_files.append(tmp.name)

        try:
            file_input = self._page.locator(SELECTORS["upload_area"])
            await file_input.set_input_files(file_paths)
            await self._page.wait_for_timeout(1000)
        finally:
            for f in tmp_files:
                try:
                    Path(f).unlink(missing_ok=True)
                except Exception:
                    pass

    async def fill_prompt(self, prompt: str) -> None:
        textarea = self._page.locator(SELECTORS["prompt_input"])
        await textarea.click()
        await textarea.fill(prompt)

    async def set_aspect_ratio(self, ratio: str) -> None:
        selector_key = ASPECT_SELECTOR_MAP[ratio]
        await self._page.locator(SELECTORS[selector_key]).click()
        await self._page.wait_for_timeout(300)

    async def set_duration(self, duration: int) -> None:
        selector_key = DURATION_SELECTOR_MAP[duration]
        await self._page.locator(SELECTORS[selector_key]).click()
        await self._page.wait_for_timeout(300)

    async def click_generate(self) -> None:
        await self._page.locator(SELECTORS["generate_button"]).click()

    async def wait_for_result(self, timeout: int = 300) -> dict:
        poll_interval = 5000  # 5 seconds
        elapsed = 0

        while elapsed < timeout * 1000:
            # Check for moderation error
            moderation = self._page.locator(SELECTORS["moderation_error"])
            if await moderation.count() > 0:
                return {
                    "status": "failed",
                    "error_code": "content_moderated",
                    "error_message": "Content review rejected the input. Change prompt or images and retry.",
                }

            # Check for video result
            video = self._page.locator(SELECTORS["video_result"])
            if await video.count() > 0:
                video_url = await video.first.get_attribute("src")
                if video_url:
                    return {"status": "completed", "video_url": video_url}

            await self._page.wait_for_timeout(poll_interval)
            elapsed += poll_interval

        return {
            "status": "failed",
            "error_code": "generation_timeout",
            "error_message": f"Video generation exceeded {timeout}s timeout",
        }

    async def reset_page(self) -> None:
        try:
            await self._page.goto(JIMENG_URL, wait_until="domcontentloaded", timeout=30000)
        except Exception:
            logger.warning("Failed to reset page")

    async def check_login(self) -> bool:
        login_indicator = self._page.locator(SELECTORS["login_indicator"])
        return await login_indicator.count() > 0

    async def generate_video(
        self,
        model: str,
        mode: str,
        prompt: str,
        aspect_ratio: str,
        duration: int,
        reference_images: list[str],
        timeout: int = 300,
    ) -> dict:
        try:
            await self.select_model(model)
            await self.select_mode(mode)
            await self.upload_reference_images(reference_images)
            await self.fill_prompt(prompt)
            await self.set_aspect_ratio(aspect_ratio)
            await self.set_duration(duration)
            await self.click_generate()
            return await self.wait_for_result(timeout=timeout)
        except Exception as e:
            logger.exception("Error during video generation")
            return {
                "status": "failed",
                "error_code": "page_error",
                "error_message": str(e),
            }
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_jimeng.py -v`
Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add app/browser/jimeng.py tests/test_jimeng.py
git commit -m "feat: add Jimeng page automation with full video generation flow"
```

---

### Task 14: Celery Worker and Tasks

**Files:**
- Create: `app/worker/__init__.py`
- Create: `app/worker/celery_app.py`
- Create: `app/worker/tasks.py`
- Create: `app/worker/beat_schedule.py`

- [ ] **Step 1: Create app/worker/__init__.py**

Empty file.

- [ ] **Step 2: Create app/worker/celery_app.py**

```python
from celery import Celery

from app.config import settings

celery_app = Celery(
    "seedance",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

celery_app.autodiscover_tasks(["app.worker"])
```

- [ ] **Step 3: Create app/worker/tasks.py**

```python
from __future__ import annotations

import asyncio
import logging

from app.worker.celery_app import celery_app
from app.config import settings

logger = logging.getLogger(__name__)

# Browser pool and stores are initialized once per worker process
_browser_pool = None
_task_store = None
_account_store = None
_redis = None


def _get_event_loop():
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop


async def _ensure_initialized():
    global _browser_pool, _task_store, _account_store, _redis

    if _redis is not None:
        return

    from redis.asyncio import Redis
    from app.storage.task_store import TaskStore
    from app.storage.account_store import AccountStore

    _redis = Redis.from_url(settings.redis_url, decode_responses=True)
    _task_store = TaskStore(_redis)
    _account_store = AccountStore(_redis)


async def _ensure_browser_pool():
    global _browser_pool

    if _browser_pool is not None:
        return

    await _ensure_initialized()

    from playwright.async_api import async_playwright
    from app.browser.pool import BrowserPool, CHROMIUM_ARGS

    pw = await async_playwright().start()
    browser = await pw.chromium.launch(headless=True, args=CHROMIUM_ARGS)

    accounts = await _account_store.list()
    healthy = [a for a in accounts if a["status"] == "healthy"]

    _browser_pool = BrowserPool(playwright_browser=browser)
    await _browser_pool.init(healthy)
    logger.info("Browser pool initialized with %d accounts", len(healthy))


async def _run_generate_video(task_id: str) -> None:
    await _ensure_initialized()
    await _ensure_browser_pool()

    from app.browser.jimeng import JimengAutomation
    from app.api.webhooks import dispatch_webhook

    task = await _task_store.get(task_id)
    if task is None:
        logger.error("Task %s not found", task_id)
        return

    await _task_store.update(task_id, status="processing")

    entry = await _browser_pool.acquire()
    if entry is None:
        await _task_store.update(
            task_id,
            status="failed",
            error_code="account_unavailable",
            error_message="No browser instance available. Try again later.",
        )
        return

    try:
        auto = JimengAutomation(entry["page"])
        result = await auto.generate_video(
            model=task["model"],
            mode=task["mode"],
            prompt=task["prompt"],
            aspect_ratio=task["aspect_ratio"],
            duration=task["duration"],
            reference_images=task["reference_images"],
            timeout=settings.task_timeout,
        )

        if result["status"] == "completed":
            await _task_store.update(task_id, status="completed", video_url=result["video_url"])
        else:
            await _task_store.update(
                task_id,
                status="failed",
                error_code=result["error_code"],
                error_message=result["error_message"],
            )

        # Reset page for next task
        await auto.reset_page()
        await _browser_pool.release(entry["id"])

    except Exception:
        logger.exception("Fatal error processing task %s", task_id)
        await _browser_pool.destroy(entry["id"])
        # Try to rebuild
        try:
            await _browser_pool.rebuild(entry["account"])
        except Exception:
            logger.exception("Failed to rebuild browser for %s", entry["id"])

        await _task_store.update(
            task_id,
            status="failed",
            error_code="page_error",
            error_message="Browser error during generation",
        )

    # Dispatch webhook
    updated_task = await _task_store.get(task_id)
    if updated_task and updated_task.get("webhook_url"):
        event = f"generation.{updated_task['status']}"
        await dispatch_webhook(
            url=updated_task["webhook_url"],
            secret=updated_task.get("webhook_secret", ""),
            event=event,
            data=updated_task,
        )


@celery_app.task(name="generate_video")
def generate_video_task(task_id: str) -> None:
    loop = _get_event_loop()
    loop.run_until_complete(_run_generate_video(task_id))


async def _run_health_check() -> None:
    await _ensure_initialized()
    await _ensure_browser_pool()

    from app.browser.jimeng import JimengAutomation

    accounts = await _account_store.list()
    for account in accounts:
        if account["id"] not in _browser_pool._entries:
            continue

        entry = _browser_pool._entries[account["id"]]
        if entry["status"] != "idle":
            continue

        auto = JimengAutomation(entry["page"])
        is_logged_in = await auto.check_login()

        if is_logged_in:
            await _account_store.update_status(account["id"], "healthy")
        else:
            await _account_store.update_status(account["id"], "unhealthy")
            logger.warning("Account %s is no longer logged in", account["id"])


@celery_app.task(name="check_account_health")
def check_account_health_task() -> None:
    loop = _get_event_loop()
    loop.run_until_complete(_run_health_check())
```

- [ ] **Step 4: Create app/worker/beat_schedule.py**

```python
from app.worker.celery_app import celery_app

celery_app.conf.beat_schedule = {
    "health-check-every-30-min": {
        "task": "check_account_health",
        "schedule": 1800.0,  # 30 minutes
    },
}
```

- [ ] **Step 5: Commit**

```bash
git add app/worker/
git commit -m "feat: add Celery worker with video generation and health check tasks"
```

---

### Task 15: Docker & Deployment Config

**Files:**
- Create: `Dockerfile`
- Create: `docker-compose.yml`
- Create: `supervisord.conf`

- [ ] **Step 1: Create Dockerfile**

```dockerfile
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

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Create docker-compose.yml**

```yaml
version: "3.8"

services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  api:
    build: .
    ports:
      - "8000:8000"
    env_file: .env
    depends_on:
      - redis
    command: uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --reload

  worker:
    build: .
    env_file: .env
    depends_on:
      - redis
    command: supervisord -c supervisord.conf

  beat:
    build: .
    env_file: .env
    depends_on:
      - redis
    command: celery -A app.worker.celery_app beat --loglevel=info

volumes:
  redis_data:
```

- [ ] **Step 3: Create supervisord.conf**

```ini
[supervisord]
nodaemon=true
logfile=/dev/stdout
logfile_maxbytes=0

[program:celery-worker]
command=celery -A app.worker.celery_app worker --loglevel=info --concurrency=3 --pool=solo
directory=/app
autostart=true
autorestart=true
stdout_logfile=/dev/stdout
stdout_logfile_maxbytes=0
stderr_logfile=/dev/stderr
stderr_logfile_maxbytes=0
```

- [ ] **Step 4: Verify Docker build**

Run: `cd /Users/yingwei/seedance-api && docker compose build`
Expected: Build succeeds with no errors.

- [ ] **Step 5: Commit**

```bash
git add Dockerfile docker-compose.yml supervisord.conf
git commit -m "feat: add Docker and docker-compose deployment config"
```

---

### Task 16: Integration Test — Full Flow

**Files:**
- Create: `tests/test_integration.py`

- [ ] **Step 1: Write integration test**

```python
# tests/test_integration.py
import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from fakeredis import FakeAsyncRedis

from app.main import create_app
from app.storage.api_key_store import ApiKeyStore
from app.storage.account_store import AccountStore
from app.storage.task_store import TaskStore
from app.config import settings


@pytest.fixture
async def full_setup(fake_redis):
    app = create_app(redis=fake_redis)
    client = TestClient(app)
    admin_headers = {"Authorization": f"Bearer {settings.admin_api_key}"}

    # Create an account
    client.post(
        "/v1/admin/accounts",
        json={"name": "Test Account", "cookies": "session=test123"},
        headers=admin_headers,
    )

    # Create an API key
    key_resp = client.post(
        "/v1/admin/api-keys",
        json={"name": "Test User"},
        headers=admin_headers,
    )
    user_key = key_resp.json()["key"]
    user_headers = {"Authorization": f"Bearer {user_key}"}

    return {
        "client": client,
        "admin_headers": admin_headers,
        "user_headers": user_headers,
        "redis": fake_redis,
    }


class TestFullFlow:
    async def test_submit_and_query(self, full_setup):
        s = await full_setup

        with patch("app.api.generations.submit_generation_task") as mock_task:
            mock_task.delay = lambda *a, **kw: None

            # Submit
            resp = s["client"].post(
                "/v1/generations",
                json={
                    "model": "seedance-2.0-fast",
                    "mode": "universal",
                    "prompt": "A robot dancing in the rain",
                    "aspect_ratio": "16:9",
                    "duration": 4,
                    "reference_images": ["https://example.com/robot.png"],
                    "webhook_url": "https://myapp.com/callback",
                    "webhook_secret": "secret123",
                },
                headers=s["user_headers"],
            )
            assert resp.status_code == 202
            task_id = resp.json()["id"]

        # Query — should be pending
        resp = s["client"].get(
            f"/v1/generations/{task_id}",
            headers=s["user_headers"],
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "pending"

        # Simulate completion
        task_store = TaskStore(s["redis"])
        await task_store.update(task_id, status="completed", video_url="https://jimeng.example.com/v.mp4")

        # Query — should be completed
        resp = s["client"].get(
            f"/v1/generations/{task_id}",
            headers=s["user_headers"],
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "completed"
        assert data["video_url"] == "https://jimeng.example.com/v.mp4"

    async def test_admin_manages_accounts(self, full_setup):
        s = await full_setup

        # List accounts
        resp = s["client"].get("/v1/admin/accounts", headers=s["admin_headers"])
        assert resp.status_code == 200
        accounts = resp.json()
        assert len(accounts) >= 1

        # Check health
        acc_id = accounts[0]["id"]
        resp = s["client"].get(f"/v1/admin/accounts/{acc_id}/health", headers=s["admin_headers"])
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"

    async def test_content_moderation_error(self, full_setup):
        s = await full_setup

        with patch("app.api.generations.submit_generation_task") as mock_task:
            mock_task.delay = lambda *a, **kw: None

            resp = s["client"].post(
                "/v1/generations",
                json={
                    "model": "seedance-2.0",
                    "mode": "universal",
                    "prompt": "test",
                    "reference_images": ["https://example.com/img.png"],
                },
                headers=s["user_headers"],
            )
            task_id = resp.json()["id"]

        # Simulate moderation failure
        task_store = TaskStore(s["redis"])
        await task_store.update(
            task_id,
            status="failed",
            error_code="content_moderated",
            error_message="Content review rejected the input",
        )

        resp = s["client"].get(f"/v1/generations/{task_id}", headers=s["user_headers"])
        data = resp.json()
        assert data["status"] == "failed"
        assert data["error"]["code"] == "content_moderated"
```

- [ ] **Step 2: Run full test suite**

Run: `pytest tests/ -v`
Expected: All tests PASS.

- [ ] **Step 3: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add integration tests for full API flow"
```

---

### Task 17: Final Wiring and README

**Files:**
- Modify: `app/main.py` — ensure all wiring is correct
- Create: `README.md`

- [ ] **Step 1: Verify app/main.py has correct final wiring**

Review and ensure `create_app` properly initializes all stores and wires all routers. Run `pytest tests/ -v` to confirm everything passes.

- [ ] **Step 2: Create README.md**

```markdown
# Seedance API

REST API wrapping ByteDance Jimeng's Seedance 2.0 / 2.0 Fast video generation.

## Quick Start

```bash
cp .env.example .env
# Edit .env with your Redis URL and admin key

docker compose up
```

API available at `http://localhost:8000`.

## Usage

### Create API Key (admin)

```bash
curl -X POST http://localhost:8000/v1/admin/api-keys \
  -H "Authorization: Bearer YOUR_ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name": "My App"}'
```

### Add Jimeng Account (admin)

```bash
curl -X POST http://localhost:8000/v1/admin/accounts \
  -H "Authorization: Bearer YOUR_ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name": "Account 1", "cookies": "SESSION_COOKIE_HERE"}'
```

### Submit Video Generation

```bash
curl -X POST http://localhost:8000/v1/generations \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "seedance-2.0-fast",
    "mode": "universal",
    "prompt": "A cat dancing on a table",
    "reference_images": ["https://example.com/cat.png"],
    "webhook_url": "https://myapp.com/callback"
  }'
```

### Check Status

```bash
curl http://localhost:8000/v1/generations/gen_abc123 \
  -H "Authorization: Bearer YOUR_API_KEY"
```

## Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest tests/ -v
```

## Deployment (Railway)

Deploy 4 services: `api`, `worker`, `redis`, `beat`. See `docker-compose.yml` for service definitions.
```

- [ ] **Step 3: Final test run**

Run: `pytest tests/ -v --tb=short`
Expected: All tests PASS.

- [ ] **Step 4: Commit**

```bash
git add app/main.py README.md
git commit -m "feat: finalize wiring and add README"
```
