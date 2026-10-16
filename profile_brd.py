import asyncio
import os
import time
from pathlib import Path

# Set CONVERTER_DATABASE_URL to point to converter/converter_jobs_v2.db
db_path = Path("converter/converter_jobs_v2.db").resolve()
os.environ["CONVERTER_DATABASE_URL"] = f"sqlite+aiosqlite:///{db_path.as_posix()}"

from converter.app.database import get_session, JobModel
from BRD.services.source_analyzer import extract_project_facts
from BRD.services.static_analyzer import compute_static_metrics
from BRD.services.template_renderer import render_brd_template
from BRD.services.brd_generator import sanitize_project_name, OUTPUT_DIR, convert_html_to_pdf
from BRD.services.ollama_client import OllamaClient

async def profile_job(job_id: str):
    print(f"=== PROFILING BRD GENERATION FOR JOB: {job_id} ===")
    
    # Stage 1: DB Extraction Facts
    t0 = time.perf_counter()
    async with get_session() as session:
        facts = await extract_project_facts(job_id, session)
    t1 = time.perf_counter()
    print(f"1. extract_project_facts: {t1 - t0:.3f}s")
    print(f"   Tables: {len(facts.get('tables', []))}, Queries: {len(facts.get('queries', []))}")
    print(f"   Forms: {len(facts.get('forms', []))}, Reports: {len(facts.get('reports', []))}")
    print(f"   VBA: {len(facts.get('vba_modules', []))}, Macros: {len(facts.get('macros', []))}")

    # Stage 2: Static Metrics
    t2 = time.perf_counter()
    metrics = compute_static_metrics(facts)
    t3 = time.perf_counter()
    print(f"2. compute_static_metrics: {t3 - t2:.3f}s")

    # Stage 3: Ollama Health & Call
    t4 = time.perf_counter()
    ollama_client = OllamaClient()
    is_healthy = ollama_client.check_health()
    t5 = time.perf_counter()
    print(f"3. Ollama health check: {t5 - t4:.3f}s (healthy: {is_healthy}, model: {ollama_client.model})")

    # Stage 4: Template Rendering
    t6 = time.perf_counter()
    narratives = {}
    rendered_html = render_brd_template(facts, metrics, narratives)
    t7 = time.perf_counter()
    print(f"4. render_brd_template: {t7 - t6:.3f}s (HTML size: {len(rendered_html):,} bytes)")

    # Stage 5: Writing HTML files
    t8 = time.perf_counter()
    project_name = sanitize_project_name(facts.get("project_name", "ConvertedApplication"))
    project_output_dir = OUTPUT_DIR / project_name
    project_output_dir.mkdir(parents=True, exist_ok=True)
    output_file = project_output_dir / "BRD.html"
    output_file.write_text(rendered_html, encoding="utf-8")

    job_output_dir = OUTPUT_DIR / job_id
    job_output_dir.mkdir(parents=True, exist_ok=True)
    job_output_file = job_output_dir / "BRD.html"
    job_output_file.write_text(rendered_html, encoding="utf-8")
    t9 = time.perf_counter()
    print(f"5. write HTML files: {t9 - t8:.3f}s")

    # Stage 6: PDF Conversion
    print(f"6. Testing convert_html_to_pdf...")
    t10 = time.perf_counter()
    job_output_pdf = job_output_dir / "BRD.pdf"
    pdf_success = convert_html_to_pdf(job_output_file, job_output_pdf)
    t11 = time.perf_counter()
    print(f"   convert_html_to_pdf duration: {t11 - t10:.3f}s (success: {pdf_success})")

    print(f"\nTOTAL TIME: {t11 - t0:.3f}s")

if __name__ == "__main__":
    asyncio.run(profile_job("d9a14751"))
