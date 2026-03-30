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
