"""Central runtime settings for the single Access2Java FastAPI application.

All paths are anchored to the repository root (not the process CWD), so
``run_backend.py``, ``run_wizard.py`` and Render all read/write the same
locations. Every value can be overridden with an environment variable.
"""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _path(env: str, default: Path) -> Path:
    value = os.environ.get(env, "").strip()
    p = Path(value) if value else default
    return p if p.is_absolute() else (REPO_ROOT / p)


def _int(env: str, default: int) -> int:
    try:
        return int(os.environ.get(env, default))
    except (TypeError, ValueError):
        return default


# ------------------------------------------------------------------ storage
DATA_DIR = _path("A2J_DATA_DIR", REPO_ROOT)
UPLOAD_DIR = _path("A2J_UPLOAD_DIR", DATA_DIR / "uploads")
OUTPUT_DIR = _path("A2J_OUTPUT_DIR", DATA_DIR / "outputs")

#: "local" (default) or "s3" (S3, MinIO, or GCS via its S3-compatible API)
STORAGE_BACKEND = os.environ.get("A2J_STORAGE_BACKEND", "local").strip().lower()
#: Job files older than this are removed by the cleanup task (0 = never).
#: Off by default locally so existing outputs aren't deleted; Render sets 72.
RETENTION_HOURS = _int("A2J_RETENTION_HOURS", 0)
CLEANUP_INTERVAL_MINUTES = _int("A2J_CLEANUP_INTERVAL_MINUTES", 60)
#: Uploaded source databases are sensitive: delete them after this many hours
#: even when RETENTION_HOURS (outputs) is 0. Set to 0 to keep uploads forever.
UPLOAD_RETENTION_HOURS = _int("A2J_UPLOAD_RETENTION_HOURS", 24)
#: Analysis cache: extraction results keyed by a SHA-256 of the source file,
#: so analysing the same Access application again skips MS Access entirely.
ANALYSIS_CACHE_DIR = _path("A2J_ANALYSIS_CACHE_DIR", DATA_DIR / "storage" / "analysis-cache")
ANALYSIS_CACHE_ENABLED = os.environ.get("A2J_ANALYSIS_CACHE", "1").strip().lower() not in {"0", "false", "no", "off"}
#: Cached entries older than this many days are ignored and removed (0 = keep forever).
ANALYSIS_CACHE_MAX_AGE_DAYS = _int("A2J_ANALYSIS_CACHE_MAX_AGE_DAYS", 30)


def _bool(env: str, default: bool) -> bool:
    value = os.environ.get(env)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _list(env: str, default: list[str]) -> list[str]:
    value = os.environ.get(env, "").strip()
    return [v.strip() for v in value.split(",") if v.strip()] if value else default


# ------------------------------------------------------------------ security
#: Max size (MB) of a single uploaded file.
MAX_UPLOAD_MB = _int("A2J_MAX_UPLOAD_MB", 500)
#: When true every /api endpoint (except auth + health) requires a Bearer JWT.
#: Off by default so the local wizard keeps working; enable in shared deployments.
REQUIRE_AUTH = _bool("A2J_REQUIRE_AUTH", False)
#: Roles allowed to run conversions when REQUIRE_AUTH is on.
WRITE_ROLES = set(_list("A2J_WRITE_ROLES", ["admin", "user"]))
ADMIN_ROLES = set(_list("A2J_ADMIN_ROLES", ["admin"]))
#: Simple per-client rate limit (requests/minute) for /api. 0 disables.
RATE_LIMIT_PER_MINUTE = _int("A2J_RATE_LIMIT_PER_MINUTE", 300)
#: Stricter limit for upload / job-creation endpoints.
UPLOAD_RATE_LIMIT_PER_MINUTE = _int("A2J_UPLOAD_RATE_LIMIT_PER_MINUTE", 20)
#: Explicit CORS origins (comma separated), plus the configured frontend URL.
_cors_origins = _list(
    "A2J_CORS_ORIGINS",
    [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
)
_frontend_url = os.environ.get("FRONTEND_URL", "").strip()
if _frontend_url:
    if "://" not in _frontend_url:
        _frontend_url = f"https://{_frontend_url}"
    from urllib.parse import urlsplit
    _parsed_frontend_url = urlsplit(_frontend_url)
    if _parsed_frontend_url.scheme in {"http", "https"} and _parsed_frontend_url.netloc:
        _cors_origins.append(f"{_parsed_frontend_url.scheme}://{_parsed_frontend_url.netloc}")
CORS_ORIGINS = list(dict.fromkeys(_cors_origins))
#: Optional origin regex; empty disables (LAN wildcard is opt-in now).
CORS_ORIGIN_REGEX = os.environ.get("A2J_CORS_ORIGIN_REGEX", "").strip() or None
#: Optional antivirus command, e.g. "clamscan --no-summary {path}". Non-zero exit = reject.
UPLOAD_SCAN_COMMAND = os.environ.get("A2J_UPLOAD_SCAN_COMMAND", "").strip()

# ------------------------------------------------------------------ jobs
#: "inprocess" (default, no infra) or "arq" (Redis-backed, needs REDIS_URL)
JOB_QUEUE_BACKEND = os.environ.get("A2J_JOB_QUEUE", "inprocess").strip().lower()
JOB_CONCURRENCY = _int("A2J_JOB_CONCURRENCY", 1)  # SQLite-safe default
JOB_MAX_RETRIES = _int("A2J_JOB_MAX_RETRIES", 0)
JOB_TIMEOUT_SECONDS = _int("A2J_JOB_TIMEOUT_SECONDS", 2 * 60 * 60)
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")

# ------------------------------------------------------------------ database
DEFAULT_DATABASE_URL = "sqlite+aiosqlite:///" + (DATA_DIR / "converter_jobs_v2.db").as_posix()

# ------------------------------------------------------------------ git integration
GIT_USERNAME = os.environ.get("GIT_USERNAME", os.environ.get("GITHUB_USERNAME", "")).strip()
GIT_TOKEN = os.environ.get("GIT_TOKEN", os.environ.get("GITHUB_TOKEN", os.environ.get("GITHUB_PAT", os.environ.get("GIT_PAT", "")))).strip()


def ensure_dirs() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
