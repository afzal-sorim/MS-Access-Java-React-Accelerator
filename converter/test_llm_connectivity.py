import json

import httpx
import pytest

from converter.app.llm.client import LLMClient, ResponseCache, UsageTracker
from converter.app.llm.provider import LLMConfig, LLMProviderType, OllamaProvider


def _client(handler, headers=None):
    return httpx.Client(transport=httpx.MockTransport(handler), headers=headers)


def test_cloud_ollama_uses_remote_url_and_backend_token(monkeypatch):
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "backend.example")
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("LLM_BASE_URL", "https://ollama.example")
    monkeypatch.setenv("LLM_API_KEY", "backend-token")
    monkeypatch.setenv("LLM_MODEL", "deepseek-r1:8b")
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    monkeypatch.delenv("OLLAMA_API_KEY", raising=False)
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)

    config = LLMConfig()

    assert config.base_url == "https://ollama.example"
    assert config.api_key == "backend-token"
    assert config.model == "deepseek-r1:8b"


def test_cloud_ollama_never_defaults_to_localhost(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    monkeypatch.delenv("OLLAMA_HOST", raising=False)
    monkeypatch.delenv("LLM_BASE_URL", raising=False)

    provider = OllamaProvider(LLMConfig())

    assert provider.base_url == ""
    with pytest.raises(RuntimeError, match="cloud deployments cannot use localhost"):
        provider.list_models()


def test_cloud_ollama_rejects_configured_loopback_url(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434")

    with pytest.raises(ValueError, match="Render cannot reach Ollama at a loopback address"):
        LLMConfig()


def test_ollama_tags_authenticates_and_validates_configured_model(monkeypatch):
    config = LLMConfig(
        provider_type=LLMProviderType.OLLAMA,
        base_url="https://ollama.example",
        model="deepseek-r1:8b",
        api_key="private-token",
    )
    provider = OllamaProvider(config)
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={"models": [{"name": "deepseek-r1:8b"}]},
        )

    real_client = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda timeout, headers: real_client(
            timeout=timeout,
            headers=headers,
            transport=httpx.MockTransport(handler),
        ),
    )

    assert provider.validate_model() == ["deepseek-r1:8b"]
    assert requests[0].url.path == "/api/tags"
    assert requests[0].headers["Authorization"] == "Bearer private-token"


def test_ollama_missing_model_is_reported():
    provider = OllamaProvider(
        LLMConfig(
            provider_type=LLMProviderType.OLLAMA,
            base_url="https://ollama.example",
            model="deepseek-r1:8b",
        )
    )
    provider._client = _client(
        lambda request: httpx.Response(200, json={"models": [{"name": "llama3:8b"}]})
    )

    with pytest.raises(ValueError, match="deepseek-r1:8b.*llama3:8b"):
        provider.validate_model()


def test_ollama_non_streaming_response_is_validated():
    provider = OllamaProvider(
        LLMConfig(
            provider_type=LLMProviderType.OLLAMA,
            base_url="https://ollama.example",
            model="deepseek-r1:8b",
        )
    )
    provider._client = _client(
        lambda request: httpx.Response(
            200,
            json={
                "model": "deepseek-r1:8b",
                "response": "actual response payload",
                "prompt_eval_count": 4,
                "eval_count": 3,
            },
        )
    )

    result = provider.generate("prompt")

    assert result.content == "actual response payload"
    assert result.tokens_used == 7


def test_ollama_stream_reports_tokens_to_shared_usage_tracker():
    chunks = [
        {"model": "deepseek-r1:8b", "response": "stream ", "done": False},
        {
            "model": "deepseek-r1:8b",
            "response": "output",
            "done": True,
            "prompt_eval_count": 5,
            "eval_count": 2,
        },
    ]
    body = "".join(json.dumps(chunk) + "\n" for chunk in chunks).encode()
    provider = OllamaProvider(
        LLMConfig(
            provider_type=LLMProviderType.OLLAMA,
            base_url="https://ollama.example",
            model="deepseek-r1:8b",
        )
    )
    provider._client = _client(lambda request: httpx.Response(200, content=body))
    usage = UsageTracker()
    client = LLMClient(provider, cache=ResponseCache(directory=None), usage=usage, max_retries=0)

    streamed = list(client.generate_stream("prompt"))

    assert [chunk["response"] for chunk in streamed] == ["stream ", "output"]
    total = usage.snapshot()["total"]
    assert total["calls"] == 1
    assert total["failures"] == 0
    assert total["prompt_tokens"] == 5
    assert total["completion_tokens"] == 2
    assert total["total_tokens"] == 7


def test_invalid_ollama_payload_is_not_treated_as_success():
    provider = OllamaProvider(
        LLMConfig(
            provider_type=LLMProviderType.OLLAMA,
            base_url="https://ollama.example",
            model="deepseek-r1:8b",
        )
    )
    provider._client = _client(lambda request: httpx.Response(200, json={"unexpected": True}))

    with pytest.raises(RuntimeError, match="invalid response payload"):
        provider.generate("prompt")
