"""HTTP security helpers: upload validation, auth/RBAC and rate limiting.

Everything is configured via ``converter.app.settings`` (environment variables),
so no secrets or hosts are hardcoded here.
"""

from __future__ import annotations

import logging
import os
import re
import shlex
import subprocess
import threading
import time
import unicodedata
from collections import defaultdict, deque
from pathlib import Path
from typing import BinaryIO, Iterable, Optional

from fastapi import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from converter.app import settings

logger = logging.getLogger(__name__)

# ------------------------------------------------------------------ filenames

_WINDOWS_RESERVED = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
_SAFE_CHARS = re.compile(r"[^A-Za-z0-9_.\- ]")


def sanitize_filename(name: Optional[str], default: str = "upload") -> str:
    """Return a safe basename: no directories, traversal, control or reserved names."""
    if not name:
        return default
    name = unicodedata.normalize("NFKC", str(name))
    # Strip any directory component for both separators (Windows + POSIX).
    name = name.replace("\\", "/").split("/")[-1]
    name = _SAFE_CHARS.sub("_", name).strip(" .")
    name = re.sub(r"\.{2,}", ".", name)
    if not name:
        return default
    stem = name.split(".", 1)[0].upper()
    if stem in _WINDOWS_RESERVED:
        name = f"_{name}"
    return name[:150]


def safe_join(base: Path, name: str) -> Path:
    """Join *name* to *base* and guarantee the result stays inside *base*."""
    base_resolved = base.resolve()
    target = (base_resolved / name).resolve()
    if target != base_resolved and base_resolved not in target.parents:
        raise HTTPException(status_code=400, detail="Invalid file path")
    return target


# ------------------------------------------------------------------ content checks

_ACCESS_SIGNATURES = (b"Standard Jet DB", b"Standard ACE DB")
_ZIP_SIGNATURE = b"PK\x03\x04"


def looks_like_access_db(head: bytes) -> bool:
    """Access .mdb/.accdb files carry a Jet/ACE signature at offset 4."""
    return any(head[4 : 4 + len(sig)] == sig for sig in _ACCESS_SIGNATURES)


def looks_like_text(head: bytes) -> bool:
    if not head:
        return True
    if b"\x00" in head[:4096]:
        return False
    return True


def validate_extension(filename: str, allowed: Iterable[str]) -> None:
    allowed = tuple(a.lower() for a in allowed)
    if not filename.lower().endswith(allowed):
        raise HTTPException(
            status_code=400,
            detail=f"'{filename}' has an unsupported extension. Supported: {', '.join(allowed)}",
        )


def validate_content(filename: str, head: bytes) -> None:
    """Reject files whose bytes don't match their extension."""
    lower = filename.lower()
    from converter.app.access.source_formats import ACCESS_EXTENSIONS, head_is_valid
    if lower.endswith(ACCESS_EXTENSIONS):
        if not head_is_valid(filename, head):
            raise HTTPException(status_code=400, detail=f"'{filename}' is not a valid Access database file")
    elif lower.endswith(".zip"):
        if not head.startswith(_ZIP_SIGNATURE):
            raise HTTPException(status_code=400, detail=f"'{filename}' is not a valid zip file")
    elif lower.endswith((".bas", ".cls", ".frm", ".txt", ".vba")):
        if not looks_like_text(head):
            raise HTTPException(status_code=400, detail=f"'{filename}' is not a text source file")


def save_upload_stream(src: BinaryIO, dest: Path, filename: str, max_bytes: Optional[int] = None) -> int:
    """Stream *src* to *dest* enforcing size + content checks, then virus-scan.

    The partially-written file is removed on any failure.
    """
    limit = max_bytes if max_bytes is not None else settings.MAX_UPLOAD_MB * 1024 * 1024
    written = 0
    head = b""
    try:
        with open(dest, "wb") as out:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                if len(head) < 4096:
                    head += chunk[: 4096 - len(head)]
                written += len(chunk)
                if limit and written > limit:
                    raise HTTPException(
                        status_code=413,
                        detail=f"'{filename}' exceeds the {limit // (1024 * 1024)} MB upload limit",
                    )
                out.write(chunk)
        if written == 0:
            raise HTTPException(status_code=400, detail=f"'{filename}' is empty")
        validate_content(filename, head)
        scan_file(dest)
    except BaseException:
        try:
            dest.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return written


