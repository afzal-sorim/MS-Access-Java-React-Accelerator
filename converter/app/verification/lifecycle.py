"""Start, monitor and stop generated application services for verification.

Nothing here is specific to one application.  A frontend start command is
*discovered* from the project's own ``package.json`` (script names and the
dev-server dependency decide how a free port is passed), ports are allocated
at run time, and every command / environment variable / readiness path can be
overridden through configuration (see :mod:`converter.app.verification.ui_verify`).

Only processes started by :class:`ServiceManager` are ever stopped, and they
are stopped (whole process tree) on success, failure and exceptions alike.

Failure classification (never a PASS):

* ``BLOCKED`` - the environment prevented the launch (tool missing, dependency
  install failed, no start script).
* ``FAIL``    - the service was launched but crashed or never became ready.
"""
from __future__ import annotations

import json
import logging
import os
import shlex
import shutil
import signal
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from .http_exec import _free_port
from .models import BLOCKED, FAIL

logger = logging.getLogger(__name__)

#: start scripts in order of preference (``preview`` needs a build, so it is not a candidate)
START_SCRIPTS = ("dev", "start", "serve")


class ServiceError(Exception):
    """A service could not be started / did not become ready.  ``status`` is BLOCKED or FAIL."""

    def __init__(self, message: str, status: str = BLOCKED) -> None:
        super().__init__(message)
        self.status = status


@dataclass
class ServiceSpec:
    name: str
    cwd: Path
    cmd: list[str]
    env: dict[str, str]
    host: str
    port: int
    ready_paths: list[str] = field(default_factory=lambda: ["/"])
    ready_strict: bool = False              # True: 2xx/3xx required (explicit/health path); False: any HTTP answer < 500
    ready_timeout: float = 120.0
    setup: list[tuple[list[str], float]] = field(default_factory=list)   # (command, timeout) run before start
    framework: str = "unknown"
    origin: str = ""                        # how the command was discovered

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"


@dataclass
class ManagedService:
    spec: ServiceSpec
    process: Optional[subprocess.Popen] = None
    log_path: Optional[Path] = None
    log_handle: Any = None
    started_at: float = 0.0
    ready_after_s: Optional[float] = None


# ---------------------------------------------------------------------------
# discovery
# ---------------------------------------------------------------------------

