"""Background job queue with status, progress, retries, timeout and cancellation.

Backends (``A2J_JOB_QUEUE``):

* ``inprocess`` (default) - asyncio workers inside the API process. No extra
  infrastructure; jobs are lost if the process restarts (unfinished job rows
  are marked FAILED on the next start-up by the API lifespan).
* ``arq`` - Redis-backed (``REDIS_URL``); run workers separately with
  ``arq converter.app.jobs.worker.WorkerSettings``. Survives API restarts
  and scales horizontally.

Job business state (EXTRACTING, GENERATING_...) stays in the jobs table; this
module tracks *execution* state: queued -> running -> completed|failed|cancelled.
"""
from __future__ import annotations

import asyncio
import logging
import time
import uuid
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Awaitable, Callable, Optional

logger = logging.getLogger("converter.jobs.queue")

JobFunc = Callable[..., Awaitable[Any]]


class ExecStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    RETRYING = "retrying"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def terminal(self) -> bool:
        return self in (ExecStatus.COMPLETED, ExecStatus.FAILED, ExecStatus.CANCELLED)


@dataclass
class QueuedJob:
    job_id: str
    kind: str
    status: ExecStatus = ExecStatus.QUEUED
    progress: float = 0.0
    message: str = ""
    attempts: int = 0
    max_retries: int = 0
    error: Optional[str] = None
    enqueued_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    finished_at: Optional[float] = None
    # internal
    func: Optional[JobFunc] = field(default=None, repr=False)
    args: tuple = field(default=(), repr=False)
    kwargs: dict = field(default_factory=dict, repr=False)
    task: Optional[asyncio.Task] = field(default=None, repr=False)

    def to_dict(self) -> dict:
        d = asdict(self)
        for k in ("func", "args", "kwargs", "task"):
            d.pop(k, None)
        d["status"] = self.status.value
        return d


class InProcessJobQueue:
    """asyncio worker pool. Safe default for dev and single-instance deploys."""

    backend = "inprocess"

    def __init__(self, concurrency: int = 1, max_retries: int = 0,
                 timeout_seconds: Optional[float] = None, backoff_seconds: float = 2.0,
                 history_limit: int = 500):
        self.concurrency = max(1, concurrency)
        self.default_max_retries = max(0, max_retries)
        self.timeout = timeout_seconds if timeout_seconds and timeout_seconds > 0 else None
        self.backoff = backoff_seconds
        self.history_limit = history_limit
        self._queue: asyncio.Queue[str] = asyncio.Queue()
        self._jobs: dict[str, QueuedJob] = {}
        self._workers: list[asyncio.Task] = []
        self._stopping = False

    # ---------------------------------------------------------- lifecycle
    async def start(self) -> None:
        if self._workers:
            return
        self._stopping = False
        self._workers = [asyncio.create_task(self._worker(i), name=f"job-worker-{i}")
                         for i in range(self.concurrency)]
        logger.info("Job queue started: backend=inprocess concurrency=%d retries=%d timeout=%s",
                    self.concurrency, self.default_max_retries, self.timeout)

    async def stop(self) -> None:
        self._stopping = True
        for job in self._jobs.values():
            if job.task and not job.task.done():
                job.task.cancel()
        for w in self._workers:
            w.cancel()
        await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers = []

    # ---------------------------------------------------------- API
    async def enqueue(self, func: JobFunc, *args, job_id: Optional[str] = None,
                      kind: str = "conversion", max_retries: Optional[int] = None,
                      **kwargs) -> QueuedJob:
        job_id = job_id or uuid.uuid4().hex
        existing = self._jobs.get(job_id)
        if existing and not existing.status.terminal:
            raise ValueError(f"Job {job_id} is already {existing.status.value}")
        job = QueuedJob(job_id=job_id, kind=kind, func=func, args=args, kwargs=kwargs,
                        max_retries=self.default_max_retries if max_retries is None else max_retries)
        self._jobs[job_id] = job
        self._trim_history()
        await self._queue.put(job_id)
        if not self._workers:  # lazily start (e.g. in tests without lifespan)
            await self.start()
        return job

    def get(self, job_id: str) -> Optional[QueuedJob]:
        return self._jobs.get(job_id)

    def list(self) -> list[QueuedJob]:
        return sorted(self._jobs.values(), key=lambda j: j.enqueued_at, reverse=True)

    def set_progress(self, job_id: str, percent: Optional[float] = None, message: str = "") -> None:
        job = self._jobs.get(job_id)
        if job and not job.status.terminal:
            if percent is not None:
                job.progress = max(0.0, min(100.0, float(percent)))
            if message:
                job.message = message

    async def cancel(self, job_id: str) -> bool:
        job = self._jobs.get(job_id)
        if not job or job.status.terminal:
            return False
        if job.task and not job.task.done():
            job.task.cancel()  # running: CancelledError is raised inside the job
        else:
            self._finish(job, ExecStatus.CANCELLED, "Cancelled before start")
        return True

    def stats(self) -> dict:
        counts: dict[str, int] = {}
        for j in self._jobs.values():
            counts[j.status.value] = counts.get(j.status.value, 0) + 1
        return {"backend": self.backend, "concurrency": self.concurrency,
                "pending": self._queue.qsize(), "counts": counts}

    # ---------------------------------------------------------- internals
    async def _worker(self, index: int) -> None:
        while True:
            job_id = await self._queue.get()
            try:
                job = self._jobs.get(job_id)
                if job and job.status in (ExecStatus.QUEUED, ExecStatus.RETRYING):
                    await self._execute(job)
            except asyncio.CancelledError:
                raise
            except Exception:  # never let a worker die
                logger.exception("Worker %d crashed on job %s", index, job_id)
            finally:
                self._queue.task_done()

    async def _execute(self, job: QueuedJob) -> None:
        from converter.app.observability import get_metrics, job_id_var
        token = job_id_var.set(job.job_id)
        get_metrics().job_started(job.job_id, job.kind)
        try:
            await self._execute_inner(job)
        finally:
            try:
                get_metrics().job_finished(job.job_id, job.status.value, job.error)
            except Exception:
                logger.debug("metrics finish failed", exc_info=True)
            job_id_var.reset(token)

    async def _execute_inner(self, job: QueuedJob) -> None:
        while True:
            job.attempts += 1
            job.status = ExecStatus.RUNNING
            job.started_at = job.started_at or time.time()
            coro = job.func(*job.args, **job.kwargs)
            if self.timeout:
                coro = asyncio.wait_for(coro, self.timeout)
            job.task = asyncio.create_task(coro, name=f"job-{job.job_id}")
            try:
                await job.task
            except asyncio.CancelledError:
                if self._stopping:
                    self._finish(job, ExecStatus.CANCELLED, "Server shutting down")
                    raise
                if job.task.cancelled():  # cancelled via cancel()
                    self._finish(job, ExecStatus.CANCELLED, "Cancelled by user")
                    return
                raise
            except Exception as exc:
                msg = "Timed out" if isinstance(exc, asyncio.TimeoutError) else f"{type(exc).__name__}: {exc}"
                if job.attempts <= job.max_retries:
                    delay = self.backoff * (2 ** (job.attempts - 1))
                    job.status, job.error = ExecStatus.RETRYING, msg
                    logger.warning("Job %s attempt %d failed (%s); retrying in %.1fs",
                                   job.job_id, job.attempts, msg, delay)
                    await asyncio.sleep(delay)
                    if job.status is ExecStatus.CANCELLED:
                        return
                    continue
                logger.error("Job %s failed after %d attempt(s): %s", job.job_id, job.attempts, msg)
                self._finish(job, ExecStatus.FAILED, msg)
                return
            else:
                job.progress = 100.0
                self._finish(job, ExecStatus.COMPLETED)
                return

    def _finish(self, job: QueuedJob, status: ExecStatus, error: Optional[str] = None) -> None:
        job.status = status
        job.finished_at = time.time()
        if error:
            job.error = error
        job.func, job.args, job.kwargs = None, (), {}

    def _trim_history(self) -> None:
        if len(self._jobs) <= self.history_limit:
            return
        done = sorted((j for j in self._jobs.values() if j.status.terminal), key=lambda j: j.enqueued_at)
        for j in done[: len(self._jobs) - self.history_limit]:
            self._jobs.pop(j.job_id, None)


