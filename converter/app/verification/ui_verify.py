"""UI verification stage of the verification pipeline (Selenium, via :mod:`browser_exec`).

One entry point - :func:`run_ui_verification` - is used by the engine, which in turn is
the single service behind the CLI (``--ui``) and the API trigger.  It

1. checks the browser infrastructure first (cheap) so nothing is started needlessly,
2. makes sure the services the UI needs are ready - an already running frontend
   (``VERIFY_FRONTEND_URL``) or one started from the project's own configuration,
3. runs the existing :func:`browser_exec.verify_ui` against the discovered URL,
4. maps the individual browser checks onto the engine's status vocabulary using the
   existing :func:`metrics.aggregate_status` rules, and
5. always stops the processes it started.

Result statuses (only a genuine ``PASS`` counts as verified; ``BLOCKED`` never does):

    PASS     every check passed
    FAIL     at least one check failed / a started service crashed or never became ready
    PARTIAL  some checks passed, others could not be judged (needs review / blocked)
    BLOCKED  the UI could not be exercised at all (no Selenium / browser / Node / backend ...)

Configuration (explicit arguments win over environment variables; nothing is hard coded):

    VERIFY_FRONTEND_URL        use this running frontend instead of starting one
    VERIFY_UI_FRONTEND_CMD     override start command; placeholders {port} {host} {api_url}
    VERIFY_UI_HOST             bind/connect host for started services (default: loopback)
    VERIFY_UI_READY_PATH       explicit readiness path (2xx/3xx required)
    VERIFY_UI_READY_TIMEOUT    seconds to wait for a started service (default 120)
    VERIFY_UI_MAX_LINKS        links followed by the browser check (default 10)
    VERIFY_UI_INSTALL          "0" to never run the package manager
    VERIFY_UI_REQUIRE_BACKEND  "0" to verify the UI even when no backend is available
    VERIFY_UI_HEADED           "1" to show the browser window
"""
from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from . import browser_exec
from .lifecycle import (ServiceError, ServiceManager, discover_frontend, discover_health_paths,
                        probe, wait_ready)
from .metrics import aggregate_status
from .models import BLOCKED, FAIL, NEEDS_REVIEW, NOT_TESTED, PARTIAL, PASS, SKIPPED

logger = logging.getLogger(__name__)

DEFAULT_HOST = "127.0.0.1"          # loopback is a safe default for processes we start; override with VERIFY_UI_HOST


def _flag(value: Optional[str], default: bool) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() not in ("0", "false", "no", "off")


@dataclass
class UiOptions:
    frontend_url: Optional[str] = None
    frontend_cmd: Optional[Any] = None              # str | list[str]
    frontend_env: dict[str, str] = field(default_factory=dict)
    host: str = DEFAULT_HOST
    ready_path: Optional[str] = None
    ready_timeout: float = 120.0
    install: bool = True
    install_timeout: float = 900.0
    max_links: int = 10
    headless: bool = True
    require_backend: bool = True

    @classmethod
    def from_env(cls, **overrides: Any) -> "UiOptions":
        e = os.environ
        o = cls(
            frontend_url=(e.get("VERIFY_FRONTEND_URL") or "").strip() or None,
            frontend_cmd=(e.get("VERIFY_UI_FRONTEND_CMD") or "").strip() or None,
            host=(e.get("VERIFY_UI_HOST") or DEFAULT_HOST).strip(),
            ready_path=(e.get("VERIFY_UI_READY_PATH") or "").strip() or None,
            ready_timeout=float(e.get("VERIFY_UI_READY_TIMEOUT") or 120),
            install=_flag(e.get("VERIFY_UI_INSTALL"), True),
            max_links=int(e.get("VERIFY_UI_MAX_LINKS") or 10),
            headless=not _flag(e.get("VERIFY_UI_HEADED"), False),
            require_backend=_flag(e.get("VERIFY_UI_REQUIRE_BACKEND"), True),
        )
        for k, v in overrides.items():
            if v is not None and hasattr(o, k):
                setattr(o, k, v)
        return o

    def public(self) -> dict[str, Any]:
        """Serialisable view for the stored report (no env values, which may hold secrets)."""
        return {"frontend_url": self.frontend_url, "frontend_cmd": self.frontend_cmd, "host": self.host,
                "ready_path": self.ready_path, "ready_timeout": self.ready_timeout, "install": self.install,
                "max_links": self.max_links, "headless": self.headless, "require_backend": self.require_backend,
                "frontend_env_keys": sorted(self.frontend_env)}


