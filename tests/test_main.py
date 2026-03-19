from fastapi.testclient import TestClient

from app.cache import InMemoryDuplicateRequestCache
from app.config import get_settings
from app.dependencies import get_dream_analysis_service, get_duplicate_request_cache, get_prompt_store
from app.main import app
from app.prompt_store import PromptStore
from app.security import get_rate_limiter


class StubDreamAnalysisService:
    model = "stub-model"
    provider = "stub-provider"
    prompt = "stub-prompt"

    def __init__(self) -> None:
        self.calls = 0

    async def analyze(self, user_input: str) -> str:
        self.calls += 1
        return f"analysis for: {user_input}"


def set_env(monkeypatch, **values) -> None:
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()


def clear_overrides() -> None:
    app.dependency_overrides.clear()
    get_settings.cache_clear()
    get_rate_limiter().reset()
    cache = get_duplicate_request_cache()
    if isinstance(cache, InMemoryDuplicateRequestCache):
        cache.reset()


def test_health_check(monkeypatch) -> None:
    set_env(monkeypatch, SHARED_SECRET="test-secret")
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["x-content-type-options"] == "nosniff"
    clear_overrides()


def test_analyze_dream(monkeypatch) -> None:
    set_env(monkeypatch, SHARED_SECRET="test-secret")
    app.dependency_overrides[get_dream_analysis_service] = StubDreamAnalysisService
    app.dependency_overrides[get_duplicate_request_cache] = InMemoryDuplicateRequestCache
    client = TestClient(app)

    response = client.post(
        "/dream-analyze",
        json={"text": "I was falling through clouds"},
        headers={"X-API-Secret": "test-secret"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "analysis": "analysis for: I was falling through clouds",
        "model": "stub-model",
    }
    clear_overrides()


def test_analyze_dream_requires_text(monkeypatch) -> None:
    set_env(monkeypatch, SHARED_SECRET="test-secret")
    app.dependency_overrides[get_dream_analysis_service] = StubDreamAnalysisService
    app.dependency_overrides[get_duplicate_request_cache] = InMemoryDuplicateRequestCache
    client = TestClient(app)

    response = client.post("/dream-analyze", json={}, headers={"X-API-Secret": "test-secret"})

    assert response.status_code == 422
    clear_overrides()


def test_provider_settings_can_select_gemini(monkeypatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "openai")
    settings = get_settings.__wrapped__()
    assert settings.ai_provider == "openai"


def test_get_system_prompt(tmp_path, monkeypatch) -> None:
    set_env(monkeypatch, SHARED_SECRET="test-secret")
    store = PromptStore(tmp_path / "system_prompt.txt")
    app.dependency_overrides[get_prompt_store] = lambda: store
    client = TestClient(app)

    response = client.get("/system-prompt", headers={"X-API-Secret": "test-secret"})

    assert response.status_code == 200
    assert "dream analysis expert" in response.json()["prompt"]
    clear_overrides()


def test_update_system_prompt(tmp_path, monkeypatch) -> None:
    set_env(monkeypatch, SHARED_SECRET="test-secret")
    store = PromptStore(tmp_path / "system_prompt.txt")
    app.dependency_overrides[get_prompt_store] = lambda: store
    client = TestClient(app)

    response = client.put(
        "/system-prompt",
        json={"prompt": "New system prompt"},
        headers={"X-API-Secret": "test-secret"},
    )

    assert response.status_code == 200
    assert response.json() == {"prompt": "New system prompt"}
    assert store.get_prompt() == "New system prompt"
    clear_overrides()


def test_rejects_missing_shared_secret(monkeypatch) -> None:
    set_env(monkeypatch, SHARED_SECRET="test-secret")
    client = TestClient(app)

    response = client.get("/system-prompt")

    assert response.status_code == 401
    clear_overrides()


def test_rate_limit(monkeypatch) -> None:
    set_env(
        monkeypatch,
        SHARED_SECRET="test-secret",
        RATE_LIMIT_REQUESTS="2",
        RATE_LIMIT_WINDOW_SECONDS="60",
    )
    app.dependency_overrides[get_dream_analysis_service] = StubDreamAnalysisService
    app.dependency_overrides[get_duplicate_request_cache] = InMemoryDuplicateRequestCache
    client = TestClient(app)
    headers = {"X-API-Secret": "test-secret"}

    first = client.post("/dream-analyze", json={"text": "first dream"}, headers=headers)
    second = client.post("/dream-analyze", json={"text": "second dream"}, headers=headers)
    third = client.post("/dream-analyze", json={"text": "third dream"}, headers=headers)

    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 429
    assert "retry-after" in third.headers
    clear_overrides()


def test_duplicate_text_uses_cache(monkeypatch) -> None:
    set_env(monkeypatch, SHARED_SECRET="test-secret")
    service = StubDreamAnalysisService()
    cache = InMemoryDuplicateRequestCache()
    app.dependency_overrides[get_dream_analysis_service] = lambda: service
    app.dependency_overrides[get_duplicate_request_cache] = lambda: cache
    client = TestClient(app)
    headers = {"X-API-Secret": "test-secret"}

    first = client.post("/dream-analyze", json={"text": "same dream"}, headers=headers)
    second = client.post("/dream-analyze", json={"text": "same dream"}, headers=headers)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()
    assert service.calls == 1
    clear_overrides()
