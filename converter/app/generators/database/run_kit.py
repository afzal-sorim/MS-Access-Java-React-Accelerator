"""Run kit: start database + backend (+ embedded frontend) with only Java and PostgreSQL.

* ``embed_frontend``  - builds the React app (when Node exists on the *converter*
  machine) and copies ``dist`` into ``backend/src/main/resources/static`` so the
  Spring Boot jar serves UI and API on one port.  Nothing is needed at run time
  except a JDK and PostgreSQL.
* ``write_run_kit``   - ``run.ps1`` / ``run.sh``: create the database if missing,
  then start the prebuilt jar (or build it with Maven when available).  Flyway
  creates the schema and loads the migrated Access data on first start.
"""
from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

RUN_PS1 = r"""# Starts the migrated application. Requires: JDK and PostgreSQL (psql on PATH).
param(
  [string]$DbHost = $(if ($env:DB_HOST) { $env:DB_HOST } else { "localhost" }),
  [string]$DbPort = $(if ($env:DB_PORT) { $env:DB_PORT } else { "5432" }),
  [string]$DbName = "__DB_NAME__",
  [string]$DbUser = $(if ($env:DB_USERNAME) { $env:DB_USERNAME } else { "postgres" })
)
$ErrorActionPreference = "Stop"
$env:PGPASSWORD = $env:DB_PASSWORD
$exists = & psql -h $DbHost -p $DbPort -U $DbUser -tAc "SELECT 1 FROM pg_database WHERE datname='$DbName'"
if (-not $exists) { & createdb -h $DbHost -p $DbPort -U $DbUser $DbName; Write-Host "Created database $DbName" }
$env:DB_URL = "jdbc:postgresql://${DbHost}:${DbPort}/${DbName}"
$env:DB_USERNAME = $DbUser
Set-Location (Join-Path $PSScriptRoot "backend")
$jar = Get-ChildItem target -Filter *.jar -ErrorAction SilentlyContinue | Where-Object { $_.Name -notmatch 'original' } | Select-Object -First 1
if (-not $jar) {
  if (Get-Command mvn -ErrorAction SilentlyContinue) { & mvn -q -DskipTests package; $jar = Get-ChildItem target -Filter *.jar | Where-Object { $_.Name -notmatch 'original' } | Select-Object -First 1 }
  else { throw "No built jar in backend/target and Maven is not installed. Build the jar where Maven is available." }
}
Write-Host "Starting $($jar.Name) -> http://localhost:8080"
& java -jar $jar.FullName
"""

RUN_SH = r"""#!/usr/bin/env sh
# Starts the migrated application. Requires: JDK and PostgreSQL (psql on PATH).
set -e
DB_HOST="${DB_HOST:-localhost}"; DB_PORT="${DB_PORT:-5432}"; DB_NAME="${DB_NAME:-__DB_NAME__}"; DB_USERNAME="${DB_USERNAME:-postgres}"
export PGPASSWORD="${DB_PASSWORD:-}"
if [ -z "$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USERNAME" -tAc "SELECT 1 FROM pg_database WHERE datname='$DB_NAME'")" ]; then
  createdb -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USERNAME" "$DB_NAME"; echo "Created database $DB_NAME"
fi
export DB_URL="jdbc:postgresql://$DB_HOST:$DB_PORT/$DB_NAME" DB_USERNAME
cd "$(dirname "$0")/backend"
JAR="$(ls target/*.jar 2>/dev/null | grep -v original | head -n1 || true)"
if [ -z "$JAR" ]; then
  command -v mvn >/dev/null 2>&1 || { echo "No built jar in backend/target and Maven is not installed." >&2; exit 1; }
  mvn -q -DskipTests package; JAR="$(ls target/*.jar | grep -v original | head -n1)"
fi
echo "Starting $JAR -> http://localhost:8080"
exec java -jar "$JAR"
"""


def embed_frontend(job_dir: Path) -> dict:
    """Build the React app and copy it into the backend's static resources."""
    job_dir = Path(job_dir)
    fe, be = job_dir / "frontend", job_dir / "backend"
    if not (fe / "package.json").is_file() or not be.is_dir():
        return {"embedded": False, "reason": "frontend or backend missing"}
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    dist = fe / "dist"
    if npm:
        try:
            for args in (["install", "--no-audit", "--no-fund"], ["run", "build"]):
                p = subprocess.run([npm, *args], cwd=fe, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=900)
                if p.returncode != 0:
                    return {"embedded": False, "reason": f"npm {args[0]} failed: {(p.stdout + p.stderr)[-400:]}"}
        except Exception as exc:  # noqa: BLE001 - reported, never fatal
            return {"embedded": False, "reason": f"{type(exc).__name__}: {exc}"}
    if not (dist / "index.html").is_file():
        return {"embedded": False, "reason": "no frontend/dist (Node/npm not available to build it)"}
    static = be / "src" / "main" / "resources" / "static"
    shutil.rmtree(static, ignore_errors=True)
    shutil.copytree(dist, static)
    return {"embedded": True, "files": sum(1 for _ in static.rglob("*") if _.is_file())}


def write_run_kit(job_dir: Path, db_name: str) -> None:
    job_dir = Path(job_dir)
    (job_dir / "run.ps1").write_text(RUN_PS1.replace("__DB_NAME__", db_name), encoding="utf-8")
    (job_dir / "run.sh").write_text(RUN_SH.replace("__DB_NAME__", db_name), encoding="utf-8", newline="\n")