def browser_infrastructure() -> tuple[bool, str, dict[str, Any]]:
    """(available, reason, detail) - Selenium package and a Chromium-based browser (driver is
    resolved later by Selenium Manager / VERIFY_DRIVER_PATH and reported as BLOCKED if it fails)."""
    detail: dict[str, Any] = {"selenium": browser_exec.webdriver is not None}
    if browser_exec.webdriver is None:
        return False, browser_exec._IMPORT_ERROR, detail
    try:
        import selenium
        detail["selenium_version"] = getattr(selenium, "__version__", "")
    except Exception:  # noqa: BLE001
        pass
    found = browser_exec.find_browser()
    if not found:
        return False, "no Chrome/Edge installation found (set VERIFY_BROWSER_PATH)", detail
    detail["browser"], detail["browser_path"] = found
    return True, "", detail


def _summarise(checks: list[dict[str, Any]]) -> dict[str, int]:
    out = {"total": len(checks)}
    for st in (PASS, FAIL, BLOCKED, NEEDS_REVIEW):
        out[st.lower()] = sum(1 for c in checks if c["status"] == st)
    return out


def classify(checks: list[dict[str, Any]]) -> tuple[str, str]:
    """Overall status from browser checks, using the engine's own aggregation rules."""
    if not checks:
        return BLOCKED, "the browser verifier returned no checks"
    status, reason = aggregate_status(checks)
    if status == NOT_TESTED:
        status = BLOCKED
    if status == "NEEDS_REVIEW":                     # nothing passed and nothing failed: not verified
        status = PARTIAL if any(c["status"] == PASS for c in checks) else BLOCKED
    return status, reason


def _section(status: str, reason: str, started: float, started_iso: str, **extra: Any) -> dict[str, Any]:
    return {"status": status, "reason": reason, "started_at": started_iso,
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "duration_s": round(time.monotonic() - started, 2), **extra}


