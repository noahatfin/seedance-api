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
            prompt="A dog running",
            reference_images=["https://example.com/img.png"],
        )
        assert req.model == "seedance-2.0-fast"
        assert req.mode == "universal"
        assert req.aspect_ratio == "16:9"
        assert req.duration == 5
        assert req.webhook_url is None
        assert req.jimeng_cookie is None

    def test_all_models_valid(self):
        for model in ["seedance-2.0-fast", "seedance-2.0", "seedance-1.5-pro", "seedance-1.0", "seedance-1.0-fast"]:
            req = GenerationRequest(model=model, prompt="test", reference_images=["https://example.com/img.png"])
            assert req.model == model

    def test_all_ratios_valid(self):
        for ratio in ["21:9", "16:9", "4:3", "1:1", "3:4", "9:16"]:
            req = GenerationRequest(prompt="test", aspect_ratio=ratio, reference_images=["https://example.com/img.png"])
            assert req.aspect_ratio == ratio

    def test_duration_range(self):
        for d in [4, 10, 15]:
            req = GenerationRequest(prompt="test", duration=d, reference_images=["https://example.com/img.png"])
            assert req.duration == d

    def test_invalid_duration(self):
        with pytest.raises(ValueError):
            GenerationRequest(prompt="test", duration=3, reference_images=["https://example.com/img.png"])
        with pytest.raises(ValueError):
            GenerationRequest(prompt="test", duration=16, reference_images=["https://example.com/img.png"])

    def test_invalid_aspect_ratio(self):
        with pytest.raises(ValueError):
            GenerationRequest(prompt="test", aspect_ratio="2:1", reference_images=["https://example.com/img.png"])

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
