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
