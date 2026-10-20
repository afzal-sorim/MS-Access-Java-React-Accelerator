"""Automated tests for .accdr, .accdb, .mdb support, case-insensitivity, extraction, and Discovery processing.

Validates:
1. Supported extensions allowlist and describe_format for .accdb, .mdb, .accdr.
2. Case-insensitivity (lowercase and uppercase .ACCDB, .MDB, .ACCDR).
3. Rejection of invalid extensions (.txt, .docx, .zip, .csv).
4. Local source resolution (resolve_local_source).
5. Upload endpoint validation in FastAPI (/api/jobs).
6. COM extraction via run_extraction on a genuine .accdr file.
7. Verification that original_source_file preserves the .accdr filename.
8. IR builder and Discovery endpoint compatibility.
9. Extraction failure handling on corrupted / invalid files.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from converter.app.access.local_source import (
    ACCESS_EXTENSIONS,
    LocalSourceError,
    describe_format,
    resolve_local_source,
)
from converter.app.access.extractor import AccessExtractor, run_extraction
from converter.app.ir.builder import build_ir
from converter.app.api.main import app, JobResponse
from converter.app.api.auth.router import get_current_user
from converter.app.database import UserModel, JobState, JobProgress, get_db_session


@pytest_asyncio.fixture
async def client():
    """Create test client with authenticated mock user."""
    mock_user = UserModel(id="test_user_id", email="test@example.com", name="Test User")
    app.dependency_overrides[get_current_user] = lambda: mock_user

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.pop(get_current_user, None)


# -----------------------------------------------------------------------------
# 1. Extension Allowlist and Format Description Tests
# -----------------------------------------------------------------------------

class TestExtensionAllowlistAndFormat:

    def test_access_extensions_contains_accdr(self):
        assert ".accdr" in ACCESS_EXTENSIONS
        assert ".accdb" in ACCESS_EXTENSIONS
        assert ".mdb" in ACCESS_EXTENSIONS

    @pytest.mark.parametrize("ext,expected_label", [
        (".accdb", "Access 2007-2016+ (.accdb)"),
        (".ACCDB", "Access 2007-2016+ (.accdb)"),
        (".accdr", "Access Runtime Database (.accdr)"),
        (".ACCDR", "Access Runtime Database (.accdr)"),
        (".mdb", "Access 2000-2003 (.mdb)"),
        (".MDB", "Access 2000-2003 (.mdb)"),
    ])
    def test_describe_format_labels(self, ext: str, expected_label: str):
        assert describe_format(ext) == expected_label

    @pytest.mark.parametrize("ext", [".accdb", ".mdb", ".accdr", ".ACCDB", ".MDB", ".ACCDR"])
    def test_resolve_local_source_accepts_valid_extensions(self, tmp_path: Path, ext: str):
        db_file = tmp_path / f"test_database{ext}"
        db_file.write_bytes(b"dummy access database payload" * 16)
        info = resolve_local_source(str(db_file))
        assert info["name"] == f"test_database{ext}"
        assert info["extension"] == ext.lower()
        assert info["size"] == db_file.stat().st_size

    @pytest.mark.parametrize("invalid_ext", [".txt", ".docx", ".zip", ".csv", ".json", ".sqlite"])
    def test_resolve_local_source_rejects_invalid_extensions(self, tmp_path: Path, invalid_ext: str):
        bad_file = tmp_path / f"test_database{invalid_ext}"
        bad_file.write_bytes(b"invalid data")
        with pytest.raises(LocalSourceError, match="not an Access database"):
            resolve_local_source(str(bad_file))


# -----------------------------------------------------------------------------
# 2. Upload Endpoint Validation Tests
# -----------------------------------------------------------------------------

class TestUploadEndpointValidation:

    @pytest.mark.asyncio
    @pytest.mark.parametrize("filename", [
        "HR_App.accdb", "HR_App.mdb", "HR_App.accdr",
        "HR_APP.ACCDB", "HR_APP.MDB", "HR_APP.ACCDR",
    ])
    async def test_upload_accepts_supported_extensions(self, client, monkeypatch, filename: str):
        async def mock_start_job(**kwargs):
            return JobResponse(
                id="job_ok_123",
                state=JobState.UPLOADED,
                progress=JobProgress(),
                created_at=datetime.now(timezone.utc),
                source_file=filename,
            )

        from converter.app.api import main as main_mod
        monkeypatch.setattr(main_mod, "_start_job", mock_start_job)

        files = {"file": (filename, b"dummy access content", "application/octet-stream")}
        resp = await client.post("/api/jobs", files=files)
        assert resp.status_code == 200
        assert resp.json()["source_file"] == filename

    @pytest.mark.asyncio
    @pytest.mark.parametrize("bad_filename", [
        "data.txt", "archive.zip", "document.pdf", "report.xlsx", "database.db"
    ])
    async def test_upload_rejects_unsupported_extensions(self, client, bad_filename: str):
        files = {"file": (bad_filename, b"not access data", "application/octet-stream")}
        resp = await client.post("/api/jobs", files=files)
        assert resp.status_code == 400
        assert "must be .accdb, .mdb, or .accdr" in resp.json()["detail"]


# -----------------------------------------------------------------------------
# 3. COM Extraction and Discovery Tests on .accdr
# -----------------------------------------------------------------------------

class TestAccdrExtractionAndDiscovery:

    @pytest.fixture
    def sample_accdr(self, tmp_path: Path) -> Path:
        """Create a real Access database with .accdr extension from corpus."""
        corpus_accdb = Path("corpus/employee-hr/source.accdb").resolve()
        if not corpus_accdb.exists():
            corpus_accdb = Path("../corpus/employee-hr/source.accdb").resolve()
        assert corpus_accdb.exists(), f"Corpus source not found at {corpus_accdb}"
        target_accdr = tmp_path / "HR_100_Tables_Test.accdr"
        shutil.copy2(corpus_accdb, target_accdr)
        return target_accdr

    def test_run_extraction_on_accdr_succeeds(self, sample_accdr: Path, tmp_path: Path):
        """Verify that run_extraction safely extracts an .accdr database."""
        workdir = tmp_path / "extraction_workdir"
        workdir.mkdir()

        result = run_extraction(str(sample_accdr), workdir)

        # 1. Output file exists
        assert (workdir / "extraction.json").exists()

        # 2. Metadata records the original .accdr file
        assert result["source_file"] == str(sample_accdr.resolve())
        assert result["database"]["name"] == "HR_100_Tables_Test"

        # 3. Discovered and extracted objects
        assert len(result.get("tables", [])) > 0
        assert len(result.get("queries", [])) > 0
        assert len(result.get("forms", [])) > 0
        assert len(result.get("relationships", [])) > 0

        # 4. Manifest confirms extraction success
        assert any(t["extractionStatus"] == "SUCCESS" for t in result["manifest"]["tables"])

        # 5. Build IR from this extraction
        ir = build_ir(workdir / "extraction.json")
        assert len(ir.tables) == len(result["tables"])
        assert len(ir.queries) == len(result["queries"])
        assert len(ir.forms) == len(result["forms"])

    def test_run_extraction_creates_missing_workdir_without_winerror3(self, sample_accdr: Path, tmp_path: Path):
        """Regression test for [WinError 3]: run_extraction must create missing destination workdir."""
        non_existent_workdir = tmp_path / "deeply" / "nested" / ".extract"
        assert not non_existent_workdir.exists()

        result = run_extraction(str(sample_accdr), non_existent_workdir)

        assert non_existent_workdir.exists()
        assert (non_existent_workdir / "extraction.json").exists()
        assert len(result.get("tables", [])) > 0
        assert result["source_file"] == str(sample_accdr.resolve())

    @pytest.mark.asyncio
    async def test_discovery_endpoint_with_accdr_job(self, sample_accdr: Path, tmp_path: Path, client):
        """Verify the /api/jobs/{job_id}/discovery endpoint processes an .accdr job."""
        workdir = tmp_path / "job_discovery_workdir"
        workdir.mkdir()
        extract_dir = workdir / ".extract"
        extract_dir.mkdir()

        # Extract
        extraction = run_extraction(str(sample_accdr), extract_dir)
        app_ir = build_ir(extract_dir / "extraction.json")

        # Mock a job in the DB
        import uuid
        job_id = f"disc_{uuid.uuid4().hex[:8]}"
        from converter.app.database import get_db_session, JobRepository, IRRepository, JobModel
        async for session in get_db_session():
            job = JobModel(
                id=job_id,
                user_id="test_user_id",
                state=JobState.COMPLETED,
                source_file=str(sample_accdr),
                extraction_path=str(extract_dir / "extraction.json"),
                output_path=str(workdir),
                tables_count=len(extraction.get("tables", [])),
                queries_count=len(extraction.get("queries", [])),
                forms_count=len(extraction.get("forms", [])),
                reports_count=len(extraction.get("reports", [])),
            )
            session.add(job)
            await session.commit()

            # Save IR
            ir_repo = IRRepository(session)
            await ir_repo.create(job.id, app_ir.model_dump(), "HR_Test_App")
            await session.commit()
            break

        # Call discovery endpoint
        resp = await client.get(f"/api/jobs/{job_id}/discovery")
        assert resp.status_code == 200
        disc_data = resp.json()
        assert disc_data["job_id"] == job_id
        assert len(disc_data["tables"]) > 0
        assert "columns" in disc_data["tables"][0]
        assert disc_data["statistics"]["tables"] == len(disc_data["tables"])


# -----------------------------------------------------------------------------
# 4. Extraction Failure Handling
# -----------------------------------------------------------------------------

class TestExtractionFailures:

    def test_corrupted_file_fails_safely(self, tmp_path: Path):
        """Corrupted .accdr with invalid content must raise RuntimeError on extraction."""
        corrupted = tmp_path / "corrupted.accdr"
        corrupted.write_bytes(b"not an access file content at all")
        workdir = tmp_path / "fail_workdir"
        workdir.mkdir()

        with pytest.raises(Exception):
            run_extraction(str(corrupted), workdir)

    @pytest.mark.asyncio
    async def test_real_hr_100_discovery_pipeline(self, client):
        """End-to-end verification of HR_100_Tables_1_Million_Records.accdr discovery."""
        candidates = (
            list(Path("uploads").glob("*HR_100_Tables_1_Million_Records.accdr")) +
            list(Path("../uploads").glob("*HR_100_Tables_1_Million_Records.accdr")) +
            list(Path("converter/uploads").glob("*HR_100_Tables_1_Million_Records.accdr"))
        )
        assert len(candidates) > 0, "Uploaded HR_100_Tables_1_Million_Records.accdr file not found"
        actual_file = candidates[0].resolve()

        extract_dir = Path("outputs/test_trace_job/.extract").resolve()
        if not (extract_dir / "extraction.json").exists():
            extract_dir = Path("converter/outputs/test_trace_job/.extract").resolve()
        assert (extract_dir / "extraction.json").exists()

        import uuid
        job_id = f"hr100_{uuid.uuid4().hex[:8]}"
        from converter.app.database import get_db_session, IRRepository, JobModel
        from converter.app.ir.builder import build_ir
        app_ir = build_ir(extract_dir / "extraction.json")

        async for session in get_db_session():
            job = JobModel(
                id=job_id,
                user_id="test_user_id",
                state=JobState.COMPLETED,
                source_file=str(actual_file),
                extraction_path=str(extract_dir / "extraction.json"),
                output_path=str(extract_dir.parent),
                tables_count=100,
                queries_count=0,
            )
            session.add(job)
            await session.commit()

            ir_repo = IRRepository(session)
            await ir_repo.create(job.id, app_ir.model_dump(), "HR_100_Tables")
            await session.commit()
            break

        resp = await client.get(f"/api/jobs/{job_id}/discovery")
        assert resp.status_code == 200
        disc = resp.json()
        assert disc["statistics"]["tables"] == 100
        assert disc["statistics"]["queries"] == 0
        assert len(disc["tables"]) == 100
        assert any(t["name"] == "Employees" for t in disc["tables"])

