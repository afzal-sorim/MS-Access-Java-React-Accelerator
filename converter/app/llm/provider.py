"""LLM provider abstraction for Groq and OpenRouter APIs.

The converter routes its default cloud calls through Groq and keeps the
provider-independent interface for conversion tasks.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Iterator, Optional
from urllib.parse import urlsplit, urlunsplit

logger = logging.getLogger("converter.llm")


def _safe_endpoint(value: Optional[str]) -> str:
    if not value:
        return "not configured"
    try:
        parsed = urlsplit(value)
        if not parsed.scheme or not parsed.hostname:
            return "<configured>"
        host = parsed.hostname
        if parsed.port:
            host = f"{host}:{parsed.port}"
        return urlunsplit((parsed.scheme, host, parsed.path, "", ""))
    except ValueError:
        return "<configured>"


class LLMProviderType(str, Enum):
    GROQ = "groq"
    OPENROUTER = "openrouter"
    ANTHROPIC = "anthropic"


@dataclass
class LLMResponse:
    """Structured response from LLM."""
    content: str
    model: str
    tokens_used: int
    cached: bool = False
    confidence: float = 1.0
    raw_response: Optional[dict] = None


@dataclass
class LLMConfig:
    """Configuration for LLM provider."""
    provider_type: Optional[LLMProviderType] = None
    model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    max_tokens: int = 4096
    temperature: float = 0.1
    timeout: int = 120
    max_retries: int = 3

    def __post_init__(self):
        try:
            self.timeout = max(1, int(os.environ.get("LLM_TIMEOUT", self.timeout)))
        except (TypeError, ValueError):
            raise ValueError("LLM_TIMEOUT must be a positive integer") from None

        provider_name = os.environ.get("LLM_PROVIDER", "groq").strip().lower()
        if self.provider_type is None:
            if provider_name in ("groq", ""):
                self.provider_type = LLMProviderType.GROQ
            elif provider_name in ("openrouter", "ford"):
                self.provider_type = LLMProviderType.OPENROUTER
            elif provider_name == "anthropic":
                self.provider_type = LLMProviderType.ANTHROPIC
            else:
                raise ValueError(f"Unsupported LLM_PROVIDER: {provider_name}")

        if provider_name == "ford" and self.provider_type == LLMProviderType.OPENROUTER:
            self.model = self.model or os.environ.get("FORD_LLM_MODEL")
            self.base_url = self.base_url or os.environ.get("FORD_LLM_BASE_URL")
            self.api_key = self.api_key or os.environ.get("FORD_LLM_API_KEY")

        if self.provider_type == LLMProviderType.GROQ:
            self.model = self.model or os.environ.get("GROQ_MODEL") or os.environ.get("LLM_MODEL") or "openai/gpt-oss-20b"
            self.base_url = (
                self.base_url
                or os.environ.get("GROQ_BASE_URL")
                or "https://api.groq.com/openai/v1"
            )
            self.api_key = self.api_key or os.environ.get("GROQ_API_KEY")
        elif self.provider_type == LLMProviderType.OPENROUTER:
            self.model = self.model or os.environ.get("OPENROUTER_MODEL") or os.environ.get("LLM_MODEL") or "google/gemini-2.5-flash"
            self.base_url = self.base_url or os.environ.get("OPENROUTER_BASE_URL") or os.environ.get("LLM_BASE_URL") or "https://openrouter.ai/api/v1"
            self.api_key = self.api_key or os.environ.get("OPENROUTER_API_KEY") or os.environ.get("LLM_API_KEY")
        else:
            self.model = self.model or os.environ.get("LLM_MODEL")
            self.base_url = self.base_url or os.environ.get("LLM_BASE_URL")
            self.api_key = self.api_key or os.environ.get("LLM_API_KEY")


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    def __init__(self, config: LLMConfig):
        self.config = config
        self._cache: dict[str, LLMResponse] = {}
        self._overrides = threading.local()

    # ---------------------------------------------------- task-aware sampling

    def _effective_temperature(self) -> float:
        value = getattr(getattr(self, "_overrides", None), "temperature", None)
        return self.config.temperature if value is None else value

    def _effective_max_tokens(self) -> int:
        value = getattr(getattr(self, "_overrides", None), "max_tokens", None)
        return self.config.max_tokens if value is None else value

    def generate_for_task(
        self,
        task: Optional[str],
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> "LLMResponse":
        """Generate using the sampling profile of a migration *task*.

        Overrides are thread-local, so concurrent conversion jobs never see
        each other's settings. Unknown/None task uses the global config.
        """
        from .tuning import resolve_profile

        profile = resolve_profile(task)
        if profile is None:
            return self.generate(prompt, system_prompt=system_prompt, json_mode=json_mode)
        if not hasattr(self, "_overrides"):
            self._overrides = threading.local()
        previous = (getattr(self._overrides, "temperature", None),
                    getattr(self._overrides, "max_tokens", None))
        self._overrides.temperature = profile.temperature
        self._overrides.max_tokens = profile.max_tokens
        try:
            logger.debug("LLM task '%s': temperature=%.2f max_tokens=%d",
                         task, profile.temperature, profile.max_tokens)
            return self.generate(prompt, system_prompt=system_prompt, json_mode=json_mode)
        finally:
            self._overrides.temperature, self._overrides.max_tokens = previous

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> LLMResponse:
        """Generate a response from the LLM."""
        pass

    @abstractmethod
    def generate_structured(
        self,
        prompt: str,
        schema: dict,
        system_prompt: Optional[str] = None,
    ) -> dict:
        """Generate a structured JSON response conforming to schema."""
        pass

    def _cache_key(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate cache key from prompts."""
        combined = f"{system_prompt or ''}|{prompt}"
        return hashlib.sha256(combined.encode()).hexdigest()

    def _check_cache(self, cache_key: str) -> Optional[LLMResponse]:
        """Check if response is cached."""
        return self._cache.get(cache_key)

    def _store_cache(self, cache_key: str, response: LLMResponse) -> None:
        """Store response in cache."""
        response.cached = True
        self._cache[cache_key] = response

    def list_models(self) -> list[str]:
        """Return model identifiers available from this provider."""
        raise NotImplementedError(f"{type(self).__name__} does not support model discovery")

    def validate_model(self) -> list[str]:
        """Check that the configured model is available and return all models."""
        models = self.list_models()
        if self.config.model not in models:
            raise ValueError(
                f"Configured model '{self.config.model}' is unavailable. "
                f"Available models: {', '.join(models) or 'none'}"
            )
        return models


