from __future__ import annotations

import asyncio
import logging

from app.worker.celery_app import celery_app
from app.config import settings

logger = logging.getLogger(__name__)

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
            await _task_store.update(
                task_id,
                status="completed",
                video_url=result.get("video_url", ""),
            )
        else:
            await _task_store.update(
                task_id,
                status="failed",
                error_code=result["error_code"],
                error_message=result["error_message"],
            )

        await auto.reset_page()
        await _browser_pool.release(entry["id"])

    except Exception:
        logger.exception("Fatal error processing task %s", task_id)
        await _browser_pool.destroy(entry["id"])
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
