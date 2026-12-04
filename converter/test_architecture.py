"""Unit tests for the architecture layers: pipeline, job queue, storage, LLM client."""
import asyncio
import time

import httpx
import pytest

from converter.app.jobs.queue import ExecStatus, InProcessJobQueue
from converter.app.llm.client import (
    LLMClient, LLMSchemaError, LLMUnavailableError, ResponseCache, validate_schema,
)
from converter.app.llm.prompts import PromptRegistry
from converter.app.llm.provider import LLMConfig, LLMProvider, LLMProviderType, LLMResponse
from converter.app.pipeline import (
    Pipeline, PipelineCancelled, PipelineContext, StageError,
    available_generators, build_default_pipeline, register_generator,
)
from converter.app.storage import LocalStorage, cleanup_local_dir


# ------------------------------------------------------------------ pipeline

class _Stage:
    def __init__(self, name, requires=(), provides=(), fn=None):
        self.name, self.requires, self.provides, self.fn = name, requires, provides, fn

    def run(self, ctx):
        if self.fn:
            self.fn(ctx)
        for k in self.provides:
            ctx.artifacts[k] = f"{self.name}-out"


def test_pipeline_runs_in_order_and_passes_artifacts(tmp_path):
    seen = []
    p = Pipeline([_Stage("a", provides=("x",)),
                  _Stage("b", requires=("x",), fn=lambda c: seen.append(c.artifacts["x"]))])
    results = p.run(PipelineContext("j", tmp_path))
    assert [r.status for r in results] == ["completed", "completed"]
    assert seen == ["a-out"]


def test_pipeline_missing_artifact_and_skip(tmp_path):
    p = Pipeline([_Stage("a", provides=("x",)), _Stage("b", requires=("x",))])
    with pytest.raises(StageError):
        p.run(PipelineContext("j", tmp_path), skip=["a"])


def test_pipeline_cancellation(tmp_path):
    flag = {"c": False}
    p = Pipeline([_Stage("a", fn=lambda c: flag.update(c=True)), _Stage("b")])
    with pytest.raises(PipelineCancelled):
        p.run(PipelineContext("j", tmp_path, is_cancelled=lambda: flag["c"]))


def test_generator_registry_is_pluggable():
    register_generator("brd_test", lambda: _Stage("brd_test"), replace=True)
    assert "brd_test" in available_generators()
    names = build_default_pipeline(["brd_test"], validate=False).stage_names()
    assert names == ["extract", "ir", "graph", "supportability", "brd_test"]


# ------------------------------------------------------------------ job queue

def test_queue_completes_retries_and_cancels():
    async def scenario():
        q = InProcessJobQueue(concurrency=2, max_retries=1, backoff_seconds=0.01)
        await q.start()
        calls = {"n": 0}

        async def flaky():
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("transient")

        async def slow():
            await asyncio.sleep(10)

        await q.enqueue(flaky, job_id="flaky")
        await q.enqueue(slow, job_id="slow")
        await asyncio.sleep(0.1)
        assert q.get("slow").status is ExecStatus.RUNNING
        assert await q.cancel("slow")
        await asyncio.sleep(0.05)
        await q.stop()
        return q

    q = asyncio.run(scenario())
    assert q.get("flaky").status is ExecStatus.COMPLETED
    assert q.get("flaky").attempts == 2
    assert q.get("slow").status is ExecStatus.CANCELLED


def test_queue_timeout_marks_failed():
    async def scenario():
        q = InProcessJobQueue(timeout_seconds=0.05)
        async def hang():
            await asyncio.sleep(5)
        await q.enqueue(hang, job_id="t")
        await asyncio.sleep(0.2)
        await q.stop()
        return q.get("t")

    job = asyncio.run(scenario())
    assert job.status is ExecStatus.FAILED and "Timed out" in job.error


# ------------------------------------------------------------------ storage

def test_local_storage_roundtrip_and_prefix(tmp_path):
    s = LocalStorage(tmp_path / "store")
    s.put_bytes("outputs/abc/a.txt", b"1")
    s.put_bytes("outputs/abc/sub/b.txt", b"2")
    assert s.get_bytes("outputs/abc/a.txt") == b"1"
    assert {i.key for i in s.list("outputs/abc")} == {"outputs/abc/a.txt", "outputs/abc/sub/b.txt"}
    assert s.delete_prefix("outputs/abc") == 2
    with pytest.raises(ValueError):
        s.put_bytes("../escape.txt", b"x")


