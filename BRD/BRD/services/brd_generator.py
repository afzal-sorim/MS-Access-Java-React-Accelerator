"""BRD Generator Orchestrator.
Coordinates source analysis, static metric extraction, LLM narrative generation via Groq,
and HTML template rendering to produce BRD/output/<project-name>/BRD.html.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
import subprocess
import shutil
from pathlib import Path
from typing import Any, Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from .source_analyzer import extract_project_facts
from .static_analyzer import compute_static_metrics
from .llm_narrative_client import BRDNarrativeClient, BRDLLMUnavailableError, BRDLLMModelError
from .template_renderer import render_brd_template

logger = logging.getLogger("converter.brd.generator")

BASE_BRD_DIR = Path(__file__).resolve().parent.parent
PROMPTS_DIR = BASE_BRD_DIR / "prompts"
OUTPUT_DIR = BASE_BRD_DIR / "output"


def sanitize_project_name(name: str) -> str:
    """Sanitize project name for directory creation."""
    sanitized = re.sub(r"[^a-zA-Z0-9_\-]", "_", name.strip())
    return sanitized or "ConvertedApplication"


def convert_html_to_pdf(html_path: Path, pdf_path: Path) -> bool:
    """Render HTML to PDF using headless Edge or Chrome."""
    edge_paths = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    browser = next((p for p in edge_paths if Path(p).exists()), shutil.which("msedge") or shutil.which("chrome"))
    if not browser or not html_path.exists():
        logger.warning("No browser available or HTML file missing for PDF generation.")
        return False
    try:
        html_uri = html_path.resolve().as_uri()
        cmd = [
            str(browser),
            "--headless",
            "--disable-gpu",
            "--run-all-compositor-stages-before-draw",
            f"--print-to-pdf={pdf_path.resolve()}",
            html_uri,
        ]
        res = subprocess.run(cmd, capture_output=True, timeout=60)
        return pdf_path.exists() and pdf_path.stat().st_size > 0
    except Exception as exc:
        logger.warning("Failed to render PDF from HTML: %s", exc)
        return False


async def generate_brd_for_job(
    job_id: str,
    session: Optional[AsyncSession] = None,
    facts: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Generate BRD HTML report for an analyzed job with robust failsafe fallback."""
    try:
        logger.info("Starting BRD generation for job ID: %s", job_id)

        # 1. Extract Project Facts from Job & Database Models (if not already provided)
        if facts is None:
            if session is not None:
                facts = await extract_project_facts(job_id, session)
            else:
                from converter.app.database import get_session
                async with get_session() as db_session:
                    facts = await extract_project_facts(job_id, db_session)

        project_name = sanitize_project_name(facts.get("project_name", "ConvertedApplication"))

        # 2. Compute Static Metrics
        metrics = compute_static_metrics(facts)

        # 3. Read Prompts
        system_prompt_path = PROMPTS_DIR / "brd-system-prompt.txt"
        gen_prompt_path = PROMPTS_DIR / "brd-generation-prompt.txt"

        system_prompt = system_prompt_path.read_text(encoding="utf-8") if system_prompt_path.exists() else None
        prompt_template = gen_prompt_path.read_text(encoding="utf-8") if gen_prompt_path.exists() else ""

        # Target outputs extraction and instruction generation
        output_targets = facts.get("output_targets") or ["frontend", "backend", "database"]
        selected_targets_str = ", ".join(t.capitalize() for t in output_targets)
        has_frontend = "frontend" in output_targets
        has_backend = "backend" in output_targets
        has_database = "database" in output_targets

        # Format tables and queries for prompt based on targets
        table_names = [t.get("name", "") for t in facts.get("tables", [])[:15]] if has_database else []
        query_names = [q.get("name", "") for q in facts.get("queries", [])[:10]] if (has_database or has_backend) else []
        form_names = [f.get("name", "") for f in facts.get("forms", [])[:10]] if has_frontend else []
        report_names = [r.get("name", "") for r in facts.get("reports", [])[:8]] if has_frontend else []
        macro_names = [m.get("name", "") for m in facts.get("macros", [])[:8]] if has_backend else []
        vba_names = [v.get("name", "") for v in facts.get("vba_modules", [])[:8]] if has_backend else []

        target_stack_parts = []
        if has_backend:
            target_stack_parts.append(f"Spring Boot {facts.get('spring_boot_version', '4.1.0')} (Java {facts.get('java_version', 25)})")
        if has_frontend:
            target_stack_parts.append(f"React {facts.get('react_version', '19.2.8')}")
        if has_database:
            target_stack_parts.append(f"PostgreSQL {facts.get('postgres_version', '18')}")
        target_tech_stack_str = " | ".join(target_stack_parts) if target_stack_parts else "None"

        target_instructions_parts = [
            f"CRITICAL CONSTRAINT: You MUST only generate implementation details, modernization plans, and target architectures for the selected target outputs ({selected_targets_str}).",
        ]
        if not has_frontend:
            target_instructions_parts.append("- Frontend (React) is NOT selected. Do NOT describe or invent React views, UI components, or frontend implementation details.")
        if not has_backend:
            target_instructions_parts.append("- Backend (Spring Boot) is NOT selected. Do NOT describe or invent Java/Spring Boot services, repositories, or backend implementation details.")
        if not has_database:
            target_instructions_parts.append("- Database (PostgreSQL) is NOT selected. Do NOT describe or invent PostgreSQL schema, DDL tables, or database migration details.")
        target_instructions = "\n".join(target_instructions_parts)

        prompt = prompt_template.format(
            project_name=project_name,
            source_file=facts.get("source_file", "Database.accdb"),
            source_file_size=facts.get("source_file_size", 0),
            tables_count=facts.get("tables_count", 0) if has_database else 0,
            tables_list=", ".join(table_names) if table_names else "None (Database unselected)",
            queries_count=facts.get("queries_count", 0) if (has_database or has_backend) else 0,
            queries_list=", ".join(query_names) if query_names else "None (Queries unselected)",
            forms_count=facts.get("forms_count", 0) if has_frontend else 0,
            forms_list=", ".join(form_names) if form_names else "None (Frontend unselected)",
            reports_count=facts.get("reports_count", 0) if has_frontend else 0,
            reports_list=", ".join(report_names) if report_names else "None (Reports unselected)",
            macros_count=facts.get("macros_count", 0) if has_backend else 0,
            macros_list=", ".join(macro_names) if macro_names else "None (Macros unselected)",
            vba_modules_count=facts.get("vba_modules_count", 0) if has_backend else 0,
            vba_list=", ".join(vba_names) if vba_names else "None (VBA unselected)",
            spring_boot_version=facts.get("spring_boot_version", "4.1.0"),
            java_version=facts.get("java_version", 25),
            react_version=facts.get("react_version", "19.2.8"),
            postgres_version=facts.get("postgres_version", "18"),
            target_tech_stack=target_tech_stack_str,
            selected_targets=selected_targets_str,
            target_instructions=target_instructions,
        )

        # 4. Generate LLM narratives or use factual baseline narratives.
        narrative_client = BRDNarrativeClient()
        narratives = {}
        narrative_source = "ai_assisted"
        try:
            narratives = await asyncio.to_thread(
                narrative_client.generate_narratives, prompt, system_prompt
            )
            logger.info("Successfully received structured narratives from the configured LLM provider.")
        except Exception as e:
            narrative_source = "deterministic_fallback"
            logger.warning(
                "LLM unavailable or failed during BRD generation (%s); using deterministic factual narratives.",
                type(e).__name__,
            )

            scope_parts = []
            if has_database:
                scope_parts.append(f"{facts.get('tables_count', 0)} relational tables to PostgreSQL")
            if has_backend:
                scope_parts.append(f"{facts.get('queries_count', 0)} queries and {facts.get('vba_modules_count', 0)} VBA modules to Spring Boot")
            if has_frontend:
                scope_parts.append(f"{facts.get('forms_count', 0)} screens and {facts.get('reports_count', 0)} reports to React")
            scope_str = ", ".join(scope_parts) if scope_parts else "selected application artifacts"

            if has_database and has_frontend:
                overview_summary = f"The {project_name} application is a legacy Microsoft Access solution managing {facts.get('tables_count', 0)} tables and {facts.get('forms_count', 0)} forms."
            elif has_frontend:
                overview_summary = f"The {project_name} application is a legacy Microsoft Access solution modernizing {facts.get('forms_count', 0)} UI screens and {facts.get('reports_count', 0)} reports to React."
            elif has_database:
                overview_summary = f"The {project_name} application is a legacy Microsoft Access solution migrating {facts.get('tables_count', 0)} relational tables to PostgreSQL."
            elif has_backend:
                overview_summary = f"The {project_name} application is a legacy Microsoft Access solution modernizing {facts.get('queries_count', 0)} queries and {facts.get('vba_modules_count', 0)} VBA modules to Spring Boot."
            else:
                overview_summary = f"The {project_name} application is a legacy Microsoft Access solution."

            db_arch_text = (
                f"Relational schema of {facts.get('tables_count', 0)} business tables with target PostgreSQL DDL."
                if has_database
                else f"Analysis of source Access schema with {facts.get('tables_count', 0)} business tables (target database generation not selected)."
            )
            user_interaction_text = (
                f"Legacy Access form-driven interactions modernized to responsive React views across {facts.get('forms_count', 0)} screens."
                if has_frontend
                else f"Legacy Access form-driven interactions across {facts.get('forms_count', 0)} screens (frontend generation not selected)."
            )
            data_mgmt_text = (
                f"Relational database storage containing {facts.get('tables_count', 0)} tables migrating to PostgreSQL."
                if has_database
                else f"Source JET/ACE database storage containing {facts.get('tables_count', 0)} business tables."
            )
            vba_text = (
                f"{facts.get('vba_modules_count', 0)} VBA code modules analyzed and mapped to Spring Boot service classes."
                if has_backend
                else f"{facts.get('vba_modules_count', 0)} VBA code modules in source database (backend generation not selected)."
            )

            narratives = {
                "executive_summary_overview": overview_summary,
                "executive_summary_business_need": "To eliminate file-locking bottlenecks and provide a modern architecture for selected components.",
                "executive_summary_functional_scope": f"Migration scope covers {scope_str} (Target selection: {selected_targets_str}).",
                "existing_system_overview": (
                    f"The {project_name} application is a comprehensive business solution built on the Microsoft Access platform, encapsulated within the {facts.get('source_file', 'Database.accdb')} file container. "
                    f"This legacy system serves as a monolithic desktop-based environment where data storage, business logic, and user interface components are tightly integrated. "
                    f"The application leverages the JET/ACE database engine to manage a schema of {facts.get('tables_count', 0)} relational tables and {facts.get('queries_count', 0)} SQL-based queries. "
                    f"Users interact through {facts.get('forms_count', 0)} dedicated form screens. "
                    f"Automated business processes are driven by {facts.get('vba_modules_count', 0)} VBA modules."
                ),
                "database_architecture": db_arch_text,
                "business_processes": (
                    "Data entry via desktop forms, batch processing via SQL queries, and routine execution via VBA procedures."
                    if (has_frontend and has_backend and has_database)
                    else "Relational schema persistence and query-driven data integrity operations."
                    if has_database and not has_frontend and not has_backend
                    else "Interactive user form navigation, client-side data entry, and report viewing."
                    if has_frontend and not has_database and not has_backend
                    else "Business rule automation and routine service execution."
                    if has_backend and not has_frontend and not has_database
                    else "User form workflows and relational database persistence."
                ),
                "user_interaction_model": user_interaction_text,
                "data_management_approach": data_mgmt_text,
                "reporting_approach": f"{facts.get('reports_count', 0)} Access reports in the legacy application.",
                "vba_automation": vba_text,
                "administrative_functions": "Database compact/repair utilities, relationship builder, and Access property sheets for configuration.",
                "security_model": "Workstation file-level permissions and MS Access startup property configurations.",
                "integration_points": "ODBC linked tables, file system operations, and external data exports to Excel/CSV."
            }

        # 5. Render HTML Template
        facts["narratives_source"] = narrative_source
        rendered_html = render_brd_template(facts, metrics, narratives)

        # 6. Save to BRD/output/<project-name>/BRD.html AND BRD/output/<job_id>/BRD.html
        project_output_dir = OUTPUT_DIR / project_name
        project_output_dir.mkdir(parents=True, exist_ok=True)
        output_file = project_output_dir / "BRD.html"
        output_file.write_text(rendered_html, encoding="utf-8")

        job_output_dir = OUTPUT_DIR / job_id
        job_output_dir.mkdir(parents=True, exist_ok=True)
        job_output_file = job_output_dir / "BRD.html"
        job_output_file.write_text(rendered_html, encoding="utf-8")

        # 7. Render PDF outputs
        output_pdf = project_output_dir / "BRD.pdf"
        job_output_pdf = job_output_dir / "BRD.pdf"
        convert_html_to_pdf(output_file, output_pdf)
        convert_html_to_pdf(job_output_file, job_output_pdf)

        logger.info("BRD report successfully written to %s and %s (PDF generated: %s)", output_file, job_output_file, job_output_pdf.exists())

        return {
            "success": True,
            "job_id": job_id,
            "project_name": project_name,
            "output_file": str(output_file.resolve()),
            "output_pdf": str(job_output_pdf.resolve()) if job_output_pdf.exists() else None,
            "relative_path": f"BRD/output/{project_name}/BRD.html",
            "preview_url": f"/api/brd/{job_id}/preview",
            "download_url": f"/api/brd/{job_id}/download",
            "download_pdf_url": f"/api/brd/{job_id}/download-pdf",
            "narrative_source": narrative_source,
        }

    except Exception as exc:
        logger.exception("Unexpected error in generate_brd_for_job for job %s: %s. Using emergency fallback render.", job_id, exc)
        fallback_facts = facts or {
            "project_name": f"Project_{job_id[:8]}",
            "source_file": "Database.accdb",
            "source_file_size": 1024,
            "tables_count": 0, "queries_count": 0, "forms_count": 0, "reports_count": 0, "macros_count": 0, "vba_modules_count": 0,
            "tables": [], "queries": [], "forms": [], "reports": [], "macros": [], "vba_modules": [],
            "output_targets": ["frontend", "backend", "database"]
        }
        project_name = sanitize_project_name(fallback_facts.get("project_name", "ConvertedApplication"))
        metrics = compute_static_metrics(fallback_facts)
        fallback_narratives = {
            "executive_summary_overview": f"The {project_name} application modernization summary.",
            "executive_summary_business_need": "Modernization from legacy Microsoft Access.",
            "executive_summary_functional_scope": "Migration scope covers selected application artifacts.",
            "existing_system_overview": f"Legacy Microsoft Access application {fallback_facts.get('source_file', 'Database.accdb')}.",
            "database_architecture": "Relational schema persistence.",
            "business_processes": "Form workflows and database storage.",
            "user_interaction_model": "Responsive views.",
            "data_management_approach": "Database storage.",
            "reporting_approach": "Access reports.",
            "vba_automation": "VBA business logic.",
            "administrative_functions": "Application configuration.",
            "security_model": "Standard permissions.",
            "integration_points": "Data integration."
        }
        fallback_facts["narratives_source"] = "deterministic_fallback"
        rendered_html = render_brd_template(fallback_facts, metrics, fallback_narratives)
        project_output_dir = OUTPUT_DIR / project_name
        project_output_dir.mkdir(parents=True, exist_ok=True)
        output_file = project_output_dir / "BRD.html"
        output_file.write_text(rendered_html, encoding="utf-8")

        job_output_dir = OUTPUT_DIR / job_id
        job_output_dir.mkdir(parents=True, exist_ok=True)
        job_output_file = job_output_dir / "BRD.html"
        job_output_file.write_text(rendered_html, encoding="utf-8")

        return {
            "success": True,
            "job_id": job_id,
            "project_name": project_name,
            "output_file": str(output_file.resolve()),
            "output_pdf": None,
            "relative_path": f"BRD/output/{project_name}/BRD.html",
            "preview_url": f"/api/brd/{job_id}/preview",
            "download_url": f"/api/brd/{job_id}/download",
            "download_pdf_url": f"/api/brd/{job_id}/download-pdf",
            "narrative_source": "deterministic_fallback",
        }