class OpenAICompatibleProvider(LLMProvider):
    """Provider for APIs implementing the OpenAI chat-completions protocol."""

    provider_name = "OpenAI-compatible"
    default_base_url = ""
    extra_headers: dict[str, str] = {}

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.base_url = (config.base_url or self.default_base_url).rstrip("/")
        self._client = None
        logger.info(
            "LLM connection initialized: provider=%s model=%s endpoint=%s timeout=%ss",
            self.provider_name,
            self.config.model,
            _safe_endpoint(self.base_url),
            self.config.timeout,
        )

    def _get_client(self):
        """Lazy import and create HTTP client."""
        if self._client is None:
            import httpx
            connect_timeout = max(
                1.0,
                min(float(os.environ.get("LLM_CONNECT_TIMEOUT", 10)), float(self.config.timeout)),
            )
            self._client = httpx.Client(
                timeout=httpx.Timeout(self.config.timeout, connect=connect_timeout),
                headers={"Authorization": f"Bearer {self.config.api_key}", **self.extra_headers},
            )
        return self._client

    def list_models(self) -> list[str]:
        """Discover available models using the authenticated API."""
        response = self._get_client().get(f"{self.base_url}/models")
        response.raise_for_status()
        try:
            payload = response.json()
        except ValueError as exc:
            raise RuntimeError(f"{self.provider_name} /models returned invalid JSON") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
            raise RuntimeError(f"{self.provider_name} /models returned an invalid models response")
        return [
            item["id"]
            for item in payload["data"]
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        ]

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> LLMResponse:
        """Generate response using an OpenAI-compatible API."""
        cache_key = self._cache_key(prompt, system_prompt)
        cached = self._check_cache(cache_key)
        if cached:
            logger.info("LLM cache hit for model %s (prompt length: %d)", self.config.model, len(prompt))
            return cached

        logger.info(
            "Sending request to %s: model=%s endpoint=%s prompt_length=%d",
            self.provider_name,
            self.config.model,
            _safe_endpoint(self.base_url),
            len(prompt),
        )

        client = self._get_client()

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.config.model,
            "messages": messages,
            "max_tokens": self._effective_max_tokens(),
            "temperature": self._effective_temperature(),
        }

        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        response = client.post(
            f"{self.base_url}/chat/completions",
            json=payload,
        )
        response.raise_for_status()

        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError(f"{self.provider_name} returned invalid JSON") from exc
        choices = data.get("choices") if isinstance(data, dict) else None
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise RuntimeError(f"{self.provider_name} returned an invalid completion response")
        message = choices[0].get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise RuntimeError(f"{self.provider_name} returned an invalid message")
        usage = data.get("usage", {})
        tokens = usage.get("total_tokens", 0)
        result = LLMResponse(
            content=content,
            model=data.get("model") or self.config.model,
            tokens_used=tokens,
            raw_response=data,
        )

        logger.info("Received response from %s: model=%s tokens=%d", self.provider_name, result.model, tokens)
        self._store_cache(cache_key, result)
        return result

    def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> Iterator[dict[str, Any]]:
        """Stream Server-Sent Events as the shared client's provider chunk format."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload: dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "max_tokens": self._effective_max_tokens(),
            "temperature": self._effective_temperature(),
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        model = self.config.model or ""
        usage: dict[str, Any] = {}
        completed = False
        with self._get_client().stream(
            "POST", f"{self.base_url}/chat/completions", json=payload
        ) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line or line.startswith(":"):
                    continue
                if not line.startswith("data:"):
                    continue
                event_data = line[5:].strip()
                if event_data == "[DONE]":
                    completed = True
                    break
                try:
                    chunk = json.loads(event_data)
                except ValueError as exc:
                    raise RuntimeError(f"{self.provider_name} stream returned invalid JSON") from exc
                if not isinstance(chunk, dict):
                    raise RuntimeError(f"{self.provider_name} stream returned an invalid event")
                if chunk.get("error"):
                    raise RuntimeError(f"{self.provider_name} generation failed: {chunk['error']}")
                model = chunk.get("model") or model
                if isinstance(chunk.get("usage"), dict):
                    usage = chunk["usage"]
                choices = chunk.get("choices")
                if not isinstance(choices, list):
                    raise RuntimeError(f"{self.provider_name} stream returned invalid choices")
                for choice in choices:
                    delta = choice.get("delta") if isinstance(choice, dict) else None
                    content = delta.get("content") if isinstance(delta, dict) else None
                    if isinstance(content, str) and content:
                        yield {"model": model, "response": content, "done": False}

        if not completed:
            raise RuntimeError(f"{self.provider_name} stream ended before completion")
        yield {
            "model": model,
            "response": "",
            "done": True,
            "prompt_eval_count": int(usage.get("prompt_tokens") or 0),
            "eval_count": int(usage.get("completion_tokens") or 0),
        }

    def generate_structured(
        self,
        prompt: str,
        schema: dict,
        system_prompt: Optional[str] = None,
    ) -> dict:
        """Generate structured JSON response."""
        enhanced_prompt = f"""{prompt}

