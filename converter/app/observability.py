"""Operations: structured logging with correlation IDs, job/LLM metrics and
terminal reporting.

* ``job_id_var`` / ``request_id_var`` - context variables. Every log record gets
  ``job_id`` and ``request_id`` attributes through :class:`CorrelationFilter`.
* ``LOG_FORMAT=json`` switches the console to one-JSON-object-per-line logs;
  default is a coloured, human-readable terminal format.
* :class:`MetricsStore` - conversion time, per-step timings, job failure rate,
  and per-job / per-call LLM usage (tokens, cost, failures, cache hits).
  Persisted under ``storage/metrics`` so numbers survive restarts.
* Terminal banners: job start, each step, each LLM call, job summary,
  and a "all jobs + LLM usage" table.
"""
from __future__ import annotations

import contextvars
import json
import logging
import os
import sys
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any, Optional

job_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("job_id", default="-")
request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

logger = logging.getLogger("converter.ops")

_COLOR = sys.stdout.isatty() or os.environ.get("FORCE_COLOR") == "1"
_C = {
    "reset": "\033[0m", "dim": "\033[2m", "bold": "\033[1m",
    "red": "\033[31m", "green": "\033[32m", "yellow": "\033[33m",
    "blue": "\033[34m", "magenta": "\033[35m", "cyan": "\033[36m",
}
_LEVEL_COLOR = {"DEBUG": "dim", "INFO": "green", "WARNING": "yellow", "ERROR": "red", "CRITICAL": "red"}


def _c(text: str, color: str) -> str:
    return f"{_C[color]}{text}{_C['reset']}" if _COLOR else text


# ------------------------------------------------------------------ logging

class CorrelationFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.job_id = getattr(record, "job_id", None) or job_id_var.get()
        record.request_id = getattr(record, "request_id", None) or request_id_var.get()
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(record.created)),
            "level": record.levelname,
            "logger": record.name,
            "job_id": getattr(record, "job_id", "-"),
            "request_id": getattr(record, "request_id", "-"),
            "msg": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


class ConsoleFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        ts = time.strftime("%H:%M:%S", time.localtime(record.created))
        lvl = _c(f"{record.levelname:<7}", _LEVEL_COLOR.get(record.levelname, "reset"))
        jid = getattr(record, "job_id", "-")
        tag = _c(f"[job {jid[:8]}]", "cyan") if jid and jid != "-" else _c("[system]  ", "dim")
        line = f"{_c(ts, 'dim')} {lvl} {tag} {_c(record.name, 'magenta')}: {record.getMessage()}"
        if record.exc_info:
            line += "\n" + self.formatException(record.exc_info)
        return line


def configure_logging(level: int = logging.INFO) -> None:
    """Install the correlation-aware console handler on the ``converter`` and
    ``BRD``-related loggers (idempotent)."""
    fmt = JsonFormatter() if os.environ.get("LOG_FORMAT", "").lower() == "json" else ConsoleFormatter()
    for name in ("converter",):
        lg = logging.getLogger(name)
        for h in list(lg.handlers):
            if getattr(h, "_converter_console", False):
                lg.removeHandler(h)
        h = logging.StreamHandler(sys.stdout)
        h._converter_console = True  # type: ignore[attr-defined]
        h.addFilter(CorrelationFilter())
        h.setFormatter(fmt)
        lg.addHandler(h)
        lg.setLevel(level)
        lg.propagate = False


# ------------------------------------------------------------------ metrics

def _metrics_dir() -> Path:
    base = os.environ.get("A2J_METRICS_DIR")
    if base:
        return Path(base)
    return Path(__file__).resolve().parents[2] / "storage" / "metrics"


