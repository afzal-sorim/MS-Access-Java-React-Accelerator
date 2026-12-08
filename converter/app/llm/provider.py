"""LLM Provider abstraction - supports Ollama and OpenRouter.

Spec section 36: Create an abstraction LLMProvider with OllamaProvider and OpenRouterProvider.
The converter must not depend on one specific model. Primary local mode preferred for sensitive code.
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional

logger = logging.getLogger("converter.llm")


class LLMProviderType(str, Enum):
    OLLAMA = "ollama"
    OPENROUTER = "openrouter"
    ANTHROPIC = "anthropic"
    GROQ = "groq"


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
        import os
        try:
            self.timeout = int(os.environ.get("LLM_TIMEOUT", self.timeout))
        except ValueError:
            pass

        p_type = os.environ.get("LLM_PROVIDER", "groq").strip().lower()
        if self.provider_type is None:
            if p_type in ("groq", "grog"):
                self.provider_type = LLMProviderType.GROQ
            elif p_type == "openrouter":
                self.provider_type = LLMProviderType.OPENROUTER
            elif p_type == "anthropic":
                self.provider_type = LLMProviderType.ANTHROPIC
            elif p_type in ("ollama", "local"):
                self.provider_type = LLMProviderType.OLLAMA
            elif p_type == "ford":
                self.provider_type = LLMProviderType.OPENROUTER
                self.model = self.model or os.environ.get("FORD_LLM_MODEL") or os.environ.get("LLM_MODEL")
                self.base_url = self.base_url or os.environ.get("FORD_LLM_BASE_URL")
                self.api_key = self.api_key or os.environ.get("FORD_LLM_API_KEY")
            else:
                self.provider_type = LLMProviderType.GROQ

        if self.model is None:
            if self.provider_type == LLMProviderType.GROQ:
                self.model = os.environ.get("GROQ_MODEL") or os.environ.get("LLM_MODEL") or "openai/gpt-oss-120b"
            elif self.provider_type == LLMProviderType.OLLAMA:
                self.model = os.environ.get("OLLAMA_MODEL") or os.environ.get("LLM_MODEL") or "qwen2.5-coder:7b"
            elif self.provider_type == LLMProviderType.OPENROUTER:
                self.model = os.environ.get("OPENROUTER_MODEL") or os.environ.get("LLM_MODEL") or "google/gemini-2.5-flash"
            else:
                self.model = os.environ.get("LLM_MODEL") or "openai/gpt-oss-120b"

        if self.base_url is None:
            if self.provider_type == LLMProviderType.GROQ:
                self.base_url = os.environ.get("GROQ_BASE_URL") or os.environ.get("LLM_BASE_URL") or "https://api.groq.com/openai/v1"
            elif self.provider_type == LLMProviderType.OLLAMA:
                self.base_url = os.environ.get("OLLAMA_BASE_URL") or os.environ.get("OLLAMA_HOST") or "http://localhost:11434"
            elif self.provider_type == LLMProviderType.OPENROUTER:
                self.base_url = os.environ.get("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1"

        if self.api_key is None:
            if self.provider_type == LLMProviderType.GROQ:
                self.api_key = os.environ.get("GROQ_API_KEY") or os.environ.get("LLM_API_KEY") or ""
            elif self.provider_type == LLMProviderType.OPENROUTER:
                self.api_key = os.environ.get("OPENROUTER_API_KEY") or os.environ.get("LLM_API_KEY")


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


class OllamaProvider(LLMProvider):
    """Ollama local LLM provider."""

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.base_url = config.base_url or "http://localhost:11434"
        self._client = None
        logger.info(
            "✓ LLM Connection Initialized: [Provider: OLLAMA] | [Connected Model: %s] | [Base URL: %s] | [Timeout: %ss] | [Temp: %.2f]",
            self.config.model,
            self.base_url,
            self.config.timeout,
            self.config.temperature,
        )

    def _get_client(self):
        """Lazy import and create HTTP client."""
        if self._client is None:
            import httpx
            self._client = httpx.Client(timeout=self.config.timeout)
        return self._client

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> LLMResponse:
        """Generate response using Ollama API."""
        cache_key = self._cache_key(prompt, system_prompt)
        cached = self._check_cache(cache_key)
        if cached:
            logger.info("LLM cache hit for model %s (prompt length: %d)", self.config.model, len(prompt))
            return cached

        logger.info(
            "Sending request to Ollama LLM: Model='%s' | BaseURL='%s' | PromptLength=%d | JSONMode=%s",
            self.config.model,
            self.base_url,
            len(prompt),
            json_mode,
        )

        client = self._get_client()

        payload = {
            "model": self.config.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self._effective_temperature(),
                "num_predict": self._effective_max_tokens(),
            },
        }

        if system_prompt:
            payload["system"] = system_prompt

        if json_mode:
            payload["format"] = "json"

        response = client.post(
            f"{self.base_url}/api/generate",
            json=payload,
        )
        response.raise_for_status()

        data = response.json()
        tokens = data.get("eval_count", 0) + data.get("prompt_eval_count", 0)
        result = LLMResponse(
            content=data.get("response", ""),
            model=self.config.model,
            tokens_used=tokens,
            raw_response=data,
        )

        logger.info("Received response from Ollama LLM: Model='%s' | TokensUsed=%d", self.config.model, tokens)
        self._store_cache(cache_key, result)
        return result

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

        try:
            from .tuning import extract_json
            return extract_json(response.content)
        except ValueError as e:
            logger.warning("JSON decode failed from LLM (%s), retrying with correction prompt...", e)
            # Retry with correction instruction
            retry_prompt = f"""The previous response was invalid JSON. Error: {e}

