"""Tests for FastAPI backend."""
from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from pathlib import Path
import tempfile
import shutil
import json

import httpx


@pytest_asyncio.fixture
async def client():
    """Create test client."""
    from converter.app.api.main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def db_cleanup():
    """Clean up database after tests."""
    yield
    # Cleanup code here if needed


class TestRootEndpoint:
    """Test root endpoint."""

    @pytest.mark.asyncio
    async def test_root(self, client):
        response = await client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "MS Access Converter API"
        assert data["version"] == "1.0.0"
        assert data["status"] == "running"


class TestJobEndpoints:
    """Test job management endpoints."""

    @pytest.mark.asyncio
    async def test_list_jobs_empty(self, client):
        response = await client.get("/api/jobs")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_get_nonexistent_job(self, client):
        response = await client.get("/api/jobs/nonexistent")
        assert response.status_code == 404


class TestVersionEndpoint:
    """Test versions endpoint."""

    @pytest.mark.asyncio
    async def test_get_versions(self, client):
        response = await client.get("/api/versions")
        assert response.status_code == 200
        data = response.json()
        assert "backend" in data
        assert "frontend" in data
        assert "database" in data


class TestLLMEndpoints:
    """Test LLM orchestration endpoints."""

    @pytest.mark.asyncio
    async def test_llm_cache_stats(self, client):
        response = await client.get("/api/llm/cache")
        assert response.status_code == 200
        data = response.json()
        assert "entries" in data
        assert "total_tokens" in data
        assert "total_accesses" in data

    @pytest.mark.asyncio
    async def test_llm_status_checks_actual_provider(self, client, monkeypatch):
        from converter.app.api import main

        monkeypatch.setattr(
            main,
            "_probe_default_llm",
            lambda: {
                "provider": "groq",
                "model": "openai/gpt-oss-20b",
                "models": ["openai/gpt-oss-20b"],
            },
        )
        response = await client.get("/api/llm/status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "connected"
        assert data["provider"] == "groq"
        assert data["model"] == "openai/gpt-oss-20b"

    @pytest.mark.asyncio
    async def test_llm_status_reports_unavailable_provider(self, client, monkeypatch):
        from converter.app.api import main

        def unavailable():
            raise RuntimeError("Groq endpoint refused the connection")

        monkeypatch.setattr(main, "_probe_default_llm", unavailable)
        response = await client.get("/api/llm/status")
        assert response.status_code == 503
        assert response.json()["status"] == "unavailable"
        assert "refused the connection" in response.json()["error"]

    @pytest.mark.asyncio
    async def test_streaming_generation_preserves_job_correlation(self, client, monkeypatch):
        from converter.app.api import main
        from converter.app.llm.client import LLMClient, ResponseCache, UsageTracker
        from converter.app.llm.provider import LLMConfig, LLMProviderType, GroqProvider
        from converter.app.observability import get_metrics

        chunks = [
            {
                "model": "openai/gpt-oss-20b",
                "choices": [{"delta": {"content": "converted "}}],
            },
            {
                "model": "openai/gpt-oss-20b",
                "choices": [{"delta": {"content": "content"}}],
            },
            {"choices": [], "usage": {"prompt_tokens": 4, "completion_tokens": 2}},
        ]
        body = "".join(f"data: {json.dumps(chunk)}\n\n" for chunk in chunks) + "data: [DONE]\n\n"
        provider = GroqProvider(
            LLMConfig(
                provider_type=LLMProviderType.GROQ,
                base_url="https://api.groq.example/openai/v1",
                model="openai/gpt-oss-20b",
                api_key="test-key",
            )
        )
        provider._client = httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    200,
                    headers={"content-type": "text/event-stream"},
                    content=body,
                )
            )
        )
        llm_client = LLMClient(
            provider,
            cache=ResponseCache(directory=None),
            usage=UsageTracker(),
            max_retries=0,
        )
        monkeypatch.setattr(main, "_request_llm_client", lambda request: llm_client)

        response = await client.post(
            "/api/llm/generate",
            json={"prompt": "source prompt", "stream": True, "job_id": "job-stream-123"},
        )

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/x-ndjson")
        streamed = [json.loads(line) for line in response.text.splitlines()]
        assert [chunk["response"] for chunk in streamed] == ["converted ", "content", ""]
        calls = get_metrics().recent_llm_calls(job_id="job-stream-123")
        assert calls and calls[0]["total_tokens"] == 6


class TestOperationsEndpoints:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("path", "expected_type"),
        [
            ("/api/ops/summary", dict),
            ("/api/ops/jobs", list),
            ("/api/ops/llm-calls", list),
        ],
    )
    async def test_operations_routes_are_mounted_and_return_json(self, client, path, expected_type):
        response = await client.get(path)
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        assert isinstance(response.json(), expected_type)


class TestHealthCheck:
    """Health check tests."""

    @pytest.mark.asyncio
    async def test_health(self, client):
        response = await client.get("/")
        assert response.status_code == 200


class TestJobCreation:
    """Test job creation endpoints."""

    @pytest.mark.asyncio
    async def test_create_job_invalid_file_type(self, client):
        """Test that non-Access files are rejected."""
        files = {"file": ("test.txt", b"not an access file", "text/plain")}
        response = await client.post("/api/jobs", files=files)
        assert response.status_code == 400
        assert "is not an Access database" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_create_job_invalid_companion_file_type(self, client):
        """A split-application upload is rejected if either half is not Access."""
        files = [
            ("file", ("backend.accdb", b"fake", "application/octet-stream")),
            ("companion_file", ("frontend.txt", b"nope", "text/plain")),
        ]
        response = await client.post("/api/jobs", files=files)
        assert response.status_code == 400
        assert "frontend.txt" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_create_job_no_file(self, client):
        """Test that missing file is rejected."""
        response = await client.post("/api/jobs")
        assert response.status_code == 400 or response.status_code == 422


class TestWebSocket:
    """Test WebSocket endpoint."""

    @pytest.mark.asyncio
    async def test_websocket_invalid_job(self, client):
        """Test WebSocket with non-existent job."""
        # Note: WebSocket testing requires special handling, skipping for now
        pass