def test_cleanup_removes_only_old_entries(tmp_path):
    import os
    old, new = tmp_path / "old1", tmp_path / "new1"
    old.mkdir(); new.mkdir()
    past = time.time() - 10 * 3600
    os.utime(old, (past, past))
    assert cleanup_local_dir(tmp_path, 3600) == 1
    assert not old.exists() and new.exists()


# ------------------------------------------------------------------ LLM client

class _FakeProvider(LLMProvider):
    def __init__(self, replies):
        super().__init__(LLMConfig(provider_type=LLMProviderType.OLLAMA, model="fake", base_url="x"))
        self.replies, self.calls = list(replies), 0

    def generate(self, prompt, system_prompt=None, json_mode=False):
        self.calls += 1
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return LLMResponse(content=r, model="fake", tokens_used=10,
                           raw_response={"usage": {"prompt_tokens": 6, "completion_tokens": 4}})

    def generate_structured(self, prompt, schema, system_prompt=None):
        raise NotImplementedError


def test_client_retries_transient_and_tracks_usage():
    fake = _FakeProvider([httpx.ConnectError("down"), "hello"])
    c = LLMClient(fake, max_retries=2, backoff_seconds=0, cache=ResponseCache(directory=None))
    c.usage.cost_in_per_1k, c.usage.cost_out_per_1k = 1.0, 2.0
    assert c.generate("p").content == "hello"
    assert c.generate("p").cached  # second call served from cache
    snap = c.usage.snapshot()["total"]
    assert fake.calls == 2 and snap["retries"] == 1 and snap["cache_hits"] == 1
    assert snap["prompt_tokens"] == 6 and abs(snap["cost_usd"] - 0.014) < 1e-9


def test_client_gives_up_after_retries():
    c = LLMClient(
        _FakeProvider([httpx.ReadTimeout("t")] * 3),
        max_retries=1,
        backoff_seconds=0,
        cache=ResponseCache(directory=None),
    )
    with pytest.raises(LLMUnavailableError):
        c.generate("p", use_cache=False)


def test_client_non_transient_error_not_retried():
    fake = _FakeProvider([ValueError("bad"), "x"])
    with pytest.raises(ValueError):
        LLMClient(
            fake,
            max_retries=3,
            backoff_seconds=0,
            cache=ResponseCache(directory=None),
        ).generate("p", use_cache=False)
    assert fake.calls == 1


def test_structured_output_schema_validation_and_reprompt():
    schema = {"type": "object", "required": ["n"], "properties": {"n": {"type": "integer"}}}
    fake = _FakeProvider(['{"n": "oops"}', '```json\n{"n": 3}\n```'])
    assert LLMClient(
        fake, backoff_seconds=0, cache=ResponseCache(directory=None)
    ).generate_structured("p", schema) == {"n": 3}
    with pytest.raises(LLMSchemaError):
        LLMClient(
            _FakeProvider(["{}", "{}"]),
            backoff_seconds=0,
            cache=ResponseCache(directory=None),
        ).generate_structured("p", schema)


def test_validate_schema_subset():
    s = {"type": "array", "minItems": 1, "items": {"type": "string", "enum": ["a"]}}
    assert validate_schema(["a"], s) is None
    assert "enum" not in (validate_schema([], s) or "") and validate_schema([], s)
    assert validate_schema(["b"], s)


def test_prompt_registry_versions(tmp_path):
    (tmp_path / "brd").mkdir()
    (tmp_path / "brd" / "x.txt").write_text("---\nversion: 7\n---\nHi {name} {json}", encoding="utf-8")
    (tmp_path / "brd" / "y.txt").write_text("plain", encoding="utf-8")
    reg = PromptRegistry(tmp_path)
    p = reg.get("brd/x")
    assert p.version == "7" and p.render(name="Bob") == "Hi Bob {json}"
    assert len(reg.get("brd/y").version) == 8
    assert {x["id"] for x in reg.list()} == {"brd/x", "brd/y"}
