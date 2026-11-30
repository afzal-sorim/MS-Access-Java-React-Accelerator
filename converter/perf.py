"""Lightweight performance helpers: timing metrics, a file-JSON cache and pagination.

* ``metrics`` records API latency per route and migration stage durations.
* ``load_json_cached`` parses big extraction files once per (path, mtime, size).
* ``paginate`` slices large lists so responses stay small.
"""
from __future__ import annotations

import json
import threading
import time
from collections import OrderedDict, defaultdict
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Optional


class Metrics:
    def __init__(self, max_samples: int = 500) -> None:
        self._lock = threading.Lock()
        self._max = max_samples
        self._routes: dict[str, list[float]] = defaultdict(list)
        self._stages: dict[str, dict[str, float]] = {}      # job_id -> stage -> seconds
        self._jobs: dict[str, float] = {}                    # job_id -> total seconds

    def record_request(self, route: str, seconds: float) -> None:
        with self._lock:
            s = self._routes[route]
            s.append(seconds)
            if len(s) > self._max:
                del s[: len(s) - self._max]

    def record_stage(self, job_id: str, stage: str, seconds: float) -> None:
        with self._lock:
            self._stages.setdefault(job_id, {})[stage] = round(seconds, 3)
            if len(self._stages) > 200:                       # bound memory
                self._stages.pop(next(iter(self._stages)))

    def record_job(self, job_id: str, seconds: float) -> None:
        with self._lock:
            self._jobs[job_id] = round(seconds, 3)
            if len(self._jobs) > 200:
                self._jobs.pop(next(iter(self._jobs)))

    @contextmanager
    def stage(self, job_id: str, name: str) -> Iterator[None]:
        t = time.perf_counter()
        try:
            yield
        finally:
            self.record_stage(job_id, name, time.perf_counter() - t)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            routes = {}
            for r, vals in self._routes.items():
                v = sorted(vals)
                n = len(v)
                routes[r] = {
                    "count": n,
                    "avg_ms": round(sum(v) / n * 1000, 2),
                    "p95_ms": round(v[min(n - 1, int(n * 0.95))] * 1000, 2),
                    "max_ms": round(v[-1] * 1000, 2),
                }
            return {"routes": routes, "migration_stages": dict(self._stages),
                    "migration_total_seconds": dict(self._jobs)}


metrics = Metrics()

# ------------------------------------------------------------------ JSON file cache

_json_cache: "OrderedDict[tuple, Any]" = OrderedDict()
_json_lock = threading.Lock()
_JSON_CACHE_MAX = 8


def load_json_cached(path: str | Path) -> Optional[Any]:
    """Parse a JSON file once per (path, mtime, size); None if missing/invalid."""
    p = Path(path)
    try:
        st = p.stat()
    except OSError:
        return None
    key = (str(p), st.st_mtime_ns, st.st_size)
    with _json_lock:
        if key in _json_cache:
            _json_cache.move_to_end(key)
            return _json_cache[key]
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    with _json_lock:
        _json_cache[key] = data
        while len(_json_cache) > _JSON_CACHE_MAX:
            _json_cache.popitem(last=False)
    return data


def paginate(items: list, offset: int = 0, limit: Optional[int] = None) -> tuple[list, dict[str, Any]]:
    """Return (page, meta). ``limit`` None/0 means everything (backward compatible)."""
    total = len(items)
    offset = max(0, offset)
    if not limit or limit <= 0:
        return items[offset:], {"total": total, "offset": offset, "limit": None, "has_more": False}
    limit = min(limit, 1000)
    page = items[offset: offset + limit]
    return page, {"total": total, "offset": offset, "limit": limit, "has_more": offset + limit < total}
