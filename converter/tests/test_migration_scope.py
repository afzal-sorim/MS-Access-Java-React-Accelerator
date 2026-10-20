"""Tests covering all 7 non-empty migration scope combinations:
1. Database only
2. Frontend only
3. Backend only
4. Frontend + Backend
5. Frontend + Database
6. Backend + Database
7. Frontend + Backend + Database

Verifies:
- Discovery endpoint (/api/jobs/{job_id}/discovery) filters strictly according to migration scope.
- Job status endpoint (/api/jobs/{job_id}) filters statistics and name lists.
- BRD extract_project_facts filters tables, queries, forms, reports, macros, modules, and relationships.
- Database-only retains tables, relationships, and queries; excludes forms, reports, macros, modules.
- Frontend-only shows forms, reports, macros, modules; excludes tables, relationships, queries.
- Frontend + Backend excludes database tables, queries, relationships.
- Frontend + Database shows forms, reports, macros, modules, tables, queries, relationships.
- Backend + Database shows tables, queries, macros, modules; excludes forms and reports.
- All three scopes show all extracted details.
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Dict, Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from converter.app.api.main import app
from converter.app.api.auth.router import get_current_user
from converter.app.database import (
    JobModel,
    JobState,
    ExtractionDataModel,
    IRDataModel,
    DependencyGraphModel,
    SupportabilityResultModel,
    get_db_session,
    IRRepository,
    JobRepository,
)
from BRD.services.source_analyzer import extract_project_facts


SAMPLE_EXTRACTION = {
    "tables": [
        {"name": "Employees", "columns": [{"name": "EmployeeID", "access_type": "Long Integer", "is_pk": True}, {"name": "FirstName", "access_type": "Short Text"}]},
        {"name": "Departments", "columns": [{"name": "DepartmentID", "access_type": "Long Integer", "is_pk": True}, {"name": "DeptName", "access_type": "Short Text"}]},
    ],
    "queries": [
        {"name": "qryActiveEmployees", "sql": "SELECT * FROM Employees WHERE Active = True"},
    ],
    "forms": [
        {"name": "frmEmployeeEntry", "record_source": "Employees"},
        {"name": "frmDashboard", "record_source": ""},
    ],
    "reports": [
        {"name": "rptPayrollSummary", "record_source": "qryActiveEmployees"},
    ],
    "macros": [
        {"name": "mcrOpenDashboard", "is_autoexec": True},
    ],
    "modules": [
        {"name": "modUtils", "source": "Public Function CalcBonus() As Double\nEnd Function", "loc": 25},
    ],
    "relationships": [
        {"name": "FK_Emp_Dept", "parent_table": "Departments", "child_table": "Employees", "parent_columns": ["DepartmentID"], "child_columns": ["DepartmentID"]},
    ],
}

SAMPLE_IR = {
    "application_name": "TestCorpApp",
    "tables": [
        {
            "name": "Employees",
            "columns": [
                {"name": "EmployeeID", "access_type": "Long Integer", "sql_type": "BIGINT", "primary_key": True},
                {"name": "FirstName", "access_type": "Short Text", "sql_type": "VARCHAR(255)", "primary_key": False},
            ],
        },
        {
            "name": "Departments",
            "columns": [
                {"name": "DepartmentID", "access_type": "Long Integer", "sql_type": "BIGINT", "primary_key": True},
                {"name": "DeptName", "access_type": "Short Text", "sql_type": "VARCHAR(255)", "primary_key": False},
            ],
        },
    ],
    "queries": [
        {"name": "qryActiveEmployees", "sql": "SELECT * FROM Employees WHERE Active = True"},
    ],
    "forms": [
        {"name": "frmEmployeeEntry", "record_source": "Employees"},
        {"name": "frmDashboard", "record_source": ""},
    ],
    "reports": [
        {"name": "rptPayrollSummary", "record_source": "qryActiveEmployees"},
    ],
    "relationships": [
        {"name": "FK_Emp_Dept", "parent_table": "Departments", "child_table": "Employees", "parent_columns": ["DepartmentID"], "child_columns": ["DepartmentID"]},
    ],
}


@pytest_asyncio.fixture
async def client():
    from converter.app.database import UserModel
    mock_user = UserModel(id="test_user_id", email="test@example.com", name="Test User")
    app.dependency_overrides[get_current_user] = lambda: mock_user

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.pop(get_current_user, None)


async def _create_test_job(scope: Dict[str, bool], tmp_path: Path) -> str:
    """Helper to create a fully-populated mock job with extraction, IR, graph, and supportability data."""
    job_id = f"scope_{uuid.uuid4().hex[:8]}"
    workdir = tmp_path / job_id
    workdir.mkdir(parents=True, exist_ok=True)
    extract_dir = workdir / ".extract"
    extract_dir.mkdir(parents=True, exist_ok=True)

    extract_file = extract_dir / "extraction.json"
    extract_file.write_text(json.dumps(SAMPLE_EXTRACTION), encoding="utf-8")

    async for session in get_db_session():
        job = JobModel(
            id=job_id,
            user_id="test_user_id",
            state=JobState.COMPLETED,
            source_file=str(workdir / "TestDatabase.accdb"),
            source_file_size=1024 * 50,
            extraction_path=str(extract_file),
            output_path=str(workdir),
            tables_count=len(SAMPLE_EXTRACTION["tables"]),
            queries_count=len(SAMPLE_EXTRACTION["queries"]),
            forms_count=len(SAMPLE_EXTRACTION["forms"]),
            reports_count=len(SAMPLE_EXTRACTION["reports"]),
            macros_count=len(SAMPLE_EXTRACTION["macros"]),
            vba_modules_count=len(SAMPLE_EXTRACTION["modules"]),
            migration_scope=scope,
        )
        session.add(job)
        await session.commit()

        # Add extraction data
        ext_model = ExtractionDataModel(job_id=job_id, data=SAMPLE_EXTRACTION)
        session.add(ext_model)

        # Add IR data
        ir_model = IRDataModel(job_id=job_id, data=SAMPLE_IR, application_name="TestCorpApp")
        session.add(ir_model)

        # Add Dependency Graph
        dep_model = DependencyGraphModel(
            job_id=job_id,
            nodes=[
                {"id": "table:Employees", "type": "TABLE", "name": "Employees"},
                {"id": "query:qryActiveEmployees", "type": "QUERY", "name": "qryActiveEmployees"},
                {"id": "form:frmEmployeeEntry", "type": "FORM", "name": "frmEmployeeEntry"},
                {"id": "module:modUtils", "type": "MODULE", "name": "modUtils"},
            ],
            edges=[],
            cycles=[],
            orphans=[],
        )
        session.add(dep_model)

        # Add Supportability Results
        for obj_name, cat in [
            ("Employees", "TABLE"),
            ("qryActiveEmployees", "QUERY"),
            ("frmEmployeeEntry", "FORM"),
            ("rptPayrollSummary", "REPORT"),
            ("mcrOpenDashboard", "MACRO"),
            ("modUtils", "MODULE"),
        ]:
            session.add(SupportabilityResultModel(
                job_id=job_id,
                object_name=obj_name,
                category=cat,
                status="SUPPORTED",
                complexity="LOW",
                risk="LOW",
                reason="Supported object",
            ))

        await session.commit()
        break

    return job_id


# =============================================================================
# 1. Database Only
# =============================================================================
@pytest.mark.asyncio
async def test_scope_database_only(client, tmp_path: Path):
    scope = {"database": True, "frontend": False, "backend": False}
    job_id = await _create_test_job(scope, tmp_path)

    # 1. Discovery API
    resp = await client.get(f"/api/jobs/{job_id}/discovery")
    assert resp.status_code == 200
    disc = resp.json()
    assert len(disc["tables"]) == 2
    assert len(disc["queries"]) == 1
    assert len(disc["relationships"]) == 1
    assert len(disc["forms"]) == 0
    assert len(disc["reports"]) == 0
    assert len(disc["macros"]) == 0
    assert len(disc["modules"]) == 0
    assert disc["statistics"]["tables"] == 2
    assert disc["statistics"]["queries"] == 1
    assert disc["statistics"]["forms"] == 0
    assert disc["statistics"]["reports"] == 0
    assert disc["statistics"]["macros"] == 0
    assert disc["statistics"]["vba_modules"] == 0

    # 2. Job Status API
    jresp = await client.get(f"/api/jobs/{job_id}")
    assert jresp.status_code == 200
    jdata = jresp.json()
    stats = jdata["statistics"]
    assert stats["tables"] == 2
    assert stats["queries"] == 1
    assert stats["forms"] == 0
    assert stats["reports"] == 0
    assert stats["macros"] == 0
    assert stats["vba_modules"] == 0
    assert stats["table_names"] == ["Employees", "Departments"]
    assert stats["form_names"] == []
    assert stats["report_names"] == []
    assert stats["macro_names"] == []
    assert stats["module_names"] == []

    # 3. BRD Facts
    async for session in get_db_session():
        facts = await extract_project_facts(job_id, session)
        assert facts["has_database_target"] is True
        assert facts["has_frontend_target"] is False
        assert facts["has_backend_target"] is False
        assert len(facts["tables"]) == 2
        assert len(facts["queries"]) == 1
        assert len(facts["relationships"]) == 1
        assert len(facts["forms"]) == 0
        assert len(facts["reports"]) == 0
        assert len(facts["macros"]) == 0
        assert len(facts["vba_modules"]) == 0
        break


# =============================================================================
# 2. Frontend Only
# =============================================================================
@pytest.mark.asyncio
async def test_scope_frontend_only(client, tmp_path: Path):
    scope = {"frontend": True, "backend": False, "database": False}
    job_id = await _create_test_job(scope, tmp_path)

    # 1. Discovery API
    resp = await client.get(f"/api/jobs/{job_id}/discovery")
    assert resp.status_code == 200
    disc = resp.json()
    assert len(disc["tables"]) == 0
    assert len(disc["queries"]) == 0
    assert len(disc["relationships"]) == 0
    assert len(disc["forms"]) == 2
    assert len(disc["reports"]) == 1
    assert len(disc["macros"]) == 0
    assert len(disc["modules"]) == 0
    assert disc["statistics"]["tables"] == 0
    assert disc["statistics"]["queries"] == 0
    assert disc["statistics"]["forms"] == 2
    assert disc["statistics"]["reports"] == 1
    assert disc["statistics"]["macros"] == 0
    assert disc["statistics"]["vba_modules"] == 0

    # 2. Job Status API
    jresp = await client.get(f"/api/jobs/{job_id}")
    stats = jresp.json()["statistics"]
    assert stats["tables"] == 0
    assert stats["queries"] == 0
    assert stats["forms"] == 2
    assert stats["reports"] == 1
    assert stats["macros"] == 0
    assert stats["vba_modules"] == 0
    assert stats["table_names"] == []
    assert len(stats["form_names"]) == 2
    assert len(stats["report_names"]) == 1
    assert stats["macro_names"] == []
    assert stats["module_names"] == []

    # 3. BRD Facts
    async for session in get_db_session():
        facts = await extract_project_facts(job_id, session)
        assert facts["has_frontend_target"] is True
        assert facts["has_database_target"] is False
        assert facts["has_backend_target"] is False
        assert len(facts["tables"]) == 0
        assert len(facts["queries"]) == 0
        assert len(facts["relationships"]) == 0
        assert len(facts["forms"]) == 2
        assert len(facts["reports"]) == 1
        assert len(facts["macros"]) == 0
        assert len(facts["vba_modules"]) == 0
        break


# =============================================================================
# 3. Backend Only
# =============================================================================
@pytest.mark.asyncio
async def test_scope_backend_only(client, tmp_path: Path):
    scope = {"backend": True, "frontend": False, "database": False}
    job_id = await _create_test_job(scope, tmp_path)

    # 1. Discovery API
    resp = await client.get(f"/api/jobs/{job_id}/discovery")
    disc = resp.json()
    assert len(disc["tables"]) == 0
    assert len(disc["queries"]) == 0
    assert len(disc["relationships"]) == 0
    assert len(disc["forms"]) == 0
    assert len(disc["reports"]) == 0
    assert len(disc["macros"]) == 1
    assert len(disc["modules"]) == 1
    assert disc["statistics"]["tables"] == 0
    assert disc["statistics"]["forms"] == 0
    assert disc["statistics"]["macros"] == 1
    assert disc["statistics"]["vba_modules"] == 1

    # 2. Job Status API
    jresp = await client.get(f"/api/jobs/{job_id}")
    stats = jresp.json()["statistics"]
    assert stats["tables"] == 0
    assert stats["forms"] == 0
    assert stats["macros"] == 1
    assert stats["vba_modules"] == 1

    # 3. BRD Facts
    async for session in get_db_session():
        facts = await extract_project_facts(job_id, session)
        assert facts["has_backend_target"] is True
        assert facts["has_database_target"] is False
        assert facts["has_frontend_target"] is False
        assert len(facts["tables"]) == 0
        assert len(facts["forms"]) == 0
        assert len(facts["macros"]) == 1
        assert len(facts["vba_modules"]) == 1
        break


# =============================================================================
# 4. Frontend + Backend
# =============================================================================
@pytest.mark.asyncio
async def test_scope_frontend_and_backend(client, tmp_path: Path):
    scope = {"frontend": True, "backend": True, "database": False}
    job_id = await _create_test_job(scope, tmp_path)

    # 1. Discovery API
    resp = await client.get(f"/api/jobs/{job_id}/discovery")
    disc = resp.json()
    assert len(disc["tables"]) == 0
    assert len(disc["queries"]) == 0
    assert len(disc["relationships"]) == 0
    assert len(disc["forms"]) == 2
    assert len(disc["reports"]) == 1
    assert len(disc["macros"]) == 1
    assert len(disc["modules"]) == 1
    assert disc["statistics"]["tables"] == 0
    assert disc["statistics"]["queries"] == 0
    assert disc["statistics"]["forms"] == 2
    assert disc["statistics"]["reports"] == 1
    assert disc["statistics"]["macros"] == 1
    assert disc["statistics"]["vba_modules"] == 1

    # 2. Job Status API
    jresp = await client.get(f"/api/jobs/{job_id}")
    stats = jresp.json()["statistics"]
    assert stats["tables"] == 0
    assert stats["forms"] == 2
    assert stats["reports"] == 1
    assert stats["macros"] == 1
    assert stats["vba_modules"] == 1

    # 3. BRD Facts
    async for session in get_db_session():
        facts = await extract_project_facts(job_id, session)
        assert facts["has_frontend_target"] is True
        assert facts["has_backend_target"] is True
        assert facts["has_database_target"] is False
        assert len(facts["tables"]) == 0
        assert len(facts["relationships"]) == 0
        assert len(facts["forms"]) == 2
        assert len(facts["reports"]) == 1
        assert len(facts["macros"]) == 1
        assert len(facts["vba_modules"]) == 1
        break


# =============================================================================
# 5. Frontend + Database
# =============================================================================
@pytest.mark.asyncio
async def test_scope_frontend_and_database(client, tmp_path: Path):
    scope = {"frontend": True, "database": True, "backend": False}
    job_id = await _create_test_job(scope, tmp_path)

    # 1. Discovery API
    resp = await client.get(f"/api/jobs/{job_id}/discovery")
    disc = resp.json()
    assert len(disc["tables"]) == 2
    assert len(disc["queries"]) == 1
    assert len(disc["relationships"]) == 1
    assert len(disc["forms"]) == 2
    assert len(disc["reports"]) == 1
    assert len(disc["macros"]) == 0
    assert len(disc["modules"]) == 0
    assert disc["statistics"]["tables"] == 2
    assert disc["statistics"]["queries"] == 1
    assert disc["statistics"]["forms"] == 2
    assert disc["statistics"]["reports"] == 1
    assert disc["statistics"]["macros"] == 0
    assert disc["statistics"]["vba_modules"] == 0

    # 2. Job Status API
    jresp = await client.get(f"/api/jobs/{job_id}")
    stats = jresp.json()["statistics"]
    assert stats["tables"] == 2
    assert stats["queries"] == 1
    assert stats["forms"] == 2
    assert stats["reports"] == 1
    assert stats["macros"] == 0
    assert stats["vba_modules"] == 0
    assert stats["macro_names"] == []
    assert stats["module_names"] == []

    # 3. BRD Facts
    async for session in get_db_session():
        facts = await extract_project_facts(job_id, session)
        assert facts["has_frontend_target"] is True
        assert facts["has_database_target"] is True
        assert facts["has_backend_target"] is False
        assert len(facts["tables"]) == 2
        assert len(facts["queries"]) == 1
        assert len(facts["relationships"]) == 1
        assert len(facts["forms"]) == 2
        assert len(facts["reports"]) == 1
        assert len(facts["macros"]) == 0
        assert len(facts["vba_modules"]) == 0
        break


# =============================================================================
# 6. Backend + Database
# =============================================================================
@pytest.mark.asyncio
async def test_scope_backend_and_database(client, tmp_path: Path):
    scope = {"backend": True, "database": True, "frontend": False}
    job_id = await _create_test_job(scope, tmp_path)

    # 1. Discovery API
    resp = await client.get(f"/api/jobs/{job_id}/discovery")
    disc = resp.json()
    assert len(disc["tables"]) == 2
    assert len(disc["queries"]) == 1
    assert len(disc["relationships"]) == 1
    assert len(disc["forms"]) == 0
    assert len(disc["reports"]) == 0
    assert len(disc["macros"]) == 1
    assert len(disc["modules"]) == 1
    assert disc["statistics"]["tables"] == 2
    assert disc["statistics"]["queries"] == 1
    assert disc["statistics"]["forms"] == 0
    assert disc["statistics"]["reports"] == 0
    assert disc["statistics"]["macros"] == 1
    assert disc["statistics"]["vba_modules"] == 1

    # 2. Job Status API
    jresp = await client.get(f"/api/jobs/{job_id}")
    stats = jresp.json()["statistics"]
    assert stats["tables"] == 2
    assert stats["queries"] == 1
    assert stats["forms"] == 0
    assert stats["reports"] == 0
    assert stats["macros"] == 1
    assert stats["vba_modules"] == 1

    # 3. BRD Facts
    async for session in get_db_session():
        facts = await extract_project_facts(job_id, session)
        assert facts["has_backend_target"] is True
        assert facts["has_database_target"] is True
        assert facts["has_frontend_target"] is False
        assert len(facts["tables"]) == 2
        assert len(facts["queries"]) == 1
        assert len(facts["relationships"]) == 1
        assert len(facts["forms"]) == 0
        assert len(facts["reports"]) == 0
        assert len(facts["macros"]) == 1
        assert len(facts["vba_modules"]) == 1
        break


# =============================================================================
# 7. Frontend + Backend + Database
# =============================================================================
@pytest.mark.asyncio
async def test_scope_all_three(client, tmp_path: Path):
    scope = {"frontend": True, "backend": True, "database": True}
    job_id = await _create_test_job(scope, tmp_path)

    # 1. Discovery API
    resp = await client.get(f"/api/jobs/{job_id}/discovery")
    disc = resp.json()
    assert len(disc["tables"]) == 2
    assert len(disc["queries"]) == 1
    assert len(disc["relationships"]) == 1
    assert len(disc["forms"]) == 2
    assert len(disc["reports"]) == 1
    assert len(disc["macros"]) == 1
    assert len(disc["modules"]) == 1
    assert disc["statistics"]["tables"] == 2
    assert disc["statistics"]["queries"] == 1
    assert disc["statistics"]["forms"] == 2
    assert disc["statistics"]["reports"] == 1
    assert disc["statistics"]["macros"] == 1
    assert disc["statistics"]["vba_modules"] == 1

    # 2. Job Status API
    jresp = await client.get(f"/api/jobs/{job_id}")
    stats = jresp.json()["statistics"]
    assert stats["tables"] == 2
    assert stats["queries"] == 1
    assert stats["forms"] == 2
    assert stats["reports"] == 1
    assert stats["macros"] == 1
    assert stats["vba_modules"] == 1

    # 3. BRD Facts
    async for session in get_db_session():
        facts = await extract_project_facts(job_id, session)
        assert facts["has_frontend_target"] is True
        assert facts["has_backend_target"] is True
        assert facts["has_database_target"] is True
        assert len(facts["tables"]) == 2
        assert len(facts["queries"]) == 1
        assert len(facts["relationships"]) == 1
        assert len(facts["forms"]) == 2
        assert len(facts["reports"]) == 1
        assert len(facts["macros"]) == 1
        assert len(facts["vba_modules"]) == 1
        break


# =============================================================================
# 8. Regression Test: Pipeline update_state Enclosing Scope Lifetime
# =============================================================================
@pytest.mark.asyncio
async def test_regression_pipeline_early_update_state_enclosing_scope(client, tmp_path: Path):
    """Regression test ensuring update_state in _run_conversion_pipeline_locked can access
    migration_scope without raising:
    'cannot access free variable migration_scope where it is not associated with a value in enclosing scope'.
    """
    from unittest.mock import patch, MagicMock
    from converter.app.api.main import _run_conversion_pipeline_locked
    from converter.app.ir.models import ApplicationIR

    scope = {"frontend": True, "database": True, "backend": False}
    job_id = f"reg_{uuid.uuid4().hex[:8]}"
    workdir = tmp_path / job_id
    workdir.mkdir(parents=True, exist_ok=True)
    fake_db_file = workdir / "app.accdb"
    fake_db_file.write_text("fake db", encoding="utf-8")

    async for session in get_db_session():
        job = JobModel(
            id=job_id,
            user_id="test_user_id",
            state=JobState.UPLOADED,
            source_file=str(fake_db_file),
            source_file_size=1024,
            migration_scope=scope,
        )
        session.add(job)
        await session.commit()

        mock_ir = MagicMock()
        mock_ir.application_name = "TestApp"
        mock_ir.model_dump.return_value = SAMPLE_IR
        mock_ir.tables = []
        mock_ir.queries = []
        mock_ir.forms = []
        mock_ir.warnings = []

        with patch("converter.app.api.main.run_extraction", return_value=SAMPLE_EXTRACTION), \
             patch("converter.app.api.main.build_ir", return_value=mock_ir), \
             patch("converter.app.api.main.build_dependency_graph") as mock_graph, \
             patch("converter.app.api.main.analyze_supportability", return_value=[]), \
             patch("converter.app.api.main.SupportabilityEngine") as mock_eng, \
             patch("converter.app.api.main.summarize_functionalities", return_value={}):

            mock_g = MagicMock()
            mock_g.nodes = {}
            mock_g._adjacency = {}
            mock_g.find_cycles.return_value = []
            mock_graph.return_value = mock_g

            mock_e = MagicMock()
            mock_e.calculate_coverage.return_value = {}
            mock_eng.return_value = mock_e

            # Execute pipeline — MUST NOT raise free variable error during early update_state calls
            await _run_conversion_pipeline_locked(job_id, session)

        # Check job completed successfully
        updated_job = await session.get(JobModel, job_id)
        assert updated_job.state in (JobState.COMPLETED, JobState.GENERATING_FRONTEND, JobState.FAILED)
        assert updated_job.error is None
        break

    # Verify discovery endpoint succeeds and filters by the selected scope
    resp = await client.get(f"/api/jobs/{job_id}/discovery")
    assert resp.status_code == 200
    data = resp.json()
    assert data["statistics"]["tables"] == 2
    assert data["statistics"]["queries"] == 1
    assert data["statistics"]["forms"] == 2
    assert data["statistics"]["reports"] == 1
    # Backend was not selected in scope
    assert data["statistics"]["macros"] == 0
    assert data["statistics"]["vba_modules"] == 0


# =============================================================================
# 9. Dedicated Regression Test: Frontend + DB Scope Filtering & BRD Generation
# =============================================================================
@pytest.mark.asyncio
async def test_regression_frontend_and_database_brd_and_discovery(client, tmp_path: Path):
    """Specific regression test for the user reported issue:
    Frontend + DB selected:
    - Discovery must show Forms, Reports, Tables, and Queries.
    - Discovery must exclude Macros and Modules (count=0, empty arrays).
    - Summary statistics must match returned object collections.
    - Generated BRD must contain Forms, Reports, Tables, Queries.
    - Generated BRD must exclude VBA automation / macros / backend deliverables.
    """
    from BRD.services.template_renderer import render_brd_template
    from BRD.services.static_analyzer import compute_static_metrics

    scope = {"frontend": True, "database": True, "backend": False}
    job_id = await _create_test_job(scope, tmp_path)

    # 1. Discovery Verification
    resp = await client.get(f"/api/jobs/{job_id}/discovery")
    assert resp.status_code == 200
    disc = resp.json()

    # Tables and Queries must be present
    assert len(disc["tables"]) == 2
    assert [t["name"] for t in disc["tables"]] == ["Employees", "Departments"]
    assert len(disc["queries"]) == 1
    assert disc["queries"][0]["name"] == "qryActiveEmployees"
    assert len(disc["relationships"]) == 1

    # Forms and Reports must be present
    assert len(disc["forms"]) == 2
    assert [f["name"] for f in disc["forms"]] == ["frmEmployeeEntry", "frmDashboard"]
    assert len(disc["reports"]) == 1
    assert disc["reports"][0]["name"] == "rptPayrollSummary"

    # Macros and Modules MUST BE EXCLUDED
    assert len(disc["macros"]) == 0
    assert len(disc["modules"]) == 0

    # Summary statistics must match exactly
    assert disc["statistics"]["tables"] == 2
    assert disc["statistics"]["queries"] == 1
    assert disc["statistics"]["forms"] == 2
    assert disc["statistics"]["reports"] == 1
    assert disc["statistics"]["macros"] == 0
    assert disc["statistics"]["vba_modules"] == 0

    # 2. BRD Facts & Rendered Template Verification
    async for session in get_db_session():
        facts = await extract_project_facts(job_id, session)
        assert facts["has_frontend_target"] is True
        assert facts["has_database_target"] is True
        assert facts["has_backend_target"] is False

        assert len(facts["tables"]) == 2
        assert len(facts["queries"]) == 1
        assert len(facts["forms"]) == 2
        assert len(facts["reports"]) == 1
        assert len(facts["macros"]) == 0
        assert len(facts["vba_modules"]) == 0

        metrics = compute_static_metrics(facts)
        html = render_brd_template(facts, metrics, narratives={})

        # DB deliverables present
        assert "Table Inventory" in html or "Core Business Tables" in html
        assert "Query Requirements" in html
        assert "Employees" in html

        # Frontend deliverables present
        assert "Individual Form Inventory" in html or "User Interface Screen Inventory" in html
        assert "frmEmployeeEntry" in html
        assert "rptPayrollSummary" in html

        # Backend deliverables excluded
        assert "Backend Module &amp; Automation Inventory" not in html
        assert "Backend Module & Automation Inventory" not in html
        assert "Backend target not selected for this migration" in html
        break


# =============================================================================
# 10. Scope Rerun & Switching Isolation
# =============================================================================
@pytest.mark.asyncio
async def test_scope_rerun_isolation(client, tmp_path: Path):
    """Ensure running with a different scope does not reuse or leak stale filtered results."""
    # First job: All 3 targets
    job1_id = await _create_test_job({"frontend": True, "backend": True, "database": True}, tmp_path)
    resp1 = await client.get(f"/api/jobs/{job1_id}/discovery")
    disc1 = resp1.json()
    assert disc1["statistics"]["tables"] == 2
    assert disc1["statistics"]["queries"] == 1
    assert disc1["statistics"]["forms"] == 2
    assert disc1["statistics"]["reports"] == 1
    assert disc1["statistics"]["macros"] == 1
    assert disc1["statistics"]["vba_modules"] == 1

    # Second job: Frontend only
    job2_id = await _create_test_job({"frontend": True, "backend": False, "database": False}, tmp_path)
    resp2 = await client.get(f"/api/jobs/{job2_id}/discovery")
    disc2 = resp2.json()
    assert disc2["statistics"]["tables"] == 0
    assert disc2["statistics"]["queries"] == 0
    assert disc2["statistics"]["forms"] == 2
    assert disc2["statistics"]["reports"] == 1
    assert disc2["statistics"]["macros"] == 0
    assert disc2["statistics"]["vba_modules"] == 0

    # Ensure job 1 output remains unaffected
    resp1_check = await client.get(f"/api/jobs/{job1_id}/discovery")
    assert resp1_check.json()["statistics"]["tables"] == 2


# =============================================================================
# 11. Empty Category Handling (e.g. HR 100 Tables accdr with 0 forms/reports)
# =============================================================================
@pytest.mark.asyncio
async def test_empty_category_handling(client, tmp_path: Path):
    """Verify that when the source file genuinely has 0 forms/reports/queries/macros/modules,
    accurate 0 counts are returned without fabrication or error.
    """
    job_id = f"empty_{uuid.uuid4().hex[:8]}"
    workdir = tmp_path / job_id
    workdir.mkdir(parents=True, exist_ok=True)
    fake_db = workdir / "HR_100_Tables.accdr"
    fake_db.write_text("fake db", encoding="utf-8")

    extraction_empty = {
        "tables": [{"name": f"Table_{i}", "columns": [{"name": "ID", "access_type": "Long Integer"}]} for i in range(100)],
        "queries": [],
        "forms": [],
        "reports": [],
        "macros": [],
        "modules": [],
        "relationships": [],
    }

    ir_empty = {
        "application_name": "HRApp",
        "tables": [{"name": f"Table_{i}", "columns": []} for i in range(100)],
        "queries": [],
        "forms": [],
        "reports": [],
        "macros": [],
        "modules": [],
        "relationships": [],
    }

    async for session in get_db_session():
        job = JobModel(
            id=job_id,
            user_id="test_user_id",
            state=JobState.COMPLETED,
            source_file=str(fake_db),
            source_file_size=5000000,
            project_name="HRApp",
            tables_count=100,
            queries_count=0,
            forms_count=0,
            reports_count=0,
            macros_count=0,
            vba_modules_count=0,
            migration_scope={"frontend": True, "database": True, "backend": False},
        )
        session.add(job)
        await session.commit()

        session.add(ExtractionDataModel(job_id=job_id, data=extraction_empty))
        session.add(IRDataModel(job_id=job_id, data=ir_empty, application_name="HRApp"))
        await session.commit()
        break

    resp = await client.get(f"/api/jobs/{job_id}/discovery")
    assert resp.status_code == 200
    disc = resp.json()
    assert disc["statistics"]["tables"] == 100
    assert disc["statistics"]["queries"] == 0
    assert disc["statistics"]["forms"] == 0
    assert disc["statistics"]["reports"] == 0
    assert disc["statistics"]["macros"] == 0
    assert disc["statistics"]["vba_modules"] == 0
    assert len(disc["tables"]) == 100
    assert len(disc["forms"]) == 0
    assert len(disc["reports"]) == 0


# =============================================================================
# 12. DB-Only with 100 Tables and 101 Relationships (HR accdr regression)
# =============================================================================
@pytest.mark.asyncio
async def test_db_only_discovery_with_100_tables_and_relationships(client, tmp_path: Path):
    """Verify that a DB-only job with 100 tables and 101 relationships returns nonzero,
    exact counts across Discovery and Job Status endpoints, and BRD facts strictly
    include database entities while excluding unselected frontend/backend objects.
    """
    job_id = f"hr100_{uuid.uuid4().hex[:8]}"
    workdir = tmp_path / job_id
    workdir.mkdir(parents=True, exist_ok=True)
    fake_db = workdir / "HR_100_Tables.accdr"
    fake_db.write_text("fake db", encoding="utf-8")

    tables_100 = [
        {
            "name": f"Table_{i}",
            "columns": [
                {"name": f"Table_{i}_id", "access_type": "Long Integer", "is_pk": True},
                {"name": f"Val_{i}", "access_type": "Short Text"},
            ],
        }
        for i in range(100)
    ]
    relationships_101 = [
        {
            "name": f"FK_Table_{i}_Table_{(i+1)%100}",
            "parent_table": f"Table_{i % 100}",
            "child_table": f"Table_{(i + 1) % 100}",
            "parent_columns": [f"Table_{i % 100}_id"],
            "child_columns": [f"Table_{i % 100}_id"],
        }
        for i in range(101)
    ]

    extraction_data = {
        "tables": tables_100,
        "queries": [],
        "forms": [{"name": "frmHR"}],
        "reports": [{"name": "rptHR"}],
        "macros": [{"name": "mcrHR"}],
        "modules": [{"name": "modHR"}],
        "relationships": relationships_101,
    }

    ir_data = {
        "application_name": "HR100App",
        "tables": tables_100,
        "queries": [],
        "forms": [{"name": "frmHR"}],
        "reports": [{"name": "rptHR"}],
        "macros": [{"name": "mcrHR"}],
        "modules": [{"name": "modHR"}],
        "relationships": relationships_101,
    }

    async for session in get_db_session():
        job = JobModel(
            id=job_id,
            user_id="test_user_id",
            state=JobState.COMPLETED,
            source_file=str(fake_db),
            source_file_size=3400000,
            project_name="HR100App",
            tables_count=100,
            queries_count=0,
            forms_count=1,
            reports_count=1,
            macros_count=1,
            vba_modules_count=1,
            migration_scope={"frontend": False, "database": True, "backend": False},
        )
        session.add(job)
        await session.commit()

        session.add(ExtractionDataModel(job_id=job_id, data=extraction_data))
        session.add(IRDataModel(job_id=job_id, data=ir_data, application_name="HR100App"))
        await session.commit()
        break

    # 1. Discovery Endpoint
    resp = await client.get(f"/api/jobs/{job_id}/discovery")
    assert resp.status_code == 200
    disc = resp.json()
    assert disc["statistics"]["tables"] == 100
    assert disc["statistics"]["queries"] == 0
    assert disc["statistics"]["forms"] == 0
    assert disc["statistics"]["reports"] == 0
    assert disc["statistics"]["macros"] == 0
    assert disc["statistics"]["vba_modules"] == 0
    assert len(disc["tables"]) == 100
    assert len(disc["relationships"]) == 101
    assert len(disc["forms"]) == 0
    assert len(disc["reports"]) == 0
    assert len(disc["macros"]) == 0
    assert len(disc["modules"]) == 0

    # 2. Job Status Endpoint
    resp_job = await client.get(f"/api/jobs/{job_id}")
    assert resp_job.status_code == 200
    job_payload = resp_job.json()
    assert job_payload["statistics"]["tables"] == 100
    assert len(job_payload["statistics"]["table_names"]) == 100
    assert job_payload["statistics"]["forms"] == 0
    assert len(job_payload["statistics"]["form_names"]) == 0

    # 3. BRD Facts Extraction
    async for session in get_db_session():
        facts = await extract_project_facts(job_id, session)
        break
    assert facts["output_targets"] == ["database"]
    assert facts["has_database_target"] is True
    assert facts["has_frontend_target"] is False
    assert facts["has_backend_target"] is False
    assert len(facts["tables"]) == 100
    assert len(facts["relationships"]) == 101
    assert len(facts["forms"]) == 0
    assert len(facts["reports"]) == 0
    assert len(facts["macros"]) == 0
    assert len(facts["vba_modules"]) == 0


# =============================================================================
# 13. Sequential Jobs: 100 Tables Followed by Zero-Tables Job (No Stale Leak)
# =============================================================================
@pytest.mark.asyncio
async def test_previous_100_tables_job_followed_by_zero_tables_job(client, tmp_path: Path):
    """Verify that a job with 0 database objects following a job with 100 tables
    does not leak or inherit the older job's tables or relationships.
    """
    job1_id = f"job1_{uuid.uuid4().hex[:8]}"
    job2_id = f"job2_{uuid.uuid4().hex[:8]}"

    tables_100 = [{"name": f"Tbl_{i}", "columns": []} for i in range(100)]
    rels_101 = [{"name": f"Rel_{i}", "parent_table": f"Tbl_{i}", "child_table": f"Tbl_{(i+1)%100}"} for i in range(101)]

    async for session in get_db_session():
        # Job 1: 100 tables
        j1 = JobModel(
            id=job1_id,
            user_id="test_user_id",
            state=JobState.COMPLETED,
            project_name="Job1",
            tables_count=100,
            queries_count=0,
            migration_scope={"frontend": False, "database": True, "backend": False},
        )
        session.add(j1)
        session.add(ExtractionDataModel(job_id=job1_id, data={"tables": tables_100, "queries": [], "relationships": rels_101}))
        session.add(IRDataModel(job_id=job1_id, data={"tables": tables_100, "queries": [], "relationships": rels_101}, application_name="Job1"))

        # Job 2: 0 tables (empty database)
        j2 = JobModel(
            id=job2_id,
            user_id="test_user_id",
            state=JobState.COMPLETED,
            project_name="Job2",
            tables_count=0,
            queries_count=0,
            migration_scope={"frontend": False, "database": True, "backend": False},
        )
        session.add(j2)
        session.add(ExtractionDataModel(job_id=job2_id, data={"tables": [], "queries": [], "relationships": []}))
        session.add(IRDataModel(job_id=job2_id, data={"tables": [], "queries": [], "relationships": []}, application_name="Job2"))

        await session.commit()
        break

    # Check Job 2 discovery
    resp2 = await client.get(f"/api/jobs/{job2_id}/discovery")
    assert resp2.status_code == 200
    d2 = resp2.json()
    assert d2["statistics"]["tables"] == 0
    assert d2["statistics"]["queries"] == 0
    assert len(d2["tables"]) == 0
    assert len(d2["relationships"]) == 0

    # Check Job 1 still has its 100 tables
    resp1 = await client.get(f"/api/jobs/{job1_id}/discovery")
    assert resp1.status_code == 200
    d1 = resp1.json()
    assert d1["statistics"]["tables"] == 100
    assert len(d1["tables"]) == 100
    assert len(d1["relationships"]) == 101