def _read_package(project: Path) -> dict[str, Any]:
    try:
        return json.loads((project / "package.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _tool(name: str) -> Optional[str]:
    return shutil.which(name) or shutil.which(name + ".cmd")


def _split_command(cmd: str) -> list[str]:
    """Split a configured command string; quoted arguments (e.g. a path with spaces) stay together."""
    parts = shlex.split(cmd, posix=os.name != "nt")
    return [p[1:-1] if len(p) > 1 and p[0] == p[-1] and p[0] in "\"'" else p for p in parts]


def _substitute(parts: list[str], values: dict[str, Any]) -> list[str]:
    out = []
    for p in parts:
        for k, v in values.items():
            p = p.replace("{" + k + "}", str(v))
        out.append(p)
    return out


def _port_args(pkg_deps: dict[str, Any], port: int, host: str) -> tuple[str, list[str], dict[str, str]]:
    """(framework, extra CLI args, extra env) telling the project's dev server which port to use."""
    env = {"PORT": str(port), "HOST": host, "BROWSER": "none"}
    if "vite" in pkg_deps:
        return "vite", ["--", "--port", str(port), "--strictPort", "--host", host], env
    if "next" in pkg_deps:
        return "next", ["--", "-p", str(port), "-H", host], env
    if "@angular/cli" in pkg_deps:
        return "angular", ["--", "--port", str(port), "--host", host], env
    if "@vue/cli-service" in pkg_deps:
        return "vue-cli", ["--", "--port", str(port), "--host", host], env
    if "react-scripts" in pkg_deps:
        return "react-scripts", [], env
    return "unknown", [], env             # honour PORT / HOST, the de-facto convention


def discover_frontend(project: Path, *, host: str, port: Optional[int] = None,
                      api_url: Optional[str] = None, options: Any = None) -> ServiceSpec:
    """Build the start specification of a generated frontend from its own configuration.

    ``options`` (a :class:`ui_verify.UiOptions`) may carry ``frontend_cmd`` (override, with ``{port}``,
    ``{host}``, ``{api_url}`` placeholders), ``frontend_env``, ``ready_path``, ``ready_timeout`` and
    ``install`` (run the package manager when dependencies are missing).
    """
    if not project.is_dir():
        raise ServiceError("no frontend project was generated for this job")
    pkg = _read_package(project)
    cmd_override = getattr(options, "frontend_cmd", None)
    if not pkg and not cmd_override:
        raise ServiceError(f"{project} has no readable package.json - cannot discover how to start it "
                           "(configure a frontend command)")
    deps = {**(pkg.get("dependencies") or {}), **(pkg.get("devDependencies") or {})}
    port = port or _free_port()
    framework, extra_args, env_add = _port_args(deps, port, host)
    values = {"port": port, "host": host, "api_url": api_url or ""}

    if cmd_override:
        cmd = _substitute(cmd_override if isinstance(cmd_override, list) else _split_command(cmd_override), values)
        origin, extra_args = "configured command", []
    else:
        scripts = pkg.get("scripts") or {}
        script = next((s for s in START_SCRIPTS if s in scripts), None)
        if script is None:
            raise ServiceError("package.json defines none of the start scripts "
                               f"{', '.join(START_SCRIPTS)}; configure a frontend command")
        npm = _tool("npm")
        if not npm:
            raise ServiceError("npm was not found on PATH (Node.js is required to start the generated frontend)")
        cmd = [npm, "run", script] + extra_args
        origin = f"package.json script '{script}' ({framework})"

    env = dict(os.environ)
    env.update(env_add)
    if api_url:                          # common conventions for the API base URL
        for k in ("VITE_API_BASE_URL", "VITE_API_BASE", "REACT_APP_API_BASE_URL", "REACT_APP_API_URL",
                  "NEXT_PUBLIC_API_BASE_URL"):
            env[k] = api_url
    env.update({k: _substitute([str(v)], values)[0] for k, v in (getattr(options, "frontend_env", None) or {}).items()})

    setup: list[tuple[list[str], float]] = []
    if getattr(options, "install", True) and (pkg.get("dependencies") or pkg.get("devDependencies")) \
            and not (project / "node_modules").is_dir():
        npm = _tool("npm")
        if not npm:
            raise ServiceError("npm was not found on PATH (needed to install the frontend dependencies)")
        lock = (project / "package-lock.json").exists()
        setup.append(([npm, "ci" if lock else "install", "--no-audit", "--no-fund"],
                      float(getattr(options, "install_timeout", 900.0))))

    ready_path = getattr(options, "ready_path", None)
    return ServiceSpec(
        name="frontend", cwd=project, cmd=cmd, env=env, host=host, port=port,
        ready_paths=[ready_path] if ready_path else ["/"], ready_strict=bool(ready_path),
        ready_timeout=float(getattr(options, "ready_timeout", 120.0)),
        setup=setup, framework=framework, origin=origin)


def discover_health_paths(backend_project: Path) -> list[str]:
    """Health endpoint the generated backend really exposes ('/' = plain reachability otherwise).

    Nothing is assumed: ``/actuator/health`` is used only when the project's own build/config
    mentions Spring Boot Actuator.
    """
    texts = []
    for rel in ("pom.xml", "build.gradle", "build.gradle.kts"):
        p = backend_project / rel
        if p.is_file():
            texts.append(p.read_text(encoding="utf-8", errors="replace"))
    res = backend_project / "src" / "main" / "resources"
    if res.is_dir():
        for p in list(res.glob("application*.properties")) + list(res.glob("application*.y*ml")):
            texts.append(p.read_text(encoding="utf-8", errors="replace"))
    blob = "\n".join(texts).lower()
    return ["/actuator/health"] if "spring-boot-starter-actuator" in blob or "management.endpoint" in blob else ["/"]


# ---------------------------------------------------------------------------
# readiness
# ---------------------------------------------------------------------------

def probe(url: str, timeout: float = 3.0) -> int:
    """HTTP status of a GET (0 when nothing answers)."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="GET"), timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:  # noqa: BLE001 - refused / reset / timeout
        return 0


def wait_ready(base_url: str, paths: list[str], timeout: float, *, strict: bool = False,
               process: Optional[subprocess.Popen] = None, interval: float = 0.5,
               describe: str = "service", tail: Any = None) -> tuple[str, float]:
    """Poll until one of *paths* answers.  Returns (path, seconds).  Raises :class:`ServiceError`."""
    start = time.monotonic()
    last = 0
    while True:
        for path in paths:
            status = probe(base_url.rstrip("/") + (path if path.startswith("/") else "/" + path))
            last = status or last
            if status and (status < 400 if strict else status < 500):
                return path, time.monotonic() - start
        if process is not None and process.poll() is not None:
            raise ServiceError(f"{describe} exited with code {process.returncode} before becoming ready"
                               + _tail_text(tail), FAIL)
        if time.monotonic() - start >= timeout:
            raise ServiceError(f"{describe} was not ready within {timeout:.0f}s (last HTTP status {last or 'none'})"
                               + _tail_text(tail), FAIL)
        time.sleep(interval)


def _tail_text(tail: Any, n: int = 6) -> str:
    try:
        lines = [l for l in (tail() if callable(tail) else []) if l.strip()][-n:]
    except Exception:  # noqa: BLE001
        lines = []
    return ": " + " | ".join(lines)[:600] if lines else ""


# ---------------------------------------------------------------------------
# process management
# ---------------------------------------------------------------------------

def terminate_tree(proc: subprocess.Popen) -> None:
    """Stop *proc* and everything it spawned (npm -> node -> dev server)."""
    if proc.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, timeout=30)
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except Exception:  # noqa: BLE001
        try:
            proc.kill()
        except Exception:  # noqa: BLE001
            pass
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()


class ServiceManager:
    """Context manager that owns every process it starts and always stops them."""

    def __init__(self, log: list[str], log_dir: Path) -> None:
        self.log, self.log_dir = log, Path(log_dir)
        self.services: list[ManagedService] = []

    def __enter__(self) -> "ServiceManager":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.stop_all()

    # -- start ---------------------------------------------------------------
    def start(self, spec: ServiceSpec) -> ManagedService:
        self.log_dir.mkdir(parents=True, exist_ok=True)
        for cmd, timeout in spec.setup:
            self.log.append(f"-- [{spec.name}] setup: {' '.join(cmd)} (cwd {spec.cwd})")
            try:
                r = subprocess.run(cmd, cwd=spec.cwd, env=spec.env, capture_output=True, text=True,
                                   timeout=timeout)
            except subprocess.TimeoutExpired:
                raise ServiceError(f"{spec.name} setup '{' '.join(cmd[:2])}' timed out after {timeout:.0f}s")
            except OSError as exc:
                raise ServiceError(f"{spec.name} setup could not run: {exc}")
            if r.returncode != 0:
                tail = " | ".join((r.stdout + r.stderr).strip().splitlines()[-4:])[:500]
                raise ServiceError(f"{spec.name} dependency setup failed (exit {r.returncode}): {tail}")
        log_path = self.log_dir / f"{spec.name}.log"
        handle = open(log_path, "wb")
        kwargs: dict[str, Any] = {"cwd": spec.cwd, "env": spec.env, "stdout": handle,
                                  "stderr": subprocess.STDOUT, "stdin": subprocess.DEVNULL}
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["start_new_session"] = True
        self.log.append(f"-- [{spec.name}] start: {' '.join(spec.cmd)} -> {spec.url} ({spec.origin})")
        try:
            proc = subprocess.Popen(spec.cmd, **kwargs)
        except OSError as exc:
            handle.close()
            raise ServiceError(f"{spec.name} could not be launched: {exc}")
        svc = ManagedService(spec, proc, log_path, handle, time.monotonic())
        self.services.append(svc)
        return svc

    def tail(self, svc: ManagedService, n: int = 20) -> list[str]:
        try:
            svc.log_handle.flush()
        except Exception:  # noqa: BLE001 - already closed
            pass
        try:
            return svc.log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
        except Exception:  # noqa: BLE001
            return []

    def wait_ready(self, svc: ManagedService) -> float:
        s = svc.spec
        path, secs = wait_ready(s.url, s.ready_paths, s.ready_timeout, strict=s.ready_strict,
                                process=svc.process, describe=f"{s.name} ({s.url})",
                                tail=lambda: self.tail(svc))
        svc.ready_after_s = secs
        self.log.append(f"-- [{s.name}] ready at {s.url}{path} after {secs:.1f}s")
        return secs

    # -- stop ----------------------------------------------------------------
    def stop_all(self) -> None:
        for svc in reversed(self.services):
            try:
                if svc.process is not None:
                    terminate_tree(svc.process)
                    self.log.append(f"-- [{svc.spec.name}] stopped (exit {svc.process.returncode})")
            finally:
                try:
                    if svc.log_handle:
                        svc.log_handle.close()
                except Exception:  # noqa: BLE001
                    pass
        # keep the service logs as evidence: append the final tail of each
        for svc in self.services:
            tail = self.tail(svc, 15)
            if tail:
                self.log.append(f"-- [{svc.spec.name}] last output:")
                self.log.extend("   " + l for l in tail)
        self.services = []
