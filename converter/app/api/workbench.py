"""Wizard workbench endpoints.

* ``GET  /api/jobs/{id}/source-map``  – Access source objects paired with the
  generated files they map to (side-by-side preview).
* ``GET  /api/jobs/{id}/source-object`` – full Access source text of one object.
* ``POST /api/jobs/{id}/git-push``     – push the generated project to a git repo.
* ``GET  /api/history``                – conversion history (re-run uses the
  existing ``POST /api/jobs/{id}/regenerate``).
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote, urlsplit, urlunsplit

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from converter.app import settings as _settings
from converter.app.database import IRRepository, JobRepository, JobState, get_db_session
from converter.app.naming import to_pascal, to_snake

logger = logging.getLogger("converter.api.workbench")
router = APIRouter(tags=["Workbench"])

OUTPUT_DIR = _settings.OUTPUT_DIR
_SKIP_DIRS = {"node_modules", "target", "bin", "obj", "__pycache__", ".git", ".extract"}
_KINDS = ("tables", "queries", "forms", "reports", "macros", "vba_modules")


# ---------------------------------------------------------------- helpers

def _job_output_dir(job) -> Path:
    return (Path(job.output_path) if job.output_path else OUTPUT_DIR / job.id).resolve()


def _generated_files(root: Path) -> list[str]:
    if not root.exists():
        return []
    out = []
    for p in root.rglob("*"):
        if p.is_file() and not any(part in _SKIP_DIRS or part.startswith(".") for part in p.relative_to(root).parts):
            out.append(str(p.relative_to(root)).replace("\\", "/"))
    return sorted(out)


def _name_keys(name: str) -> set[str]:
    """Normalised identifiers a generated file for ``name`` may carry."""
    base = re.sub(r"^(tbl|frm|qry|rpt|mcr|mod|sub)_?", "", name, flags=re.I) or name
    keys = set()
    for n in {name, base}:
        p = to_pascal(n)
        keys.update({p.lower(), to_snake(n).replace("_", "")})
        if p.endswith("ies"):
            keys.add(p[:-3].lower() + "y")
        elif p.endswith("s") and not p.endswith("ss"):
            keys.add(p[:-1].lower())
    return {k for k in keys if len(k) >= 3}


_SUFFIXES = ("page", "form", "test", "controller", "service", "repository", "dto",
             "mapper", "view", "list", "detail", "api", "query", "report", "impl")


def _file_stem_key(path: str) -> str:
    stem = Path(path).stem.lower().replace("_", "").replace("-", "")
    changed = True
    while changed:
        changed = False
        for s in _SUFFIXES:
            if stem.endswith(s) and len(stem) > len(s) + 2:
                stem, changed = stem[: -len(s)], True
    return stem


def _match_files(name: str, files: list[str], kind: str) -> list[str]:
    keys = _name_keys(name)
    hits = [f for f in files if _file_stem_key(f) in keys]
    if kind in ("queries", "tables"):
        # Views / DDL live in shared .sql files: include those that mention the object.
        ident = to_snake(name)
        hits += [f for f in files if f.endswith(".sql") and f not in hits and _sql_mentions(f, ident)]
    return hits[:25]


_SQL_CACHE: dict[str, str] = {}


def _sql_mentions(path: str, ident: str) -> bool:
    text = _SQL_CACHE.get(path)
    return text is not None and re.search(rf'["\s.(]{re.escape(ident.lower())}["\s;(]', text) is not None


def _source_text(kind: str, obj: dict) -> str:
    if kind == "tables":
        cols = obj.get("columns") or []
        lines = [f"-- Access table [{obj.get('name')}]  rows={obj.get('row_count')}"]
        for c in cols:
            flags = " ".join(x for x, on in (("PK", c.get("primary_key")), ("AUTO", c.get("auto_number")),
                                             ("NOT NULL", c.get("allow_null") is False)) if on)
            size = f"({c['size']})" if c.get("size") else ""
            lines.append(f"  [{c.get('name')}] {c.get('access_type') or ''}{size} {flags}".rstrip())
        return "\n".join(lines)
    if kind == "queries":
        return obj.get("sql") or ""
    if kind in ("forms", "reports"):
        parts = [f"' {kind[:-1].title()} [{obj.get('name')}]  RecordSource: {obj.get('record_source') or '(unbound)'}"]
        for c in obj.get("controls") or []:
            src = c.get("control_source")
            parts.append(f"'   {c.get('control_type') or c.get('type') or 'Control'} {c.get('name')}"
                         + (f"  ControlSource={src}" if src else ""))
        if (obj.get("module_source") or "").strip():
            parts += ["", obj["module_source"]]
        return "\n".join(parts)
    if kind == "macros":
        if (obj.get("source") or "").strip():
            return obj["source"]
        return "\n".join(f"{a.get('action')} {a.get('arguments') or ''}" for a in obj.get("actions") or [])
    if kind == "vba_modules":
        if (obj.get("source") or "").strip():
            return obj["source"]
        return "\n\n".join(p.get("body") or "" for p in obj.get("procedures") or [])
    return ""


async def _load(job_id: str, db: AsyncSession):
    job = await JobRepository(db).get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    ir = await IRRepository(db).get(job_id)
    if not ir:
        # Regenerated jobs may share the analysis job's IR via the .reused marker.
        marker = OUTPUT_DIR / job_id / ".extract" / ".reused"
        if marker.exists():
            ir = await IRRepository(db).get(marker.read_text(encoding="utf-8").strip())
    return job, (ir.data if ir else {})


# ---------------------------------------------------------------- side-by-side

@router.get("/jobs/{job_id}/source-map")
async def source_map(job_id: str, db: AsyncSession = Depends(get_db_session)):
    """Every Access object with the generated files it maps to."""
    job, data = await _load(job_id, db)
    root = _job_output_dir(job)
    files = await asyncio.to_thread(_generated_files, root)
    _SQL_CACHE.clear()
    for f in files:
        if f.endswith(".sql"):
            try:
                _SQL_CACHE[f] = (root / f).read_text(encoding="utf-8", errors="ignore").lower()
            except OSError:
                pass
    objects = []
    for kind in _KINDS:
        for obj in data.get(kind, []) or []:
            name = obj.get("name")
            if not name:
                continue
            objects.append({
                "kind": kind, "name": name,
                "generated": _match_files(name, files, kind),
            })
    return {"job_id": job_id, "objects": objects, "generated_total": len(files)}


@router.get("/jobs/{job_id}/source-object")
async def source_object(job_id: str, kind: str, name: str, db: AsyncSession = Depends(get_db_session)):
    if kind not in _KINDS:
        raise HTTPException(status_code=400, detail=f"kind must be one of {', '.join(_KINDS)}")
    _, data = await _load(job_id, db)
    obj = next((o for o in data.get(kind, []) or [] if o.get("name") == name), None)
    if obj is None:
        raise HTTPException(status_code=404, detail="Object not found")
    lang = {"queries": "sql", "tables": "sql"}.get(kind, "vb")
    return {"kind": kind, "name": name, "language": lang, "content": _source_text(kind, obj)}


# ---------------------------------------------------------------- git push

class GitPushRequest(BaseModel):
    repo_url: str = Field(..., description="HTTPS or SSH URL of the target repository")
    branch: str = "main"
    commit_message: str = "Generated by Access2Java"
    username: Optional[str] = None
    token: Optional[str] = Field(None, description="Personal access token (HTTPS only, never stored)")
    author_name: str = "Access2Java"
    author_email: str = "access2java@localhost"


_BRANCH_RE = re.compile(r"^[A-Za-z0-9._/\-]{1,100}$")


def _auth_url(url: str, username: Optional[str], token: Optional[str]) -> str:
    if not token:
        return url
    parts = urlsplit(url)
    if parts.scheme not in ("https", "http"):
        raise HTTPException(status_code=400, detail="A token can only be used with an HTTPS repository URL")
    user = quote(username or "x-access-token", safe="")
    netloc = f"{user}:{quote(token, safe='')}@{parts.hostname}" + (f":{parts.port}" if parts.port else "")
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


def _redact(text: str, token: Optional[str] = None) -> str:
    tokens = {
        t for t in [
            token,
            getattr(_settings, "GIT_TOKEN", None),
            os.environ.get("GIT_TOKEN"),
            os.environ.get("GITHUB_TOKEN"),
            os.environ.get("GITHUB_PAT"),
            os.environ.get("GIT_PAT"),
        ]
        if t and t.strip()
    }
    for t in tokens:
        text = text.replace(t, "***")
    return text


def _git_push(src: Path, req: GitPushRequest) -> dict[str, Any]:
    if not shutil.which("git"):
        raise RuntimeError("git is not installed on the server")

    username = (
        (req.username or "").strip()
        or getattr(_settings, "GIT_USERNAME", "")
        or os.environ.get("GIT_USERNAME", "").strip()
        or os.environ.get("GITHUB_USERNAME", "").strip()
        or None
    )
    token = (
        (req.token or "").strip()
        or getattr(_settings, "GIT_TOKEN", "")
        or os.environ.get("GIT_TOKEN", "").strip()
        or os.environ.get("GITHUB_TOKEN", "").strip()
        or os.environ.get("GITHUB_PAT", "").strip()
        or os.environ.get("GIT_PAT", "").strip()
        or None
    )

    remote = _auth_url(req.repo_url, username, token)
    with tempfile.TemporaryDirectory(prefix="a2j-git-") as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(src, work, ignore=shutil.ignore_patterns(*_SKIP_DIRS))

        def git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
            res = subprocess.run(["git", *args], cwd=work, capture_output=True, text=True, timeout=180,
                                 env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
            if check and res.returncode != 0:
                err_text = res.stderr or res.stdout
                if any(p in err_text for p in ["Password authentication is not supported", "Invalid username or token", "Authentication failed"]):
                    err_text += " Note: GitHub requires a Personal Access Token (PAT with 'repo' scope, starting with ghp_ or github_pat_) instead of account password, or set GIT_TOKEN and GIT_USERNAME in environment variables."
                raise RuntimeError(_redact(f"git {args[0]} failed: {err_text}", token))
            return res

        git("init", "-q")
        git("checkout", "-q", "-b", req.branch)
        git("config", "user.name", req.author_name)
        git("config", "user.email", req.author_email)
        git("add", "-A")
        git("commit", "-q", "-m", req.commit_message)
        git("remote", "add", "origin", remote)
        # Build on top of an existing branch when it exists, otherwise create it.
        if git("fetch", "-q", "origin", req.branch, check=False).returncode == 0:
            tree = git("write-tree").stdout.strip()
            commit = git("commit-tree", tree, "-p", "FETCH_HEAD", "-m", req.commit_message).stdout.strip()
            git("reset", "-q", "--soft", commit)
        git("push", "-q", "origin", f"HEAD:refs/heads/{req.branch}")
        sha = git("rev-parse", "HEAD").stdout.strip()
    return {"success": True, "repo_url": req.repo_url, "branch": req.branch, "commit": sha}


@router.post("/jobs/{job_id}/git-push")
async def git_push(job_id: str, req: GitPushRequest, db: AsyncSession = Depends(get_db_session)):
    job = await JobRepository(db).get_simple(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.state != JobState.COMPLETED:
        raise HTTPException(status_code=400, detail="Job not completed")
    if not _BRANCH_RE.match(req.branch) or ".." in req.branch:
        raise HTTPException(status_code=400, detail="Invalid branch name")
    if not re.match(r"^(https?://|git@|ssh://)", req.repo_url):
        raise HTTPException(status_code=400, detail="Repository URL must be HTTPS or SSH")
    src = _job_output_dir(job)
    if not src.exists():
        raise HTTPException(status_code=404, detail="Output not found")
    try:
        return await asyncio.to_thread(_git_push, src, req)
    except RuntimeError as e:
        logger.warning("git push failed for job %s: %s", job_id, e)
        raise HTTPException(status_code=502, detail=str(e))


# ---------------------------------------------------------------- analysis cache

@router.get("/analysis-cache")
async def analysis_cache_entries():
    from converter.app.access import analysis_cache
    entries = await asyncio.to_thread(analysis_cache.list_entries)
    return {"enabled": _settings.ANALYSIS_CACHE_ENABLED, "entries": entries,
            "total_bytes": sum(e.get("size_bytes", 0) for e in entries)}


@router.delete("/analysis-cache")
async def analysis_cache_clear(source_hash: Optional[str] = None):
    """Clear one application's cached analysis (``?source_hash=``) or all."""
    from converter.app.access import analysis_cache
    if source_hash is not None and not re.fullmatch(r"[0-9a-f]{64}", source_hash):
        raise HTTPException(status_code=400, detail="Invalid source_hash")
    removed = await asyncio.to_thread(analysis_cache.clear, source_hash)
    return {"removed": removed}


# ---------------------------------------------------------------- history

@router.get("/history")
async def history(limit: int = Query(50, le=200), db: AsyncSession = Depends(get_db_session)):
    jobs = await JobRepository(db).list_all(limit)
    out = []
    for j in jobs:
        reused = OUTPUT_DIR / j.id / ".extract" / ".reused"
        out.append({
            "id": j.id,
            "project_name": j.project_name,
            "source_file": Path(j.source_file).name if j.source_file else None,
            "state": getattr(j.state, "value", j.state),
            "created_at": j.created_at,
            "rerun_of": reused.read_text(encoding="utf-8").strip() if reused.exists() else None,
            "from_cache": (OUTPUT_DIR / j.id / ".extract" / ".cached").exists(),
            "can_rerun": bool(j.source_file) and Path(j.source_file).exists()
                         and (OUTPUT_DIR / j.id / ".extract" / "extraction.json").exists(),
            "can_download": getattr(j.state, "value", j.state) == "COMPLETED" and bool(j.output_path),
            "statistics": {
                "tables": j.tables_count, "queries": j.queries_count, "forms": j.forms_count,
                "reports": j.reports_count, "macros": j.macros_count, "vba_modules": j.vba_modules_count,
            },
            "error": j.error,
        })
    return out
