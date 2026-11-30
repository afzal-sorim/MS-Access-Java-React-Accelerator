"""Analysis cache: same application is analysed once, then served from cache."""
import json
import os
import time

import pytest

from converter.app import settings
from converter.app.access import analysis_cache as ac

EXTRACTION = {"tables": [{"name": "Customers", "columns": []}], "queries": [], "forms": [], "modules": []}


@pytest.fixture(autouse=True)
def _cache_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "ANALYSIS_CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(settings, "OUTPUT_DIR", tmp_path / "out")
    monkeypatch.setattr(settings, "ANALYSIS_CACHE_ENABLED", True)
    monkeypatch.setattr(settings, "ANALYSIS_CACHE_MAX_AGE_DAYS", 30)
    monkeypatch.delenv("CONVERTER_EXTRACT_CACHE_DIR", raising=False)


def _db(tmp_path, name="app.accdb", data=b"access-bytes"):
    p = tmp_path / name
    p.write_bytes(data)
    return p


def test_same_content_hits_regardless_of_name(tmp_path):
    h1 = ac.hash_source(_db(tmp_path, "a.accdb"))
    assert ac.lookup(h1) is None
    ac.store(h1, EXTRACTION, source_name="a.accdb", job_id="j1")

    h2 = ac.hash_source(_db(tmp_path, "renamed_copy.accdb"))
    assert h2 == h1
    hit = ac.lookup(h2)
    assert hit and json.loads(hit.read_text())["tables"][0]["name"] == "Customers"
    meta = ac.list_entries()[0]
    assert meta["hits"] == 1 and meta["job_id"] == "j1" and not meta["stale"]


def test_changed_database_misses(tmp_path):
    ac.store(ac.hash_source(_db(tmp_path)), EXTRACTION)
    assert ac.lookup(ac.hash_source(_db(tmp_path, data=b"modified"))) is None


def test_extractor_code_change_invalidates(tmp_path, monkeypatch):
    h = ac.hash_source(_db(tmp_path))
    ac.store(h, EXTRACTION)
    monkeypatch.setattr(ac, "_fingerprint", "different-code")
    assert ac.lookup(h) is None


def test_empty_or_failed_extraction_not_cached(tmp_path):
    h = ac.hash_source(_db(tmp_path))
    assert ac.store(h, {"tables": [], "queries": []}) is None
    assert ac.store(h, {"tables": [{"name": "x"}], "error": "boom"}) is None
    assert ac.lookup(h) is None


def test_expired_entry_removed(tmp_path):
    h = ac.hash_source(_db(tmp_path))
    ac.store(h, EXTRACTION)
    meta_path = settings.ANALYSIS_CACHE_DIR / ac.cache_key(h) / "meta.json"
    meta = json.loads(meta_path.read_text())
    meta["created_at"] = time.time() - 31 * 86400
    meta_path.write_text(json.dumps(meta))
    assert ac.lookup(h) is None
    assert not meta_path.exists()


def test_disabled_cache(tmp_path, monkeypatch):
    h = ac.hash_source(_db(tmp_path))
    monkeypatch.setattr(settings, "ANALYSIS_CACHE_ENABLED", False)
    assert ac.store(h, EXTRACTION) is None and ac.lookup(h) is None


def test_folder_source_hash_is_stable(tmp_path):
    d = tmp_path / "vba"
    d.mkdir()
    (d / "Module1.bas").write_text("Sub A()\nEnd Sub")
    (d / "Module2.bas").write_text("Sub B()\nEnd Sub")
    h1 = ac.hash_source(d)
    assert h1 == ac.hash_source(d)
    (d / "Module2.bas").write_text("Sub C()\nEnd Sub")
    assert ac.hash_source(d) != h1


def test_clear_one_and_all(tmp_path):
    h1 = ac.hash_source(_db(tmp_path, "a.accdb", b"one"))
    h2 = ac.hash_source(_db(tmp_path, "b.accdb", b"two"))
    ac.store(h1, EXTRACTION)
    ac.store(h2, EXTRACTION)
    inner = settings.OUTPUT_DIR / ".extract_cache"
    inner.mkdir(parents=True)
    (inner / "abc.v3-backend.json").write_text("{}")

    assert ac.clear(h1) == 1
    assert ac.lookup(h1) is None and ac.lookup(h2) is not None
    assert (inner / "abc.v3-backend.json").exists()  # per-app clear keeps inner cache

    assert ac.clear() == 1
    assert ac.lookup(h2) is None
    assert not (inner / "abc.v3-backend.json").exists()


def test_missing_source_returns_none(tmp_path):
    assert ac.hash_source(tmp_path / "nope.accdb") is None
    assert ac.lookup(None) is None
