"""Task-aware LLM tuning for the migration pipeline (frontend + backend).

Every LLM call in the converter previously shared one global temperature /
token budget. Different tasks need different sampling:

* deterministic, schema-bound tasks (UI planning, navigation grouping, build
  repair) need temperature 0 so the same Access database converts the same way
  every time;
* descriptive tasks (business summaries) tolerate a little variety;
* sample/mock data benefits from more diversity.

This module provides:

* ``TASK_PROFILES`` — per-task defaults, overridable via environment variables
  ``LLM_TEMP_<TASK>`` and ``LLM_MAX_TOKENS_<TASK>`` (e.g. ``LLM_TEMP_REPAIR=0``).
* ``clean_llm_text`` — strips reasoning blocks (``<think>…</think>``) emitted by
  reasoning models (e.g. deepseek-r1) and markdown code fences.
* ``extract_json`` — tolerant extraction of the first JSON object/array.
* ``task_generate`` / ``generate_json`` — call a provider with the task
  profile, parse + validate JSON, retry once with the validation error, and
  return ``None`` so callers keep their deterministic fallback.

Nothing here is database specific; prompts stay owned by their callers.
"""
from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass
from typing import Any, Callable, Optional

logger = logging.getLogger("converter.llm.tuning")


@dataclass(frozen=True)
class TaskProfile:
    temperature: float
    max_tokens: int


# Defaults per migration task. Keys are stable identifiers used by callers.
_DEFAULT_PROFILES: dict[str, TaskProfile] = {
    # Frontend
    "ui_planner": TaskProfile(temperature=0.0, max_tokens=2048),
    "angular_ui_planner": TaskProfile(temperature=0.0, max_tokens=4096),
    "angular_generation": TaskProfile(temperature=0.1, max_tokens=8192),
    "nav_grouping": TaskProfile(temperature=0.0, max_tokens=1024),
    "mock_data": TaskProfile(temperature=0.4, max_tokens=4096),
    # Backend / pipeline
    "build_repair": TaskProfile(temperature=0.0, max_tokens=8192),
    "angular_build_repair": TaskProfile(temperature=0.0, max_tokens=8192),
    "summarizer": TaskProfile(temperature=0.2, max_tokens=4096),
    # Database: schema reconciliation from Access metadata + VBA AST evidence.
    # Deterministic (temperature 0) and large enough for JSON + DDL + report.
    "schema_analysis": TaskProfile(temperature=0.0, max_tokens=16384),
    # Documents
    "brd": TaskProfile(temperature=0.2, max_tokens=4096),
}


def resolve_profile(task: Optional[str]) -> Optional[TaskProfile]:
    """Return the effective profile for *task* (env overrides applied)."""
    if not task:
        return None
    base = _DEFAULT_PROFILES.get(task)
    if base is None:
        return None
    key = task.upper()
    temperature = base.temperature
    max_tokens = base.max_tokens
    env_temp = os.environ.get(f"LLM_TEMP_{key}")
    env_tokens = os.environ.get(f"LLM_MAX_TOKENS_{key}")
    try:
        if env_temp is not None:
            temperature = max(0.0, min(2.0, float(env_temp)))
    except ValueError:
        logger.warning("Ignoring invalid LLM_TEMP_%s=%r", key, env_temp)
    try:
        if env_tokens is not None:
            max_tokens = max(64, int(env_tokens))
    except ValueError:
        logger.warning("Ignoring invalid LLM_MAX_TOKENS_%s=%r", key, env_tokens)
    return TaskProfile(temperature=temperature, max_tokens=max_tokens)


TASK_PROFILES = _DEFAULT_PROFILES  # public read-only view of defaults


# ---------------------------------------------------------------- text cleanup

_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_THINK_OPEN = re.compile(r"<think>.*", re.DOTALL | re.IGNORECASE)
_FENCE = re.compile(r"^```[a-zA-Z0-9_-]*\s*|\s*```$", re.MULTILINE)


def clean_llm_text(text: str) -> str:
    """Remove reasoning blocks and markdown fences from an LLM response."""
    if not text:
        return ""
    cleaned = _THINK_BLOCK.sub("", text)
    # Unterminated <think> (truncated output) — drop everything after it only
    # if no JSON precedes it; otherwise keep the leading content.
    if "<think>" in cleaned.lower():
        cleaned = _THINK_OPEN.sub("", cleaned)
    cleaned = cleaned.strip()
    if cleaned.startswith("```"):
        cleaned = _FENCE.sub("", cleaned).strip()
    return cleaned


def extract_json(text: str) -> Any:
    """Parse the first JSON object or array found in *text*.

    Raises ``ValueError`` if no valid JSON value can be located.
    """
    cleaned = clean_llm_text(text)
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, TypeError):
        pass

    decoder = json.JSONDecoder()
    for idx, ch in enumerate(cleaned):
        if ch in "{[":
            try:
                value, _ = decoder.raw_decode(cleaned[idx:])
                return value
            except json.JSONDecodeError:
                continue
    raise ValueError("No valid JSON found in LLM response")


# ---------------------------------------------------------------- generation

def task_generate(provider, task: Optional[str], prompt: str,
                  system_prompt: Optional[str] = None, json_mode: bool = False):
    """Call *provider* with the task's sampling profile.

    Works with any provider: uses ``generate_for_task`` when available
    (built-in providers) and falls back to plain ``generate`` (custom/fake
    providers used in tests).
    """
    if hasattr(provider, "generate_for_task"):
        return provider.generate_for_task(
            task, prompt, system_prompt=system_prompt, json_mode=json_mode,
        )
    return provider.generate(prompt, system_prompt=system_prompt, json_mode=json_mode)


Validator = Callable[[Any], Optional[str]]


def generate_json(
    provider,
    task: Optional[str],
    prompt: str,
    system_prompt: Optional[str] = None,
    *,
    validate: Optional[Validator] = None,
    retries: int = 1,
) -> Optional[Any]:
    """Generate, clean, parse and validate a JSON response.

    ``validate`` receives the parsed value and returns an error message (str)
    or ``None`` when valid. On parse/validation failure the call is retried
    with the error appended. Returns ``None`` when all attempts fail; provider
    / network errors propagate so callers can decide whether to retry.
    """
    current_prompt = prompt
    for attempt in range(retries + 1):
        response = task_generate(provider, task, current_prompt, system_prompt, json_mode=True)
        content = getattr(response, "content", "") or ""
        try:
            value = extract_json(content)
        except ValueError as exc:
            error = str(exc)
        else:
            error = validate(value) if validate else None
            if not error:
                return value
        logger.info("LLM task '%s' attempt %d rejected: %s", task, attempt + 1, error)
        current_prompt = (
            f"{prompt}\n\nYour previous response was rejected: {error}\n"
            "Return ONLY corrected JSON. No explanations, no markdown, no <think> blocks."
        )
    return None