class ArqJobQueue:
    """Redis/Arq adapter. Functions are referenced by name (see jobs/worker.py)."""

    backend = "arq"

    def __init__(self, redis_url: str, max_retries: int = 0):
        self.redis_url = redis_url
        self.default_max_retries = max_retries
        self._pool = None

    async def start(self) -> None:
        from arq import create_pool
        from arq.connections import RedisSettings

        self._pool = await create_pool(RedisSettings.from_dsn(self.redis_url))
        logger.info("Job queue started: backend=arq redis=%s", self.redis_url)

    async def stop(self) -> None:
        if self._pool is not None:
            await self._pool.close()

    async def enqueue(self, func: JobFunc, *args, job_id: Optional[str] = None,
                      kind: str = "conversion", max_retries: Optional[int] = None, **kwargs):
        name = getattr(func, "arq_name", None) or func.__name__
        return await self._pool.enqueue_job(name, *args, _job_id=job_id, **kwargs)

    async def _job(self, job_id: str):
        from arq.jobs import Job
        return Job(job_id, self._pool)

    def get(self, job_id: str):  # status is async in arq; use get_async
        return None

    async def get_async(self, job_id: str) -> Optional[dict]:
        job = await self._job(job_id)
        status = await job.status()
        return {"job_id": job_id, "status": getattr(status, "value", str(status))}

    def list(self) -> list:
        return []

    def set_progress(self, *_a, **_k) -> None:  # progress is persisted in the jobs table
        pass

    async def cancel(self, job_id: str) -> bool:
        job = await self._job(job_id)
        return bool(await job.abort(timeout=5))

    def stats(self) -> dict:
        return {"backend": self.backend, "redis": self.redis_url}


_queue: Optional[Any] = None


def get_job_queue():
    """Process-wide queue configured from settings."""
    global _queue
    if _queue is None:
        from converter.app import settings

        if settings.JOB_QUEUE_BACKEND == "arq":
            _queue = ArqJobQueue(settings.REDIS_URL, settings.JOB_MAX_RETRIES)
        else:
            _queue = InProcessJobQueue(
                concurrency=settings.JOB_CONCURRENCY,
                max_retries=settings.JOB_MAX_RETRIES,
                timeout_seconds=settings.JOB_TIMEOUT_SECONDS,
            )
    return _queue


def set_job_queue(queue) -> None:
    global _queue
    _queue = queue
