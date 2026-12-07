"""LLM Client for BRD Generation.
Supports Groq API and local Ollama instance.
Handles extraction of clean JSON, stripping <think>...</think> reasoning tags,
and comprehensive error handling.
"""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Dict, Optional
import httpx

logger = logging.getLogger("converter.brd.ollama_client")


class OllamaUnavailableError(Exception):
    """Raised when the LLM server cannot be reached."""
    pass


class OllamaModelError(Exception):
    """Raised when the specified model is missing or unsupported."""
    pass


class OllamaClient:
    """Client for querying LLM instance (Groq or Ollama)."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 180,
    ):
        p_type = os.environ.get("LLM_PROVIDER", "groq").strip().lower()
        self.is_groq = p_type in ("groq", "grog") or "groq.com" in (base_url or os.environ.get("LLM_BASE_URL") or "")

        if self.is_groq:
            self.base_url = (
                base_url
                or os.environ.get("GROQ_BASE_URL")
                or os.environ.get("LLM_BASE_URL")
                or "https://api.groq.com/openai/v1"
            ).rstrip("/")
            self.model = (
                model
                or os.environ.get("GROQ_MODEL")
                or os.environ.get("LLM_MODEL")
                or "openai/gpt-oss-120b"
            )
            self.api_key = (
                os.environ.get("GROQ_API_KEY")
                or os.environ.get("LLM_API_KEY")
                or ""
            )
        else:
            self.base_url = (
                base_url
                or os.environ.get("LLM_BASE_URL")
                or os.environ.get("OLLAMA_BASE_URL")
                or os.environ.get("OLLAMA_HOST")
                or "http://localhost:11434"
            ).rstrip("/")
            self.model = (
                model
                or os.environ.get("LLM_MODEL")
                or os.environ.get("OLLAMA_MODEL")
                or "deepseek-r1:1.5b"
            )
            self.api_key = None
        self.timeout = timeout

    def check_health(self) -> bool:
        """Check if LLM service is reachable."""
        try:
            with httpx.Client(timeout=5) as client:
                if self.is_groq:
                    res = client.get(
                        f"{self.base_url}/models",
                        headers={"Authorization": f"Bearer {self.api_key}"}
                    )
                else:
                    res = client.get(f"{self.base_url}/api/tags")
                return res.status_code == 200
        except Exception as e:
            logger.warning("LLM health check failed: %s", e)
            return False

    def generate_narratives(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Send prompt to LLM and return parsed JSON structure."""
        if self.is_groq:
            url = f"{self.base_url}/chat/completions"
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": 3000,
                "response_format": {"type": "json_object"},
            }
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
        else:
            url = f"{self.base_url}/api/generate"
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "format": "json",
                "options": {
                    "temperature": 0.2,
                    "num_predict": 3000,
                },
            }
            if system_prompt:
                payload["system"] = system_prompt
            headers = None

        logger.info("Calling %s LLM at %s with model '%s'", "Groq" if self.is_groq else "Ollama", self.base_url, self.model)

        try:
            client_timeout = httpx.Timeout(self.timeout, connect=5.0)
            with httpx.Client(timeout=client_timeout) as client:
                res = client.post(url, json=payload, headers=headers)
        except httpx.ConnectError as e:
            logger.error("Failed to connect to LLM: %s", e)
            raise OllamaUnavailableError(
                f"BRD generation is unavailable because the LLM service could not be reached."
            ) from e
        except httpx.TimeoutException as e:
            logger.error("LLM request timed out after %ds", self.timeout)
            raise OllamaUnavailableError(
                f"LLM request timed out after {self.timeout}s."
            ) from e
        except Exception as e:
            logger.error("LLM communication error: %s", e)
            raise OllamaUnavailableError(f"LLM communication error: {e}") from e

        if res.status_code == 404:
            raise OllamaModelError(
                f"Model '{self.model}' was not found."
            )
        elif res.status_code != 200:
            raise OllamaUnavailableError(
                f"LLM returned HTTP error {res.status_code}: {res.text}"
            )

        data = res.json()
        if self.is_groq:
            raw_response = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        else:
            raw_response = data.get("response", "").strip()

        # Clean reasoning tokens e.g. <think>...</think> from deepseek-r1
        cleaned = re.sub(r"<think>.*?</think>", "", raw_response, flags=re.DOTALL).strip()

        # Strip markdown codeblocks if wrapped
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\n?", "", cleaned, flags=re.IGNORECASE)
            cleaned = re.sub(r"\n?```$", "", cleaned)
            cleaned = cleaned.strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.warning("Direct JSON decode failed: %s. Attempting heuristic regex match...", e)
            match = re.search(r"(\{.*\})", cleaned, flags=re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except Exception:
                    pass
            logger.error("Could not parse LLM output as JSON: %s", cleaned[:500])
            raise ValueError(f"LLM produced invalid JSON format: {e}")
