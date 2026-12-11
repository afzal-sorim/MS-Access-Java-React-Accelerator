"""Isolated Angular Sandbox build and preview service."""
from __future__ import annotations

import asyncio
import json
import logging
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from converter.app.technology_versions import load_technology_versions

logger = logging.getLogger("converter.services.angular_sandbox")

_ERROR_PATTERN = re.compile(r"(?:error\s+(?:TS|NG)\d+:|ERROR\s+in\s+|✘\s+\[ERROR\])", re.IGNORECASE)
_INSTALL_SCRIPT = (
    "if [ ! -f package-lock.json ]; then "
    "npm install --package-lock-only --ignore-scripts --no-audit --no-fund; "
    "fi && npm ci --ignore-scripts --no-audit --no-fund"
)


def _read_package(frontend_dir: Path) -> dict[str, Any]:
    package_path = frontend_dir / "package.json"
    if not package_path.is_file():
        raise FileNotFoundError(f"Angular package.json not found: {package_path}")
    package = json.loads(package_path.read_text(encoding="utf-8"))
    if not isinstance(package, dict):
        raise ValueError(f"package.json must contain an object: {package_path}")
    return package


def _dependencies(package: dict[str, Any]) -> dict[str, Any]:
    dependencies: dict[str, Any] = {}
    for section in ("dependencies", "devDependencies"):
        values = package.get(section, {})
        if isinstance(values, dict):
            dependencies.update(values)
    return dependencies


def is_angular_project(frontend_dir: Path) -> bool:
    package_path = frontend_dir / "package.json"
    if not package_path.is_file():
        return False
    return "@angular/core" in _dependencies(_read_package(frontend_dir))


