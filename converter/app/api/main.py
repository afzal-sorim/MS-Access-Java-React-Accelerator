"""FastAPI Backend for MS Access Converter - spec section 63.

Provides REST API for:
- File upload
- Conversion orchestration
- Streaming progress
- Job management
- LLM orchestration
- Build subprocess control
- Report APIs
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import shutil
import sys
import time
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime
from pathlib import Path

# Configure logging for backend
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
import asyncio

class SuppressWinError10054Filter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        return not ("10054" in msg or "_call_connection_lost" in msg or "ConnectionResetError" in msg)


def _suppress_winerror_10054():
    if os.name == "nt":
        try:
            logging.getLogger("asyncio").addFilter(SuppressWinError10054Filter())
            logging.getLogger("asyncio").setLevel(logging.CRITICAL)
            loop = asyncio.get_event_loop()
            old_handler = loop.get_exception_handler()
            def new_handler(l, ctx):
                exc = ctx.get("exception")
                if isinstance(exc, ConnectionResetError) or (isinstance(exc, OSError) and getattr(exc, "winerror", None) == 10054):
                    return
                if old_handler:
                    old_handler(l, ctx)
                else:
                    l.default_exception_handler(ctx)
            loop.set_exception_handler(new_handler)
        except Exception:
            pass
_suppress_winerror_10054()
# Guarantee pipeline logs reach the terminal even if uvicorn reconfigured the
# root logger: give the converter namespace its own correlation-aware handler
# (job_id on every line; LOG_FORMAT=json for structured output).
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from converter.app.observability import configure_logging as _configure_logging
_configure_logging()
logger = logging.getLogger("converter.api")

# Load .env file at startup
def load_dotenv():
    import os
    env_path = Path(__file__).parents[2] / ".env"
    if env_path.exists():
        try:
            for line in env_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip("'\"")
                    if key:
                        os.environ[key] = val
        except Exception:
            pass

load_dotenv()
from typing import Any, Optional

from fastapi import (
    FastAPI, File, UploadFile, HTTPException, BackgroundTasks,
    WebSocket, WebSocketDisconnect, Depends, Query, Request, Form
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from converter.app.perf import metrics as perf_metrics, load_json_cached, paginate
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager

# Import converter modules
import sys
_root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_root))
sys.path.insert(0, str(_root / "BRD"))

from converter.app.database import (
    init_database, close_database, get_db_session, get_session,
    JobRepository, ExtractionRepository, IRRepository,
    DependencyGraphRepository, SupportabilityRepository,
    BuildLogRepository, LLMCacheRepository,
    ExternalDependencyRepository, UserRepository,
    JobModel, JobState, JobError, JobProgress, JobResult
)
from converter.app.api.auth.router import router as auth_router
from converter.app.api.workbench import router as workbench_router
from BRD.api.router import router as brd_router
from converter.app.jobs.models import MigrationJob as PydanticMigrationJob
from converter.app.access.extractor import run_extraction
from converter.app.access import analysis_cache
import functools
from converter.app.access.vba_files import (
    VBA_UPLOAD_EXTENSIONS,
    is_vba_source,
    run_vba_extraction,
)
from converter.app.access.merge import (
    FRONTEND_EXTENSIONS,
    MergeError,
    merge_split_database,
)
from converter.app.access.local_source import (
    LocalSourceError,
    SOURCE_MODE_LOCAL,
    SOURCE_MODE_UPLOAD,
    discover_open_databases,
    discover_recent_databases,
    normalize_runtime_copy,
    probe_capability,
    resolve_local_source,
    stage_local_source,
)
from converter.app.ir.builder import build_ir
from converter.app.graph.builder import build_dependency_graph, DependencyGraph
from converter.app.supportability.engine import analyze_supportability, SupportabilityEngine
from converter.app.generators.database.postgres import generate_schema
from converter.app.generators.spring import generate_spring_boot
from converter.app.generators.react import generate_react
from converter.app.analyzers.business_rules import extract_business_rules
from converter.app.analyzers.functionality_summarizer import summarize_functionalities
from converter.app.analyzers.table_classifier import count_migratable_tables, is_excluded_table
from converter.app.build.validator import validate_project, BuildStatus as ValidatorBuildStatus
from converter.app.build.pipeline import (
    BuildValidator as PipelineBuildValidator,
    BuildRepair,
    BuildPhase,
    BuildStatus as PipelineBuildStatus,
    validate_generated_project,
    attempt_build_repair,
)


# ---------------------------------------------------------------- Lifespan

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("============================================================")
    logger.info("MS Access Converter Backend API starting up...")
    logger.info("============================================================")

    # Startup DB
    await init_database()
    logger.info("✓ Database initialized successfully.")

    # Initialize and log LLM Connection and Connected Model
    try:
        from converter.app.llm.provider import get_default_provider
        default_provider = get_default_provider()
        cfg = default_provider.config
        p_name = cfg.provider_type.value.upper() if cfg.provider_type else "OLLAMA"
        if os.environ.get("LLM_PROVIDER", "ollama").strip().lower() in ("ollama", "local"):
            p_name = "OLLAMA (Local LLM)"
        logger.info("------------------------------------------------------------")
        logger.info("✓ LLM Connection Initialized successfully:")
        logger.info("  • Provider:        %s", p_name)
        logger.info("  • Connected Model: %s", cfg.model)
        logger.info("  • Base URL:        %s", cfg.base_url)
        logger.info("  • Temperature:     %.2f", cfg.temperature)
        logger.info("  • Max Tokens:      %d", cfg.max_tokens)
        logger.info("------------------------------------------------------------")
    except Exception as e:
        logger.warning("! LLM Connection initialization notice: %s", e)

    # Background job queue + storage retention
    from converter.app.jobs.queue import get_job_queue
    from converter.app.storage import start_cleanup_task
    queue = get_job_queue()
    if queue.backend == "inprocess":
        await _recover_orphaned_jobs()
    await queue.start()
    cleanup_task = start_cleanup_task()
    try:
        from converter.app.observability import get_metrics, print_all_jobs
        if get_metrics().jobs:
            print_all_jobs()
    except Exception as e:
        logger.debug("startup metrics print failed: %s", e)

    yield

    # Shutdown
    if cleanup_task:
        cleanup_task.cancel()
    await queue.stop()
    await close_database()
    logger.info("MS Access Converter Backend API shut down.")


async def _recover_orphaned_jobs() -> None:
    """In-process jobs die with the process: mark unfinished ones as FAILED."""
    from sqlalchemy import update as sa_update
    try:
        async with get_session() as session:
            result = await session.execute(
                sa_update(JobModel)
                .where(JobModel.state.notin_([JobState.COMPLETED.value, JobState.FAILED.value]))
                .values(state=JobState.FAILED.value, error={
                    "code": "INTERRUPTED",
                    "message": "Job was interrupted by a server restart. Please resubmit.",
                }))
            await session.commit()
            if result.rowcount:
                logger.warning("Marked %d interrupted job(s) as FAILED", result.rowcount)
    except Exception as e:
        logger.warning("Could not recover orphaned jobs: %s", e)


# ---------------------------------------------------------------- models

class ConversionConfig(BaseModel):
    """Configuration for conversion."""
    project_name: str = "ConvertedApplication"
    base_package: str = "com.generated.app"
    java_version: int = 25
    spring_boot_version: str = "4.1.0"
    react_version: str = "19.2.8"
    node_version: int = 24
    postgres_version: str = "18"
    frontend_framework: str = "react"

    @field_validator("frontend_framework")
    @classmethod
    def validate_frontend_framework(cls, v: str) -> str:
        if v and str(v).lower() not in ("react", "angular"):
            raise ValueError("frontend_framework must be 'react' or 'angular'")
        return str(v or "react").lower()

    authentication_strategy: str = "jwt"
    report_strategy: str = "pdf"
    migration_strategy: str = "flyway"
    ui_style: str = "classic"
    ui_reasoning: str = "automatic"
    # Optional database naming (Strategy page). Empty = normal flow.
    db_region: str = ""
    db_schema_name: str = ""
    # Migration scope (Step 1 checkboxes). Unselected layers are skipped
    # entirely — no generation, no LLM calls.
    generate_frontend: bool = True
    generate_backend: bool = True
    generate_database: bool = True
    # Reuse a cached analysis of the same application (same file contents).
    # Set to False to force a fresh MS Access extraction.
    use_analysis_cache: bool = True


SCOPE_FILE_NAME = ".scope.json"
NO_CACHE_MARKER = ".no-cache"
SOURCE_HASH_FILE = ".source_hash"


class _SkipValidation(Exception):
    """Internal signal: build validation not applicable for this scope."""


def _read_job_scope(job_dir: Path) -> dict:
    """Return the migration scope saved for a job (defaults to everything)."""
    scope = {"frontend": True, "backend": True, "database": True}
    try:
        data = json.loads((job_dir / SCOPE_FILE_NAME).read_text(encoding="utf-8"))
        scope.update({k: bool(v) for k, v in data.items() if k in scope})
    except Exception:
        pass
    return scope


class JobCreateRequest(BaseModel):
    """Request to create a new job."""
    config: ConversionConfig


class LocalPathRequest(BaseModel):
    """A local filesystem path to an Access database on the backend machine."""
    path: str


class LocalJobRequest(BaseModel):
    """Request to convert a database picked directly from the local machine."""
    path: str
    config: Optional[ConversionConfig] = None


class RegenerateRequest(BaseModel):
    """Request to regenerate code from an already-analysed job."""
    config: Optional[ConversionConfig] = None


class JobResponse(BaseModel):
    """Response with job details."""
    id: str
    state: JobState
    progress: JobProgress
    created_at: datetime
    source_file: Optional[str] = None
    source_mode: str = SOURCE_MODE_UPLOAD
    source_origin: Optional[str] = None
    result: Optional[JobResult] = None
    error: Optional[dict] = None
    statistics: dict[str, Any] = {}

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------- app

app = FastAPI(
    title="MS Access Converter API",
    description="Convert MS Access applications to Spring Boot + React + PostgreSQL",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=1024)


@app.middleware("http")
async def _timing_middleware(request, call_next):
    t = time.perf_counter()
    response = await call_next(request)
    dt = time.perf_counter() - t
    route = request.scope.get("route")
    path = getattr(route, "path", None) or request.url.path   # templated, low-cardinality
    perf_metrics.record_request(f"{request.method} {path}", dt)
    response.headers["X-Process-Time-ms"] = f"{dt * 1000:.1f}"
    return response


@app.get("/api/metrics/performance")
async def performance_metrics():
    """API latency per route (avg/p95/max) and migration stage/total durations."""
    return perf_metrics.snapshot()


from converter.app import settings as app_settings
from converter.app.api.security import (
    AuthMiddleware,
    RateLimitMiddleware,
    sanitize_filename,
    save_upload_stream,
)

app.add_middleware(AuthMiddleware)
app.add_middleware(RateLimitMiddleware)


@app.middleware("http")
async def correlation_middleware(request: Request, call_next):
    """Attach X-Request-ID (and job_id when in the path) to every log line."""
    from converter.app.observability import job_id_var, request_id_var
    rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    t1 = request_id_var.set(rid)
    m = re.search(r"/jobs/([0-9a-fA-F-]{6,})", request.url.path)
    t2 = job_id_var.set(m.group(1)) if m else None
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        return response
    finally:
        if t2 is not None:
            job_id_var.reset(t2)
        request_id_var.reset(t1)

# CORS is added last so it wraps auth/rate-limit responses (401/429 keep CORS headers).
app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.CORS_ORIGINS,
    allow_origin_regex=app_settings.CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With", "X-Request-ID"],
    expose_headers=["Content-Disposition", "Retry-After", "X-Request-ID"],
)

# Include auth router
app.include_router(auth_router, prefix="/api")

# Include BRD router
app.include_router(brd_router, prefix="/api")
app.include_router(workbench_router, prefix="/api")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Global unhandled exception on %s: %s", request.url.path, exc)
    origin = request.headers.get("origin") or ""
    headers = {}
    if origin and (origin in app_settings.CORS_ORIGINS or (
            app_settings.CORS_ORIGIN_REGEX and re.match(app_settings.CORS_ORIGIN_REGEX, origin))):
        headers = {
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Credentials": "true",
            "Vary": "Origin",
        }
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc) or "Internal Server Error"},
        headers=headers,
    )

# Paths (anchored to the repo root; override with A2J_* env vars)
from converter.app import settings as _settings
UPLOAD_DIR = _settings.UPLOAD_DIR
OUTPUT_DIR = _settings.OUTPUT_DIR
_settings.ensure_dirs()


# ---------------------------------------------------------------- Database dependency

get_db = get_db_session


# ---------------------------------------------------------------- WebSocket manager

class ConnectionManager:
    """Manage WebSocket connections for progress updates."""

    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, job_id: str):
        await websocket.accept()
        if job_id not in self.active_connections:
            self.active_connections[job_id] = []
        self.active_connections[job_id].append(websocket)

    def disconnect(self, websocket: WebSocket, job_id: str):
        if job_id in self.active_connections:
            self.active_connections[job_id].remove(websocket)
            if not self.active_connections[job_id]:
                del self.active_connections[job_id]

    async def broadcast(self, job_id: str, message: dict):
        # Mirror progress into the job queue's execution status.
        try:
            from converter.app.jobs.queue import get_job_queue
            get_job_queue().set_progress(job_id, message.get("percentage"), message.get("message") or "")
        except Exception:
            pass
        if job_id in self.active_connections:
            for connection in self.active_connections[job_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    pass


manager = ConnectionManager()

# Serialize pipeline execution to avoid SQLite "database is locked" errors
# when multiple jobs are submitted concurrently.
_pipeline_lock = asyncio.Lock()


# ---------------------------------------------------------------- Conversion Pipeline

async def run_conversion_pipeline(job_id: str, db: AsyncSession):
    """Run the full conversion pipeline for a job using database repositories."""
    async with _pipeline_lock:
        _t0 = time.perf_counter()
        try:
            await _run_conversion_pipeline_locked(job_id, db)
        finally:
            _total = time.perf_counter() - _t0
            perf_metrics.record_job(job_id, _total)
            logger.info("[perf] job %s migration took %.2fs; stages=%s", job_id[:8], _total,
                        perf_metrics.snapshot()["migration_stages"].get(job_id, {}))


async def run_conversion_job(job_id: str) -> None:
    """Queue entrypoint: owns its DB session (never reuse a request session)
    and records cancellation on the job row."""
    try:
        async with get_session() as session:
            await run_conversion_pipeline(job_id, session)
    except asyncio.CancelledError:
        logger.warning("Job %s cancelled", job_id)
        try:
            async with get_session() as session:
                repo = JobRepository(session)
                job = await repo.get_simple(job_id)
                if job and job.state not in (JobState.COMPLETED.value, JobState.FAILED.value):
                    job.transition_to(JobState.FAILED)
                    job.error = {"code": "CANCELLED", "message": "Job cancelled by user."}
                    await repo.update(job)
                    await session.commit()
        except Exception as e:
            logger.warning("Could not record cancellation for job %s: %s", job_id, e)
        await manager.broadcast(job_id, {"state": JobState.FAILED.value, "error": "Job cancelled by user."})
        raise
    else:
        # Persist outputs to durable storage when configured (e.g. S3 on Render).
        try:
            from converter.app.storage import get_storage
            storage = get_storage()
            if storage.durable:
                job_dir = OUTPUT_DIR / job_id
                if job_dir.exists():
                    await asyncio.to_thread(storage.upload_dir, job_dir, f"outputs/{job_id}")
        except Exception as e:
            logger.warning("Could not persist outputs for job %s: %s", job_id, e)


run_conversion_job.arq_name = "run_conversion"  # name registered in jobs/worker.py


async def _run_conversion_pipeline_locked(job_id: str, db: AsyncSession):
    job_repo = JobRepository(db)
    extraction_repo = ExtractionRepository(db)
    ir_repo = IRRepository(db)
    graph_repo = DependencyGraphRepository(db)
    support_repo = SupportabilityRepository(db)
    build_log_repo = BuildLogRepository(db)

    try:
        job = await job_repo.get_simple(job_id)
        if not job:
            return

        job_dir = OUTPUT_DIR / job.id
        job_dir.mkdir(parents=True, exist_ok=True)
        job.output_path = str(job_dir)
        await job_repo.update(job)
        await db.commit()

        scope = _read_job_scope(job_dir)
        do_frontend = scope["frontend"]
        do_backend = scope["backend"]
        do_database = scope["database"]
        logger.info("Job %s migration scope: %s", job_id, scope)

        # Helper to update job state and broadcast
        _stage_clock: dict = {"last": None, "name": ""}
        async def update_state(new_state: JobState, step: str = None, percentage: float = 0.0, description: str = ""):
            # Time the stage that just finished (interval since the previous update).
            _now = time.perf_counter()
            _prev = _stage_clock.get("last")
            if _prev is not None:
                perf_metrics.record_stage(job_id, _stage_clock["name"], _now - _prev)
            _stage_clock["last"], _stage_clock["name"] = _now, (step or new_state.value)
            job.transition_to(new_state)
            progress_dict = dict(job.progress or {})
            stats = {
                "tables": job.tables_count or 0,
                "queries": job.queries_count or 0,
                "forms": job.forms_count or 0,
                "reports": job.reports_count or 0,
                "macros": job.macros_count or 0,
                "vba_modules": job.vba_modules_count or 0,
                "dependencies": getattr(job, "dependencies_count", 0) or 0,
            }
            progress_dict.update({
                **stats,
                "percentage": percentage,
                "current_step": step or new_state.value,
                "message": description,
            })
            job.progress = progress_dict
            await job_repo.update(job)
            await db.commit()

            logger.info(
                ">> [Job %s] [%3.0f%%] %s - %s",
                job.id[:8],
                percentage,
                (step or new_state.value).upper(),
                description,
            )
            try:
                from converter.app.observability import get_metrics
                get_metrics().step(job.id, step or new_state.value, percentage, description)
                if new_state == JobState.FAILED:
                    get_metrics().mark_failed(job.id, description)
            except Exception:
                pass

            await manager.broadcast(job.id, {
                "state": job.state,
                "step": step,
                "percentage": percentage,
                "message": description,
                "progress": job.progress,
                "statistics": stats,
            })

        _step_started: dict[str, float] = {}
        _step_names: dict[str, str] = {}

        async def log_build(phase: str, step: str, status: str = "started", output: str = None, error: str = None):
            entry = await build_log_repo.create(job.id, phase, step, status, output, error)
            import time as _t
            _step_started[entry.id] = _t.time()
            _step_names[entry.id] = f"{phase}/{step}"
            logger.info("   [START] [Job %s] %s/%s", job.id[:8], phase, step)
            return entry

        async def update_build_log(log_id: str, status: str, output: str = None, error: str = None):
            await build_log_repo.update(log_id, status, output, error)
            await db.commit()
            import time as _t
            secs = _t.time() - _step_started.pop(log_id, _t.time())
            name = _step_names.pop(log_id, log_id)
            log_fn = logger.error if error or status == "failed" else logger.info
            log_fn("   %s [Job %s] %s (%.1fs)%s%s",
                   "[FAIL] " if log_fn is logger.error else "[DONE] ", job.id[:8], name, secs,
                   f" - {output}" if output else "", f" - ERROR: {error}" if error else "")

        # Step 1: Extract
        await update_state(JobState.EXTRACTING, "extracting", 10.0, f"Extracting Access database objects from {Path(job.source_file).name}...")
        extract_log = await log_build("extraction", "run_extraction")

        extract_dir = job_dir / ".extract"
        # Extraction drives MS Access in an isolated child process under a
        # watchdog (hang -> kill -> retry without the stuck object). Progress
        # snapshots arrive on a worker thread and are marshalled back here.
        loop = asyncio.get_running_loop()
        stage_pct = {"attached": 11.0, "tables": 12.0, "queries": 13.0, "forms": 14.0,
                     "reports": 15.0, "macros": 15.5, "modules": 16.0, "finalizing": 17.0,
                     "retry": 11.0}
        count_keys = {"tables": "tables_count", "queries": "queries_count", "forms": "forms_count",
                      "reports": "reports_count", "macros": "macros_count", "vba_modules": "vba_modules_count"}

        progress_lock = asyncio.Lock()

        async def push_extract_progress(p: dict):
            async with progress_lock:
                await _push_extract_progress(p)

        async def _push_extract_progress(p: dict):
            for key, attr in count_keys.items():
                if isinstance(p.get(key), int):
                    setattr(job, attr, p[key])
            pct = stage_pct.get(p.get("stage"), 10.0)
            msg = p.get("detail") or "Extracting Access database objects..."
            if (p.get("attempt") or 1) > 1:
                msg = f"[attempt {p['attempt']}] {msg}"
            logger.info("   [....] [Job %s] [%3.0f%%] EXTRACT/%s - %s",
                        job.id[:8], pct, str(p.get("stage") or "").upper(), msg)
            stats = {
                "tables": job.tables_count or 0, "queries": job.queries_count or 0,
                "forms": job.forms_count or 0, "reports": job.reports_count or 0,
                "macros": job.macros_count or 0, "vba_modules": job.vba_modules_count or 0,
            }
            progress_dict = dict(job.progress or {})
            progress_dict.update({**stats, "percentage": pct, "current_step": "extracting", "message": msg})
            job.progress = progress_dict
            try:
                await job_repo.update(job)
                await db.commit()
            except Exception:
                logger.debug("progress persist failed", exc_info=True)
            await manager.broadcast(job.id, {
                "state": job.state, "step": "extracting", "percentage": pct,
                "message": msg, "progress": job.progress, "statistics": stats,
            })

        pending_progress: list = []

        def on_extract_progress(p: dict):
            pending_progress.append(asyncio.run_coroutine_threadsafe(push_extract_progress(p), loop))

        seeded = extract_dir / "extraction.json"
        use_cache = not (extract_dir / NO_CACHE_MARKER).exists()
        source_hash = None
        cache_hit = False
        try:
            if (extract_dir / ".reused").exists() and seeded.exists():
                # Regeneration from an already-analysed job: skip MS Access.
                extraction = json.loads(seeded.read_text(encoding="utf-8"))
                logger.info("Job %s reusing existing extraction %s", job.id, seeded)
            else:
                # Same application analysed before (identical file contents)?
                # Also hashed on a forced refresh so the fresh result replaces the entry.
                # Prefer the fingerprint taken at upload time (pristine bytes).
                hash_file = extract_dir / SOURCE_HASH_FILE
                source_hash = hash_file.read_text(encoding="utf-8").strip() if hash_file.exists() else None
                if not source_hash:
                    source_hash = await asyncio.to_thread(analysis_cache.hash_source, job.source_file)
                logger.info("Job %s: analysis cache key %s", job.id, (source_hash or "none")[:12])
                cached = analysis_cache.lookup(source_hash) if use_cache else None
                if cached is not None:
                    await update_state(JobState.EXTRACTING, "extracting", 15.0,
                                       "Same application analysed before - loading cached analysis...")
                    extract_dir.mkdir(parents=True, exist_ok=True)
                    await asyncio.to_thread(shutil.copyfile, cached, seeded)
                    extraction = json.loads(seeded.read_text(encoding="utf-8"))
                    cache_hit = True
                    logger.info("Job %s: analysis cache HIT (%s)", job.id, source_hash[:12])
                elif is_vba_source(job.source_file):
                    # Standalone VBA files: no MS Access needed; parse sources directly.
                    logger.info("Job %s: VBA-file source detected (%s)", job.id, job.source_file)
                    extraction = await asyncio.to_thread(
                        run_vba_extraction, job.source_file, str(extract_dir), on_extract_progress,
                    )
                else:
                    extraction = await asyncio.to_thread(
                        functools.partial(run_extraction, job.source_file, str(extract_dir),
                                          on_extract_progress, use_cache=use_cache),
                    )
                if not cache_hit:
                    incomplete = any(t.get("schema_complete") is False for t in (extraction or {}).get("tables", []))
                    if not incomplete:
                        await asyncio.to_thread(
                            analysis_cache.store, source_hash, extraction,
                            source_name=Path(job.source_file).name, job_id=job.id,
                        )
        finally:
            # Drain queued progress updates before the session is used again.
            for fut in pending_progress:
                try:
                    await asyncio.wrap_future(fut)
                except Exception:
                    pass
        if cache_hit:
            (extract_dir / ".cached").write_text(source_hash or "", encoding="utf-8")
        # Optional runtime probe (compiled files only, opt-in). Never fails the job.
        if (os.environ.get("CONVERTER_RUNTIME_PROBE") == "1" and not cache_hit
                and isinstance(extraction, dict) and extraction.get("compiled_analysis")):
            try:
                from ..access.runtime_probe import probe_runtime
                from ..access.compiled_analysis import merge_observations
                await update_state(JobState.EXTRACTING, "runtime_probe", 17.0,
                                   "Probing compiled application on an isolated copy...")
                probe = await asyncio.to_thread(
                    probe_runtime, job.source_file, str(extract_dir),
                    [f["name"] for f in extraction.get("forms", [])],
                    [r["name"] for r in extraction.get("reports", [])])
                merge_observations(extraction["compiled_analysis"], probe)
                (extract_dir / "extraction.json").write_text(
                    json.dumps(extraction, default=str), encoding="utf-8")
            except Exception as exc:  # probing is optional
                logger.warning("Job %s: runtime probe skipped: %s", job.id, exc)
        await extraction_repo.create(job.id, extraction)

        # Exclude Access system / Ribbon-XML config tables (USysRibbons, MSys*)
        # so the count never shows N then drops to N-1 when the UI filters them.
        job.tables_count = count_migratable_tables(extraction.get("tables", []))
        job.queries_count = len(extraction.get("queries", []))
        job.forms_count = len(extraction.get("forms", []))
        job.reports_count = len(extraction.get("reports", []))
        job.macros_count = len(extraction.get("macros", []))
        job.vba_modules_count = len(extraction.get("modules", []))
        job.extraction_path = str(extract_dir / "extraction.json")
        await update_build_log(extract_log.id, "completed", f"Extracted {job.tables_count} tables, {job.queries_count} queries, {job.forms_count} forms, {job.reports_count} reports")
        await update_state(JobState.EXTRACTING, "extraction_completed", 18.0, ("Loaded cached analysis: " if cache_hit else "Extracted ") + f"{job.tables_count} tables, {job.queries_count} queries, {job.forms_count} forms, {job.reports_count} reports, {job.vba_modules_count} VBA modules")

        # Step 2: Build IR
        await update_state(JobState.ANALYZING, "building_ir", 25.0, f"Building canonical Intermediate Representation (AIR) for {job.project_name}...")
        ir_log = await log_build("ir", "build_ir")

        app_ir = await asyncio.to_thread(build_ir, job.extraction_path)
        app_ir.application_name = job.project_name
        extracted_form_count = len(extraction.get("forms") or [])
        ir_form_count = len(app_ir.forms)
        logger.info(
            "Job %s form propagation: extracted_forms=%d ir_forms=%d",
            job.id, extracted_form_count, ir_form_count,
        )
        if extracted_form_count != ir_form_count:
            raise RuntimeError(
                f"Form metadata propagation failed: extraction found {extracted_form_count} "
                f"forms but ApplicationIR contains {ir_form_count}"
            )
        job.ir_path = str(job_dir / "application_ir.json")

        ir_data = app_ir.model_dump()
        await ir_repo.create(job.id, ir_data, app_ir.application_name)

        Path(job.ir_path).write_text(json.dumps(ir_data, indent=2, default=str), encoding="utf-8")
        await update_build_log(ir_log.id, "completed", f"IR built: {app_ir.application_name}")
        await db.commit()

        # Step 3: Build dependency graph
        await update_state(JobState.DEPENDENCIES_DISCOVERED, "building_graph", 35.0, "Constructing dependency graph and analyzing object relationships...")
        graph_log = await log_build("graph", "build_dependency_graph")

        graph = await asyncio.to_thread(build_dependency_graph, app_ir)
        job.dependencies_count = len(graph.nodes)

        # New intermediate progress update
        await update_state(JobState.DEPENDENCIES_DISCOVERED, "analyzing_cycles", 40.0, f"Analyzing {len(graph.nodes)} objects for circular dependencies and orphans...")

        # Build edges list from the internal adjacency dict
        edges_list = []
        for from_id, to_ids in graph._adjacency.items():
            for to_id in to_ids:
                edges_list.append({"from": from_id, "to": to_id, "type": "depends_on"})

        # find_cycles returns list[list[str]] (node IDs, not node objects)
        cycles = await asyncio.to_thread(graph.find_cycles)

        # Find orphans: nodes with no dependencies and no dependents
        orphans = [
            n.id for n in graph.nodes.values()
            if not graph.get_dependencies(n.id) and not graph.get_dependents(n.id)
        ]

        await graph_repo.create(
            job.id,
            nodes=[{"id": n.id, "type": n.node_type.value, "name": n.name} for n in graph.nodes.values()],
            edges=edges_list,
            cycles=cycles,
            orphans=orphans,
        )
        await update_build_log(graph_log.id, "completed", f"Graph: {len(graph.nodes)} nodes, {len(cycles)} cycles")
        await db.commit()

        # Step 4: Analyze supportability
        await update_state(JobState.SUPPORTABILITY_ANALYZED, "analyzing_supportability", 48.0, "Analyzing conversion feasibility, complexity, and feature supportability...")
        support_log = await log_build("supportability", "analyze_supportability")

        support_results = await asyncio.to_thread(analyze_supportability, app_ir)
        engine = SupportabilityEngine(app_ir)
        engine.results = support_results
        coverage = engine.calculate_coverage()

        await support_repo.create_batch(job.id, [
            {
                "object": r.object,
                "category": r.category,
                "status": r.status.value,
                "complexity": r.complexity,
                "risk": r.risk,
                "conversion": r.conversion,
                "confidence": r.confidence,
                "reason": r.reason,
            }
            for r in support_results
        ])
        await update_build_log(support_log.id, "completed", f"Analyzed {len(support_results)} objects")
        await db.commit()

        # Step 4.5: Generate functionality summaries (LLM-enhanced business descriptions)
        await update_state(JobState.SUPPORTABILITY_ANALYZED, "summarizing_functionalities", 53.0, "Generating business-logic functionality descriptions...")
        func_log = await log_build("summarization", "summarize_functionalities")

        support_dicts = [
            {
                "object": r.object,
                "category": r.category,
                "status": r.status.value,
                "complexity": r.complexity,
                "risk": r.risk,
                "conversion": r.conversion,
                "confidence": r.confidence,
                "reason": r.reason,
            }
            for r in support_results
        ]
        functionality_summaries = []
        if do_frontend or do_backend:
            functionality_summaries = await asyncio.to_thread(
                summarize_functionalities, app_ir, support_dicts,
            )
            await update_build_log(func_log.id, "completed", f"Generated {len(functionality_summaries)} functionality summaries")
        else:
            await update_build_log(func_log.id, "completed", "Skipped (database-only scope)")
        await db.commit()

        # Step 5: Generate database
        db_dir = job_dir / "database"
        schema_path = db_dir / "schema.sql"
        app_ir._raw_data = extraction

        # Tables that are Access application configuration (e.g. UI XML)
        # stay visible in discovery but are not migrated. Decided per table
        # from its content + references by the LLM (heuristic fallback).
        from ..analyzers.table_classifier import classify_tables_detailed, migration_view
        review_flags: dict = {}
        try:
            excluded_tables, review_flags = await asyncio.to_thread(
                classify_tables_detailed, app_ir, (extraction or {}).get("table_data") or {})
        except Exception as exc:
            logger.warning("Job %s: table classification failed: %s", job_id, exc)
            excluded_tables = {}
        for _name, _reason in excluded_tables.items():
            logger.info("Job %s: not migrating table %s - %s", job_id, _name, _reason)
        gen_ir = migration_view(app_ir, excluded_tables)
        try:
            from ..analyzers.table_classifier import validation_summary
            db_dir.mkdir(parents=True, exist_ok=True)
            (db_dir / "validation_summary.md").write_text(
                validation_summary(app_ir, excluded_tables, review_flags), encoding="utf-8")
        except Exception as exc:
            logger.warning("Job %s: could not write validation summary: %s", job_id, exc)

        if do_database:
            await update_state(JobState.GENERATING_DATABASE, "generating_database", 60.0, f"Generating PostgreSQL DDL schema and seed data SQL ({len(gen_ir.tables)} tables)...")
            db_log = await log_build("database", "generate_schema")
            db_dir.mkdir(exist_ok=True)
            await asyncio.to_thread(
                generate_schema, gen_ir, schema_path,
                schema_name=getattr(job, "db_schema_name", None) or None,
                region=getattr(job, "db_region", None) or None,
            )
            await update_build_log(db_log.id, "completed", f"Schema: {schema_path}")
            await db.commit()

        # Step 6: Generate backend
        spring_gen: dict = {}
        if do_backend:
            await update_state(JobState.GENERATING_BACKEND, "generating_backend", 75.0, f"Generating Spring Boot backend: Entities, Repositories, Services, and REST Controllers...")
            backend_log = await log_build("backend", "generate_spring_boot")

            backend_dir = job_dir / "backend"
            spring_gen = await asyncio.to_thread(
                generate_spring_boot,
                gen_ir, backend_dir,
                base_package=job.base_package,
                app_name=job.project_name,
                db_schema_name=getattr(job, "db_schema_name", None) or None,
                db_region=getattr(job, "db_region", None) or None,
            )
            # Write generated backend files to disk
            def write_backend():
                for file_path, content in spring_gen.items():
                    p = Path(file_path)
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text(content, encoding="utf-8")
            await asyncio.to_thread(write_backend)
            # Flyway: schema + real Access data on the backend classpath, so the
            # backend builds and fills its own PostgreSQL database at startup.
            if schema_path.is_file():
                try:
                    from converter.app.generators.database.flyway_export import export_flyway
                    fw = await asyncio.to_thread(
                        export_flyway, schema_path,
                        seeded if seeded.is_file() else None, backend_dir, db_dir)
                    logger.info("Job %s: Flyway migrations written (%d source rows)",
                                job_id, fw.get("source_rows", 0))
                except Exception as exc:
                    logger.warning("Job %s: Flyway export failed: %s", job_id, exc)
            await update_build_log(backend_log.id, "completed", f"Generated {len(spring_gen)} backend files")
            await db.commit()

        # Step 7: Generate frontend
        react_gen: dict = {}
        angular_form_generation = None
        if do_frontend:
            frontend_framework = getattr(job, "frontend_framework", "react") or "react"
            frontend_dir = job_dir / "frontend"
            if frontend_framework.lower() == "angular":
                source_form_count = len(extraction.get("forms") or [])
                generator_form_count = len(gen_ir.forms)
                logger.info(
                    "Job %s Angular generator input: extracted_forms=%d generator_forms=%d",
                    job.id, source_form_count, generator_form_count,
                )
                if source_form_count != generator_form_count:
                    raise RuntimeError(
                        f"Angular form propagation failed: extraction found {source_form_count} "
                        f"forms but the generator received {generator_form_count}"
                    )
                await update_state(JobState.GENERATING_FRONTEND, "generating_frontend", 88.0, f"Generating Angular frontend (Standalone Components, Routing, HttpClient): {job.project_name}...")
                frontend_log = await log_build("frontend", "generate_angular")
                from converter.app.generators.angular import generate_angular_frontend
                angular_dir = await asyncio.to_thread(
                    generate_angular_frontend,
                    gen_ir,
                    job_dir,
                    job
                )
                angular_mapping_path = angular_dir / "angular-ui-mapping.json"
                if not angular_mapping_path.is_file():
                    raise RuntimeError("Angular generation did not produce angular-ui-mapping.json")
                angular_mapping = json.loads(angular_mapping_path.read_text(encoding="utf-8"))
                generated_form_count = int(angular_mapping.get("generated_component_count", 0))
                logger.info(
                    "Job %s Angular generation result: source_forms=%d generator_forms=%d generated_components=%d",
                    job.id, source_form_count, generator_form_count, generated_form_count,
                )
                if generated_form_count != source_form_count:
                    raise RuntimeError(
                        f"Angular generation incomplete: extracted {source_form_count} forms, "
                        f"generator received {generator_form_count}, generated {generated_form_count} components"
                    )
                angular_form_generation = {
                    "extracted_forms": source_form_count,
                    "generator_input_forms": generator_form_count,
                    "generated_components": generated_form_count,
                    "mapping": str(angular_mapping_path.relative_to(job_dir)).replace("\\", "/"),
                }
                fe_files = list(angular_dir.glob("**/*"))
                react_gen = {str(p): p.read_text(encoding="utf-8") for p in fe_files if p.is_file()}
                await update_build_log(
                    frontend_log.id, "completed",
                    f"Generated Angular frontend ({len(react_gen)} files; "
                    f"{source_form_count} source forms, {generated_form_count} form components)",
                )
                await db.commit()
            else:
                await update_state(JobState.GENERATING_FRONTEND, "generating_frontend", 88.0, f"Generating React frontend: Pages, Components, Router, and API Client...")
                frontend_log = await log_build("frontend", "generate_react")
                form_conversions = {
                    result.object: result.conversion
                    for result in support_results
                    if result.category == "FORM"
                }
                react_gen = await asyncio.to_thread(
                    generate_react,
                    gen_ir,
                    frontend_dir,
                    form_conversions=form_conversions,
                    ui_style=getattr(job, "ui_style", "classic"),
                    ui_reasoning=getattr(job, "ui_reasoning", "automatic"),
                    ui_debug=True,
                )
                def write_frontend():
                    for file_path, content in react_gen.items():
                        p = Path(file_path)
                        p.parent.mkdir(parents=True, exist_ok=True)
                        p.write_text(content, encoding="utf-8")
                await asyncio.to_thread(write_frontend)
                await update_build_log(frontend_log.id, "completed", f"Generated {len(react_gen)} frontend files")
                await db.commit()

            # Single-jar run kit: embed the built UI in the backend and add run scripts,
            # so a machine with only Java + PostgreSQL can run the whole application.
            if do_backend:
                try:
                    from converter.app.generators.database.run_kit import embed_frontend, write_run_kit
                    embed = await asyncio.to_thread(embed_frontend, job_dir)
                    await asyncio.to_thread(
                        write_run_kit, job_dir,
                        re.sub(r"[^a-z0-9_]+", "_", (job.project_name or "app").lower()).strip("_") or "app")
                    logger.info("Job %s: frontend embed %s", job_id, embed)
                except Exception as exc:
                    logger.warning("Job %s: run kit skipped: %s", job_id, exc)

        # Step 8: Generate migration report
        await update_state(JobState.GENERATING_FRONTEND, "generating_reports", 92.0, "Generating migration summary and transparent coverage reports...")
        report_dir = job_dir / "migration-report"
        report_dir.mkdir(exist_ok=True)

        report = {
            "excluded_tables": [
                {"table": n, "reason": r} for n, r in (excluded_tables or {}).items()
            ],
            "tables_flagged_for_review": [
                {"table": n, "reason": r} for n, r in (review_flags or {}).items()
            ],
            "source": {
                "file": job.source_file,
                "application": app_ir.application_name,
                # For a local-direct job, source_file is the staged copy the
                # extractor consumed; source_origin is the database the user
                # actually picked.
                "mode": job.source_mode or SOURCE_MODE_UPLOAD,
                "origin": job.source_origin,
            },
            "statistics": {
                "tables": job.tables_count,
                "queries": job.queries_count,
                "forms": job.forms_count,
                "reports": job.reports_count,
                "macros": job.macros_count,
                "vba_modules": job.vba_modules_count,
            },
            "coverage": coverage,
            "tables_detail": _tables_detail(extraction),
            "supportability": [
                {
                    "object": r.object,
                    "category": r.category,
                    "status": r.status.value,
                    "complexity": r.complexity,
                    "risk": r.risk,
                    "conversion": r.conversion,
                    "confidence": r.confidence,
                    "reason": r.reason,
                }
                for r in support_results
            ],
            "extraction_failures": [
                {
                    "object": r.object,
                    "category": r.category,
                    "reason": r.reason,
                }
                for r in support_results
                if r.status.value == "FAILED_EXTRACTION"
            ],
            "dropped_queries": [
                {
                    "name": q.name,
                    "kind": q.kind.value if hasattr(q.kind, 'value') else str(q.kind),
                    "sql_present": bool((q.sql or "").strip()),
                    "custom_vba_functions": [
                        f for f in q.access_functions
                        if f not in ('Nz', 'IIf', 'Format', 'DatePart', 'DateAdd',
                                     'DateDiff', 'Year', 'Month', 'Day', 'Now',
                                     'Date', 'Time', 'Trim', 'UCase', 'LCase',
                                     'Left', 'Right', 'Mid', 'Len', 'InStr')
                    ],
                    "reason": "References custom VBA functions not available in target"
                              if any(f not in ('Nz', 'IIf', 'Format', 'DatePart', 'DateAdd',
                                               'DateDiff', 'Year', 'Month', 'Day', 'Now',
                                               'Date', 'Time', 'Trim', 'UCase', 'LCase',
                                               'Left', 'Right', 'Mid', 'Len', 'InStr')
                                     for f in q.access_functions)
                              else "Query not converted to endpoint (emitted as TODO stub)",
                }
                for q in app_ir.queries
            ],
            "forms_breakdown": {
                "total_forms": len(app_ir.forms),
                "bound_crud_forms": len([f for f in app_ir.forms if f.record_source]),
                "unbound_ui_forms": len([f for f in app_ir.forms if not f.record_source]),
                "unbound_form_names": [f.name for f in app_ir.forms if not f.record_source],
                "forms_with_unconverted_vba_events": len([
                    f for f in app_ir.forms if f.events or f.module_name
                ]),
                "notice": "Unbound forms were converted to informational layout scaffolds; Access VBA event handlers were not modernized into backend logic.",
            },
            "warnings": app_ir.warnings,
            "functionality_summaries": functionality_summaries,
            "generated": {
                "backend_files": len(spring_gen),
                "frontend_files": len(react_gen),
                "database_file": str(schema_path),
            },
            "angular_form_generation": angular_form_generation,
            "config": {
                "project_name": job.project_name,
                "base_package": job.base_package,
                "java_version": job.java_version,
                "spring_boot_version": job.spring_boot_version,
                "react_version": job.react_version,
                "authentication_strategy": getattr(job, "authentication_strategy", "jwt"),
                "report_strategy": getattr(job, "report_strategy", "spring-boot"),
                "migration_strategy": getattr(job, "migration_strategy", "direct"),
            },
        }

        report_path = report_dir / "migration-report.json"
        report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")

        # Evidence-based BL/FL coverage (static evidence; never blocks the job)
        try:
            from ..reporting.coverage_engine import compute_coverage, render_markdown
            _cov = await asyncio.to_thread(compute_coverage, job_dir)
            report["bl_fl_coverage"] = _cov
            (report_dir / "bl-fl-coverage.json").write_text(
                json.dumps(_cov, indent=2, default=str), encoding="utf-8")
            (report_dir / "bl-fl-coverage.md").write_text(render_markdown(_cov), encoding="utf-8")
            report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        except Exception as _exc:  # noqa: BLE001
            logger.warning("BL/FL coverage engine failed: %s", _exc)

        # Generate HTML report
        html_report = generate_html_report(report)
        html_path = report_dir / "migration-report.html"
        html_path.write_text(html_report, encoding="utf-8")
        await db.commit()

        # Step 9: Build validation
        await update_state(JobState.BUILDING, "validating_build", 95.0, "Validating Maven and React build artifacts...")
        build_log = await log_build("build", "validate_project")
        repair_errors = 0

        try:
            if not (do_backend or do_frontend):
                raise _SkipValidation()
            validation_result = await asyncio.to_thread(validate_project, str(job_dir))
            repair_errors = sum(
                len(phase.get("errors", []))
                for phase in validation_result.get("results", {}).values()
            )
            await update_build_log(build_log.id, "completed", f"Build validation: {validation_result['status']}")

            build_success = validation_result["status"] == "success"
            job.build_validation = validation_result

            # Self-healing build repair if validation failed (spec section 35)
            if not build_success:
                await update_state(JobState.BUILDING, "self_healing_repair", 97.0, "Running self-healing build repairs...")
                await self_heal_build(job_id, job_dir, validation_result, db)
        except _SkipValidation:
            await update_build_log(build_log.id, "completed", "Skipped (database-only scope)")
            build_success = True
            job.build_validation = {"status": "skipped", "reason": "database-only scope"}
        except Exception as e:
            await update_build_log(build_log.id, "failed", error=str(e))
            build_success = False
            job.build_validation = {"status": "error", "error": str(e)}

        # Step 10: Complete
        total_files = len(spring_gen) + len(react_gen) + (1 if do_database else 0)
        await update_state(JobState.COMPLETED, "completed", 100.0, f"Conversion complete! Successfully generated {total_files} project files.")
        job.output_path = str(job_dir)
        job_result = JobResult(
            output_path=str(job_dir),
            coverage=coverage,
            statistics={
                "tables": job.tables_count,
                "queries": job.queries_count,
                "forms": job.forms_count,
                "reports": job.reports_count,
                "macros": job.macros_count,
                "vba_modules": job.vba_modules_count,
                "dependencies": getattr(job, "dependencies_count", 0) or 0,
            },
            files_generated=total_files,
            unit_tests_count=sum(
                1 for path in [*spring_gen.keys(), *react_gen.keys()]
                if "test" in Path(path).name.lower()
            ),
            dependency_count=job.dependencies_count or 0,
            repair_errors=repair_errors,
            build_success=build_success,
            test_success=False,
            warnings=app_ir.warnings,
            unsupported_objects=[
                r.object for r in support_results
                if r.status.value == "UNSUPPORTED"
            ],
        )
        job.result = job_result.model_dump()
        await job_repo.update(job)
        await db.commit()

        await manager.broadcast(job.id, {
            "state": job.state,
            "step": "completed",
            "percentage": 100.0,
            "message": f"Conversion complete! Successfully generated {total_files} project files.",
            "result": job.result,
        })

    except Exception as e:
        import traceback
        print(f"[PIPELINE ERROR] Job {job_id}: {e}")
        traceback.print_exc()
        try:
            await db.rollback()
            job = await job_repo.get_simple(job_id)
            if job:
                job.transition_to(JobState.FAILED)
                job.error = {"code": "CONVERSION_ERROR", "message": str(e), "details": {"traceback": traceback.format_exc()}}
                await job_repo.update(job)
                await db.commit()
        except Exception:
            pass
        await manager.broadcast(job_id, {
            "state": JobState.FAILED.value,
            "error": str(e),
        })


_COMPONENT_TO_BUILD_PHASE = {
    "backend": BuildPhase.MAVEN,
    "maven": BuildPhase.MAVEN,
    "frontend": BuildPhase.NPM,
    "npm": BuildPhase.NPM,
    "database": BuildPhase.DATABASE,
    "test": BuildPhase.TEST,
}


async def self_heal_build(job_id: str, job_dir: Path, validation_result: dict, db: AsyncSession):
    """Self-healing build repair - spec section 35.

    Attempts deterministic fixes for known build failures.
    If deterministic fixes don't work, LLM-based repair would be triggered.
    """
    from converter.app.database import BuildLogRepository, JobRepository

    build_log_repo = BuildLogRepository(db)

    # Find failed phases from validation result
    failed_phases = []
    for phase_name, phase_result in validation_result.get("results", {}).items():
        if phase_result.get("status") == "failed":
            for error in phase_result.get("errors", []):
                failed_phases.append({
                    "phase": phase_name,
                    "category": error.get("category"),
                    "message": error.get("message"),
                })

    if not failed_phases:
        return

    # Log repair attempt
    repair_log = await build_log_repo.create(job_id, "repair", "self_heal_start", "started",
                                             output=f"Attempting self-heal for {len(failed_phases)} failures")

    try:
        # Create pipeline validator and repair
        validator = PipelineBuildValidator(job_dir, job_id, build_log_repo, db)
        repair = BuildRepair(job_dir, job_id, build_log_repo, db)

        max_repair_attempts = 3
        repair_results = []

        for attempt in range(max_repair_attempts):
            attempt_log = await build_log_repo.create(job_id, "repair", f"attempt_{attempt + 1}", "started")

            for failure in failed_phases:
                # Map the validator's component name onto the build phase.
                # The validator reports components ("backend", "frontend",
                # "database") while BuildPhase is tool-oriented ("maven",
                # "npm", "database").  The previous `.upper()` lookup never
                # matched any enum value, so every failure — including
                # frontend ones — silently fell back to MAVEN and was
                # routed to the backend repair path.
                phase = _COMPONENT_TO_BUILD_PHASE.get(
                    failure["phase"].lower(), BuildPhase.MAVEN
                )
                step = failure["phase"]

                # Attempt repair
                repairs = await repair.attempt_repair(phase, step, failure["message"], "")
                repair_results.extend(repairs)

            # Re-validate after repair attempt
            revalidation = validate_project(str(job_dir))
            if revalidation["status"] == "success":
                await build_log_repo.update(attempt_log.id, "completed", output=f"Repair successful on attempt {attempt + 1}")
                await db.commit()

                # Update validation result
                job_repo = JobRepository(db)
                job = await job_repo.get_simple(job_id)
                if job:
                    job.build_validation = revalidation
                    await job_repo.update(job)
                    await db.commit()

                await build_log_repo.update(repair_log.id, "completed", output=f"Self-heal successful after {attempt + 1} attempts")
                return

            await build_log_repo.update(attempt_log.id, "failed", output=f"Repair attempt {attempt + 1} failed, revalidation still failing")

        await build_log_repo.update(repair_log.id, "completed", output=f"Self-heal exhausted {max_repair_attempts} attempts, manual review required")

    except Exception as e:
        await build_log_repo.update(repair_log.id, "failed", error=str(e))


def generate_html_report(report: dict) -> str:
    """Generate HTML migration report."""
    cov = report.get("coverage", {})
    stats = report.get("statistics", {})
    support = report.get("supportability", [])
    warnings = report.get("warnings", [])

    supported = sum(1 for s in support if s["status"] == "SUPPORTED")
    review = sum(1 for s in support if s["status"] == "SUPPORTED_WITH_REVIEW")
    unsupported = sum(1 for s in support if s["status"] == "UNSUPPORTED")

    rows = ""
    for s in support:
        status_class = s["status"].lower().replace("_", "-")
        rows += f"""
        <tr>
            <td>{s['object']}</td>
            <td>{s['category']}</td>
            <td><span class="badge {status_class}">{s['status']}</span></td>
            <td><span class="badge risk-{s['risk'].lower()}">{s['risk']}</span></td>
            <td>{s.get('confidence', 0):.0%}</td>
            <td>{s.get('reason', '')}</td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Migration Report - {report['source']['application']}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }}
        h2 {{ color: #555; margin-top: 30px; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0; }}
        .stat-card {{ background: #f8f9fa; padding: 20px; border-radius: 8px; text-align: center; }}
        .stat-value {{ font-size: 2rem; font-weight: bold; color: #007bff; }}
        .stat-label {{ color: #666; margin-top: 5px; }}
        .coverage {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 15px; margin: 20px 0; }}
        .cov-card {{ padding: 15px; border-radius: 8px; text-align: center; }}
        .cov-overall {{ background: #e3f2fd; }} .cov-supported {{ background: #e8f5e9; }} .cov-review {{ background: #fff3e0; }} .cov-unsupported {{ background: #ffebee; }}
        .cov-value {{ font-size: 1.5rem; font-weight: bold; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #eee; }}
        th {{ background: #f8f9fa; font-weight: 600; }}
        tr:hover {{ background: #f5f5f5; }}
        .badge {{ padding: 4px 8px; border-radius: 4px; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; }}
        .badge-supported {{ background: #c8e6c9; color: #2e7d32; }}
        .badge-supported_with_review {{ background: #ffe0b2; color: #e65100; }}
        .badge-unsupported {{ background: #ffcdd2; color: #c62828; }}
        .risk-low {{ background: #c8e6c9; color: #2e7d32; }}
        .risk-medium {{ background: #ffe0b2; color: #e65100; }}
        .risk-high {{ background: #ffcdd2; color: #c62828; }}
        .risk-critical {{ background: #f8bbd0; color: #ad1457; }}
        .warnings {{ background: #fff3e0; padding: 15px; border-radius: 8px; margin-top: 20px; }}
        .warning-item {{ margin: 5px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Migration Report: {report['source']['application']}</h1>
        <p><strong>Source:</strong> {report['source']['file']}</p>
        <p><strong>Generated:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC</p>

        <h2>📈 Statistics</h2>
        <div class="stats">
            <div class="stat-card"><div class="stat-value">{stats.get('tables', 0)}</div><div class="stat-label">Tables</div></div>
            <div class="stat-card"><div class="stat-value">{stats.get('queries', 0)}</div><div class="stat-label">Queries</div></div>
            <div class="stat-card"><div class="stat-value">{stats.get('forms', 0)}</div><div class="stat-label">Forms</div></div>
            <div class="stat-card"><div class="stat-value">{stats.get('reports', 0)}</div><div class="stat-label">Reports</div></div>
            <div class="stat-card"><div class="stat-value">{stats.get('macros', 0)}</div><div class="stat-label">Macros</div></div>
            <div class="stat-card"><div class="stat-value">{stats.get('vba_modules', 0)}</div><div class="stat-label">VBA Modules</div></div>
        </div>

        <h2>🎯 Coverage</h2>
        <div class="coverage">
            <div class="cov-card cov-overall"><div class="cov-value">{cov.get('overall', 0):.1f}%</div><div>Overall</div></div>
            <div class="cov-card cov-supported"><div class="cov-value">{cov.get('fully_supported_pct', 0):.1f}%</div><div>Fully Supported</div></div>
            <div class="cov-card cov-review"><div class="cov-value">{cov.get('supported_with_review_pct', 0):.1f}%</div><div>Needs Review</div></div>
            <div class="cov-card cov-unsupported"><div class="cov-value">{cov.get('unsupported_pct', 0):.1f}%</div><div>Unsupported</div></div>
        </div>

        <h2>📋 Object Supportability ({len(support)} objects)</h2>
        <div style="overflow-x: auto;">
        <table>
            <thead>
                <tr><th>Object</th><th>Category</th><th>Status</th><th>Risk</th><th>Confidence</th><th>Reason</th></tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
        </div>

        <h2>⚠️ Warnings ({len(warnings)})</h2>
        <div class="warnings">
            {''.join(f'<div class="warning-item">• {w}</div>' for w in warnings) if warnings else '<p>No warnings.</p>'}
        </div>

        <h2>⚙️ Configuration</h2>
        <pre style="background: #f8f9fa; padding: 15px; border-radius: 4px; overflow-x: auto;">{json.dumps(report.get('config', {}), indent=2, default=str)}</pre>
    </div>
</body>
</html>"""


# ---------------------------------------------------------------- Endpoints

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "MS Access Converter API",
        "version": "1.0.0",
        "status": "running",
    }


async def _start_job(
    *,
    job_id: str,
    source_path: Path,
    display_name: str,
    source_mode: str,
    source_origin: Optional[str],
    config: ConversionConfig,
    background_tasks: BackgroundTasks,
    db: AsyncSession,
    source_hash: Optional[str] = None,
) -> JobResponse:
    """Persist a job for an already-staged source file and queue the pipeline."""
    if (not config.project_name or config.project_name == "ConvertedApplication") and display_name:
        stem = Path(display_name).stem
        sanitized_stem = re.sub(r"[^a-zA-Z0-9_\-]", "_", stem)
        if sanitized_stem:
            config.project_name = sanitized_stem

    job_repo = JobRepository(db)
    job = JobModel(
        id=job_id,
        source_file=str(source_path),
        source_file_size=source_path.stat().st_size,
        source_mode=source_mode,
        source_origin=source_origin,
        project_name=config.project_name,
        base_package=config.base_package,
        java_version=config.java_version,
        spring_boot_version=config.spring_boot_version,
        react_version=config.react_version,
        node_version=config.node_version,
        postgres_version=config.postgres_version,
        frontend_framework=getattr(config, "frontend_framework", "react"),
        ui_style=getattr(config, "ui_style", "classic"),
        ui_reasoning=getattr(config, "ui_reasoning", "automatic"),
        db_region=(getattr(config, "db_region", "") or "").strip() or None,
        db_schema_name=(getattr(config, "db_schema_name", "") or "").strip() or None,
    )
    logger.info(
        "Job %s created with config: ui_style=%s, ui_reasoning=%s, project=%s",
        job_id, config.ui_style, config.ui_reasoning, config.project_name,
    )
    job.transition_to(JobState.UPLOADED)
    await job_repo.create(job)
    await db.commit()

    try:
        scope_dir = OUTPUT_DIR / job_id
        scope_dir.mkdir(parents=True, exist_ok=True)
        (scope_dir / SCOPE_FILE_NAME).write_text(json.dumps({
            "frontend": bool(getattr(config, "generate_frontend", True)),
            "backend": bool(getattr(config, "generate_backend", True)),
            "database": bool(getattr(config, "generate_database", True)),
        }), encoding="utf-8")
        if not getattr(config, "use_analysis_cache", True):
            (scope_dir / ".extract").mkdir(parents=True, exist_ok=True)
            (scope_dir / ".extract" / NO_CACHE_MARKER).write_text("1", encoding="utf-8")
        if source_hash:
            (scope_dir / ".extract").mkdir(parents=True, exist_ok=True)
            (scope_dir / ".extract" / SOURCE_HASH_FILE).write_text(source_hash, encoding="utf-8")
    except Exception as e:
        logger.warning("Could not persist migration scope for job %s: %s", job_id, e)

    from converter.app.jobs.queue import get_job_queue
    await get_job_queue().enqueue(run_conversion_job, job_id, job_id=job_id, kind="conversion")

    return JobResponse(
        id=job.id,
        state=job.state,
        progress=job.progress,
        created_at=job.created_at,
        source_file=display_name,
        source_mode=source_mode,
        source_origin=source_origin,
        statistics={},
    )


def _validate_access_upload(filename: str) -> None:
    """Reject anything that is not an Access database the converter can open."""
    safe = sanitize_filename(filename)
    if not safe.lower().endswith(FRONTEND_EXTENSIONS):
        raise HTTPException(
            status_code=400,
            detail=(f"'{safe}' is not an Access database. Supported: "
                    + ", ".join(FRONTEND_EXTENSIONS)))


@app.post("/api/jobs/vba", response_model=JobResponse)
async def create_vba_job(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    config_json: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db_session),
):
    """Create a conversion job from standalone VBA source files.

    Accepts one or more .bas/.cls/.frm/.txt/.vba files (or .zip archives of
    them). They are staged into one folder and run through the same pipeline
    as an Access database.
    """
    valid = [f for f in files if f.filename and f.filename.lower().endswith(VBA_UPLOAD_EXTENSIONS)]
    if not valid:
        raise HTTPException(status_code=400, detail=(
            "No VBA files provided. Supported: " + ", ".join(VBA_UPLOAD_EXTENSIONS)))

    job_id = str(uuid.uuid4())[:8]
    staging = UPLOAD_DIR / f"vba-{job_id}"
    staging.mkdir(parents=True, exist_ok=True)
    (staging / ".vba_source").write_text("1", encoding="utf-8")
    for f in valid:
        safe = sanitize_filename(f.filename)
        try:
            save_upload_stream(f.file, staging / safe, safe)
        except HTTPException:
            shutil.rmtree(staging, ignore_errors=True)
            raise
        logger.info("Job %s: staged VBA file %s", job_id, safe)

    parsed_config = ConversionConfig()
    if config_json:
        try:
            parsed_config = ConversionConfig.model_validate_json(config_json)
        except Exception:
            pass

    display_name = Path(valid[0].filename).stem if len(valid) == 1 else "VBA_Project"
    logger.info("Job %s: VBA upload of %d file(s) -> %s", job_id, len(valid), staging)
    return await _start_job(
        job_id=job_id,
        source_path=staging,
        display_name=display_name,
        source_mode=SOURCE_MODE_UPLOAD,
        source_origin=None,
        config=parsed_config,
        background_tasks=background_tasks,
        db=db,
    )


@app.post("/api/jobs", response_model=JobResponse)
async def create_job(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    companion_file: Optional[UploadFile] = File(None),
    config_json: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db_session),
):
    """Create a new conversion job from one or two uploaded Access files.

    A split application can be uploaded as a pair (back-end data file plus
    front-end `.accdb`/`.accdr`); the two halves are merged into a single
    database before the pipeline runs.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    _validate_access_upload(file.filename)
    companion = companion_file if companion_file and companion_file.filename else None
    if companion:
        _validate_access_upload(companion.filename)

    job_id = str(uuid.uuid4())[:8]

    # Save uploaded file (sanitized name, size/type/content checked, AV-scanned)
    safe_name = sanitize_filename(file.filename)
    upload_path = UPLOAD_DIR / f"{job_id}_{safe_name}"
    save_upload_stream(file.file, upload_path, safe_name)
    # Fingerprint the pristine upload NOW: MS Access rewrites internal bytes of
    # any file it opens (merge, extraction), which would defeat the cache.
    source_hash = await asyncio.to_thread(analysis_cache.hash_source, upload_path)
    upload_path = normalize_runtime_copy(upload_path)

    display_name = safe_name
    source_path = upload_path

    if companion:
        companion_name = sanitize_filename(companion.filename)
        companion_path = UPLOAD_DIR / f"{job_id}_{companion_name}"
        try:
            save_upload_stream(companion.file, companion_path, companion_name)
        except HTTPException:
            upload_path.unlink(missing_ok=True)
            raise
        companion_hash = await asyncio.to_thread(analysis_cache.hash_source, companion_path)
        if source_hash and companion_hash:
            # Order-independent: the pair is the same app whichever slot each half used.
            source_hash = analysis_cache.combine_hashes(source_hash, companion_hash)
        else:
            source_hash = None
        companion_path = normalize_runtime_copy(companion_path)

        try:
            # Which half is the back-end is decided inside the merge, from the
            # databases themselves. COM blocks; keep it off the event loop.
            merge = await asyncio.to_thread(
                merge_split_database, upload_path, companion_path,
                UPLOAD_DIR / f"merge-{job_id}")
        except MergeError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        source_path = Path(merge["path"])
        display_name = source_path.name
        for warning in merge["warnings"]:
            logger.warning("Job %s merge: %s", job_id, warning)
        logger.info("Job %s merged %s + %s", job_id,
                    Path(merge["backend"]).name, Path(merge["frontend"]).name)

    parsed_config = ConversionConfig()
    if config_json:
        try:
            parsed_config = ConversionConfig.model_validate_json(config_json)
        except Exception:
            pass

    return await _start_job(
        job_id=job_id,
        source_path=source_path,
        display_name=display_name,
        source_mode=SOURCE_MODE_UPLOAD,
        source_origin=None,
        config=parsed_config,
        background_tasks=background_tasks,
        db=db,
        source_hash=source_hash,
    )


# ------------------------------------------- Direct local MS Access source

@app.get("/api/local-access/capability")
async def local_access_capability():
    """Report whether this backend can extract directly from local MS Access.

    The wizard calls this to decide whether to offer the direct input mode, so
    an unavailable Access install is a normal 200 response with a reason.
    """
    # COM calls are blocking; keep them off the event loop.
    return await asyncio.to_thread(probe_capability)


@app.get("/api/local-access/sources")
async def local_access_sources():
    """List Access databases discoverable on the backend machine."""
    open_dbs: list[dict] = []
    recent: list[dict] = []
    errors: list[str] = []

    # Discovery is best-effort and independent: a failure to attach to a
    # running Access instance must not hide the recent-files list.
    try:
        open_dbs = await asyncio.to_thread(discover_open_databases)
    except Exception as exc:
        logger.warning("open-database discovery failed: %s", exc)
        errors.append(f"Could not inspect the running MS Access instance: {exc}")

    try:
        recent = await asyncio.to_thread(discover_recent_databases)
    except Exception as exc:
        logger.warning("recent-database discovery failed: %s", exc)
        errors.append(f"Could not read the MS Access recent-files list: {exc}")

    return {"open": open_dbs, "recent": recent, "errors": errors}


@app.post("/api/local-access/validate")
async def local_access_validate(request: LocalPathRequest):
    """Validate a local path and return database metadata for Step 1."""
    try:
        return resolve_local_source(request.path)
    except LocalSourceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/jobs/local", response_model=JobResponse)
async def create_local_job(
    request: LocalJobRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session),
):
    """Create a conversion job from a database on the backend machine."""
    try:
        info = resolve_local_source(request.path)
    except LocalSourceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    job_id = str(uuid.uuid4())[:8]
    staging_dir = UPLOAD_DIR / f"local-{job_id}"
    try:
        staged = await asyncio.to_thread(stage_local_source, info["path"], staging_dir)
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not copy the local database into the workspace: {exc}",
        ) from exc
    # Fingerprint the fresh copy before Access opens it.
    source_hash = await asyncio.to_thread(analysis_cache.hash_source, staged)

    logger.info(
        "Local-direct job %s: staged %s (%s) -> %s",
        job_id, info["path"], info["formatted_size"], staged,
    )

    return await _start_job(
        job_id=job_id,
        source_path=staged,
        display_name=info["name"],
        source_mode=SOURCE_MODE_LOCAL,
        source_origin=info["path"],
        config=request.config or ConversionConfig(),
        background_tasks=background_tasks,
        db=db,
        source_hash=source_hash,
    )


@app.post("/api/jobs/{job_id}/regenerate", response_model=JobResponse)
async def regenerate_job(
    job_id: str,
    request: RegenerateRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session),
):
    """Start a new generation job reusing an analysed job's extraction.

    Skips the (slow) MS Access extraction; only IR/analysis/generation run.
    """
    src_job = await JobRepository(db).get(job_id)
    if not src_job:
        raise HTTPException(status_code=404, detail="Job not found")
    src_extract = Path(getattr(src_job, "extraction_path", None) or (OUTPUT_DIR / job_id / ".extract" / "extraction.json"))
    if not src_extract.exists():
        raise HTTPException(status_code=409, detail="Source job has no extraction yet")
    source_path = Path(src_job.source_file)
    if not source_path.exists():
        raise HTTPException(status_code=409, detail="Source database file no longer exists")

    new_id = str(uuid.uuid4())[:8]
    dest = OUTPUT_DIR / new_id / ".extract"
    dest.mkdir(parents=True, exist_ok=True)
    await asyncio.to_thread(shutil.copy2, src_extract, dest / "extraction.json")
    (dest / ".reused").write_text(job_id, encoding="utf-8")

    return await _start_job(
        job_id=new_id,
        source_path=source_path,
        display_name=source_path.name,
        source_mode=src_job.source_mode or SOURCE_MODE_UPLOAD,
        source_origin=src_job.source_origin,
        config=request.config or ConversionConfig(),
        background_tasks=background_tasks,
        db=db,
    )


@app.get("/api/jobs", response_model=list[JobResponse])
async def list_jobs(
    limit: int = Query(50, le=100),
    db: AsyncSession = Depends(get_db_session),
):
    """List all jobs."""
    job_repo = JobRepository(db)
    jobs = await job_repo.list_all(limit)
    return [
        JobResponse(
            id=job.id,
            state=job.state,
            progress=JobProgress(**job.progress) if job.progress else JobProgress(),
            created_at=job.created_at,
            source_file=Path(job.source_file).name if job.source_file else None,
            source_mode=job.source_mode or SOURCE_MODE_UPLOAD,
            source_origin=job.source_origin,
            result=JobResult(**job.result) if job.result else None,
            error=job.error,
            statistics={
                "tables": job.tables_count,
                "queries": job.queries_count,
                "forms": job.forms_count,
                "reports": job.reports_count,
                "macros": job.macros_count,
                "vba_modules": job.vba_modules_count,
            },
        )
        for job in jobs
    ]


@app.get("/api/jobs/{job_id}", response_model=JobResponse)
async def get_job(job_id: str, db: AsyncSession = Depends(get_db)):
    """Get job details."""
    job_repo = JobRepository(db)
    job = await job_repo.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    extract_path = getattr(job, "extraction_path", None)
    candidate_paths = [
        extract_path,
        str(Path("converter/outputs") / job_id / ".extract" / "extraction.json"),
        str(Path(job.output_path or "") / ".extract" / "extraction.json") if job.output_path else None,
    ]
    extraction = {}
    for cp in candidate_paths:
        if cp and Path(cp).exists():
            try:
                extraction = json.loads(Path(cp).read_text(encoding="utf-8"))
                break
            except Exception:
                pass

    return JobResponse(
        id=job.id,
        state=job.state,
        progress=JobProgress(**job.progress) if job.progress else JobProgress(),
        created_at=job.created_at,
        source_file=Path(job.source_file).name if job.source_file else None,
        source_mode=job.source_mode or SOURCE_MODE_UPLOAD,
        source_origin=job.source_origin,
        result=JobResult(**job.result) if job.result else None,
        error=job.error,
        statistics={
            "tables": count_migratable_tables(extraction.get("tables", [])) if extraction.get("tables") else (job.tables_count or 0),
            "queries": _object_count(extraction, "queries", job.queries_count),
            "forms": _object_count(extraction, "forms", job.forms_count),
            "reports": _object_count(extraction, "reports", job.reports_count),
            "macros": _object_count(extraction, "macros", job.macros_count),
            "vba_modules": _object_count(extraction, "modules", job.vba_modules_count),
            "table_names": [n for n in (t.get("name") if isinstance(t, dict) else t for t in extraction.get("tables", []))
                            if not is_excluded_table(n)],
            "query_names": [q.get("name") if isinstance(q, dict) else q for q in extraction.get("queries", [])],
            "form_names": [f.get("name") if isinstance(f, dict) else f for f in extraction.get("forms", [])],
            "report_names": [r.get("name") if isinstance(r, dict) else r for r in extraction.get("reports", [])],
            "macro_names": [m.get("name") if isinstance(m, dict) else m for m in extraction.get("macros", [])],
            "module_names": [m.get("name") if isinstance(m, dict) else m for m in extraction.get("modules", [])],
            "dependencies": getattr(job, "dependencies_count", 0) or 0,
        },
    )


@app.get("/api/jobs/{job_id}/discovery")
async def get_job_discovery(
    job_id: str,
    offset: int = 0,
    limit: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
):
    """Get extracted discovery objects. ``offset``/``limit`` page every collection
    (max 1000 per page); without ``limit`` the full result is returned as before."""
    job_repo = JobRepository(db)
    ir_repo = IRRepository(db)
    job = await job_repo.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    extraction = {}
    extract_path = getattr(job, "extraction_path", None)
    
    candidate_paths = [
        extract_path,
        str(OUTPUT_DIR / job_id / ".extract" / "extraction.json"),
        str(Path("converter/outputs") / job_id / ".extract" / "extraction.json"),
        str(Path(job.output_path or "") / ".extract" / "extraction.json") if job.output_path else None,
    ]
    for cp in candidate_paths:
        if cp and Path(cp).exists():
            # Parsed once per (path, mtime): repeat/paged calls skip the large JSON parse.
            data = await asyncio.to_thread(load_json_cached, cp)
            if isinstance(data, dict):
                extraction = data
                break

    # Enrich with IR data if available for detailed columns and relationships
    ir_model = await ir_repo.get(job_id)
    ir_data = ir_model.data if ir_model else {}

    tables = []
    if ir_data.get("tables"):
        for t in ir_data["tables"]:
            tables.append({
                "name": t.get("name"),
                "columns": [
                    {
                        "name": c.get("name"),
                        "access_type": c.get("access_type"),

                        "pg_type": c.get("sql_type"),
                        "is_pk": c.get("primary_key", False),
                        "is_fk": c.get("is_lookup", False) or any(r.get("child_table") == t.get("name") and c.get("name") in r.get("child_columns", []) for r in ir_data.get("relationships", []))
                    }
                    for c in t.get("columns", [])
                ],
                "has_primary_key": any(c.get("primary_key") for c in t.get("columns", []))
            })
    else:
        tables = extraction.get("tables", [])

    relationships = ir_data.get("relationships") or extraction.get("relationships", [])
    tables = [t for t in tables if not is_excluded_table(t.get("name") if isinstance(t, dict) else t)]

    page_meta: dict = {}

    def _page(name: str, items: list) -> list:
        page, meta = paginate(items or [], offset, limit)
        page_meta[name] = meta
        return page

    return {
        "job_id": job.id,
        "tables": _page("tables", tables),
        "queries": _page("queries", extraction.get("queries", [])),
        "forms": _page("forms", extraction.get("forms", [])),
        "reports": _page("reports", extraction.get("reports", [])),
        "macros": _page("macros", extraction.get("macros", [])),
        "modules": _page("modules", extraction.get("modules", [])),
        "relationships": _page("relationships", relationships),
        "pagination": page_meta,
        "statistics": {
            "tables": len(tables) if tables else (job.tables_count or 0),
            "queries": _object_count(extraction, "queries", job.queries_count),
            "forms": _object_count(extraction, "forms", job.forms_count),
            "reports": _object_count(extraction, "reports", job.reports_count),
            "macros": _object_count(extraction, "macros", job.macros_count),
            "vba_modules": _object_count(extraction, "modules", job.vba_modules_count),
            "dependencies": getattr(job, "dependencies_count", 0) or 0,
        }
    }


def _object_count(extraction: dict, key: str, stored) -> int:
    """Count shown in the UI: the loaded extraction is the source of truth.

    The job row's counter is only a fallback (extraction not on disk) so a
    stale counter from an earlier extractor version can never disagree with
    the object lists rendered next to it.
    """
    items = (extraction or {}).get(key)
    if isinstance(items, list) and (extraction.get("tables") or items):
        return len(items)
    return stored or 0


@app.websocket("/ws/jobs/{job_id}")
async def websocket_progress(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for real-time progress updates."""
    await manager.connect(websocket, job_id)
    ws_closed = False
    last_sig = None          # skip DB-row -> JSON -> socket work when nothing changed
    idle_polls = 0
    try:
        while True:
            try:
                # Use a new session for polling
                async with get_session() as session:
                    job_repo = JobRepository(session)
                    job = await job_repo.get_simple(job_id)
                    if job:
                        sig = (job.state, json.dumps(job.progress or {}, sort_keys=True, default=str))
                        changed = sig != last_sig
                        last_sig = sig
                        idle_polls = 0 if changed else idle_polls + 1
                        stats = {
                            "tables": job.tables_count or 0,
                            "queries": job.queries_count or 0,
                            "forms": job.forms_count or 0,
                            "reports": job.reports_count or 0,
                            "macros": job.macros_count or 0,
                            "vba_modules": job.vba_modules_count or 0,
                            "dependencies": getattr(job, "dependencies_count", 0) or 0,
                        }
                        if changed:
                            await websocket.send_json({
                                "state": job.state,
                                "step": (job.progress or {}).get("current_step"),
                                "percentage": (job.progress or {}).get("percentage", 0),
                                "message": (job.progress or {}).get("message", ""),
                                "progress": job.progress,
                                "statistics": stats,
                            })
                        if job.state in (JobState.COMPLETED.value, JobState.FAILED.value):
                            break
            except (RuntimeError, WebSocketDisconnect):
                # Client disconnected while we were sending — stop cleanly
                ws_closed = True
                break
            except Exception as poll_err:
                logger.debug("WS poll error for job %s: %s", job_id, poll_err)
            # back off while the job is quiet (1s -> max 5s)
            await asyncio.sleep(min(5, 1 + idle_polls // 5))
    except WebSocketDisconnect:
        ws_closed = True
    finally:
        manager.disconnect(websocket, job_id)
        if not ws_closed:
            try:
                await websocket.close()
            except Exception:
                pass


_file_tree_cache: dict[str, tuple[float, dict]] = {}


@app.get("/api/jobs/{job_id}/files")
async def list_job_files(job_id: str, db: AsyncSession = Depends(get_db)):
    """List all generated files for a job, grouped by category (cached for performance)."""
    job_repo = JobRepository(db)
    job = await job_repo.get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    output_dir = Path(job.output_path) if job.output_path else OUTPUT_DIR / job_id
    output_dir = output_dir.resolve()
    if not output_dir.exists():
        return {}

    try:
        dir_mtime = output_dir.stat().st_mtime
        if job_id in _file_tree_cache:
            cached_mtime, cached_tree = _file_tree_cache[job_id]
            if cached_mtime == dir_mtime:
                return cached_tree
    except Exception:
        dir_mtime = 0.0

    def get_file_tree(root_path: Path, current_path: Path):
        tree = []
        for item in sorted(current_path.iterdir(), key=lambda entry: entry.name.lower()):
            try:
                # Skip hidden files and certain directories
                if item.name.startswith('.') or item.name in ('node_modules', 'target', 'bin', 'obj', '__pycache__'):
                    continue

                relative_path = str(item.relative_to(root_path)).replace('\\', '/')
                if item.is_dir():
                    tree.append({
                        "name": item.name,
                        "path": relative_path,
                        "type": "directory",
                        "children": get_file_tree(root_path, item)
                    })
                else:
                    tree.append({
                        "name": item.name,
                        "path": relative_path,
                        "type": "file",
                        "size": item.stat().st_size
                    })
            except (OSError, ValueError):
                continue
        return tree

    # Organize by the requested categories: Frontend, Backend, Database
    def find_category_dir(name: str):
        direct = output_dir / name
        if direct.is_dir():
            return direct
        # Generated app may be nested one or two levels deep (e.g. output/<id>/<AppName>/backend)
        for pattern in (f"*/{name}", f"*/*/{name}"):
            for candidate in sorted(output_dir.glob(pattern)):
                if candidate.is_dir() and not any(p in ('node_modules', 'target') for p in candidate.parts):
                    return candidate
        return None

    categories = {}
    for category in ("frontend", "backend", "database"):
        cat_dir = find_category_dir(category)
        if cat_dir is not None:
            categories[category] = get_file_tree(output_dir, cat_dir)

    _file_tree_cache[job_id] = (dir_mtime, categories)
    return categories


@app.get("/api/jobs/{job_id}/file-content")
async def get_file_content(job_id: str, path: str, db: AsyncSession = Depends(get_db)):
    """Get the content of a generated file with robust path resolution."""
    job_repo = JobRepository(db)
    job = await job_repo.get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    output_dir = (Path(job.output_path) if job.output_path else OUTPUT_DIR / job_id).resolve()
    
    clean_subpath = path.lstrip("/\\")
    candidates = [
        output_dir / clean_subpath,
        output_dir / "frontend" / clean_subpath,
    ]
    if job.output_path:
        candidates.append(Path(job.output_path) / clean_subpath)
        candidates.append(Path(job.output_path) / "frontend" / clean_subpath)

    target_name = Path(clean_subpath).name
    for base_d in (output_dir, OUTPUT_DIR / job_id):
        if base_d.is_dir():
            for found in base_d.rglob(target_name):
                if found.is_file() and str(found).replace("\\", "/").endswith(clean_subpath.replace("\\", "/")):
                    candidates.append(found)

    final_path = None
    for cand in candidates:
        try:
            resolved = cand.resolve()
            if resolved.is_file():
                final_path = resolved
                break
        except Exception:
            continue

    if not final_path or not final_path.is_file():
        raise HTTPException(status_code=404, detail=f"File not found: {path}")

    try:
        content = final_path.read_text(encoding="utf-8")
        return {"content": content, "path": path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading file: {str(e)}")


@app.get("/api/jobs/{job_id}/sql/{file_name}")
async def download_generated_sql(
    job_id: str,
    file_name: str,
    sample_rows: int = Query(5, ge=0, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """Download schema.sql (DDL only) or data.sql, generated deterministically
    (pure Python, no LLM) from the job's schema.sql plus cached MS Access data."""
    from fastapi.responses import PlainTextResponse
    from converter.app.generators.database.sql_files import build_sql_files

    if file_name not in ("schema.sql", "data.sql"):
        raise HTTPException(status_code=400, detail="file_name must be schema.sql or data.sql")
    job_repo = JobRepository(db)
    job = await job_repo.get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    output_dir = (Path(job.output_path) if job.output_path else OUTPUT_DIR / job_id).resolve()
    candidates = [output_dir / "database" / "schema.sql",
                  output_dir.with_name(f"{output_dir.name}_removed") / "database" / "schema.sql"]
    schema_path = next((p for p in candidates if p.is_file()), None)
    if schema_path is None and output_dir.exists():
        schema_path = next(iter(sorted(output_dir.rglob("schema.sql"))), None)
    if schema_path is None:
        raise HTTPException(status_code=404, detail="schema.sql not found for this job")

    extraction_candidates = [
        getattr(job, "extraction_path", None),
        str(output_dir / ".extract" / "extraction.json"),
        str(OUTPUT_DIR / job_id / ".extract" / "extraction.json"),
    ]
    extraction_path = next((Path(p) for p in extraction_candidates if p and Path(p).is_file()), None)

    try:
        files = await asyncio.to_thread(build_sql_files, schema_path, extraction_path, sample_rows)
    except Exception as e:
        logger.exception("SQL generation failed for job %s", job_id)
        raise HTTPException(status_code=500, detail=f"SQL generation failed: {e}")

    return PlainTextResponse(
        files[file_name],
        media_type="application/sql; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )


@app.get("/api/jobs/{job_id}/preview-data")
async def get_job_preview_data(
    job_id: str,
    max_rows: int = Query(500, ge=1, le=5000),
    db: AsyncSession = Depends(get_db),
):
    """Real extracted MS Access rows ({table: [rows]}) used by the UI preview
    to answer the generated app's /api calls dynamically."""
    from converter.app.generators.database.sql_files import load_access_table_data

    job = await JobRepository(db).get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    output_dir = (Path(job.output_path) if job.output_path else OUTPUT_DIR / job_id).resolve()
    candidates = [
        getattr(job, "extraction_path", None),
        str(output_dir / ".extract" / "extraction.json"),
        str(OUTPUT_DIR / job_id / ".extract" / "extraction.json"),
    ]
    extraction_path = next((Path(p) for p in candidates if p and Path(p).is_file()), None)
    if extraction_path is None:
        return {"tables": {}}
    try:
        data = await asyncio.to_thread(load_access_table_data, extraction_path)
        ir_data = await IRRepository(db).get(job_id)
        if ir_data and ir_data.data:
            from converter.app.generators.database.preview_seed import generate_preview_seed_data
            tables_meta = ir_data.data.get("tables") or []
            rels_meta = ir_data.data.get("relationships") or []
            data = generate_preview_seed_data(tables_meta, data, rels_meta)
    except Exception as e:
        logger.exception("Preview data load failed for job %s", job_id)
        raise HTTPException(status_code=500, detail=f"Could not load table data: {e}")
    return {"tables": {t: (rows or [])[:max_rows] for t, rows in (data or {}).items()}}


@app.get("/api/jobs/{job_id}/db-schema")
async def get_job_db_schema(job_id: str, db: AsyncSession = Depends(get_db)):
    """Get database schema (tables and relationships) for ER diagram."""
    ir_repo = IRRepository(db)
    ir_data = await ir_repo.get(job_id)
    if not ir_data:
        raise HTTPException(status_code=404, detail="IR data not found for job")

    data = ir_data.data
    tables = []
    for t in data.get("tables", []):
        tables.append({
            "name": t.get("name"),
            "columns": [
                {
                    "name": c.get("name"),
                    "type": c.get("sql_type") or c.get("access_type"),
                    "pk": c.get("primary_key", False),
                    "fk": c.get("is_lookup", False)
                }
                for c in t.get("columns", [])
            ]
        })

    relationships = []
    for r in data.get("relationships", []):
        relationships.append({
            "name": r.get("name"),
            "parent_table": r.get("parent_table"),
            "child_table": r.get("child_table"),
            "parent_columns": r.get("parent_columns"),
            "child_columns": r.get("child_columns")
        })

    return {"tables": tables, "relationships": relationships}


def _resolve_job_frontend_dir(job: Any, job_id: str) -> Path:
    output_dir = (Path(job.output_path) if getattr(job, "output_path", None) else OUTPUT_DIR / job_id).resolve()
    return output_dir / "frontend"


def _build_angular_data_adapter_script(table_data: dict) -> str:
    payload = json.dumps(table_data or {}, default=str)
    return f"""<script>
(function() {{
  window.__A2J_DATA__ = {payload};
  window.addEventListener('error', function(e) {{
    try {{ window.parent.postMessage({{ type: 'a2j-angular-error', message: e.message || String(e.error || 'Runtime error') }}, '*'); }} catch (_) {{}}
  }});
  window.addEventListener('unhandledrejection', function(e) {{
    try {{ window.parent.postMessage({{ type: 'a2j-angular-error', message: String(e.reason || 'Unhandled promise rejection') }}, '*'); }} catch (_) {{}}
  }});

  var RAW = window.__A2J_DATA__ || {{}};
  var norm = function(s) {{ return String(s || '').toLowerCase().replace(/[^a-z0-9]/g, ''); }};
  var camel = function(s) {{
    var p = String(s || '').replace(/[^A-Za-z0-9]+/g, ' ').trim().split(' ');
    return p.map(function(w, i) {{ return i ? w.charAt(0).toUpperCase() + w.slice(1) : w.charAt(0).toLowerCase() + w.slice(1); }}).join('');
  }};
  var tables = {{}};
  Object.keys(RAW).forEach(function(name) {{
    var rows = (RAW[name] || []).map(function(r) {{
      var o = Object.assign({{}}, r);
      Object.keys(r || {{}}).forEach(function(k) {{ o[camel(k)] = r[k]; }});
      return o;
    }});
    tables[norm(name)] = {{ name: name, rows: rows, keys: Object.keys((RAW[name] && RAW[name][0]) || {{}}) }};
  }});
  var pkOf = function(t) {{
    if (!t) return [];
    var keys = t.keys || [];
    var k = keys.find(function(x) {{ return norm(x) === 'id'; }}) || keys.find(function(x) {{ return /id$/i.test(x); }}) || keys[0];
    return k ? [k, camel(k)] : [];
  }};
  var seq = 1000000;

  function handleApi(url, method, bodyStr) {{
    var path = String(url || '').replace(/^https?:\\/\\/[^/]+/, '').replace(/\\?.*$/, '');
    var parts = path.split('/').filter(Boolean);
    if (parts[0] === 'api') parts.shift();
    var resource = parts[0] || '';
    if (resource === 'dashboard') {{
      return {{ status: 200, data: {{ totalTables: Object.keys(tables).length, totalForms: 12, totalReports: 6 }} }};
    }}
    var t = tables[norm(resource)];
    if (!t) {{
      var normRes = norm(resource);
      var matchedKey = Object.keys(tables).find(function(k) {{ return k && (normRes.indexOf(k) !== -1 || k.indexOf(normRes) !== -1); }});
      if (matchedKey) t = tables[matchedKey];
    }}
    var m = String(method || 'GET').toUpperCase();
    var body = {{}};
    if (bodyStr && typeof bodyStr === 'string') {{ try {{ body = JSON.parse(bodyStr); }} catch (_) {{}} }}
    if (!t) {{
      if (m === 'GET') return {{ status: 200, data: parts[1] != null ? {{ id: parts[1], name: 'Record ' + parts[1] }} : [] }};
      return {{ status: 200, data: {{ id: ++seq, message: 'Success' }} }};
    }}
    var idVal = parts[1] != null ? decodeURIComponent(parts[1]) : null;
    var pk = pkOf(t);
    var idx = function() {{ return t.rows.findIndex(function(r) {{ return pk.some(function(k) {{ return String(r[k]) === idVal; }}); }}); }};
    if (m === 'GET') {{
      if (idVal == null) return {{ status: 200, data: t.rows }};
      var i = idx();
      return {{ status: 200, data: i >= 0 ? t.rows[i] : {{ id: idVal, name: 'Record ' + idVal }} }};
    }} else if (m === 'POST') {{
      var row = Object.assign({{ id: ++seq }}, body);
      t.rows.push(row);
      return {{ status: 201, data: row }};
    }} else if (m === 'PUT' || m === 'PATCH') {{
      var j = idx();
      if (j >= 0) {{ t.rows[j] = Object.assign({{}}, t.rows[j], body); return {{ status: 200, data: t.rows[j] }}; }}
      var nr = Object.assign({{ id: idVal || ++seq }}, body);
      t.rows.push(nr);
      return {{ status: 200, data: nr }};
    }} else if (m === 'DELETE') {{
      var k = idx();
      if (k >= 0) t.rows.splice(k, 1);
      return {{ status: 200, data: {{ success: true }} }};
    }}
    return {{ status: 200, data: {{}} }};
  }}

  var origFetch = window.fetch;
  window.fetch = function(input, init) {{
    var url = typeof input === 'string' ? input : (input && input.url) || '';
    if (url.indexOf('/api/') !== -1 && url.indexOf('/angular-preview/') === -1) {{
      var res = handleApi(url, (init && init.method) || 'GET', init && init.body);
      return Promise.resolve(new Response(JSON.stringify(res.data), {{
        status: res.status,
        headers: {{ 'Content-Type': 'application/json' }}
      }}));
    }}
    return origFetch.apply(this, arguments);
  }};

  var OrigXHR = window.XMLHttpRequest;
  window.XMLHttpRequest = function() {{
    var xhr = new OrigXHR();
    var _url = '';
    var _method = 'GET';
    var origOpen = xhr.open;
    var origSend = xhr.send;
    xhr.open = function(method, url) {{
      _method = method;
      _url = String(url || '');
      return origOpen.apply(xhr, arguments);
    }};
    xhr.send = function(body) {{
      if (_url.indexOf('/api/') !== -1 && _url.indexOf('/angular-preview/') === -1) {{
        var res = handleApi(_url, _method, body);
        var jsonText = JSON.stringify(res.data);
        setTimeout(function() {{
          Object.defineProperty(xhr, 'readyState', {{ value: 4, configurable: true }});
          Object.defineProperty(xhr, 'status', {{ value: res.status, configurable: true }});
          Object.defineProperty(xhr, 'statusText', {{ value: 'OK', configurable: true }});
          Object.defineProperty(xhr, 'responseText', {{ value: jsonText, configurable: true }});
          Object.defineProperty(xhr, 'response', {{ value: jsonText, configurable: true }});
          if (typeof xhr.onreadystatechange === 'function') xhr.onreadystatechange();
          if (typeof xhr.onload === 'function') xhr.onload();
          xhr.dispatchEvent(new Event('load'));
        }}, 10);
        return;
      }}
      return origSend.apply(xhr, arguments);
    }};
    return xhr;
  }};
}})();
</script>"""


@app.post("/api/jobs/{job_id}/angular-sandbox/build")
async def build_angular_sandbox(
    job_id: str,
    rebuild: bool = Query(False),
    db: AsyncSession = Depends(get_db),
):
    """Install dependencies and compile the generated Angular project for a job."""
    from converter.app.services.angular_sandbox import angular_sandbox_service

    job = await JobRepository(db).get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if str(getattr(job, "frontend_framework", "react") or "react").lower() != "angular":
        raise HTTPException(status_code=409, detail="This job is not configured for Angular.")

    frontend_dir = _resolve_job_frontend_dir(job, job_id)
    await angular_sandbox_service.build(job_id, frontend_dir, rebuild=rebuild)
    return angular_sandbox_service.to_dict(job_id)


@app.get("/api/jobs/{job_id}/angular-sandbox/status")
async def get_angular_sandbox_status(job_id: str):
    """Get current Angular sandbox build status and errors for a job."""
    from converter.app.services.angular_sandbox import angular_sandbox_service

    return angular_sandbox_service.to_dict(job_id)


@app.get("/api/jobs/{job_id}/angular-preview")
@app.get("/api/jobs/{job_id}/angular-preview/{file_path:path}")
async def serve_angular_preview(
    job_id: str,
    file_path: str = "",
    db: AsyncSession = Depends(get_db),
):
    """Serve compiled Angular static assets with injected MS Access preview data adapter."""
    from fastapi.responses import HTMLResponse
    from converter.app.services.angular_sandbox import angular_sandbox_service, resolve_preview_asset
    from converter.app.generators.database.sql_files import load_access_table_data

    job = await JobRepository(db).get_simple(job_id)
    frontend_dir = _resolve_job_frontend_dir(job, job_id) if job else OUTPUT_DIR / job_id / "frontend"
    st = angular_sandbox_service.get_state(job_id, frontend_dir)

    if st.status != "ready" or not st.dist_dir or not st.dist_dir.is_dir():
        raise HTTPException(status_code=404, detail="Angular preview not built yet")

    dist_root = st.dist_dir.resolve()
    try:
        target = resolve_preview_asset(dist_root, file_path)
    except PermissionError:
        raise HTTPException(status_code=403, detail="Forbidden")

    if target.name == "index.html":
        html = target.read_text(encoding="utf-8", errors="replace")
        table_data = {}
        output_dir = (Path(job.output_path) if job and getattr(job, "output_path", None) else OUTPUT_DIR / job_id).resolve()
        extraction_candidates = [
            getattr(job, "extraction_path", None) if job else None,
            str(output_dir / ".extract" / "extraction.json"),
            str(OUTPUT_DIR / job_id / ".extract" / "extraction.json"),
        ]
        extraction_path = next((Path(p) for p in extraction_candidates if p and Path(p).is_file()), None)
        if extraction_path:
            try:
                table_data = await asyncio.to_thread(load_access_table_data, extraction_path)
            except Exception as exc:
                logger.warning(f"Could not load MS Access table data for preview adapter: {exc}")
                table_data = {}

        adapter_script = _build_angular_data_adapter_script(table_data)
        if "</head>" in html:
            html = html.replace("</head>", f"{adapter_script}\n</head>", 1)
        else:
            html = adapter_script + html
        return HTMLResponse(content=html)

    return FileResponse(path=target)


@app.get("/api/jobs/{job_id}/download")
async def download_result(job_id: str, db: AsyncSession = Depends(get_db)):
    """Download the generated project as a ZIP file."""
    job_repo = JobRepository(db)
    job = await job_repo.get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    state_str = str(job.state or "").upper()
    if state_str not in ("COMPLETED", "SUCCESS", "FINISHED") and not job.output_path:
        raise HTTPException(status_code=400, detail=f"Job not completed (current state: {job.state})")

    if not job.output_path:
        raise HTTPException(status_code=404, detail="Output path not found")

    raw_output_path = Path(job.output_path)
    candidate_dirs = [raw_output_path]
    if not raw_output_path.is_absolute():
        converter_root = Path(__file__).resolve().parents[2]
        workspace_root = Path(__file__).resolve().parents[3]
        candidate_dirs.extend([
            Path.cwd() / raw_output_path,
            converter_root / raw_output_path,
            workspace_root / raw_output_path,
            workspace_root / "outputs" / raw_output_path.name,
            converter_root / "outputs" / raw_output_path.name,
        ])

    output_dir = next((p for p in candidate_dirs if p.exists() and p.is_dir()), None)
    if not output_dir:
        raise HTTPException(status_code=404, detail=f"Output directory does not exist: {raw_output_path}")

    import uuid
    import zipfile
    import tempfile
    uid = uuid.uuid4().hex[:8]
    zip_path = Path(tempfile.gettempdir()) / f"{output_dir.name}_{uid}.zip"

    _skip_dirs = {"node_modules", "target", ".git", "__pycache__", ".venv", "venv"}

    def _build_zip() -> None:
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(output_dir):
                dirs[:] = [d for d in dirs if d not in _skip_dirs]
                for file in files:
                    file_path = Path(root) / file
                    arcname = file_path.relative_to(output_dir)
                    zf.write(file_path, arcname)

    try:
        await asyncio.to_thread(_build_zip)
    except Exception as exc:
        logger.error(f"Failed to create ZIP archive for job {job_id}: {exc}")
        raise HTTPException(status_code=500, detail=f"Failed to create ZIP archive: {str(exc)}")

    if not zip_path.exists():
        raise HTTPException(status_code=500, detail="ZIP archive was not created successfully")

    safe_name = "".join(c for c in (job.project_name or "ConvertedApplication") if c.isalnum() or c in ("-", "_", ".")).strip() or "ConvertedApplication"
    logger.info(f"Streaming ZIP archive for job {job_id}: {zip_path} ({zip_path.stat().st_size} bytes)")
    from starlette.background import BackgroundTask
    return FileResponse(
        path=zip_path,
        filename=f"{safe_name}.zip",
        media_type="application/zip",
        background=BackgroundTask(lambda p=zip_path: p.unlink(missing_ok=True)),
    )


class RemoveFilesRequest(BaseModel):
    files: list[str]

@app.post("/api/jobs/{job_id}/remove-files")
async def remove_files(job_id: str, request: RemoveFilesRequest, db: AsyncSession = Depends(get_db)):
    """Remove specific files from the generated project and move them to a removed_files directory."""
    job_repo = JobRepository(db)
    job = await job_repo.get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if not job.output_path:
        raise HTTPException(status_code=404, detail="Output not found")

    output_dir = Path(job.output_path)
    removed_dir = output_dir.parent / f"{output_dir.name}_removed"
    removed_dir.mkdir(parents=True, exist_ok=True)

    removed_files = []
    for file_path in request.files:
        try:
            import os
            clean_path = os.path.normpath(file_path).lstrip('\\/')
            if '..' in clean_path:
                continue

            src_file = output_dir / clean_path
            
            # Security check
            if output_dir.resolve() not in src_file.resolve().parents:
                continue

            if src_file.exists() and src_file.is_file():
                dest_file = removed_dir / clean_path
                dest_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src_file), str(dest_file))
                removed_files.append(clean_path)
        except Exception as e:
            logger.error(f"Error removing file {file_path}: {e}")

    return {"status": "success", "removed": removed_files}


@app.get("/api/jobs/{job_id}/download-removed")
async def download_removed_files(job_id: str, db: AsyncSession = Depends(get_db)):
    """Download the removed files as a ZIP."""
    job_repo = JobRepository(db)
    job = await job_repo.get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if not job.output_path:
        raise HTTPException(status_code=404, detail="Output not found")

    output_dir = Path(job.output_path)
    removed_dir = output_dir.parent / f"{output_dir.name}_removed"

    if not removed_dir.exists() or not any(removed_dir.iterdir()):
        raise HTTPException(status_code=404, detail="No removed files found")

    import uuid
    uid = uuid.uuid4().hex[:8]
    zip_path = output_dir.parent / f"{output_dir.name}_removed_{uid}.zip"
    try:
        shutil.make_archive(str(zip_path.with_suffix('')), "zip", removed_dir)
    except Exception as exc:
        logger.error(f"Failed to create removed files ZIP for job {job_id}: {exc}")
        raise HTTPException(status_code=500, detail=f"Failed to create ZIP archive: {str(exc)}")

    if not zip_path.exists():
        raise HTTPException(status_code=500, detail="ZIP archive was not created successfully")

    return FileResponse(
        path=zip_path,
        filename=f"{job.project_name or 'ConvertedApplication'}_removed_files.zip",
        media_type="application/zip",
    )


@app.get("/api/jobs/{job_id}/report")
async def get_report(job_id: str, db: AsyncSession = Depends(get_db)):
    """Get the migration report."""
    job_repo = JobRepository(db)
    job = await job_repo.get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if not job.output_path:
        raise HTTPException(status_code=404, detail="Report not available yet")

    report_path = Path(job.output_path) / "migration-report" / "migration-report.json"
    if not report_path.exists():
        support_repo = SupportabilityRepository(db)
        supportability = await support_repo.get_by_job(job_id)
        if not supportability:
            raise HTTPException(status_code=404, detail="Report not available yet")

        extraction_data: dict = {}
        if getattr(job, "extraction_path", None) and Path(job.extraction_path).exists():
            try:
                extraction_data = json.loads(Path(job.extraction_path).read_text(encoding="utf-8"))
            except Exception:
                extraction_data = {}

        return JSONResponse(content={
            "statistics": {
                "tables": job.tables_count or 0,
                "queries": job.queries_count or 0,
                "forms": job.forms_count or 0,
                "reports": job.reports_count or 0,
                "macros": job.macros_count or 0,
                "vba_modules": job.vba_modules_count or 0,
            },
            "coverage": {},
            "tables_detail": _tables_detail(extraction_data),
            "supportability": [
                {
                    "object": item.object_name,
                    "category": item.category,
                    "status": item.status,
                    "complexity": item.complexity,
                    "risk": item.risk,
                    "conversion": item.conversion,
                    "confidence": item.confidence,
                    "reason": item.reason,
                }
                for item in supportability
            ],
        })

    report_content = json.loads(report_path.read_text(encoding="utf-8"))
    # Latest *executed* functional verification (never a cached/static figure): the Result page reads
    # Verified FL from here so it always reflects the most recent run.
    report_content["verification"] = await _latest_verification(job.output_path)
    if not report_content.get("tables_detail"):
        report_content["tables_detail"] = []
        for cp in (
            getattr(job, "extraction_path", None),
            str(Path("converter/outputs") / job_id / ".extract" / "extraction.json"),
            str(Path(job.output_path) / ".extract" / "extraction.json"),
        ):
            if cp and Path(cp).exists():
                try:
                    report_content["tables_detail"] = _tables_detail(
                        json.loads(Path(cp).read_text(encoding="utf-8")))
                    break
                except Exception:
                    pass
    return JSONResponse(content=report_content)


def _tables_detail(extraction: Optional[dict]) -> list[dict]:
    """Per-table summary (name, rows, columns) for the Modernization page."""
    out = []
    for t in (extraction or {}).get("tables", []) or []:
        name = t.get("name")
        if not name or name.startswith("MSys") or name.startswith("~"):
            continue
        out.append({
            "name": name,
            "row_count": t.get("row_count"),
            "columns": len(t.get("columns") or []),
            "is_linked": bool(t.get("is_linked")),
        })
    return out


_verification_cache: dict[str, tuple[float, dict]] = {}
_verification_running: set[str] = set()


async def _latest_verification(output_path: Optional[str]) -> dict:
    """Metrics of the latest stored verification run (cached with directory mtime)."""
    if not output_path:
        return {"available": False, "note": "no output directory for this job"}
    path_obj = Path(output_path)
    if not path_obj.exists():
        return {"available": False, "note": "output directory does not exist"}
    try:
        mtime = path_obj.stat().st_mtime
        if output_path in _verification_cache:
            cached_mtime, cached_metrics = _verification_cache[output_path]
            if cached_mtime == mtime:
                return cached_metrics

        from ..verification.engine import load_metrics
        metrics = await asyncio.to_thread(load_metrics, output_path)
        result = json.loads(json.dumps(metrics, default=str))
        _verification_cache[output_path] = (mtime, result)
        return result
    except Exception as exc:  # noqa: BLE001 - the Result page must still render
        logger.warning("could not load verification metrics: %s", exc)
        return {"available": False, "error": str(exc)}


async def _verification_job(job_id: str, db: AsyncSession):
    job = await JobRepository(db).get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if not job.output_path or not Path(job.output_path).exists():
        raise HTTPException(status_code=404, detail="Job output not available yet")
    return job


@app.get("/api/jobs/{job_id}/verification")
async def get_verification(job_id: str, detail: bool = False, db: AsyncSession = Depends(get_db)):
    """Latest executed verification: Verified FL/BL (functionality- and test-level), per-module
    breakdown, environment, and - with ``detail=true`` - every functionality with its test evidence."""
    job = await _verification_job(job_id, db)
    result = await _latest_verification(job.output_path)
    if detail and result.get("available"):
        from ..verification.store import VerificationStore
        run = await asyncio.to_thread(VerificationStore(job.output_path).load_latest)
        result["functionalities"] = json.loads(json.dumps(
            (run or {}).get("functionalities", []), default=str))
    return JSONResponse(content=result)


@app.post("/api/jobs/{job_id}/verification/run")
async def run_job_verification(job_id: str, rerun: Optional[str] = None, ui: bool = False,
                               db: AsyncSession = Depends(get_db)):
    """Execute functional verification now (database, backend routes when a backend is reachable, ...).
    ``rerun`` = comma-separated statuses (e.g. ``FAIL,BLOCKED``) to execute again.
    ``ui=true`` also runs the Selenium UI verification (same engine as ``--ui`` on the CLI); the response
    carries its real status (PASS/FAIL/PARTIAL/BLOCKED) under ``ui_verification`` and a report reference."""
    job = await _verification_job(job_id, db)
    if job_id in _verification_running:
        raise HTTPException(status_code=409, detail="A verification run is already in progress for this job")
    from ..verification.engine import run_verification
    _verification_running.add(job_id)
    try:
        run = await asyncio.to_thread(
            run_verification, job.output_path, job_id=job_id,
            rerun=[s.strip() for s in rerun.split(",") if s.strip()] if rerun else None, ui=ui)
    except Exception as exc:  # noqa: BLE001
        logger.exception("verification run failed for %s", job_id)
        raise HTTPException(status_code=500, detail=f"Verification run failed: {exc}")
    finally:
        _verification_running.discard(job_id)
    result = await _latest_verification(job.output_path)
    if isinstance(result, dict):
        result["report"] = {"run_id": run["run_id"], "latest": f"/api/jobs/{job_id}/verification?detail=true",
                            "evidence": f"/api/jobs/{job_id}/verification/evidence/{run['run_id']}"}
    return JSONResponse(content=result)


@app.get("/api/jobs/{job_id}/verification/evidence/{run_id}")
async def get_verification_evidence(job_id: str, run_id: str, db: AsyncSession = Depends(get_db)):
    """Full execution log (executed statements / HTTP calls) of one verification run."""
    job = await _verification_job(job_id, db)
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}-[0-9a-f]{6}", run_id):
        raise HTTPException(status_code=400, detail="Invalid run id")
    from ..verification.store import VerificationStore
    log = VerificationStore(job.output_path).evidence_path(run_id)
    if not log.exists():
        raise HTTPException(status_code=404, detail="Evidence log not found")
    return FileResponse(path=log, media_type="text/plain")


@app.get("/api/jobs/{job_id}/verification/screenshot/{run_id}/{name}")
async def get_verification_screenshot(job_id: str, run_id: str, name: str, db: AsyncSession = Depends(get_db)):
    """A screenshot captured by the browser (Selenium) verification of one run."""
    job = await _verification_job(job_id, db)
    from ..verification.store import VerificationStore
    path = VerificationStore(job.output_path).screenshot_path(run_id, name)   # validates ids, no traversal
    if path is None:
        raise HTTPException(status_code=404, detail="Screenshot not found")
    return FileResponse(path=path, media_type="image/png")


@app.get("/api/jobs/{job_id}/verification/report")
async def get_verification_report(job_id: str, download: bool = False, db: AsyncSession = Depends(get_db)):
    """Self-contained HTML verification report (metrics, evidence, UI checks with embedded screenshots)
    built from the latest stored run."""
    job = await _verification_job(job_id, db)
    from fastapi.responses import HTMLResponse
    from ..verification.report_html import render_latest
    page = await asyncio.to_thread(render_latest, job.output_path, job_id)
    if page is None:
        raise HTTPException(status_code=404, detail="No verification run recorded for this job yet")
    headers = {"Content-Security-Policy": "default-src 'none'; img-src data:; style-src 'unsafe-inline'"}
    if download:
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", job_id)
        headers["Content-Disposition"] = f'attachment; filename="verification-report-{safe}.html"'
    return HTMLResponse(content=page, headers=headers)


@app.get("/api/jobs/{job_id}/report/html")
async def get_report_html(job_id: str, db: AsyncSession = Depends(get_db)):
    """Get the migration report as HTML."""
    job_repo = JobRepository(db)
    job = await job_repo.get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if not job.output_path:
        raise HTTPException(status_code=404, detail="HTML report not available yet")

    report_path = Path(job.output_path) / "migration-report" / "migration-report.html"
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="HTML report not found")

    return FileResponse(path=report_path, media_type="text/html")


@app.post("/api/jobs/{job_id}/cancel")
async def cancel_job(job_id: str):
    """Cancel a queued or running conversion job."""
    from converter.app.jobs.queue import get_job_queue
    if not await get_job_queue().cancel(job_id):
        raise HTTPException(status_code=409, detail="Job is not queued or running")
    return {"job_id": job_id, "status": "cancelling"}


@app.get("/api/jobs/{job_id}/execution")
async def get_job_execution(job_id: str):
    """Execution status from the job queue: queued/running/retrying/completed/failed/cancelled,
    progress, attempts and last error."""
    from converter.app.jobs.queue import get_job_queue
    queue = get_job_queue()
    if hasattr(queue, "get_async"):
        info = await queue.get_async(job_id)
    else:
        item = queue.get(job_id)
        info = item.to_dict() if item else None
    if not info:
        raise HTTPException(status_code=404, detail="Job not known to the queue")
    return info


@app.get("/api/queue")
async def queue_stats():
    from converter.app.jobs.queue import get_job_queue
    from converter.app.storage import get_storage
    queue = get_job_queue()
    return {
        "queue": queue.stats(),
        "jobs": [j.to_dict() for j in queue.list()[:50]],
        "storage": get_storage().describe(),
    }


@app.delete("/api/jobs/{job_id}")
async def delete_job(job_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a job and its files."""
    job_repo = JobRepository(db)
    job = await job_repo.get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Stop it first if it is still queued/running
    from converter.app.jobs.queue import get_job_queue
    try:
        await get_job_queue().cancel(job_id)
    except Exception:
        pass

    # Clean up files
    if job.source_file:
        upload_path = Path(job.source_file)
        if upload_path.exists():
            upload_path.unlink()
        # A local-direct job staged its copy inside uploads/local-<job_id>/source/,
        # so removing just the file would leave the directories behind. Only
        # ever touch our own staging tree — never the user's original database.
        if job.source_mode == SOURCE_MODE_LOCAL:
            staging_dir = UPLOAD_DIR / f"local-{job.id}"
            if staging_dir.is_dir():
                shutil.rmtree(staging_dir, ignore_errors=True)

    if job.output_path:
        output_dir = Path(job.output_path)
        if output_dir.exists():
            shutil.rmtree(output_dir)
        zip_path = output_dir.with_suffix(".zip")
        if zip_path.exists():
            zip_path.unlink()

    from converter.app.storage import get_storage
    storage = get_storage()
    if storage.durable:
        await asyncio.to_thread(storage.delete_prefix, f"outputs/{job_id}")

    await job_repo.delete(job_id)
    await db.commit()
    return {"status": "deleted"}


@app.get("/api/versions")
async def get_versions():
    """Get supported technology versions."""
    return {
        "backend": {
            "framework": "Spring Boot",
            "versions": ["4.1.0"],
            "java_versions": [17, 21, 25],
        },
        "frontend": {
            "framework": "React",
            "versions": ["19.2.8"],
            "node_versions": [20, 22, 24],
        },
        "database": {
            "engine": "PostgreSQL",
            "versions": ["16", "17", "18"],
        },
    }


# ---------------------------------------------------------------- LLM Orchestration Endpoints

class LLMRequest(BaseModel):
    """LLM generation request."""
    prompt: str
    system_prompt: Optional[str] = None
    json_mode: bool = False
    model: Optional[str] = None
    provider: str = "ollama"
    temperature: float = 0.1
    max_tokens: int = 4096


def _llm_config_for_request(provider: str, model: Optional[str], temperature: float, max_tokens: int):
    """Build an LLMConfig for ad-hoc API requests.

    ``ollama`` (default) resolves model/base URL from OLLAMA_* env vars.
    ``openrouter`` / ``ford`` are honoured only when explicitly requested.
    """
    import os
    from converter.app.llm.provider import LLMConfig, LLMProviderType

    name = (provider or "ollama").strip().lower()
    if name in ("ollama", "local"):
        return LLMConfig(provider_type=LLMProviderType.OLLAMA, model=model,
                         temperature=temperature, max_tokens=max_tokens)
    if name == "openrouter":
        return LLMConfig(provider_type=LLMProviderType.OPENROUTER, model=model,
                         temperature=temperature, max_tokens=max_tokens)
    if name == "ford":
        return LLMConfig(
            provider_type=LLMProviderType.OPENROUTER,
            model=model or os.environ.get("FORD_LLM_MODEL"),
            base_url=os.environ.get("FORD_LLM_BASE_URL"),
            api_key=os.environ.get("FORD_LLM_API_KEY"),
            temperature=temperature,
            max_tokens=max_tokens,
        )
    return LLMConfig(
        provider_type=LLMProviderType.OLLAMA,
        model=model or os.environ.get("OLLAMA_MODEL"),
        temperature=temperature,
        max_tokens=max_tokens,
    )


class LLMStructuredRequest(BaseModel):
    """LLM structured generation request."""
    prompt: str
    response_schema: dict
    system_prompt: Optional[str] = None
    model: Optional[str] = None
    provider: str = "ollama"
    temperature: float = 0.1
    max_tokens: int = 4096


def _request_llm_client(request) -> "Any":
    """Ad-hoc provider/model from the request, still routed through the central
    client so retries, usage tracking and caching apply."""
    from converter.app.llm.provider import LLMProviderFactory
    from converter.app.llm.client import LLMClient, get_llm_client

    config = _llm_config_for_request(request.provider, request.model, request.temperature, request.max_tokens)
    shared = get_llm_client()
    return LLMClient(LLMProviderFactory.create(config), cache=shared.cache, usage=shared.usage)


@app.post("/api/llm/generate")
async def llm_generate(request: LLMRequest, db: AsyncSession = Depends(get_db)):
    """Generate text using LLM."""
    client = _request_llm_client(request)
    logger.info("Handling /api/llm/generate request: Model=%s", client.config.model)
    response = await asyncio.to_thread(
        client.generate, request.prompt,
        system_prompt=request.system_prompt, json_mode=request.json_mode,
    )
    return {
        "content": response.content,
        "model": response.model,
        "tokens_used": response.tokens_used,
        "cached": response.cached,
    }


@app.get("/api/llm/status")
async def llm_status():
    """Get current LLM connection status and connected model."""
    from converter.app.llm.provider import get_default_provider
    try:
        provider = get_default_provider()
        cfg = provider.config
        return {
            "status": "connected",
            "provider": "ollama" if os.environ.get("LLM_PROVIDER", "ollama").strip().lower() in ("ollama", "local")
            else (cfg.provider_type.value if cfg.provider_type else "ollama"),
            "model": cfg.model,
            "base_url": cfg.base_url,
            "temperature": cfg.temperature,
            "max_tokens": cfg.max_tokens,
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
        }


@app.post("/api/llm/generate_structured")
async def llm_generate_structured(request: LLMStructuredRequest, db: AsyncSession = Depends(get_db)):
    """Generate structured JSON using LLM (validated against response_schema)."""
    from converter.app.llm.client import LLMSchemaError

    client = _request_llm_client(request)
    try:
        return await asyncio.to_thread(
            client.generate_structured, request.prompt, request.response_schema,
            system_prompt=request.system_prompt,
        )
    except LLMSchemaError as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.get("/api/llm/usage")
async def llm_usage():
    """Token, cost, cache-hit, retry and failure counters per task and prompt version."""
    from converter.app.llm.client import get_llm_client
    client = get_llm_client()
    return {**client.usage.snapshot(), "client": client.health()}


# ---------------------------------------------------------------- Operations

@app.get("/health", tags=["ops"])
async def health():
    """Liveness: the process is up and serving requests."""
    return {"status": "ok", "time": datetime.utcnow().isoformat() + "Z"}


async def _readiness() -> tuple[bool, dict]:
    checks: dict[str, Any] = {}
    # Database
    try:
        from sqlalchemy import text as _sql
        async with get_session() as session:
            await session.execute(_sql("SELECT 1"))
        checks["database"] = {"ok": True}
    except Exception as e:
        checks["database"] = {"ok": False, "error": str(e)[:200]}
    # Writable output dir
    try:
        probe = OUTPUT_DIR / ".ready_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        checks["storage"] = {"ok": True, "path": str(OUTPUT_DIR)}
    except Exception as e:
        checks["storage"] = {"ok": False, "error": str(e)[:200]}
    # Job queue
    try:
        from converter.app.jobs.queue import get_job_queue
        checks["job_queue"] = {"ok": True, **get_job_queue().stats()}
    except Exception as e:
        checks["job_queue"] = {"ok": False, "error": str(e)[:200]}
    # LLM (informational: conversions still run deterministically without it)
    try:
        from converter.app.llm.client import get_llm_client
        checks["llm"] = {"ok": True, **get_llm_client().health()}
    except Exception as e:
        checks["llm"] = {"ok": False, "optional": True, "error": str(e)[:200]}
    ready = all(v.get("ok") or v.get("optional") for v in checks.values())
    return ready, checks


@app.get("/ready", tags=["ops"])
async def ready():
    """Readiness: database, storage and job queue are usable."""
    ok, checks = await _readiness()
    return JSONResponse(status_code=200 if ok else 503,
                        content=json.loads(json.dumps({"ready": ok, "checks": checks}, default=str)))


@app.get("/metrics", tags=["ops"])
async def prometheus_metrics():
    """Prometheus text format: conversion time, job failure rate, LLM cost/failures."""
    from fastapi.responses import PlainTextResponse
    from converter.app.observability import get_metrics
    return PlainTextResponse(get_metrics().prometheus())


@app.get("/api/ops/summary", tags=["ops"])
async def ops_summary():
    """Aggregate job + LLM metrics (used by the UI usage pop-up)."""
    try:
        from converter.app.observability import get_metrics
        return get_metrics().summary()
    except Exception as e:
        logger.warning("ops_summary fallback: %s", e)
        return {
            "jobs_total": 0, "jobs_running": 0, "jobs_completed": 0,
            "jobs_failed": 0, "failure_rate": 0.0, "avg_conversion_s": 0.0,
            "max_conversion_s": 0.0, "llm": {"calls": 0, "completed": 0, "failed": 0, "cached": 0, "retries": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "cost_usd": 0.0, "latency_s": 0.0}, "llm_failure_rate": 0.0
        }


@app.get("/api/ops/jobs", tags=["ops"])
async def ops_jobs(limit: int = Query(50, ge=1, le=500)):
    """Per-job metrics: status, duration, step timings and LLM usage."""
    try:
        from converter.app.observability import get_metrics
        return get_metrics().list_jobs(limit)
    except Exception as e:
        logger.warning("ops_jobs fallback: %s", e)
        return []


@app.get("/api/ops/jobs/{job_id}", tags=["ops"])
async def ops_job(job_id: str):
    try:
        from converter.app.observability import get_metrics
        j = get_metrics().get_job(job_id)
        if not j:
            raise HTTPException(status_code=404, detail="No metrics for this job")
        return j
    except HTTPException:
        raise
    except Exception as e:
        logger.warning("ops_job fallback: %s", e)
        raise HTTPException(status_code=404, detail="No metrics for this job")


@app.get("/api/ops/llm-calls", tags=["ops"])
async def ops_llm_calls(job_id: Optional[str] = None, limit: int = Query(50, ge=1, le=500)):
    """Most recent LLM calls (status completed/cached/failed, tokens, cost, latency)."""
    try:
        from converter.app.observability import get_metrics
        return get_metrics().recent_llm_calls(job_id, limit)
    except Exception as e:
        logger.warning("ops_llm_calls fallback: %s", e)
        return []


@app.post("/api/ops/print", tags=["ops"])
async def ops_print():
    """Print the all-jobs + LLM usage table to the server terminal."""
    from converter.app.observability import print_all_jobs
    print_all_jobs()
    return {"printed": True}


@app.get("/api/llm/prompts")
async def llm_prompts():
    """Versioned prompts available under prompts/."""
    from converter.app.llm.prompts import get_prompt_registry
    return get_prompt_registry().list()


@app.get("/api/llm/cache")
async def llm_cache_stats(db: AsyncSession = Depends(get_db)):
    """Get LLM cache statistics."""
    from sqlalchemy import select, func
    from converter.app.database import LLMCacheModel

    result = await db.execute(
        select(
            func.count(LLMCacheModel.id),
            func.sum(LLMCacheModel.tokens_used),
            func.sum(LLMCacheModel.access_count),
        )
    )
    count, total_tokens, total_access = result.one()

    return {
        "entries": count or 0,
        "total_tokens": total_tokens or 0,
        "total_accesses": total_access or 0,
    }


@app.delete("/api/llm/cache")
async def llm_clear_cache(db: AsyncSession = Depends(get_db)):
    """Clear LLM cache."""
    from sqlalchemy import delete
    from converter.app.database import LLMCacheModel

    await db.execute(delete(LLMCacheModel))
    await db.commit()
    from converter.app.llm.client import get_llm_client
    get_llm_client().cache.clear()
    return {"status": "cleared"}


# ---------------------------------------------------------------- External Dependency Endpoints

@app.get("/api/jobs/{job_id}/dependencies")
async def get_external_dependencies(job_id: str, db: AsyncSession = Depends(get_db)):
    """Get external dependencies for a job."""
    ext_repo = ExternalDependencyRepository(db)
    deps = await ext_repo.get_by_job(job_id)
    return [
        {
            "id": str(d.id),
            "type": d.dependency_type,
            "connection_info": d.connection_info,
            "location": d.location,
            "source_table": d.source_table,
            "target_table": d.target_table,
            "migration_strategy": d.migration_strategy,
            "support_status": d.support_status,
            "risk_level": d.risk_level,
            "has_credentials": d.has_credentials,
            "details": d.details,
        }
        for d in deps
    ]


# ---------------------------------------------------------------- Build Logs Endpoints

@app.get("/api/jobs/{job_id}/build-logs")
async def get_build_logs(job_id: str, db: AsyncSession = Depends(get_db)):
    """Get build logs for a job."""
    build_log_repo = BuildLogRepository(db)
    logs = await build_log_repo.get_by_job(job_id)
    return [
        {
            "id": str(log.id),
            "phase": log.phase,
            "step": log.step,
            "status": log.status,
            "output": log.output,
            "error": log.error,
            "started_at": log.started_at.isoformat() if log.started_at else None,
            "completed_at": log.completed_at.isoformat() if log.completed_at else None,
        }
        for log in logs
    ]


# ---------------------------------------------------------------- main

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)