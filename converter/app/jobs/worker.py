"""Arq worker (only used when A2J_JOB_QUEUE=arq).

    arq converter.app.jobs.worker.WorkerSettings

Progress is written to the jobs table by the pipeline, so the API/WebSocket
can report it regardless of which process runs the job.
"""
from __future__ import annotations

from converter.app import settings


async def run_conversion(ctx, job_id: str) -> None:
    from converter.app.api.main import run_conversion_job

    await run_conversion_job(job_id)


async def startup(ctx) -> None:
    from converter.app.database import init_database

    await init_database()


async def shutdown(ctx) -> None:
    from converter.app.database import close_database

    await close_database()


class WorkerSettings:
    functions = [run_conversion]
    on_startup = startup
    on_shutdown = shutdown
    max_tries = settings.JOB_MAX_RETRIES + 1
    job_timeout = settings.JOB_TIMEOUT_SECONDS
    allow_abort_jobs = True
    max_jobs = settings.JOB_CONCURRENCY

    try:
        from arq.connections import RedisSettings

        redis_settings = RedisSettings.from_dsn(settings.REDIS_URL)
    except ImportError:  # arq not installed: module still importable
        pass
