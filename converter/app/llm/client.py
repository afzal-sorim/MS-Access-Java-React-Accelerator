"""Central LLM client: the single entry point for every LLM call.

Wraps a concrete provider (Ford/OpenAI-compatible, OpenRouter, Ollama) and adds:

* **timeouts**      - per-request HTTP timeout from ``LLMConfig.timeout`` (``LLM_TIMEOUT``)
* **retries**       - exponential backoff on transient errors (timeouts,
  connection errors, HTTP 408/429/5xx); ``LLM_MAX_RETRIES``
* **usage/cost**    - prompt/completion tokens and estimated cost per task and
  prompt version (``LLM_COST_PER_1K_INPUT`` / ``LLM_COST_PER_1K_OUTPUT``, USD)
* **caching**       - in-memory LRU keyed by model + prompt (+ prompt version),
  optionally persisted to disk (``LLM_CACHE_DIR``)
* **prompts**       - versioned prompts from ``prompts/`` (see prompts.py)
* **schemas**       - JSON output validated against a JSON-schema subset or a
  Pydantic model, with corrective re-prompting

Because ``LLMClient`` is itself an ``LLMProvider``, ``get_default_provider()``
returns it and every existing call site benefits without code changes.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import random
import threading
import time
from urllib.parse import urlsplit, urlunsplit
from collections import OrderedDict
from itertools import chain
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional, Union

from .provider import LLMProvider, LLMResponse

logger = logging.getLogger("converter.llm.client")


class LLMError(Exception):
    """Base error for the LLM layer."""


class LLMUnavailableError(LLMError):
    """The LLM could not be reached / kept failing after retries."""


class LLMSchemaError(LLMError):
    """The LLM output did not match the expected schema after retries."""


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _safe_endpoint(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    parsed = urlsplit(value)
    if not parsed.scheme or not parsed.hostname:
        return "<configured>"
    host = parsed.hostname
    if parsed.port:
        host = f"{host}:{parsed.port}"
    return urlunsplit((parsed.scheme, host, parsed.path, "", ""))


# ------------------------------------------------------------------ errors

_RETRYABLE_STATUS = {408, 409, 425, 429, 500, 502, 503, 504}


def is_transient(exc: BaseException) -> bool:
    try:
        import httpx
    except ImportError:  # pragma: no cover
        return isinstance(exc, (TimeoutError, ConnectionError))
    if isinstance(exc, (httpx.TimeoutException, httpx.TransportError, TimeoutError, ConnectionError)):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in _RETRYABLE_STATUS
    return False


# ------------------------------------------------------------------ usage

@dataclass
class UsageBucket:
    calls: int = 0
    cache_hits: int = 0
    failures: int = 0
    retries: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    latency_s: float = 0.0


@dataclass
class UsageTracker:
    cost_in_per_1k: float = field(default_factory=lambda: _env_float("LLM_COST_PER_1K_INPUT", 0.0))
    cost_out_per_1k: float = field(default_factory=lambda: _env_float("LLM_COST_PER_1K_OUTPUT", 0.0))

    def __post_init__(self):
        self._lock = threading.Lock()
        self.total = UsageBucket()
        self.by_task: dict[str, UsageBucket] = {}
        self.by_prompt: dict[str, UsageBucket] = {}

    def _buckets(self, task: Optional[str], prompt_ref: Optional[str]):
        yield self.total
        yield self.by_task.setdefault(task or "default", UsageBucket())
        if prompt_ref:
            yield self.by_prompt.setdefault(prompt_ref, UsageBucket())

    def record(self, *, task, prompt_ref, response: Optional[LLMResponse] = None,
               cached=False, failed=False, retries=0, latency=0.0,
               error: Optional[str] = None, job_id: Optional[str] = None) -> None:
        p_tok = c_tok = total = 0
        if response is not None and not cached:
            usage = (response.raw_response or {}).get("usage") or {}
            raw = response.raw_response or {}
            p_tok = int(usage.get("prompt_tokens") or raw.get("prompt_eval_count") or 0)
            c_tok = int(usage.get("completion_tokens") or raw.get("eval_count") or 0)
            total = int(response.tokens_used or (p_tok + c_tok))
            if not (p_tok or c_tok):
                c_tok = total  # unknown split: count as output (conservative)
        cost = p_tok / 1000 * self.cost_in_per_1k + c_tok / 1000 * self.cost_out_per_1k
        with self._lock:
            for b in self._buckets(task, prompt_ref):
                b.calls += 1
                b.cache_hits += int(cached)
                b.failures += int(failed)
                b.retries += retries
                b.prompt_tokens += p_tok
                b.completion_tokens += c_tok
                b.total_tokens += total
                b.cost_usd += cost
                b.latency_s += latency
        try:
            from converter.app.observability import get_metrics
            get_metrics().llm_call(
                task=task, prompt_ref=prompt_ref,
                model=str(getattr(response, "model", "") or "") if response is not None else "",
                prompt_tokens=p_tok, completion_tokens=c_tok, total_tokens=total,
                cost_usd=cost, latency_s=latency, cached=cached, failed=failed,
                retries=retries, error=error, job_id=job_id)
        except Exception:  # metrics must never break an LLM call
            logger.debug("metrics record failed", exc_info=True)

    def snapshot(self) -> dict:
        from dataclasses import asdict

        with self._lock:
            return {
                "total": asdict(self.total),
                "by_task": {k: asdict(v) for k, v in self.by_task.items()},
                "by_prompt": {k: asdict(v) for k, v in self.by_prompt.items()},
                "pricing": {"input_per_1k": self.cost_in_per_1k, "output_per_1k": self.cost_out_per_1k},
            }

    def reset(self) -> None:
        with self._lock:
            self.__post_init__()


# ------------------------------------------------------------------ cache

class ResponseCache:
    def __init__(self, max_items: int = 512, directory: Optional[Path] = None):
        self.max_items = max_items
        self.directory = Path(directory) if directory else None
        if self.directory:
            self.directory.mkdir(parents=True, exist_ok=True)
        self._mem: OrderedDict[str, LLMResponse] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[LLMResponse]:
        with self._lock:
            if key in self._mem:
                self._mem.move_to_end(key)
                return self._mem[key]
        if self.directory:
            f = self.directory / f"{key}.json"
            if f.is_file():
                try:
                    d = json.loads(f.read_text(encoding="utf-8"))
                    resp = LLMResponse(content=d["content"], model=d["model"], tokens_used=d.get("tokens_used", 0))
                    self._put_mem(key, resp)
                    return resp
                except Exception:
                    pass
        return None

    def put(self, key: str, response: LLMResponse) -> None:
        self._put_mem(key, response)
        if self.directory:
            try:
                (self.directory / f"{key}.json").write_text(json.dumps({
                    "content": response.content, "model": response.model,
                    "tokens_used": response.tokens_used}), encoding="utf-8")
            except OSError:
                logger.debug("disk cache write failed", exc_info=True)

    def _put_mem(self, key: str, response: LLMResponse) -> None:
        with self._lock:
            self._mem[key] = response
            self._mem.move_to_end(key)
            while len(self._mem) > self.max_items:
                self._mem.popitem(last=False)

    def clear(self) -> int:
        with self._lock:
            n = len(self._mem)
            self._mem.clear()
        if self.directory:
            for f in self.directory.glob("*.json"):
                f.unlink(missing_ok=True)
        return n

    def __len__(self) -> int:
        return len(self._mem)


# ------------------------------------------------------------------ schema

SchemaLike = Union[dict, type]


def validate_schema(value: Any, schema: dict, path: str = "$") -> Optional[str]:
    """Validate *value* against a practical JSON-schema subset.

    Supports: type, properties, required, items, enum, minItems, maxItems,
    minLength, additionalProperties(false). Returns an error string or None.
    """
    t = schema.get("type")
    types = {"object": dict, "array": list, "string": str, "boolean": bool,
             "integer": int, "number": (int, float), "null": type(None)}
    if t:
        allowed = t if isinstance(t, list) else [t]
        ok = any(isinstance(value, types[x]) and not (x in ("integer", "number") and isinstance(value, bool))
                 for x in allowed if x in types)
        if not ok:
            return f"{path}: expected {t}, got {type(value).__name__}"
    if "enum" in schema and value not in schema["enum"]:
        return f"{path}: {value!r} not in {schema['enum']}"
    if isinstance(value, str) and len(value) < schema.get("minLength", 0):
        return f"{path}: string shorter than {schema['minLength']}"
    if isinstance(value, dict):
        for req in schema.get("required", []):
            if req not in value:
                return f"{path}: missing required property '{req}'"
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = set(value) - set(props)
            if extra:
                return f"{path}: unexpected properties {sorted(extra)}"
        for k, sub in props.items():
            if k in value:
                err = validate_schema(value[k], sub, f"{path}.{k}")
                if err:
                    return err
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            return f"{path}: fewer than {schema['minItems']} items"
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            return f"{path}: more than {schema['maxItems']} items"
        if isinstance(schema.get("items"), dict):
            for i, item in enumerate(value):
                err = validate_schema(item, schema["items"], f"{path}[{i}]")
                if err:
                    return err
    return None


def _schema_dict(schema: SchemaLike) -> dict:
    if isinstance(schema, dict):
        return schema
    if hasattr(schema, "model_json_schema"):  # Pydantic v2 model
        return schema.model_json_schema()
    raise TypeError("schema must be a JSON-schema dict or a Pydantic model class")


def _check(value: Any, schema: SchemaLike) -> tuple[Any, Optional[str]]:
    if isinstance(schema, type) and hasattr(schema, "model_validate"):
        try:
            return schema.model_validate(value), None
        except Exception as e:
            return None, str(e)[:800]
    return value, validate_schema(value, schema)


# ------------------------------------------------------------------ client

class LLMClient(LLMProvider):
    """Reliability/observability decorator around a concrete provider."""

    def __init__(self, inner: LLMProvider, *, max_retries: Optional[int] = None,
                 backoff_seconds: float = 1.0, cache: Optional[ResponseCache] = None,
                 usage: Optional[UsageTracker] = None):
        # Intentionally not calling super().__init__: config is the inner one.
        self.inner = inner
        configured_retries = int(os.environ.get("LLM_MAX_RETRIES", 3)) if max_retries is None else max_retries
        self.max_retries = min(5, max(0, configured_retries))
        self.backoff = min(5.0, max(0.0, backoff_seconds))
        cache_dir = os.environ.get("LLM_CACHE_DIR", "").strip()
        if not cache_dir and os.environ.get("LLM_DISK_CACHE", "1").strip().lower() not in ("0", "false", "no"):
            # Persist by default so identical prompts survive restarts (set LLM_DISK_CACHE=0 to disable).
            cache_dir = str(Path(__file__).resolve().parents[2] / "outputs" / ".llm_cache")
        cache_dir = cache_dir or None
        self.cache = cache if cache is not None else ResponseCache(directory=Path(cache_dir) if cache_dir else None)
        self.usage = usage or UsageTracker()
        self._cache = {}  # base-class attribute some callers inspect

    # -- compatibility with LLMProvider consumers
    @property
    def config(self):
        return self.inner.config

    def __getattr__(self, name):  # e.g. base_url, _get_client
        if name == "inner":
            raise AttributeError(name)
        return getattr(self.inner, name)

    # -- core call with cache / retry / tracking
    def _key(self, prompt: str, system_prompt: Optional[str], json_mode: bool,
             task: Optional[str], prompt_ref: Optional[str]) -> str:
        cfg = self.inner.config
        raw = "|".join([str(getattr(cfg, "model", "")), str(getattr(cfg, "temperature", "")),
                        str(json_mode), task or "",
                        prompt_ref or "", system_prompt or "", prompt])
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _call(self, fn, prompt, system_prompt, json_mode, *, task=None,
              prompt_ref=None, use_cache=True, job_id=None) -> LLMResponse:
        key = self._key(prompt, system_prompt, json_mode, task, prompt_ref)
        if use_cache:
            hit = self.cache.get(key)
            if hit is not None:
                self.usage.record(task=task, prompt_ref=prompt_ref, cached=True, job_id=job_id)
                return LLMResponse(content=hit.content, model=hit.model,
                                   tokens_used=hit.tokens_used, cached=True)
        attempt, started = 0, time.perf_counter()
        while True:
            try:
                response = fn()
                break
            except Exception as exc:
                if attempt >= self.max_retries or not is_transient(exc):
                    self.usage.record(task=task, prompt_ref=prompt_ref, failed=True,
                                      retries=attempt, latency=time.perf_counter() - started,
                                      error=f"{type(exc).__name__}: {exc}"[:300],
                                      job_id=job_id)
                    if is_transient(exc):
                        raise LLMUnavailableError(
                            f"LLM unavailable after {attempt + 1} attempt(s): {exc}") from exc
                    raise
                delay = self.backoff * (2 ** attempt) * (1 + random.random() * 0.25)
                logger.warning("LLM transient error (%s); retry %d/%d in %.1fs",
                               type(exc).__name__, attempt + 1, self.max_retries, delay)
                time.sleep(delay)
                attempt += 1
        self.usage.record(task=task, prompt_ref=prompt_ref, response=response,
                          retries=attempt, latency=time.perf_counter() - started,
                          job_id=job_id)
        if use_cache and response.content:
            self.cache.put(key, response)
        return response

    # -- LLMProvider API
    def generate(self, prompt: str, system_prompt: Optional[str] = None,
                 json_mode: bool = False, *, task: Optional[str] = None,
                 prompt_ref: Optional[str] = None, use_cache: bool = True,
                 job_id: Optional[str] = None) -> LLMResponse:
        if task:
            return self.generate_for_task(task, prompt, system_prompt, json_mode,
                                          prompt_ref=prompt_ref, use_cache=use_cache,
                                          job_id=job_id)
        return self._call(lambda: self.inner.generate(prompt, system_prompt=system_prompt, json_mode=json_mode),
                          prompt, system_prompt, json_mode, prompt_ref=prompt_ref,
                          use_cache=use_cache, job_id=job_id)

    def generate_for_task(self, task: Optional[str], prompt: str,
                          system_prompt: Optional[str] = None, json_mode: bool = False,
                          *, prompt_ref: Optional[str] = None, use_cache: bool = True,
                          job_id: Optional[str] = None) -> LLMResponse:
        fn = (lambda: self.inner.generate_for_task(task, prompt, system_prompt=system_prompt, json_mode=json_mode)) \
            if hasattr(self.inner, "generate_for_task") else \
            (lambda: self.inner.generate(prompt, system_prompt=system_prompt, json_mode=json_mode))
        return self._call(fn, prompt, system_prompt, json_mode, task=task,
                          prompt_ref=prompt_ref, use_cache=use_cache, job_id=job_id)

    def generate_stream(self, prompt: str, system_prompt: Optional[str] = None,
                        json_mode: bool = False, *, task: Optional[str] = None,
                        prompt_ref: Optional[str] = None, job_id: Optional[str] = None):
        """Yield provider chunks and record one completed or failed LLM call."""
        stream_factory = getattr(self.inner, "generate_stream", None)
        if stream_factory is None:
            raise ValueError(f"{type(self.inner).__name__} does not support streaming")

        started = time.perf_counter()
        content: list[str] = []
        recorded = False
        attempt = 0
        try:
            while True:
                try:
                    iterator = iter(stream_factory(
                        prompt, system_prompt=system_prompt, json_mode=json_mode
                    ))
                    first_chunk = next(iterator)
                    break
                except StopIteration as exc:
                    raise RuntimeError("LLM stream ended without a response") from exc
                except Exception as exc:
                    if attempt >= self.max_retries or not is_transient(exc):
                        raise
                    delay = min(15.0, self.backoff * (2 ** attempt) * (1 + random.random() * 0.25))
                    logger.warning(
                        "LLM stream connection failed (%s); retry %d/%d in %.1fs",
                        type(exc).__name__, attempt + 1, self.max_retries, delay,
                    )
                    time.sleep(delay)
                    attempt += 1

            for chunk in chain((first_chunk,), iterator):
                if not isinstance(chunk, dict):
                    raise RuntimeError("LLM stream returned an invalid chunk")
                text = chunk.get("response")
                if isinstance(text, str):
                    content.append(text)
                yield chunk
                if chunk.get("done") is True:
                    response = LLMResponse(
                        content="".join(content),
                        model=chunk.get("model") or self.config.model or "",
                        tokens_used=int(chunk.get("eval_count") or 0)
                        + int(chunk.get("prompt_eval_count") or 0),
                        raw_response=chunk,
                    )
                    self.usage.record(
                        task=task, prompt_ref=prompt_ref, response=response,
                        retries=attempt, latency=time.perf_counter() - started,
                        job_id=job_id,
                    )
                    recorded = True
            if not recorded:
                raise RuntimeError("LLM stream ended without a final completion chunk")
        except Exception as exc:
            if not recorded:
                self.usage.record(
                    task=task, prompt_ref=prompt_ref, failed=True,
                    retries=attempt,
                    latency=time.perf_counter() - started,
                    error=f"{type(exc).__name__}: {exc}"[:300],
                    job_id=job_id,
                )
            raise

    def generate_structured(self, prompt: str, schema: SchemaLike,
                            system_prompt: Optional[str] = None, *, task: Optional[str] = None,
                            prompt_ref: Optional[str] = None, retries: int = 1,
                            job_id: Optional[str] = None) -> Any:
        """Return JSON validated against *schema* (dict or Pydantic model).

        Re-prompts with the validation error up to *retries* times, then
        raises :class:`LLMSchemaError`.
        """
        from .tuning import extract_json

        schema_json = json.dumps(_schema_dict(schema), indent=2, default=str)
        base = (f"{prompt}\n\nRespond ONLY with JSON conforming to this schema:\n{schema_json}")
        current, error = base, None
        for attempt in range(retries + 1):
            resp = self.generate_for_task(task, current, system_prompt, json_mode=True,
                                          prompt_ref=prompt_ref, use_cache=attempt == 0,
                                          job_id=job_id)
            try:
                value = extract_json(resp.content)
            except ValueError as e:
                value, error = None, str(e)
            else:
                value, error = _check(value, schema)
                if error is None:
                    return value
            logger.info("LLM structured output rejected (attempt %d): %s", attempt + 1, error)
            current = (f"{base}\n\nYour previous response was rejected: {error}\n"
                       "Return ONLY corrected JSON. No markdown, no explanations.")
        raise LLMSchemaError(f"LLM output failed schema validation: {error}")

    def generate_from_prompt(self, prompt_id: str, *, system_prompt_id: Optional[str] = None,
                             schema: Optional[SchemaLike] = None, task: Optional[str] = None,
                             **values) -> Any:
        """Render a versioned prompt from ``prompts/`` and call the LLM."""
        from .prompts import get_prompt

        p = get_prompt(prompt_id)
        sys_p = get_prompt(system_prompt_id) if system_prompt_id else None
        ref = f"{p.id}@{p.version}" + (f"+{sys_p.id}@{sys_p.version}" if sys_p else "")
        text = p.render(**values)
        sys_text = sys_p.text if sys_p else None
        if schema is not None:
            return self.generate_structured(text, schema, sys_text, task=task, prompt_ref=ref)
        return self.generate_for_task(task, text, sys_text, prompt_ref=ref)

    # -- ops
    def health(self) -> dict:
        cfg = self.inner.config
        return {"model": cfg.model, "base_url": _safe_endpoint(cfg.base_url),
                "provider": getattr(cfg.provider_type, "value", None),
                "timeout": cfg.timeout, "max_retries": self.max_retries,
                "cache_entries": len(self.cache)}


def get_llm_client() -> LLMClient:
    """The process-wide client (same object as ``get_default_provider()``)."""
    from .provider import get_default_provider

    p = get_default_provider()
    if isinstance(p, LLMClient):
        return p
    return LLMClient(p)  # a raw/fake provider was injected (tests)
