"""Compatibility client for BRD narratives using the shared LLM provider."""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Optional

logger = logging.getLogger("converter.brd.llm_narrative")


class BRDLLMUnavailableError(Exception):
    """Raised when the configured LLM cannot complete a BRD request."""


class BRDLLMModelError(Exception):
    """Raised when the configured model is missing or unsupported."""


class BRDNarrativeClient:
    """Generate BRD narratives through the shared, metered LLM client."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None,
    ):
        self.base_url = base_url
        self.model = model
        self.timeout = timeout

    def _get_llm_client(self):
        from converter.app.llm.client import LLMClient, get_llm_client
        from converter.app.llm.provider import (
            LLMConfig,
            LLMProviderFactory,
            LLMProviderType,
        )

        shared = get_llm_client()
        if self.base_url or self.model or self.timeout:
            config = LLMConfig(
                provider_type=LLMProviderType.GROQ,
                base_url=self.base_url,
                model=self.model,
                timeout=self.timeout or 180,
            )
            return LLMClient(
                LLMProviderFactory.create(config),
                cache=shared.cache,
                usage=shared.usage,
            )
        return shared

    def check_health(self) -> bool:
        """Check reachability and configured-model availability."""
        try:
            client = self._get_llm_client()
            provider = getattr(client, "inner", client)
            provider.validate_model()
            return True
        except Exception as exc:
            logger.warning("Configured LLM health check failed: %s", type(exc).__name__)
            return False

    def generate_narratives(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Call the configured provider and parse its JSON narrative response."""
        try:
            response = self._get_llm_client().generate_for_task(
                "brd_generation",
                prompt,
                system_prompt=system_prompt,
                json_mode=True,
                use_cache=False,
            )
        except Exception as exc:
            raise BRDLLMUnavailableError(
                f"BRD generation failed through the configured LLM provider: {exc}"
            ) from exc

        raw_response = re.sub(
            r"<think>.*?</think>", "", response.content, flags=re.DOTALL
        ).strip()
        if raw_response.startswith("```"):
            raw_response = re.sub(r"^```(?:json)?\n?", "", raw_response, flags=re.IGNORECASE)
            raw_response = re.sub(r"\n?```$", "", raw_response).strip()

        try:
            parsed = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            raise ValueError(f"LLM produced invalid BRD JSON: {exc}") from exc
        if not isinstance(parsed, dict):
            raise ValueError("LLM BRD response must be a JSON object")
        return parsed
