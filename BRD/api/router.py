"""BRD API Router.
Provides endpoints for BRD report generation, asynchronous status polling, HTML preview, and HTML download.
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from converter.app.database import get_db_session, get_session, JobModel
from BRD.services.source_analyzer import extract_project_facts
from BRD.services.brd_generator import generate_brd_for_job, sanitize_project_name, OUTPUT_DIR
from BRD.services.ollama_client import OllamaUnavailableError, OllamaModelError

logger = logging.getLogger("converter.brd.api")

router = APIRouter(prefix="/brd", tags=["BRD Report"])

# In-memory generation task registry and concurrency lock
_brd_tasks: Dict[str, dict] = {}
_brd_lock = asyncio.Lock()


class BRDGenerateRequest(BaseModel):
    job_id: str


class BRDGenerateResponse(BaseModel):
    success: bool
    job_id: str
    project_name: str
    preview_url: str
    download_url: str
    download_pdf_url: Optional[str] = None
    relative_path: str
    status: str = "completed"
    stage: Optional[str] = "completed"
    stage_message: Optional[str] = None


class BRDStatusResponse(BaseModel):
    success: bool
    job_id: str
    project_name: Optional[str] = None
    status: str  # "idle" | "queued" | "generating" | "completed" | "failed"
    stage: Optional[str] = None  # "extracting" | "analyzing" | "synthesizing" | "rendering" | "completed" | "failed"
    stage_message: Optional[str] = None
    preview_url: Optional[str] = None
    download_url: Optional[str] = None
    download_pdf_url: Optional[str] = None
    relative_path: Optional[str] = None
    error: Optional[str] = None


async def _run_brd_generation_task(job_id: str, facts: dict):
    """Background worker for executing BRD generation with real-time stage tracking."""
    def on_progress(stage: str, message: str):
        if job_id in _brd_tasks:
            _brd_tasks[job_id]["stage"] = stage
            _brd_tasks[job_id]["stage_message"] = message
            _brd_tasks[job_id]["updated_at"] = time.time()
            logger.info("BRD Task [%s] -> %s: %s", job_id, stage, message)

    try:
        res = await generate_brd_for_job(job_id, facts=facts, progress_callback=on_progress)
        if job_id in _brd_tasks:
            _brd_tasks[job_id].update({
                "status": "completed",
                "stage": "completed",
                "stage_message": "BRD report is ready.",
                "result": res,
                "preview_url": res.get("preview_url"),
                "download_url": res.get("download_url"),
                "download_pdf_url": res.get("download_pdf_url"),
                "relative_path": res.get("relative_path"),
                "project_name": res.get("project_name"),
                "error": None,
                "updated_at": time.time(),
            })
            logger.info("BRD Task [%s] completed successfully.", job_id)
    except Exception as exc:
        logger.exception("BRD Task [%s] failed: %s", job_id, exc)
        if job_id in _brd_tasks:
            _brd_tasks[job_id].update({
                "status": "failed",
                "stage": "failed",
                "stage_message": str(exc),
                "error": str(exc),
                "updated_at": time.time(),
            })


@router.get("/{job_id}/status", response_model=BRDStatusResponse)
async def get_brd_status(job_id: str):
    """Query generation status for a job (checks active in-flight task first, then persisted artifact)."""
    job_id = job_id.strip()
    if not job_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job ID is required.",
        )

    # 1. Check in-flight task registry
    async with _brd_lock:
        task = _brd_tasks.get(job_id)
        if task:
            return BRDStatusResponse(
                success=task["status"] != "failed",
                job_id=job_id,
                project_name=task.get("project_name"),
                status=task["status"],
                stage=task.get("stage"),
                stage_message=task.get("stage_message"),
                preview_url=task.get("preview_url") or f"/api/brd/{job_id}/preview",
                download_url=task.get("download_url") or f"/api/brd/{job_id}/download",
                download_pdf_url=task.get("download_pdf_url") or f"/api/brd/{job_id}/download-pdf",
                relative_path=task.get("relative_path"),
                error=task.get("error"),
            )

    # 2. Check persisted filesystem artifact
    job_dir = OUTPUT_DIR / job_id
    html_file = job_dir / "BRD.html"
    meta_file = job_dir / "metadata.json"

    if html_file.exists() and html_file.stat().st_size > 0:
        meta = {}
        if meta_file.exists():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
            except Exception:
                pass
        project_name = meta.get("project_name") or "ConvertedApplication"
        return BRDStatusResponse(
            success=True,
            job_id=job_id,
            project_name=project_name,
            status="completed",
            stage="completed",
            stage_message="BRD report is ready.",
            preview_url=meta.get("preview_url") or f"/api/brd/{job_id}/preview",
            download_url=meta.get("download_url") or f"/api/brd/{job_id}/download",
            download_pdf_url=meta.get("download_pdf_url") or f"/api/brd/{job_id}/download-pdf",
            relative_path=meta.get("relative_path") or f"BRD/output/{project_name}/BRD.html",
        )

    return BRDStatusResponse(
        success=True,
        job_id=job_id,
        status="idle",
        stage="idle",
        stage_message="BRD report has not been generated yet.",
    )


@router.post("/generate", response_model=BRDGenerateResponse)
async def generate_brd(payload: BRDGenerateRequest):
    """Trigger BRD generation for an analyzed project/job.
    
    If already completed for the active scope, returns immediately.
    If generation is already running, reconnects and returns in-flight status.
    Otherwise initiates generation, returning promptly or polling-ready status.
    """
    job_id = payload.job_id.strip()
    if not job_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload or select a project before generating the BRD.",
        )

    # STEP 0 — HARD SYNCHRONIZATION GATE:
    # If analysis is asynchronous, poll/await completion — never generate against a partial set.
    max_wait = 30.0
    poll_interval = 1.0
    elapsed = 0.0

    facts = None
    while True:
        async with get_session() as session:
            stmt = select(JobModel).where(JobModel.id == job_id)
            res = await session.execute(stmt)
            job = res.scalar_one_or_none()
            if not job:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Please upload or select a project before generating the BRD.",
                )

            current_state = str(getattr(job, "state", "")).upper()
            if current_state in ("EXTRACTING", "ANALYZING", "CREATED", "UPLOADED") and elapsed < max_wait:
                logger.info(
                    "Step 0 Gate: Job %s is currently in state '%s'. Awaiting analysis completion (elapsed: %.1fs)...",
                    job_id,
                    current_state,
                    elapsed,
                )
                await asyncio.sleep(poll_interval)
                elapsed += poll_interval
                continue

            facts = await extract_project_facts(job_id, session)
            break

    current_targets = sorted(list(facts.get("output_targets", [])))

    # STEP 1 — Reconnect to active task if already running (deduplication)
    async with _brd_lock:
        existing_task = _brd_tasks.get(job_id)
        if existing_task and existing_task.get("status") in ("queued", "generating"):
            logger.info("Deduplication: reconnecting to running generation task for job %s", job_id)
            return BRDGenerateResponse(
                success=True,
                job_id=job_id,
                project_name=existing_task.get("project_name", "ConvertedApplication"),
                preview_url=f"/api/brd/{job_id}/preview",
                download_url=f"/api/brd/{job_id}/download",
                download_pdf_url=f"/api/brd/{job_id}/download-pdf",
                relative_path=f"BRD/output/{job_id}/BRD.html",
                status="generating",
                stage=existing_task.get("stage", "generating"),
                stage_message=existing_task.get("stage_message", "Generating BRD report..."),
            )

    # STEP 2 — Scope matching: Check if valid artifact already exists for the current selection
    job_dir = OUTPUT_DIR / job_id
    html_file = job_dir / "BRD.html"
    meta_file = job_dir / "metadata.json"

    if html_file.exists() and html_file.stat().st_size > 0 and meta_file.exists():
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            if meta.get("output_targets") == current_targets:
                logger.info(
                    "Reusing existing valid BRD artifact for job %s with matching scope %s",
                    job_id,
                    current_targets,
                )
                project_name = meta.get("project_name") or sanitize_project_name(facts.get("project_name", "ConvertedApplication"))
                return BRDGenerateResponse(
                    success=True,
                    job_id=job_id,
                    project_name=project_name,
                    preview_url=meta.get("preview_url") or f"/api/brd/{job_id}/preview",
                    download_url=meta.get("download_url") or f"/api/brd/{job_id}/download",
                    download_pdf_url=meta.get("download_pdf_url") or f"/api/brd/{job_id}/download-pdf",
                    relative_path=meta.get("relative_path") or f"BRD/output/{project_name}/BRD.html",
                    status="completed",
                    stage="completed",
                    stage_message="BRD report is ready.",
                )
        except Exception as e:
            logger.warning("Could not read cached metadata for job %s: %s", job_id, e)

    # STEP 3 — Launch asynchronous generation task with bounded immediate await
    project_name = sanitize_project_name(facts.get("project_name", "ConvertedApplication"))
    async with _brd_lock:
        _brd_tasks[job_id] = {
            "status": "generating",
            "stage": "extracting",
            "stage_message": "Starting BRD generation...",
            "project_name": project_name,
            "started_at": time.time(),
            "updated_at": time.time(),
            "error": None,
            "result": None,
        }

    task = asyncio.create_task(_run_brd_generation_task(job_id, facts))

    # Give generation up to 2.5 seconds to finish synchronously if it is fast
    done, pending = await asyncio.wait([task], timeout=2.5)

    if task in done:
        task_info = _brd_tasks.get(job_id, {})
        if task_info.get("status") == "completed":
            res = task_info.get("result", {})
            return BRDGenerateResponse(
                success=True,
                job_id=job_id,
                project_name=res.get("project_name", project_name),
                preview_url=res.get("preview_url", f"/api/brd/{job_id}/preview"),
                download_url=res.get("download_url", f"/api/brd/{job_id}/download"),
                download_pdf_url=res.get("download_pdf_url", f"/api/brd/{job_id}/download-pdf"),
                relative_path=res.get("relative_path", f"BRD/output/{project_name}/BRD.html"),
                status="completed",
                stage="completed",
                stage_message="BRD report is ready.",
            )
        error_msg = task_info.get("error") or "Unable to generate the BRD. Please try again."
        logger.error("BRD generation completed with error: %s", error_msg)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_msg,
        )

    # Task is still in flight (e.g. large model or extensive synthesis)
    # Return 200 with status="generating" so frontend can poll /status smoothly without HTTP timeouts
    current_stage = _brd_tasks[job_id].get("stage", "generating")
    current_msg = _brd_tasks[job_id].get("stage_message", "Synthesizing project facts and active target specifications...")

    return BRDGenerateResponse(
        success=True,
        job_id=job_id,
        project_name=project_name,
        preview_url=f"/api/brd/{job_id}/preview",
        download_url=f"/api/brd/{job_id}/download",
        download_pdf_url=f"/api/brd/{job_id}/download-pdf",
        relative_path=f"BRD/output/{project_name}/BRD.html",
        status="generating",
        stage=current_stage,
        stage_message=current_msg,
    )


def find_brd_html_for_job(job: JobModel) -> Path:
    """Locate the generated BRD.html file for a job strictly matching the job ID or project name."""
    job_path = OUTPUT_DIR / job.id / "BRD.html"
    if job_path.exists() and job_path.stat().st_size > 0:
        return job_path

    if job.project_name:
        sanitized = sanitize_project_name(job.project_name)
        proj_path = OUTPUT_DIR / sanitized / "BRD.html"
        if proj_path.exists() and proj_path.stat().st_size > 0:
            return proj_path

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="BRD report has not been generated yet for this project. Please generate the BRD first.",
    )


@router.get("/{job_id}/preview", response_class=HTMLResponse)
async def preview_brd(
    job_id: str,
    session: AsyncSession = Depends(get_db_session),
):
    """Preview the generated BRD.html directly in the browser."""
    stmt = select(JobModel).where(JobModel.id == job_id)
    res = await session.execute(stmt)
    job = res.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    html_path = find_brd_html_for_job(job)
    content = html_path.read_text(encoding="utf-8")
    return HTMLResponse(content=content, media_type="text/html")


@router.get("/{job_id}/download")
async def download_brd(
    job_id: str,
    session: AsyncSession = Depends(get_db_session),
):
    """Download the generated BRD report as '<ProjectName>-BRD-Report.html'."""
    stmt = select(JobModel).where(JobModel.id == job_id)
    res = await session.execute(stmt)
    job = res.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    html_path = find_brd_html_for_job(job)
    safe_proj_name = sanitize_project_name(job.project_name or "ConvertedApplication")
    filename = f"{safe_proj_name}-BRD-Report.html"
    return FileResponse(
        path=str(html_path),
        filename=filename,
        media_type="text/html",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def find_brd_pdf_for_job(job: JobModel) -> Path:
    """Locate or generate the BRD.pdf file for a job matching job ID or project name."""
    # 1. Primary check: Exact job ID output path
    job_path = OUTPUT_DIR / job.id / "BRD.pdf"
    if job_path.exists() and job_path.stat().st_size > 0:
        return job_path

    # 2. Secondary check: Project name output path
    if job.project_name:
        sanitized = sanitize_project_name(job.project_name)
        proj_pdf = OUTPUT_DIR / sanitized / "BRD.pdf"
        if proj_pdf.exists() and proj_pdf.stat().st_size > 0:
            return proj_pdf

    # 3. If HTML exists but PDF does not, attempt on-the-fly conversion
    html_path = find_brd_html_for_job(job)
    from BRD.services.brd_generator import convert_html_to_pdf
    if convert_html_to_pdf(html_path, job_path):
        return job_path

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="BRD PDF report has not been generated yet for this project.",
    )


@router.get("/{job_id}/download-pdf")
async def download_brd_pdf(
    job_id: str,
    session: AsyncSession = Depends(get_db_session),
):
    """Download the generated BRD report as '<ProjectName>-BRD-Report.pdf'."""
    stmt = select(JobModel).where(JobModel.id == job_id)
    res = await session.execute(stmt)
    job = res.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    pdf_path = find_brd_pdf_for_job(job)
    safe_proj_name = sanitize_project_name(job.project_name or "ConvertedApplication")
    filename = f"{safe_proj_name}-BRD-Report.pdf"
    return FileResponse(
        path=str(pdf_path),
        filename=filename,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