class MetricsStore:
    """Thread-safe in-memory metrics with JSON/JSONL persistence."""

    def __init__(self, directory: Optional[Path] = None, recent_calls: int = 200):
        self.dir = Path(directory or _metrics_dir())
        self.dir.mkdir(parents=True, exist_ok=True)
        self._jobs_file = self.dir / "jobs.json"
        self._llm_file = self.dir / "llm_calls.jsonl"
        self._totals_file = self.dir / "llm_totals.json"
        self._lock = threading.RLock()
        self.jobs: dict[str, dict[str, Any]] = {}
        self.recent_llm: deque[dict] = deque(maxlen=recent_calls)
        # Every LLM call, whether or not it belongs to a job (BRD, /api/llm/*, ...)
        self.llm_totals: dict[str, Any] = _empty_llm()
        self._load()

    # -- persistence
    def _load(self) -> None:
        try:
            if self._jobs_file.is_file():
                self.jobs = json.loads(self._jobs_file.read_text(encoding="utf-8"))
        except Exception:
            self.jobs = {}
        try:
            if self._totals_file.is_file():
                self.llm_totals.update(json.loads(self._totals_file.read_text(encoding="utf-8")))
            elif self._llm_file.is_file():  # first run after upgrade: rebuild from the call log
                for ln in self._llm_file.read_text(encoding="utf-8").splitlines():
                    try:
                        _add_llm(self.llm_totals, json.loads(ln))
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            if self._llm_file.is_file():
                lines = self._llm_file.read_text(encoding="utf-8").splitlines()[-self.recent_llm.maxlen:]
                for ln in lines:
                    self.recent_llm.append(json.loads(ln))
        except Exception:
            pass

    def _save_totals(self) -> None:
        try:
            self._totals_file.write_text(json.dumps(self.llm_totals, indent=2), encoding="utf-8")
        except OSError:
            logger.debug("could not persist LLM totals", exc_info=True)

    def _running_job_id(self) -> Optional[str]:
        """The only running job, used to attribute LLM calls made from worker
        threads that did not inherit the job's context variable."""
        running = [k for k, j in self.jobs.items() if j.get("status") == "running"]
        return running[0] if len(running) == 1 else None

    def _save_jobs(self) -> None:
        try:
            tmp = self._jobs_file.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.jobs, indent=2, default=str), encoding="utf-8")
            tmp.replace(self._jobs_file)
        except OSError:
            logger.debug("could not persist job metrics", exc_info=True)

    # -- jobs
    def _job(self, job_id: str) -> dict:
        return self.jobs.setdefault(job_id, {
            "job_id": job_id, "kind": "conversion", "status": "queued",
            "started_at": None, "finished_at": None, "duration_s": None,
            "current_step": None, "percentage": 0.0, "error": None,
            "steps": [], "llm": _empty_llm(),
        })

    def job_started(self, job_id: str, kind: str = "conversion") -> None:
        with self._lock:
            j = self._job(job_id)
            j.update(kind=kind, status="running", started_at=time.time(), finished_at=None,
                     duration_s=None, error=None, steps=[], llm=_empty_llm())
            j.pop("_failed", None)
            self._save_jobs()
        banner(f"JOB STARTED  {job_id}  ({kind})", "blue")

    def step(self, job_id: str, step: str, percentage: float = 0.0, message: str = "") -> None:
        now = time.time()
        closed = None
        with self._lock:
            j = self._job(job_id)
            steps = j["steps"]
            if steps and steps[-1]["name"] == step:
                steps[-1]["message"] = message
            else:
                if steps and steps[-1].get("ended_at") is None:
                    closed = self._close_step(steps[-1], now)
                steps.append({"name": step, "started_at": now, "ended_at": None,
                              "duration_s": None, "message": message, "llm": _empty_llm()})
            j["current_step"], j["percentage"] = step, percentage
            job_llm = dict(j["llm"])
            self._save_jobs()
        if closed:
            print_step_llm(closed, job_llm)

    @staticmethod
    def _close_step(s: dict, now: float) -> dict:
        s["ended_at"] = now
        s["duration_s"] = round(now - s["started_at"], 3)
        s.setdefault("llm", _empty_llm())
        return dict(s)

    def mark_failed(self, job_id: str, error: str = "") -> None:
        """Business-level failure (pipeline caught the error itself)."""
        with self._lock:
            j = self._job(job_id)
            j["_failed"] = True
            j["error"] = error or j.get("error")
            self._save_jobs()

    def job_finished(self, job_id: str, status: str, error: Optional[str] = None) -> None:
        now = time.time()
        with self._lock:
            j = self._job(job_id)
            if j.pop("_failed", False) and status == "completed":
                status, error = "failed", error or j.get("error")
            closed = None
            if j["steps"] and j["steps"][-1].get("ended_at") is None:
                closed = self._close_step(j["steps"][-1], now)
            j.update(status=status, finished_at=now, error=error,
                     duration_s=round(now - (j["started_at"] or now), 3))
            self._save_jobs()
        if closed:
            print_step_llm(closed, j["llm"])
        print_job_summary(j)
        print_all_jobs(self)

    # -- LLM
    def llm_call(self, *, task: Optional[str], prompt_ref: Optional[str], model: str = "",
                 prompt_tokens: int = 0, completion_tokens: int = 0, total_tokens: int = 0,
                 cost_usd: float = 0.0, latency_s: float = 0.0, cached: bool = False,
                 failed: bool = False, retries: int = 0, error: Optional[str] = None,
                 job_id: Optional[str] = None) -> None:
        jid = job_id or job_id_var.get()
        if jid == "-":
            jid = self._running_job_id() or "-"
        status = "failed" if failed else ("cached" if cached else "completed")
        event = {
            "ts": time.time(), "job_id": jid, "task": task or "default", "prompt_ref": prompt_ref,
            "model": model, "status": status, "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens, "total_tokens": total_tokens,
            "cost_usd": round(cost_usd, 6), "latency_s": round(latency_s, 3),
            "retries": retries, "error": error,
        }
        step_name = "-"
        job_llm = None
        with self._lock:
            self.recent_llm.append(event)
            if jid != "-":
                j = self._job(jid)
                buckets = [j["llm"]]
                if j["steps"] and j["steps"][-1].get("ended_at") is None:
                    cur = j["steps"][-1]
                    step_name = cur["name"]
                    buckets.append(cur.setdefault("llm", _empty_llm()))
                event["step"] = step_name
                for agg in buckets:
                    _add_llm(agg, event)
                job_llm = dict(j["llm"])
                self._save_jobs()
            else:
                event["step"] = "-"
            _add_llm(self.llm_totals, event)
            self._save_totals()
            try:
                with self._llm_file.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(event, default=str) + "\n")
            except OSError:
                pass
        color = {"failed": "red", "cached": "yellow", "completed": "green"}[status]
        running = (f" | job total: calls={job_llm['calls']} failed={job_llm['failed']} "
                   f"tokens={job_llm['total_tokens']} cost=${job_llm['cost_usd']:.4f}") if job_llm else ""
        logger.info("%s step=%s task=%s model=%s tokens=%d (in %d / out %d) cost=$%.4f latency=%.2fs retries=%d%s%s",
                    _c(f"LLM {status.upper()}", color), step_name, event["task"], model or "?", total_tokens,
                    prompt_tokens, completion_tokens, cost_usd, latency_s, retries,
                    f" error={error}" if error else "", running)

    # -- read API
    def summary(self) -> dict:
        with self._lock:
            jobs = list(self.jobs.values())
        done = [j for j in jobs if j["status"] in ("completed", "failed", "cancelled")]
        failed = [j for j in done if j["status"] == "failed"]
        durations = [j["duration_s"] for j in done if j.get("duration_s")]
        with self._lock:
            llm = dict(self.llm_totals)
        attributed = sum(j["llm"].get("calls", 0) for j in jobs)
        llm["unattributed"] = max(0, llm["calls"] - attributed)
        llm["cost_usd"] = round(llm["cost_usd"], 6)
        return {
            "jobs_total": len(jobs),
            "jobs_running": sum(1 for j in jobs if j["status"] == "running"),
            "jobs_completed": sum(1 for j in done if j["status"] == "completed"),
            "jobs_failed": len(failed),
            "failure_rate": round(len(failed) / len(done), 4) if done else 0.0,
            "avg_conversion_s": round(sum(durations) / len(durations), 2) if durations else 0.0,
            "max_conversion_s": round(max(durations), 2) if durations else 0.0,
            "llm": llm,
            "llm_failure_rate": round(llm["failed"] / llm["calls"], 4) if llm["calls"] else 0.0,
        }

    def list_jobs(self, limit: int = 50) -> list[dict]:
        with self._lock:
            jobs = sorted(self.jobs.values(), key=lambda j: j.get("started_at") or 0, reverse=True)
        return jobs[:limit]

    def get_job(self, job_id: str) -> Optional[dict]:
        with self._lock:
            return self.jobs.get(job_id)

    def recent_llm_calls(self, job_id: Optional[str] = None, limit: int = 50) -> list[dict]:
        with self._lock:
            calls = [c for c in self.recent_llm if not job_id or c["job_id"] == job_id]
        return list(reversed(calls))[:limit]

    def prometheus(self) -> str:
        s = self.summary()
        llm = s["llm"]
        lines = [
            "# TYPE a2j_jobs_total counter", f"a2j_jobs_total {s['jobs_total']}",
            "# TYPE a2j_jobs_failed_total counter", f"a2j_jobs_failed_total {s['jobs_failed']}",
            "# TYPE a2j_jobs_running gauge", f"a2j_jobs_running {s['jobs_running']}",
            "# TYPE a2j_job_failure_rate gauge", f"a2j_job_failure_rate {s['failure_rate']}",
            "# TYPE a2j_conversion_seconds_avg gauge", f"a2j_conversion_seconds_avg {s['avg_conversion_s']}",
            "# TYPE a2j_llm_calls_total counter", f"a2j_llm_calls_total {llm['calls']}",
            "# TYPE a2j_llm_failures_total counter", f"a2j_llm_failures_total {llm['failed']}",
            "# TYPE a2j_llm_cache_hits_total counter", f"a2j_llm_cache_hits_total {llm['cached']}",
            "# TYPE a2j_llm_tokens_total counter", f"a2j_llm_tokens_total {llm['total_tokens']}",
            "# TYPE a2j_llm_cost_usd_total counter", f"a2j_llm_cost_usd_total {llm['cost_usd']}",
        ]
        return "\n".join(lines) + "\n"