Original prompt: {prompt}

Please respond with valid JSON conforming to this schema:
{json.dumps(schema, indent=2)}"""

            retry_response = self.generate(
                retry_prompt,
                system_prompt=system_prompt,
                json_mode=True,
            )
            return extract_json(retry_response.content)


class OpenRouterProvider(LLMProvider):
    """OpenRouter API provider for cloud LLMs."""

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.base_url = config.base_url or "https://openrouter.ai/api/v1"
        self._client = None
        logger.info(
            "✓ LLM Connection Initialized: [Provider: OPENROUTER] | [Connected Model: %s] | [Base URL: %s] | [Timeout: %ss]",
            self.config.model,
            self.base_url,
            self.config.timeout,
        )

    def _get_client(self):
        """Lazy import and create HTTP client."""
        if self._client is None:
            import httpx
            self._client = httpx.Client(
                timeout=self.config.timeout,
                headers={
                    "Authorization": f"Bearer {self.config.api_key}",
                    "HTTP-Referer": "https://github.com/access-converter",
                    "X-Title": "MS Access Converter",
                },
            )
        return self._client

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> LLMResponse:
        """Generate response using OpenRouter API."""
        cache_key = self._cache_key(prompt, system_prompt)
        cached = self._check_cache(cache_key)
        if cached:
            logger.info("LLM cache hit for model %s (prompt length: %d)", self.config.model, len(prompt))
            return cached

        logger.info(
            "Sending request to OpenRouter LLM: Model='%s' | BaseURL='%s' | PromptLength=%d",
            self.config.model,
            self.base_url,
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

        data = response.json()
        usage = data.get("usage", {})
        tokens = usage.get("total_tokens", 0)
        result = LLMResponse(
            content=data["choices"][0]["message"]["content"],
            model=self.config.model,
            tokens_used=tokens,
            raw_response=data,
        )

        logger.info("Received response from OpenRouter LLM: Model='%s' | TokensUsed=%d", self.config.model, tokens)
        self._store_cache(cache_key, result)
        return result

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


class GroqProvider(LLMProvider):
    """Groq API provider for ultra-fast cloud LLM inference."""

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.base_url = (config.base_url or "https://api.groq.com/openai/v1").rstrip("/")
        self._client = None
        logger.info(
            "✓ LLM Connection Initialized: [Provider: GROQ] | [Connected Model: %s] | [Base URL: %s] | [Timeout: %ss]",
            self.config.model,
            self.base_url,
            self.config.timeout,
        )

    def _get_client(self):
        """Lazy import and create HTTP client."""
        if self._client is None:
            import httpx
            api_key = self.config.api_key or os.environ.get("GROQ_API_KEY") or os.environ.get("LLM_API_KEY") or ""
            self._client = httpx.Client(
                timeout=self.config.timeout,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
            )
        return self._client

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> LLMResponse:
        """Generate response using Groq API."""
        cache_key = self._cache_key(prompt, system_prompt)
        cached = self._check_cache(cache_key)
        if cached:
            logger.info("LLM cache hit for model %s (prompt length: %d)", self.config.model, len(prompt))
            return cached

        logger.info(
            "Sending request to Groq LLM: Model='%s' | BaseURL='%s' | PromptLength=%d | JSONMode=%s",
            self.config.model,
            self.base_url,
            len(prompt),
            json_mode,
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

        url = f"{self.base_url}/chat/completions"
        response = client.post(url, json=payload)
        response.raise_for_status()

        data = response.json()
        usage = data.get("usage", {})
        tokens = usage.get("total_tokens", 0)
        content = data["choices"][0]["message"]["content"]

        # Clean reasoning tokens e.g. <think>...</think> if present
        import re
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()

        result = LLMResponse(
            content=content,
            model=self.config.model,
            tokens_used=tokens,
            raw_response=data,
        )

        logger.info("Received response from Groq LLM: Model='%s' | TokensUsed=%d", self.config.model, tokens)
        self._store_cache(cache_key, result)
        return result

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

Respond ONLY with valid JSON, no other text."""

        response = self.generate(
            enhanced_prompt,
            system_prompt=system_prompt,
            json_mode=True,
        )

        from .tuning import extract_json
        return extract_json(response.content)


class LLMProviderFactory:
    """Factory for creating LLM providers."""

    @staticmethod
    def create(config: LLMConfig) -> LLMProvider:
        """Create an LLM provider based on configuration."""
        p_type = config.provider_type.value if config.provider_type else "unknown"
        logger.info("Initializing LLM connection provider: [Type: %s] | [Target Model: %s]", p_type, config.model)
        if config.provider_type == LLMProviderType.GROQ:
            return GroqProvider(config)
        elif config.provider_type == LLMProviderType.OLLAMA:
            return OllamaProvider(config)
        elif config.provider_type == LLMProviderType.OPENROUTER:
            if not config.api_key:
                raise ValueError("OpenRouter requires an API key")
            return OpenRouterProvider(config)
        else:
            return GroqProvider(config)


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

