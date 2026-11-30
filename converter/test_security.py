"""Unit tests for converter.app.api.security (uploads, auth/RBAC, rate limit, CORS)."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from fastapi import HTTPException

from converter.app import settings
from converter.app.api import security as sec

ACCESS_HEAD = b"\x00\x01\x00\x00Standard ACE DB\x00" + b"\x00" * 64


# ------------------------------------------------------------------ filenames


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("../../etc/passwd", "passwd"),
        ("..\\..\\Windows\\win.ini", "win.ini"),
        ("C:\\temp\\My DB.accdb", "My DB.accdb"),
        ("a<b>c|d.accdb", "a_b_c_d.accdb"),
        ("evil..accdb", "evil.accdb"),
        ("CON.accdb", "_CON.accdb"),
        ("", "upload"),
        (None, "upload"),
        ("...", "upload"),
    ],
)
def test_sanitize_filename(raw, expected):
    assert sec.sanitize_filename(raw) == expected


def test_sanitize_filename_limits_length():
    assert len(sec.sanitize_filename("a" * 500 + ".accdb")) <= 150


def test_safe_join_blocks_traversal(tmp_path: Path):
    assert sec.safe_join(tmp_path, "ok/file.txt").parent.name == "ok"
    with pytest.raises(HTTPException):
        sec.safe_join(tmp_path, "../outside.txt")


# ------------------------------------------------------------------ content / size


def test_validate_extension():
    sec.validate_extension("db.ACCDB", (".accdb", ".mdb"))
    with pytest.raises(HTTPException) as e:
        sec.validate_extension("db.exe", (".accdb", ".mdb"))
    assert e.value.status_code == 400


def test_save_upload_accepts_real_access_header(tmp_path: Path):
    dest = tmp_path / "x.accdb"
    n = sec.save_upload_stream(io.BytesIO(ACCESS_HEAD), dest, "x.accdb")
    assert n == len(ACCESS_HEAD) and dest.exists()


def test_save_upload_rejects_spoofed_extension(tmp_path: Path):
    dest = tmp_path / "x.accdb"
    with pytest.raises(HTTPException) as e:
        sec.save_upload_stream(io.BytesIO(b"MZ" + b"\x00" * 100), dest, "x.accdb")
    assert e.value.status_code == 400
    assert not dest.exists(), "rejected upload must be deleted"


def test_save_upload_enforces_size(tmp_path: Path):
    dest = tmp_path / "x.accdb"
    with pytest.raises(HTTPException) as e:
        sec.save_upload_stream(io.BytesIO(ACCESS_HEAD * 10), dest, "x.accdb", max_bytes=50)
    assert e.value.status_code == 413
    assert not dest.exists()


def test_save_upload_rejects_empty(tmp_path: Path):
    with pytest.raises(HTTPException):
        sec.save_upload_stream(io.BytesIO(b""), tmp_path / "x.bas", "x.bas")


def test_text_source_rejects_binary(tmp_path: Path):
    with pytest.raises(HTTPException):
        sec.save_upload_stream(io.BytesIO(b"abc\x00def"), tmp_path / "m.bas", "m.bas")


def test_scan_command_rejects(tmp_path: Path, monkeypatch):
    import sys

    monkeypatch.setattr(settings, "UPLOAD_SCAN_COMMAND", f'"{sys.executable}" -c "import sys; sys.exit(1)"')
    dest = tmp_path / "x.accdb"
    with pytest.raises(HTTPException):
        sec.save_upload_stream(io.BytesIO(ACCESS_HEAD), dest, "x.accdb")
    assert not dest.exists()


# ------------------------------------------------------------------ RBAC


def test_public_paths():
    assert sec.is_public("/api/auth/login")
    assert sec.is_public("/api/versions")
    assert sec.is_public("/assets/app.js")
    assert not sec.is_public("/api/jobs")
    assert not sec.is_public("/ws/jobs/abc")


def test_required_roles():
    assert sec.required_role("GET", "/api/jobs") is None
    assert "user" in sec.required_role("POST", "/api/jobs")
    assert sec.required_role("DELETE", "/api/llm/cache") == settings.ADMIN_ROLES


def test_role_from_admin_email(monkeypatch):
    monkeypatch.setenv("A2J_ADMIN_EMAILS", "boss@x.com")
    assert sec.role_for_claims({"sub": "boss@x.com"}) == "admin"
    assert sec.role_for_claims({"sub": "dev@x.com"}) == "user"
    assert sec.role_for_claims({"sub": "dev@x.com", "role": "Viewer"}) == "viewer"


# ------------------------------------------------------------------ rate limit


def test_rate_limiter_window():
    rl = sec.RateLimiter()
    assert rl.allow("k", 2)[0]
    assert rl.allow("k", 2)[0]
    ok, retry = rl.allow("k", 2)
    assert not ok and retry >= 1
    assert rl.allow("other", 2)[0]
    assert rl.allow("k", 0)[0], "limit 0 disables"


# ------------------------------------------------------------------ HTTP integration


@pytest.fixture
def client(monkeypatch):
    from fastapi.testclient import TestClient
    from converter.app.api.main import app

    sec.rate_limiter.reset()
    with TestClient(app) as c:
        yield c
    sec.rate_limiter.reset()


def test_auth_required_when_enabled(client, monkeypatch):
    from converter.app.api.auth.utils import create_access_token

    monkeypatch.setattr(settings, "REQUIRE_AUTH", True)
    assert client.get("/api/jobs").status_code == 401
    assert client.get("/api/versions").status_code == 200
    token = create_access_token({"sub": "a@b.com", "role": "viewer"})
    hdr = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/jobs", headers=hdr).status_code == 200
    # viewer cannot write
    assert client.post("/api/jobs/local", json={"path": "x"}, headers=hdr).status_code == 403


def test_rate_limit_returns_429(client, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_PER_MINUTE", 3)
    codes = [client.get("/api/versions").status_code for _ in range(5)]
    assert codes[:3] == [200, 200, 200] and codes[-1] == 429


def test_cors_rejects_unknown_origin(client):
    ok = client.options(
        "/api/jobs", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"}
    )
    bad = client.options("/api/jobs", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in bad.headers


def test_upload_rejects_bad_extension(client):
    r = client.post("/api/jobs", files={"file": ("evil.exe", b"MZ", "application/octet-stream")})
    assert r.status_code == 400


def test_upload_rejects_spoofed_access_file(client):
    r = client.post("/api/jobs", files={"file": ("../../x.accdb", b"not access", "application/octet-stream")})
    assert r.status_code == 400
    assert not any(
        p.name.endswith("x.accdb") and p.parent != settings.UPLOAD_DIR
        for p in settings.UPLOAD_DIR.parent.glob("*.accdb")
    )


# ------------------------------------------------------------------ retention


def test_upload_retention_deletes_old_files(tmp_path: Path, monkeypatch):
    import os
    import time
    from converter.app import storage

    up = tmp_path / "uploads"
    up.mkdir()
    old = up / "deadbeef_old.accdb"
    new = up / "cafebabe_new.accdb"
    old.write_bytes(b"x")
    new.write_bytes(b"x")
    past = time.time() - 48 * 3600
    os.utime(old, (past, past))
    monkeypatch.setattr(settings, "UPLOAD_DIR", up)
    monkeypatch.setattr(settings, "OUTPUT_DIR", tmp_path / "outputs")
    monkeypatch.setattr(settings, "UPLOAD_RETENTION_HOURS", 24)
    monkeypatch.setattr(settings, "RETENTION_HOURS", 0)
    result = storage.run_cleanup()
    assert result["uploads"] == 1
    assert not old.exists() and new.exists()
