import httpx
import pytest

from converter.app.llm.provider import (
    GroqProvider,
    LLMConfig,
    LLMProviderFactory,
    LLMProviderType,
)


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_groq_is_the_default_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-20b")
    monkeypatch.delenv("GROQ_BASE_URL", raising=False)

    config = LLMConfig()
    provider = LLMProviderFactory.create(config)

    assert config.provider_type == LLMProviderType.GROQ
    assert config.base_url == "https://api.groq.com/openai/v1"
    assert config.model == "openai/gpt-oss-20b"
    assert isinstance(provider, GroqProvider)


def test_groq_requires_a_backend_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    config = LLMConfig(provider_type=LLMProviderType.GROQ)

    with pytest.raises(ValueError, match="Groq requires GROQ_API_KEY"):
        LLMProviderFactory.create(config)


def test_groq_authenticates_model_discovery_and_completion(monkeypatch):
    config = LLMConfig(
        provider_type=LLMProviderType.GROQ,
        base_url="https://api.groq.example/openai/v1",
        model="openai/gpt-oss-20b",
        api_key="test-key",
    )
    provider = GroqProvider(config)
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path.endswith("/models"):
            return httpx.Response(
                200,
                json={"data": [{"id": "openai/gpt-oss-20b"}]},
            )
        return httpx.Response(
            200,
            json={
                "model": "openai/gpt-oss-20b",
                "choices": [{"message": {"content": "OK"}}],
                "usage": {"total_tokens": 7},
            },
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

    assert provider.validate_model() == ["openai/gpt-oss-20b"]
    response = provider.generate("Say OK")

    assert response.content == "OK"
    assert response.tokens_used == 7
    assert requests[0].url.path == "/openai/v1/models"
    assert requests[0].headers["Authorization"] == "Bearer test-key"
    assert requests[1].url.path == "/openai/v1/chat/completions"


def test_groq_stream_is_adapted_to_shared_chunk_format():
    config = LLMConfig(
        provider_type=LLMProviderType.GROQ,
        base_url="https://api.groq.example/openai/v1",
        model="openai/gpt-oss-20b",
        api_key="test-key",
    )
    provider = GroqProvider(config)
    body = (
        'data: {"model":"openai/gpt-oss-20b","choices":[{"delta":{"content":"O"}}]}\n\n'
        'data: {"model":"openai/gpt-oss-20b","choices":[{"delta":{"content":"K"}}]}\n\n'
        'data: {"choices":[],"usage":{"prompt_tokens":3,"completion_tokens":2}}\n\n'
        "data: [DONE]\n\n"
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

    chunks = list(provider.generate_stream("Say OK"))

    assert [chunk["response"] for chunk in chunks] == ["O", "K", ""]
    assert chunks[-1]["done"] is True
    assert chunks[-1]["prompt_eval_count"] == 3
    assert chunks[-1]["eval_count"] == 2