def _is_docker_available() -> bool:
    try:
        res = subprocess.run(
            ["docker", "version"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        return res.returncode == 0
    except (FileNotFoundError, subprocess.SubprocessError, OSError):
        return False


def _docker_command(frontend_dir: Path, network: str, command: List[str]) -> List[str]:
    if network not in ("bridge", "none"):
        raise ValueError(f"Unsupported Angular container network: {network}")
    frontend = frontend_dir.resolve(strict=True)
    image = load_technology_versions()["converter"]["containers"]["nodeImage"]
    if not isinstance(image, str) or not image:
        raise RuntimeError("technology-versions.json must define converter.nodeImage")
    return [
        "docker", "run", "--rm",
        "--network", network,
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=256",
        "--memory=2g",
        "--cpus=2",
        "--tmpfs=/tmp:rw,noexec,nosuid,size=512m",
        "--env=HOME=/tmp",
        "--env=npm_config_cache=/tmp/npm-cache",
        "--mount", f"type=bind,source={frontend.as_posix()},target=/workspace",
        "--workdir=/workspace",
        image,
        *command,
    ]


def angular_install_command(frontend_dir: Path) -> List[str]:
    if not is_angular_project(frontend_dir):
        raise ValueError("Angular dependency installation requires @angular/core in package.json")
    if _is_docker_available():
        return _docker_command(frontend_dir, "bridge", ["sh", "-c", _INSTALL_SCRIPT])
    else:
        if (frontend_dir / "package-lock.json").is_file():
            return ["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"]
        else:
            return ["npm", "install", "--ignore-scripts", "--no-audit", "--no-fund"]


def angular_cli_command(frontend_dir: Path, arguments: List[str]) -> List[str]:
    if not is_angular_project(frontend_dir):
        raise ValueError("Angular CLI execution requires @angular/core in package.json")
    if _is_docker_available():
        return _docker_command(
            frontend_dir,
            "none",
            ["node", "node_modules/@angular/cli/bin/ng.js", *arguments],
        )
    else:
        return ["node", "node_modules/@angular/cli/bin/ng.js", *arguments]


def angular_build_command(frontend_dir: Path, base_href: str = "/") -> List[str]:
    if not base_href.startswith("/") or not base_href.endswith("/"):
        raise ValueError("Angular preview base href must start and end with '/'")
    return angular_cli_command(
        frontend_dir,
        ["build", "--configuration", "production", "--base-href", base_href],
    )


def angular_target_exists(frontend_dir: Path, target: str) -> bool:
    config_path = frontend_dir / "angular.json"
    if not config_path.is_file():
        return False
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError(f"angular.json must contain an object: {config_path}")
    projects = config.get("projects", {})
    if not isinstance(projects, dict):
        return False
    return any(
        target in (project.get("architect") or project.get("targets") or {})
        for project in projects.values()
        if isinstance(project, dict)
    )


def resolve_preview_asset(dist_root: Path, file_path: str) -> Path:
    root = dist_root.resolve(strict=True)
    relative_path = (file_path or "").lstrip("/\\")
    target = (root / relative_path).resolve() if relative_path else root / "index.html"
    try:
        target.relative_to(root)
    except ValueError as exc:
        raise PermissionError("Preview asset path is outside the build directory") from exc
    return target if target.is_file() else root / "index.html"


@dataclass
class AngularSandboxState:
    job_id: str
    status: str = "idle"  # idle | installing | building | ready | error
    message: str = ""
    errors: List[str] = field(default_factory=list)
    logs: str = ""
    dist_dir: Optional[Path] = None
    angular_version: Optional[str] = None


class AngularSandboxService:
    """Manages isolated per-job Angular dependency installation, compilation, and preview serving."""

    def __init__(self) -> None:
        self._states: Dict[str, AngularSandboxState] = {}
        self._locks: Dict[str, asyncio.Lock] = {}

    def _get_lock(self, job_id: str) -> asyncio.Lock:
        if job_id not in self._locks:
            self._locks[job_id] = asyncio.Lock()
        return self._locks[job_id]

    def get_state(self, job_id: str, frontend_dir: Optional[Path] = None) -> AngularSandboxState:
        if job_id not in self._states:
            st = AngularSandboxState(job_id=job_id)
            if not frontend_dir:
                candidate = Path("outputs") / job_id / "frontend"
                if candidate.is_dir():
                    frontend_dir = candidate
            if frontend_dir and frontend_dir.is_dir():
                dist = self._find_dist_dir(frontend_dir)
                if dist and (dist / "index.html").is_file():
                    st.dist_dir = dist
                    st.status = "ready"
                    st.message = "Angular build ready"
                    st.angular_version = self._detect_angular_version(frontend_dir)
            self._states[job_id] = st
        else:
            st = self._states[job_id]
            if st.status != "ready":
                if not frontend_dir:
                    candidate = Path("outputs") / job_id / "frontend"
                    if candidate.is_dir():
                        frontend_dir = candidate
                if frontend_dir and frontend_dir.is_dir():
                    dist = self._find_dist_dir(frontend_dir)
                    if dist and (dist / "index.html").is_file():
                        st.dist_dir = dist
                        st.status = "ready"
                        st.message = "Angular build ready"
                        st.angular_version = self._detect_angular_version(frontend_dir)
        return self._states[job_id]

    def to_dict(self, job_id: str) -> Dict[str, Any]:
        st = self.get_state(job_id)
        return {
            "job_id": st.job_id,
            "status": st.status,
            "message": st.message,
            "errors": st.errors,
            "logs": st.logs,
            "angular_version": st.angular_version,
            "preview_mode": "frontend-only",
            "preview_url": f"/api/jobs/{job_id}/angular-preview/" if st.status == "ready" else None,
        }

    def cleanup(self, job_id: str) -> None:
        self._states.pop(job_id, None)
        self._locks.pop(job_id, None)

    @staticmethod
    def _detect_angular_version(frontend_dir: Path) -> Optional[str]:
        package = _read_package(frontend_dir)
        version = _dependencies(package).get("@angular/core")
        return version if isinstance(version, str) else None

    @staticmethod
    def _find_dist_dir(frontend_dir: Path) -> Optional[Path]:
        for candidate in (
            frontend_dir / "dist" / "browser",
            frontend_dir / "dist",
        ):
            if (candidate / "index.html").is_file():
                return candidate
        dist_root = frontend_dir / "dist"
        if dist_root.is_dir():
            for idx in sorted(dist_root.rglob("index.html")):
                return idx.parent
        return None

    @staticmethod
    def _extract_errors(output: str) -> List[str]:
        lines = output.splitlines()
        errors = [line.strip() for line in lines if _ERROR_PATTERN.search(line)]
        if not errors and output.strip():
            # Fallback to last few non-empty lines if command failed
            tail = [l.strip() for l in lines if l.strip()][-10:]
            return tail
        return errors[:30]

    @staticmethod
    def _run_cmd(cmd: List[str], cwd: Path, timeout: int = 300) -> subprocess.CompletedProcess[str]:
        executable = cmd[0]
        if sys.platform == "win32":
            if executable in ("npm", "npx"):
                cmd = ["cmd.exe", "/c", *cmd]
            elif executable == "node":
                resolved = shutil.which("node") or shutil.which("node.exe")
                if resolved:
                    cmd = [resolved] + cmd[1:]
        return subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )

    async def build(self, job_id: str, frontend_dir: Path, rebuild: bool = False) -> AngularSandboxState:
        lock = self._get_lock(job_id)
        async with lock:
            st = self.get_state(job_id)
            if not frontend_dir.is_dir() or not (frontend_dir / "package.json").is_file():
                st.status = "error"
                st.message = "Generated Angular project (package.json) not found."
                st.errors = [st.message]
                return st

            logs_parts: List[str] = []
            try:
                st.angular_version = self._detect_angular_version(frontend_dir)
                if not st.angular_version:
                    raise ValueError("The selected frontend is not an Angular project.")

            # Reuse existing build if ready and not forced to rebuild
                if not rebuild and st.status == "ready" and st.dist_dir and (st.dist_dir / "index.html").is_file():
                    return st

                st.status = "installing"
                st.message = "Installing Angular dependencies in an isolated container..."
                st.errors = []
                install = await asyncio.to_thread(
                    self._run_cmd,
                    angular_install_command(frontend_dir),
                    frontend_dir,
                    600,
                )
                install_output = (install.stdout or "") + "\n" + (install.stderr or "")
                logs_parts.append(f"=== isolated npm install ===\n{install_output}")
                if install.returncode != 0:
                    st.status = "error"
                    st.message = self._command_failure_message("dependency installation", install_output)
                    st.errors = self._extract_errors(install_output)
                    st.logs = "\n".join(logs_parts)
                    return st

                st.status = "building"
                st.message = "Compiling Angular application in an isolated container..."
                base_href = f"/api/jobs/{job_id}/angular-preview/"
                build = await asyncio.to_thread(
                    self._run_cmd,
                    angular_build_command(frontend_dir, base_href),
                    frontend_dir,
                    600,
                )
                build_output = (build.stdout or "") + "\n" + (build.stderr or "")
                logs_parts.append(f"=== isolated Angular build ===\n{build_output}")
                st.logs = "\n".join(logs_parts)
                if build.returncode != 0:
                    st.status = "error"
                    st.message = self._command_failure_message("Angular compilation", build_output)
                    st.errors = self._extract_errors(build_output)
                    return st

                dist_dir = self._find_dist_dir(frontend_dir)
                if not dist_dir:
                    st.status = "error"
                    st.message = "Angular build succeeded but dist/index.html was not found."
                    st.errors = [st.message]
                    return st

                st.dist_dir = dist_dir
                st.status = "ready"
                st.message = "Angular build ready"
                st.errors = []
                return st
            except (OSError, subprocess.SubprocessError, RuntimeError, ValueError) as exc:
                st.status = "error"
                st.message = f"Angular sandbox build could not run: {exc}"
                st.errors = [st.message]
                st.logs = "\n".join(logs_parts)
                return st

    @staticmethod
    def _command_failure_message(step: str, output: str) -> str:
        lowered = output.lower()
        if "docker api" in lowered or "docker daemon" in lowered or "dockerdesktoplinuxengine" in lowered:
            return "Docker Desktop's Linux container engine is not available."
        return f"Angular {step} failed in the isolated container."


angular_sandbox_service = AngularSandboxService()