def _empty_llm() -> dict:
    return {"calls": 0, "completed": 0, "failed": 0, "cached": 0, "retries": 0,
            "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0,
            "cost_usd": 0.0, "latency_s": 0.0}


def _add_llm(agg: dict, event: dict) -> None:
    status = event.get("status", "completed")
    agg["calls"] = agg.get("calls", 0) + 1
    if status in ("completed", "failed", "cached"):
        agg[status] = agg.get(status, 0) + 1
    for k in ("retries", "prompt_tokens", "completion_tokens", "total_tokens"):
        agg[k] = agg.get(k, 0) + int(event.get(k) or 0)
    agg["cost_usd"] = round(agg.get("cost_usd", 0.0) + float(event.get("cost_usd") or 0), 6)
    agg["latency_s"] = round(agg.get("latency_s", 0.0) + float(event.get("latency_s") or 0), 3)


_store: Optional[MetricsStore] = None
_store_lock = threading.Lock()


def get_metrics() -> MetricsStore:
    global _store
    with _store_lock:
        if _store is None:
            _store = MetricsStore()
        return _store


# ------------------------------------------------------------------ terminal output

def _out(text: str = "") -> None:
    try:
        print(text, flush=True)
    except Exception:
        pass


def banner(text: str, color: str = "cyan") -> None:
    bar = "=" * 78
    _out(_c(bar, color))
    _out(_c(f"  {text}", "bold"))
    _out(_c(bar, color))