def scan_file(path: Path) -> None:
    """Run the configured antivirus command (if any). Non-zero exit rejects the file."""
    cmd = settings.UPLOAD_SCAN_COMMAND
    if not cmd:
        return
    args = [a.replace("{path}", str(path)) for a in shlex.split(cmd, posix=os.name != "nt")]
    if not any(str(path) in a for a in args):
        args.append(str(path))
    try:
        proc = subprocess.run(args, capture_output=True, timeout=300, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        logger.error("Upload scan failed to run: %s", exc)
        raise HTTPException(status_code=503, detail="Upload virus scan unavailable") from exc
    if proc.returncode != 0:
        logger.warning("Upload rejected by scanner: %s", path.name)
        raise HTTPException(status_code=400, detail="Upload rejected by virus scan")


# ------------------------------------------------------------------ auth / RBAC

PUBLIC_PATHS = (
    "/",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/health",
    "/api/health",
    "/api/versions",
    "/api/llm/status",
)
PUBLIC_PREFIXES = ("/api/auth/",)
ADMIN_RULES = (
    ("DELETE", "/api/llm/cache"),
    ("POST", "/api/llm/"),
)
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _admin_emails() -> set[str]:
    raw = os.environ.get("A2J_ADMIN_EMAILS", "")
    return {e.strip().lower() for e in raw.split(",") if e.strip()}


def role_for_claims(claims: dict) -> str:
    role = str(claims.get("role") or "").strip().lower()
    if role:
        return role
    email = str(claims.get("sub") or "").lower()
    return "admin" if email and email in _admin_emails() else "user"


def required_role(method: str, path: str) -> Optional[set[str]]:
    """Return the set of roles allowed for this request (None = any authenticated user)."""
    for m, prefix in ADMIN_RULES:
        if method == m and path.startswith(prefix):
            return settings.ADMIN_ROLES
    if method in WRITE_METHODS:
        return settings.WRITE_ROLES | settings.ADMIN_ROLES
    return None


def is_public(path: str) -> bool:
    return (
        path in PUBLIC_PATHS
        or path.startswith(PUBLIC_PREFIXES)
        or not (path.startswith("/api/") or path.startswith("/ws/"))
    )


class AuthMiddleware(BaseHTTPMiddleware):
    """Enforce Bearer-JWT auth + role checks on every /api and /ws route.

    Enabled with ``A2J_REQUIRE_AUTH=true``. Auth routes and health stay public.
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not settings.REQUIRE_AUTH or request.method == "OPTIONS" or is_public(request.url.path):
            return await call_next(request)

        from converter.app.api.auth.utils import decode_token

        header = request.headers.get("authorization", "")
        token = header[7:].strip() if header.lower().startswith("bearer ") else ""
        if not token:
            token = request.query_params.get("token", "")  # WebSocket / download links
        claims = decode_token(token) if token else None
        if not claims or claims.get("refresh"):
            return JSONResponse(
                {"detail": "Not authenticated"}, status_code=401, headers={"WWW-Authenticate": "Bearer"}
            )
        role = role_for_claims(claims)
        allowed = required_role(request.method, request.url.path)
        if allowed is not None and role not in allowed:
            return JSONResponse({"detail": "Insufficient permissions"}, status_code=403)
        request.state.user = {"email": claims.get("sub"), "role": role}
        return await call_next(request)


# ------------------------------------------------------------------ rate limiting


class RateLimiter:
    """In-memory sliding-window limiter keyed by client + bucket."""

    def __init__(self) -> None:
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window: float = 60.0) -> tuple[bool, int]:
        if limit <= 0:
            return True, 0
        now = time.monotonic()
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] > window:
                q.popleft()
            if len(q) >= limit:
                return False, int(window - (now - q[0])) + 1
            q.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = RateLimiter()
UPLOAD_PATHS = ("/api/jobs", "/api/jobs/vba", "/api/jobs/local", "/api/brd/generate")


def _client_key(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    ip = fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "?")
    return ip


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path = request.url.path
        if not path.startswith("/api/") or request.method == "OPTIONS":
            return await call_next(request)
        # Read-only bulk/polling endpoints (UI preview loads every generated file,
        # ops pop-up polls) must not be throttled - they caused 429 + blank preview.
        if request.method == "GET" and (
            path.startswith("/api/ops/")
            or (path.startswith("/api/jobs/") and (path.endswith("/file-content") or path.endswith("/files")))
        ):
            return await call_next(request)
        client = _client_key(request)
        checks = [("all", settings.RATE_LIMIT_PER_MINUTE)]
        if request.method == "POST" and (path in UPLOAD_PATHS or path.startswith("/api/auth/")):
            checks.append(("upload", settings.UPLOAD_RATE_LIMIT_PER_MINUTE))
        for bucket, limit in checks:
            ok, retry = rate_limiter.allow(f"{client}:{bucket}", limit)
            if not ok:
                return JSONResponse(
                    {"detail": "Too many requests"}, status_code=429, headers={"Retry-After": str(retry)}
                )
        return await call_next(request)
