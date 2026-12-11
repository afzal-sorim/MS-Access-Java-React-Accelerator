from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from converter.app.services.angular_sandbox import (
    AngularSandboxService,
    resolve_preview_asset,
)


def _write_angular_package(frontend_dir: Path) -> None:
    frontend_dir.mkdir(parents=True, exist_ok=True)
    (frontend_dir / "package.json").write_text(
        json.dumps({
            "dependencies": {"@angular/core": "22.3.2"},
            "devDependencies": {"@angular/cli": "22.3.0"},
        }),
        encoding="utf-8",
    )


@pytest.mark.asyncio
async def test_angular_build_runs_install_and_compile_in_hardened_containers(tmp_path, monkeypatch):
    frontend_dir = tmp_path / "frontend"
    _write_angular_package(frontend_dir)
    commands: list[list[str]] = []

    def fake_run(command: list[str], cwd: Path, timeout: int = 300):
        commands.append(command)
        if "node_modules/@angular/cli/bin/ng.js" in command:
            dist_dir = cwd / "dist" / "browser"
            dist_dir.mkdir(parents=True, exist_ok=True)
            (dist_dir / "index.html").write_text("<html></html>", encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr("converter.app.services.angular_sandbox._is_docker_available", lambda: True)
    monkeypatch.setattr(AngularSandboxService, "_run_cmd", staticmethod(fake_run))
    state = await AngularSandboxService().build("job-1", frontend_dir)

    assert state.status == "ready"
    assert len(commands) == 2
    assert all(command[0] == "docker" for command in commands)
    assert commands[0][commands[0].index("--network") + 1] == "bridge"
    assert commands[1][commands[1].index("--network") + 1] == "none"
    assert all("--read-only" in command for command in commands)
    assert all("--cap-drop=ALL" in command for command in commands)
    assert all("--security-opt=no-new-privileges" in command for command in commands)
    assert "npm ci --ignore-scripts" in commands[0][-1]
    assert commands[1][-5:] == [
        "build",
        "--configuration",
        "production",
        "--base-href",
        "/api/jobs/job-1/angular-preview/",
    ]


@pytest.mark.asyncio
async def test_angular_build_host_fallback_when_docker_unavailable(tmp_path, monkeypatch):
    frontend_dir = tmp_path / "frontend"
    _write_angular_package(frontend_dir)
    commands: list[list[str]] = []

    def fake_run(command: list[str], cwd: Path, timeout: int = 300):
        commands.append(command)
        if "node_modules/@angular/cli/bin/ng.js" in command:
            dist_dir = cwd / "dist" / "browser"
            dist_dir.mkdir(parents=True, exist_ok=True)
            (dist_dir / "index.html").write_text("<html></html>", encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr("converter.app.services.angular_sandbox._is_docker_available", lambda: False)
    monkeypatch.setattr(AngularSandboxService, "_run_cmd", staticmethod(fake_run))
    state = await AngularSandboxService().build("job-fallback", frontend_dir)

    assert state.status == "ready"
    assert len(commands) == 2
    assert commands[0][0] == "npm"
    assert commands[1][0] == "node"
    assert commands[1][-5:] == [
        "build",
        "--configuration",
        "production",
        "--base-href",
        "/api/jobs/job-fallback/angular-preview/",
    ]


def test_preview_asset_resolution_rejects_traversal_and_falls_back_to_spa_route(tmp_path):
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    (dist_dir / "index.html").write_text("<html></html>", encoding="utf-8")
    (tmp_path / "dist-evil").mkdir()

    assert resolve_preview_asset(dist_dir, "unknown/route") == dist_dir / "index.html"
    with pytest.raises(PermissionError):
        resolve_preview_asset(dist_dir, "../dist-evil/secret.txt")