def _fmt_s(v: Optional[float]) -> str:
    return "-" if v is None else f"{v:.1f}s"


def print_step_llm(s: dict, job_llm: Optional[dict] = None) -> None:
    """One line when a step ends: its duration + LLM usage within that step."""
    llm = s.get("llm") or _empty_llm()
    fail = _c(f"failed={llm['failed']}", "red" if llm["failed"] else "reset")
    line = (f"  ✔ STEP DONE {s['name']:<26} {_fmt_s(s.get('duration_s')):>7} | "
            f"LLM calls={llm['calls']} ok={llm['completed']} {fail} cached={llm['cached']} "
            f"tokens={llm['total_tokens']} cost=${llm['cost_usd']:.4f}")
    if job_llm:
        line += _c(f" | job so far: calls={job_llm['calls']} tokens={job_llm['total_tokens']} "
                   f"cost=${job_llm['cost_usd']:.4f}", "dim")
    _out(_c(line, "cyan") if not llm["failed"] else line)


def print_job_summary(j: dict) -> None:
    color = {"completed": "green", "failed": "red"}.get(j["status"], "yellow")
    banner(f"JOB {j['status'].upper()}  {j['job_id']}  in {_fmt_s(j.get('duration_s'))}", color)
    _out(_c("  Steps (end-to-end migration) with LLM usage per step:", "bold"))
    _out(_c(f"   {'#':>2}  {'STEP':<28} {'TIME':>8} {'LLM':>4} {'OK':>4} {'FAIL':>4} {'CACHE':>5} "
            f"{'TOKENS':>8} {'COST $':>9}  MESSAGE", "bold"))
    for i, s in enumerate(j.get("steps", []), 1):
        sl = s.get("llm") or _empty_llm()
        fail = _c(f"{sl['failed']:>4}", "red") if sl["failed"] else f"{sl['failed']:>4}"
        _out(f"   {i:>2}. {s['name'][:28]:<28} {_fmt_s(s.get('duration_s')):>8} {sl['calls']:>4} "
             f"{sl['completed']:>4} {fail} {sl['cached']:>5} {sl['total_tokens']:>8} "
             f"{sl['cost_usd']:>9.4f}  {(s.get('message') or '')[:50]}")
    llm = j.get("llm") or _empty_llm()
    _out(_c("  LLM usage for this job:", "bold"))
    _out(f"     calls={llm['calls']}  completed={llm['completed']}  "
         + _c(f"failed={llm['failed']}", "red" if llm["failed"] else "reset")
         + f"  cached={llm['cached']}  retries={llm['retries']}")
    _out(f"     tokens={llm['total_tokens']} (in {llm['prompt_tokens']} / out {llm['completion_tokens']})"
         f"  cost=${llm['cost_usd']:.4f}  llm_time={llm['latency_s']:.1f}s")
    if j.get("error"):
        _out(_c(f"  Error: {j['error']}", "red"))


