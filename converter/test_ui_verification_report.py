"""Screenshots in the verification report: capture (real browser), storage, API serving, HTML report.

Everything is derived from the stored run - these tests also check that nothing is injected unescaped and
that screenshot file names can never be used to read other files.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from converter.app.verification import browser_exec, report_html, ui_verify
from converter.app.verification.engine import load_metrics
from converter.app.verification.engine import run_verification as _REAL_RUN
from converter.app.verification.models import FAIL, PASS, STALE
from converter.app.verification.store import VerificationStore
from converter.app.verification.ui_verify import UiOptions, run_ui_verification
from converter.app.verification.util import compute_fingerprints

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
RUN_ID = "20260101T000000-abcdef"
PAGE = ("<html><title>app</title><body><a href='/p2'>next</a><form method=get action=/p2>"
        "<input name=email type=email required><button type=submit>go</button></form></body></html>")


def _write(p: Path, text: str) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def _serve_cmd() -> list[str]:
    import sys
    return [sys.executable, "-m", "http.server", "{port}", "--bind", "{host}"]


def _job_with_site(tmp_path: Path, page: str = PAGE) -> Path:
    job = tmp_path / "job"
    _write(job / "application_ir.json", "{}")
    _write(job / "frontend" / "index.html", page)
    _write(job / "frontend" / "p2", page)
    return job


@pytest.fixture
def browser_ok():
    ok, why, _ = ui_verify.browser_infrastructure()
    if not ok:
        pytest.skip(f"browser infrastructure unavailable: {why}")


def _stored_run(job: Path, ui: dict | None = None, shots: dict[str, bytes] | None = None) -> VerificationStore:
    """A minimal but genuine stored run (written through the real store)."""
    job.mkdir(parents=True, exist_ok=True)
    store = VerificationStore(job)
    run = {"run_id": RUN_ID, "job_id": "j1", "generated_at": "2026-01-01T00:00:00+00:00", "scope": {},
           "environment": {"toolchain": {"java": None, "node": "x"}}, "fingerprints": compute_fingerprints(job),
           "functionalities": [], "summary": {}}
    if ui is not None:
        run["ui_verification"] = ui
    store.save_run(run, ["-- log"])
    for name, data in (shots or {}).items():
        d = store.screenshot_dir(RUN_ID)
        d.mkdir(parents=True, exist_ok=True)
        (d / name).write_bytes(data)
    return store


UI_SECTION = {
    "status": FAIL, "reason": "form #1 failed", "run_id": RUN_ID, "base_url": "http://127.0.0.1:5555",
    "duration_s": 3.2, "frontend": {"mode": "managed", "framework": "vite", "discovered_from": "package.json script 'dev'"},
    "infrastructure": {"browser": "edge", "selenium_version": "4.52.0"},
    "checks": [
        {"test_id": "ui::01", "description": "page loads", "status": PASS, "error": None, "screenshot": "01-page-loads.png"},
        {"test_id": "ui::02", "description": "<script>alert(1)</script>", "status": FAIL, "error": "<b>boom</b>",
         "screenshot": "02-x.png"},
        {"test_id": "ui::03", "description": "no shot", "status": PASS, "error": None, "screenshot": None},
    ],
}


# =============================================================================== capture
def test_slug_makes_safe_file_names_from_any_step_name():
    for label in ("form #1 fill+submit (2 fields)", "navigate http://h:1/a/b?c=d", "<script>", "../../etc/passwd", "", "ü ñ"):
        s = browser_exec._slug(label)
        assert s and all(ch.isalnum() or ch == "-" for ch in s) and len(s) <= 40, (label, s)


def test_screenshot_is_best_effort_and_disabled_without_a_directory(tmp_path):
    class Bad:
        def save_screenshot(self, path):
            raise OSError("disk full")

    class Good:
        def save_screenshot(self, path):
            Path(path).write_bytes(PNG)
            return True
    assert browser_exec._screenshot(Good(), None, 1, "x") is None                # disabled
    assert browser_exec._screenshot(Bad(), tmp_path / "s", 1, "x") is None       # failure never raises
    assert browser_exec._screenshot(Good(), tmp_path / "s", 7, "Page Loads!") == "07-page-loads.png"
    assert (tmp_path / "s" / "07-page-loads.png").read_bytes().startswith(b"\x89PNG")


def test_real_browser_saves_a_screenshot_per_step(tmp_path, browser_ok):
    job = _job_with_site(tmp_path)
    shots = tmp_path / "shots"
    r = run_ui_verification(job, options=UiOptions(frontend_cmd=_serve_cmd(), install=False, require_backend=False,
                                                   ready_timeout=30), screenshot_dir=shots, run_id=RUN_ID)
    assert r["status"] == PASS and r["run_id"] == RUN_ID, r
    named = [c for c in r["checks"] if c["screenshot"]]
    assert named, "at least the page load must have evidence"
    assert any(c["description"] == "page loads" for c in named)
    for c in named:
        f = shots / c["screenshot"]
        assert f.is_file() and f.read_bytes().startswith(b"\x89PNG\r\n\x1a\n") and f.stat().st_size > 500
    assert sorted(p.name for p in shots.glob("*.png")) == sorted(c["screenshot"] for c in named)


def test_engine_stores_screenshots_under_the_run_and_keeps_them_when_carried_over(tmp_path, browser_ok):
    job = _job_with_site(tmp_path)
    opts = UiOptions(frontend_cmd=_serve_cmd(), install=False, require_backend=False, ready_timeout=30)
    first = _REAL_RUN(job, ui=True, ui_options=opts)
    store = VerificationStore(job)
    ui = store.load_latest()["ui_verification"]
    assert ui["run_id"] == first["run_id"]
    shot_names = [c["screenshot"] for c in ui["checks"] if c["screenshot"]]
    assert shot_names and all(store.screenshot_path(first["run_id"], n) for n in shot_names)
    second = _REAL_RUN(job)                                    # no --ui: evidence preserved, still resolvable
    carried = store.load_latest()["ui_verification"]
    assert second["run_id"] != first["run_id"] and carried["run_id"] == first["run_id"]
    assert all(store.screenshot_path(carried["run_id"], n) for n in shot_names)
    assert load_metrics(job)["ui_verification"]["checks"][0]["screenshot"] == ui["checks"][0]["screenshot"]


# =============================================================================== storage safety
def test_store_only_resolves_well_formed_names_inside_the_run_folder(tmp_path):
    store = _stored_run(tmp_path / "j", shots={"01-ok.png": PNG})
    (store.root / "secret.png").write_bytes(PNG)
    assert store.screenshot_path(RUN_ID, "01-ok.png") is not None
    for run_id, name in [(RUN_ID, "../secret.png"), (RUN_ID, "..\\secret.png"), (RUN_ID, "a/b.png"),
                         (RUN_ID, "01-ok.PNG.exe"), (RUN_ID, "01-ok.txt"), (RUN_ID, ""), (RUN_ID, "missing.png"),
                         ("../..", "01-ok.png"), ("..", "01-ok.png"), ("20260101T000000-ABCDEF", "01-ok.png"),
                         ("", "01-ok.png")]:
        assert store.screenshot_path(run_id, name) is None, (run_id, name)


# =============================================================================== HTML report
def test_report_embeds_screenshots_and_escapes_everything(tmp_path):
    store = _stored_run(tmp_path / "j", UI_SECTION, {"01-page-loads.png": PNG, "02-x.png": PNG})
    page = report_html.render_latest(tmp_path / "j", job_id="<img src=x onerror=alert(1)>")
    assert page.count("data:image/png;base64,") == 2
    assert base64.b64encode(PNG).decode() in page
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "<b>boom</b>" not in page and "&lt;b&gt;boom&lt;/b&gt;" in page
    assert "<img src=x onerror" not in page
    assert "UI verification (Selenium)" in page and "FAIL" in page and "form #1 failed" in page
    assert "http://127.0.0.1:5555" in page and "vite" in page and "edge" in page
    assert "no screenshot" in page                                           # check 3 has none
    assert "Verification report" in page and RUN_ID in page


def test_report_reflects_missing_oversized_and_absent_ui_data(tmp_path, monkeypatch):
    _stored_run(tmp_path / "j", UI_SECTION, {"01-page-loads.png": PNG})      # 02-x.png was never stored
    page = report_html.render_latest(tmp_path / "j")
    assert page.count("data:image/png;base64,") == 1 and "02-x.png is no longer stored" in page
    monkeypatch.setattr(report_html, "MAX_EMBED_BYTES", 10)
    big = report_html.render_latest(tmp_path / "j")
    assert "data:image/png;base64," not in big and "not embedded" in big
    _stored_run(tmp_path / "k")                                              # run without a UI stage
    none = report_html.render_latest(tmp_path / "k")
    assert "Not executed in this run" in none and "data:image" not in none


def test_report_is_none_before_any_run(tmp_path):
    (tmp_path / "j").mkdir()
    assert report_html.render_latest(tmp_path / "j") is None


# =============================================================================== staleness of UI evidence
def test_ui_result_turns_stale_when_the_frontend_changes(tmp_path):
    job = tmp_path / "j"
    _write(job / "frontend" / "index.html", "<html>v1</html>")
    ui = dict(UI_SECTION, status=PASS, fingerprints={k: compute_fingerprints(job).get(k) for k in ("backend", "frontend")})
    _stored_run(job, ui, {"01-page-loads.png": PNG})
    assert load_metrics(job)["ui_verification"]["status"] == PASS
    (job / "frontend" / "index.html").write_text("<html>v2</html>", encoding="utf-8")
    m = load_metrics(job)["ui_verification"]
    assert m["status"] == STALE and m["status_before_stale"] == PASS
    assert "STALE" in report_html.render_latest(job)


# =============================================================================== API
async def _async(v):
    return v


@pytest.fixture
def api(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from converter.app.api import main as m
    from converter.app.api import security as sec
    job = tmp_path / "job"
    job.mkdir()
    monkeypatch.setattr(m, "_verification_job", lambda job_id, db: _async(SimpleNamespace(output_path=str(job))))
    sec.rate_limiter.reset()
    with TestClient(m.app) as c:
        yield c, job
    sec.rate_limiter.reset()


def test_api_serves_screenshots_and_rejects_bad_requests(api):
    c, job = api
    _stored_run(job, UI_SECTION, {"01-page-loads.png": PNG})
    r = c.get(f"/api/jobs/j1/verification/screenshot/{RUN_ID}/01-page-loads.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png" and r.content == PNG
    for bad in (f"/api/jobs/j1/verification/screenshot/{RUN_ID}/missing.png",
                f"/api/jobs/j1/verification/screenshot/{RUN_ID}/..%2Fsecret.png",
                f"/api/jobs/j1/verification/screenshot/{RUN_ID}/..%5Csecret.png",
                f"/api/jobs/j1/verification/screenshot/..%2F..%2Fx/01-page-loads.png",
                f"/api/jobs/j1/verification/screenshot/20990101T000000-abcdef/01-page-loads.png",
                f"/api/jobs/j1/verification/screenshot/{RUN_ID}/01-page-loads.txt"):
        assert c.get(bad).status_code in (400, 404), bad


def test_api_report_view_and_download(api):
    c, job = api
    assert c.get("/api/jobs/j1/verification/report").status_code == 404          # nothing verified yet
    _stored_run(job, UI_SECTION, {"01-page-loads.png": PNG, "02-x.png": PNG})
    r = c.get("/api/jobs/j1/verification/report")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert "default-src 'none'" in r.headers["content-security-policy"] and "img-src data:" in r.headers["content-security-policy"]
    assert r.text.count("data:image/png;base64,") == 2 and "content-disposition" not in r.headers
    d = c.get("/api/jobs/j1/verification/report?download=true")
    assert d.headers["content-disposition"] == 'attachment; filename="verification-report-j1.html"'


def test_api_metrics_expose_the_ui_section_with_screenshot_names(api):
    c, job = api
    _stored_run(job, UI_SECTION, {"01-page-loads.png": PNG})
    ui = c.get("/api/jobs/j1/verification").json()["ui_verification"]
    assert ui["run_id"] == RUN_ID and ui["checks"][0]["screenshot"] == "01-page-loads.png"
    assert json.dumps(ui)                                                         # plain JSON, nothing binary
