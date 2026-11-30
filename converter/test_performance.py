import time

from converter.app.perf import Metrics, load_json_cached, paginate
from converter.app.llm.client import LLMClient, ResponseCache
from converter.app.llm.provider import LLMProvider, LLMResponse


def test_paginate_and_backward_compat():
    items = list(range(2500))
    page, meta = paginate(items, 0, 1000)
    assert len(page) == 1000 and meta["has_more"] and meta["total"] == 2500
    page, meta = paginate(items, 2000, 1000)
    assert len(page) == 500 and not meta["has_more"]
    page, meta = paginate(items)            # no limit -> everything
    assert len(page) == 2500 and meta["limit"] is None
    assert len(paginate(items, 0, 10**6)[0]) == 1000   # capped


def test_metrics_snapshot():
    m = Metrics()
    for v in (0.01, 0.02, 0.03):
        m.record_request("GET /x", v)
    with m.stage("j1", "extract"):
        time.sleep(0.01)
    m.record_job("j1", 1.5)
    s = m.snapshot()
    assert s["routes"]["GET /x"]["count"] == 3
    assert s["migration_stages"]["j1"]["extract"] > 0
    assert s["migration_total_seconds"]["j1"] == 1.5


def test_json_cache_reparses_only_on_change(tmp_path):
    f = tmp_path / "e.json"
    f.write_text('{"a": 1}')
    first = load_json_cached(f)
    assert load_json_cached(f) is first          # same object -> no re-parse
    f.write_text('{"a": 2, "b": 3}')
    assert load_json_cached(f) == {"a": 2, "b": 3}


class _Fake(LLMProvider):
    def __init__(self):
        self.calls = 0
        self.config = type("C", (), {"model": "m", "temperature": 0.1})()

    def generate(self, prompt, system_prompt=None, json_mode=False, **kw):
        self.calls += 1
        return LLMResponse(content="ok:" + prompt, model="m", tokens_used=1)

    def generate_structured(self, *a, **kw):
        raise NotImplementedError


def test_llm_identical_calls_hit_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_CACHE_DIR", str(tmp_path))
    inner = _Fake()
    c = LLMClient(inner)
    a = c.generate("same")
    b = c.generate("same")
    c.generate("different")
    assert inner.calls == 2 and b.cached and a.content == b.content
    # a fresh client (restart) reuses the disk cache
    c2 = LLMClient(_Fake())
    assert c2.generate("same").cached