You must respond with valid JSON conforming to this schema:
{json.dumps(schema, indent=2)}

Respond ONLY with the JSON, no other text."""

        response = self.generate(
            enhanced_prompt,
            system_prompt=system_prompt,
            json_mode=True,
        )

        from .tuning import extract_json
        return extract_json(response.content)


class GroqProvider(OpenAICompatibleProvider):
    """Groq Cloud API provider."""

    provider_name = "Groq"
    default_base_url = "https://api.groq.com/openai/v1"


class OpenRouterProvider(OpenAICompatibleProvider):
    """OpenRouter API provider."""

    provider_name = "OpenRouter"
    default_base_url = "https://openrouter.ai/api/v1"
    extra_headers = {
        "HTTP-Referer": "https://github.com/access-converter",
        "X-Title": "MS Access Converter",
    }


class LLMProviderFactory:
    """Factory for creating LLM providers."""

    @staticmethod
    def create(config: LLMConfig) -> LLMProvider:
        """Create an LLM provider based on configuration."""
        p_type = config.provider_type.value if config.provider_type else "unknown"
        logger.info("Initializing LLM connection provider: [Type: %s] | [Target Model: %s]", p_type, config.model)
        if config.provider_type == LLMProviderType.GROQ:
            if not config.api_key:
                raise ValueError("Groq requires GROQ_API_KEY")
            return GroqProvider(config)
        elif config.provider_type == LLMProviderType.OPENROUTER:
            if not config.api_key:
                raise ValueError("OpenRouter requires an API key")
            return OpenRouterProvider(config)
        else:
            raise ValueError(f"Unknown provider type: {config.provider_type}")


# Default provider instance
_default_provider: Optional[LLMProvider] = None


def get_default_provider() -> LLMProvider:
    """Get or create the default LLM provider.

    Always returns the central :class:`~converter.app.llm.client.LLMClient`
    (retries, timeouts, usage/cost tracking, caching, schema validation)
    wrapping the configured concrete provider.
    """
    global _default_provider
    if _default_provider is None:
        from .client import LLMClient

        logger.info("Loading default LLM provider from environment configuration...")
        config = LLMConfig()
        _default_provider = LLMClient(LLMProviderFactory.create(config))
    return _default_provider


def set_default_provider(provider: LLMProvider) -> None:
    """Set the default LLM provider."""
    global _default_provider
    _default_provider = provider
    logger.info("Default LLM provider updated: Model=%s", getattr(provider.config, 'model', 'unknown'))