def print_all_jobs(store: Optional[MetricsStore] = None, limit: int = 15) -> None:
    store = store or get_metrics()
    s = store.summary()
    banner("ALL JOBS & LLM USAGE", "magenta")
    hdr = f"  {'JOB':<10} {'STATUS':<10} {'TIME':>8} {'STEP':<24} {'LLM':>5} {'FAIL':>5} {'TOKENS':>9} {'COST $':>9}"
    _out(_c(hdr, "bold"))
    for j in store.list_jobs(limit):
        llm = j.get("llm") or _empty_llm()
        _out(f"  {j['job_id'][:8]:<10} {j['status']:<10} {_fmt_s(j.get('duration_s')):>8} "
             f"{(j.get('current_step') or '-')[:24]:<24} {llm['calls']:>5} {llm['failed']:>5} "
             f"{llm['total_tokens']:>9} {llm['cost_usd']:>9.4f}")
    llm = s["llm"]
    _out(_c(f"  Totals: jobs={s['jobs_total']} completed={s['jobs_completed']} failed={s['jobs_failed']} "
            f"failure_rate={s['failure_rate']:.0%} avg_time={s['avg_conversion_s']}s", "bold"))
    _out(_c(f"  LLM:    calls={llm['calls']} failed={llm['failed']} ({s['llm_failure_rate']:.0%}) "
            f"cached={llm['cached']} tokens={llm['total_tokens']} cost=${llm['cost_usd']:.4f}", "bold"))
    _out("=" * 78)