def run_ui_verification(job_dir: Path, *, backend: Any = None, scope: Optional[dict[str, bool]] = None,
                        options: Optional[UiOptions] = None, log: Optional[list[str]] = None,
                        run_dir: Optional[Path] = None, screenshot_dir: Optional[Path] = None,
                        run_id: Optional[str] = None) -> dict[str, Any]:
    """Run the Selenium UI verification for *job_dir*; never raises, never reports BLOCKED as success.

    ``backend`` is the engine's :class:`BackendHandle` (reused - the backend is not started twice).
    """
    log = log if log is not None else []
    options = options or UiOptions.from_env()
    scope = scope or {}
    t0, started_iso = time.monotonic(), datetime.now(timezone.utc).isoformat()
    job = Path(job_dir)
    env: dict[str, Any] = {"options": options.public(), "run_id": run_id}
    api_calls: list[dict[str, Any]] = []

    def done(status: str, reason: str, **extra: Any) -> dict[str, Any]:
        log.append(f"-- ui verification: {status}" + (f" - {reason}" if reason else ""))
        return _section(status, reason, t0, started_iso, **env, **extra)

    if not scope.get("frontend", True):
        return done(SKIPPED, "not applicable: this job was migrated without the frontend layer, so there is no UI "
                    "to open. Re-run the migration with the Frontend scope selected to get browser "
                    "screenshots and a UI report.", checks=[], summary=_summarise([]))

    ok, why, infra = browser_infrastructure()
    env["infrastructure"] = infra
    if not ok:
        return done(BLOCKED, why, checks=[], summary=_summarise([]))

    api_url: Optional[str] = None
    http = getattr(backend, "http", None)
    env["backend"] = {"mode": getattr(backend, "mode", "none"), "blocker": getattr(backend, "blocker", "")}
    if http is not None:
        api_url = http.base_url + (http.api_prefix or "")
        env["backend"]["url"] = http.base_url
        paths = discover_health_paths(job / "backend")
        try:
            used, secs = wait_ready(http.base_url, paths + (["/"] if paths != ["/"] else []), 30.0,
                                    strict=False, process=getattr(http, "process", None), describe="backend")
            env["backend"].update(ready_path=used, ready_after_s=round(secs, 2))
            log.append(f"-- ui verification: backend ready at {http.base_url}{used}")
        except ServiceError as exc:
            return done(exc.status, f"backend is not ready: {exc}", checks=[], summary=_summarise([]))
    elif options.require_backend and scope.get("backend", True) and (job / "backend").exists():
        return done(BLOCKED, "the backend the UI depends on is not available: "
                    + (getattr(backend, "blocker", "") or "no backend adapter") +
                    " (set VERIFY_BACKEND_URL, or VERIFY_UI_REQUIRE_BACKEND=0 to test the UI alone)",
                    checks=[], summary=_summarise([]))

    manager = ServiceManager(log, (run_dir or (job / "migration-report" / "verification")) / "services")
    try:
        with manager:
            if options.frontend_url:
                base_url = options.frontend_url.rstrip("/")
                env["frontend"] = {"mode": "external", "url": base_url}
                try:
                    wait_ready(base_url, [options.ready_path or "/"], min(options.ready_timeout, 60.0),
                               strict=bool(options.ready_path), describe="frontend")
                except ServiceError as exc:
                    return done(BLOCKED, f"VERIFY_FRONTEND_URL is not reachable: {exc}", checks=[],
                                summary=_summarise([]))
            else:
                try:
                    spec = discover_frontend(job / "frontend", host=options.host, api_url=api_url, options=options)
                    svc = manager.start(spec)
                    env["frontend"] = {"mode": "managed", "url": spec.url, "framework": spec.framework,
                                       "command": spec.cmd, "discovered_from": spec.origin,
                                       "log": str(svc.log_path)}
                    manager.wait_ready(svc)
                    env["frontend"]["ready_after_s"] = round(svc.ready_after_s or 0, 2)
                except ServiceError as exc:
                    return done(exc.status, f"frontend: {exc}", checks=[], summary=_summarise([]))
                base_url = spec.url

            log.append(f"-- ui verification: running Selenium against {base_url}")
            try:
                raw = browser_exec.verify_ui(base_url, headless=options.headless, max_links=options.max_links,
                                             screenshot_dir=screenshot_dir, api_calls=api_calls)
                if raw and raw[0]["status"] != BLOCKED:
                    from . import scenarios
                    raw += scenarios.run_scenarios(base_url, job, http, headless=options.headless,
                                                   max_links=options.max_links, screenshot_dir=screenshot_dir,
                                                   start_index=len(raw), api_calls=api_calls)
            except Exception as exc:  # noqa: BLE001 - verifier crash is not a PASS
                return done(FAIL, f"browser verification raised {type(exc).__name__}: {exc}", checks=[],
                            summary=_summarise([]), base_url=base_url)
    except Exception as exc:  # noqa: BLE001
        logger.exception("ui verification failed")
        return done(FAIL, f"ui verification error: {type(exc).__name__}: {exc}", checks=[], summary=_summarise([]))

    checks = []
    framework = f"Selenium WebDriver ({infra.get('browser', 'browser')})"
    for i, r in enumerate(raw, 1):
        checks.append({"test_id": f"ui::{i:02d}", "description": r["name"], "status": r["status"],
                       "error": r.get("detail") or None, "framework": framework,
                       "screenshot": r.get("screenshot"),
                       "timestamp": datetime.now(timezone.utc).isoformat()})
        log.append(f"-- ui check {r['status']}: {r['name']}" + (f" | {r['detail']}" if r.get("detail") else "")
                   + (f" [screenshot {r['screenshot']}]" if r.get("screenshot") else ""))
    status, reason = classify(checks)
    calls = api_calls[:500]
    api_summary = {"total": len(api_calls), "passed": sum(1 for c in api_calls if c["result"] == PASS),
                   "failed": sum(1 for c in api_calls if c["result"] == FAIL)}
    return done(status, reason, base_url=base_url, checks=checks, summary=_summarise(checks),
                api_calls=calls, api_summary=api_summary)
