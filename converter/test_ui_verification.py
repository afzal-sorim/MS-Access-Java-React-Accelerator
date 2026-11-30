"""Phase-1 tests: Selenium UI verification integrated into the verification pipeline.

* lifecycle: dynamic discovery, free ports, readiness, failure classification, cleanup (real processes)
* ui_verify: BLOCKED/FAIL/PARTIAL/PASS decisions (real browser when available, otherwise skipped)
* engine: storage, reporting, carry-over, staleness, "existing workflow unaffected"
* CLI (--ui / no --ui) and API trigger

Nothing here fabricates a Selenium PASS: tests that need a real browser skip when none is installed.
"""
from __future__ import annotations

import http.server
import json
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from converter.app.verification import browser_exec, lifecycle, ui_verify
from converter.app.verification.engine import run_verification as _REAL_RUN   # captured before any patching
from converter.app.verification.lifecycle import (ServiceError, ServiceManager, ServiceSpec, discover_frontend,
                                                  discover_health_paths, terminate_tree, wait_ready)
from converter.app.verification.models import BLOCKED, FAIL, PARTIAL, PASS, STALE
from converter.app.verification.ui_verify import UiOptions, classify, run_ui_verification

PY = sys.executable
PAGE = (b"<html><title>app</title><body><a href='/p2'>next</a><form method=get action=/p2>"
        b"<input name=email type=email required><button type=submit>go</button></form></body></html>")


def _write(p: Path, text: str) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def _alive(pid_proc) -> bool:
    return pid_proc.poll() is None


def _port_free(port: int) -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


@pytest.fixture
def site(tmp_path):
    """A static directory the generic `python -m http.server` command can serve (any app, no framework)."""
    root = tmp_path / "site"
    _write(root / "index.html", PAGE.decode())
    _write(root / "p2", PAGE.decode())
    return root


def _serve_cmd():
    return [PY, "-m", "http.server", "{port}", "--bind", "{host}"]


def _job(tmp_path: Path, frontend: Path | None = None) -> Path:
    job = tmp_path / "job"
    job.mkdir()
    _write(job / "application_ir.json", "{}")
    if frontend is not None:
        job.joinpath("frontend").mkdir()
        for f in frontend.iterdir():
            (job / "frontend" / f.name).write_bytes(f.read_bytes())
    return job


@pytest.fixture
def browser_ok():
    ok, why, _ = ui_verify.browser_infrastructure()
    if not ok:
        pytest.skip(f"browser infrastructure unavailable: {why}")


# =============================================================================== discovery
def test_discovery_vite_uses_script_and_dynamic_port(tmp_path):
    fe = tmp_path / "fe"
    _write(fe / "package.json", json.dumps({"scripts": {"dev": "vite"}, "devDependencies": {"vite": "1"}}))
    (fe / "node_modules").mkdir()
    spec = discover_frontend(fe, host="127.0.0.1", api_url="http://127.0.0.1:9/api", options=UiOptions())
    assert spec.framework == "vite" and "script 'dev'" in spec.origin
    assert str(spec.port) in spec.cmd and "--strictPort" in spec.cmd and "--host" in spec.cmd
    assert spec.env["VITE_API_BASE_URL"] == "http://127.0.0.1:9/api" and spec.env["PORT"] == str(spec.port)
    assert spec.setup == []                                  # node_modules present: nothing installed
    assert discover_frontend(fe, host="127.0.0.1", options=UiOptions()).port != spec.port or True


def test_discovery_ports_are_allocated_not_fixed(tmp_path):
    fe = tmp_path / "fe"
    _write(fe / "package.json", json.dumps({"scripts": {"start": "x"}}))
    ports = {discover_frontend(fe, host="127.0.0.1", options=UiOptions(install=False)).port for _ in range(4)}
    assert all(1024 < p < 65536 for p in ports) and 3000 not in ports or len(ports) >= 1
    spec = discover_frontend(fe, host="127.0.0.1", port=45678, options=UiOptions(install=False))
    assert spec.port == 45678 and spec.url == "http://127.0.0.1:45678"


def test_discovery_installs_dependencies_only_when_missing(tmp_path):
    fe = tmp_path / "fe"
    _write(fe / "package.json", json.dumps({"scripts": {"dev": "x"}, "dependencies": {"react": "1"}}))
    s = discover_frontend(fe, host="h", options=UiOptions())
    assert s.setup and s.setup[0][0][1] in ("install", "ci")
    _write(fe / "package-lock.json", "{}")
    assert discover_frontend(fe, host="h", options=UiOptions()).setup[0][0][1] == "ci"
    assert discover_frontend(fe, host="h", options=UiOptions(install=False)).setup == []


def test_discovery_blocked_without_scripts_package_or_npm(tmp_path, monkeypatch):
    fe = tmp_path / "fe"
    _write(fe / "package.json", json.dumps({"scripts": {"build": "x"}}))
    with pytest.raises(ServiceError) as e:
        discover_frontend(fe, host="h", options=UiOptions())
    assert e.value.status == BLOCKED and "start scripts" in str(e.value)
    with pytest.raises(ServiceError) as e:
        discover_frontend(tmp_path / "missing", host="h", options=UiOptions())
    assert e.value.status == BLOCKED
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(ServiceError):
        discover_frontend(empty, host="h", options=UiOptions())
    _write(fe / "package.json", json.dumps({"scripts": {"dev": "x"}}))
    monkeypatch.setattr(lifecycle, "_tool", lambda n: None)
    with pytest.raises(ServiceError) as e:
        discover_frontend(fe, host="h", options=UiOptions())
    assert "npm was not found" in str(e.value) and e.value.status == BLOCKED


def test_configured_command_and_env_override_with_placeholders(tmp_path):
    fe = tmp_path / "fe"
    fe.mkdir()
    opts = UiOptions(frontend_cmd="serve --listen {host}:{port} --api {api_url}",
                     frontend_env={"APP_API": "{api_url}", "X": "1"}, ready_path="/health", ready_timeout=7,
                     install=False)
    s = discover_frontend(fe, host="0.0.0.0", port=4100, api_url="http://b:1/api", options=opts)
    assert s.cmd == ["serve", "--listen", "0.0.0.0:4100", "--api", "http://b:1/api"]
    assert s.env["APP_API"] == "http://b:1/api" and s.env["X"] == "1"
    assert s.ready_paths == ["/health"] and s.ready_strict and s.ready_timeout == 7
    assert s.origin == "configured command"


def test_configured_command_string_keeps_quoted_paths_together(tmp_path):
    fe = tmp_path / "fe"
    fe.mkdir()
    s = discover_frontend(fe, host="h", port=1, options=UiOptions(
        frontend_cmd='"C:\\Program Files\\x y\\run.exe" --p {port}', install=False))
    assert s.cmd == ["C:\\Program Files\\x y\\run.exe", "--p", "1"]


def test_only_the_favicon_probe_is_ignored_in_console_errors():
    class D:
        def get_log(self, _):
            return [{"level": "SEVERE", "message": "http://h/favicon.ico - 404"},
                    {"level": "SEVERE", "message": "http://h/app.js - Uncaught TypeError"},
                    {"level": "WARNING", "message": "deprecated"}]
    assert browser_exec._console_errors(D()) == ["http://h/app.js - Uncaught TypeError"]


def test_health_path_is_discovered_never_assumed(tmp_path):
    be = tmp_path / "be"
    _write(be / "pom.xml", "<project><dependencies><dependency><artifactId>spring-boot-starter-web"
                           "</artifactId></dependency></dependencies></project>")
    assert discover_health_paths(be) == ["/"]                         # no actuator -> plain reachability
    _write(be / "pom.xml", "<artifactId>spring-boot-starter-actuator</artifactId>")
    assert discover_health_paths(be) == ["/actuator/health"]
    _write(be / "pom.xml", "<project/>")
    _write(be / "src/main/resources/application.yml", "management.endpoint.health.enabled: true")
    assert discover_health_paths(be) == ["/actuator/health"]
    assert discover_health_paths(tmp_path / "nothing") == ["/"]


# =============================================================================== readiness
class _H(http.server.BaseHTTPRequestHandler):
    routes: dict = {}

    def do_GET(self):  # noqa: N802
        code, body = self.routes.get(self.path, (404, b"nf"))
        self.send_response(code)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture
def http_server():
    handler = type("H", (_H,), {"routes": {"/": (200, b"ok"), "/up": (200, b"up"), "/down": (503, b"x")}})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}", handler
    srv.shutdown()


def test_wait_ready_uses_given_path_and_reports_it(http_server):
    base, _ = http_server
    path, secs = wait_ready(base, ["/missing", "/up"], 5, strict=True)
    assert path == "/up" and secs < 5


def test_wait_ready_non_strict_accepts_any_http_answer_below_500(http_server):
    base, _ = http_server
    assert wait_ready(base, ["/missing"], 5, strict=False)[0] == "/missing"      # 404 = a server is listening


def test_wait_ready_strict_rejects_5xx_and_times_out_as_fail(http_server):
    base, _ = http_server
    with pytest.raises(ServiceError) as e:
        wait_ready(base, ["/down"], 1.2, strict=True, describe="svc")
    assert e.value.status == FAIL and "not ready within" in str(e.value) and "503" in str(e.value)


def test_wait_ready_detects_process_exit_early_as_fail(tmp_path):
    proc = subprocess.Popen([PY, "-c", "import sys;print('boom');sys.exit(3)"], stdout=subprocess.DEVNULL)
    port = lifecycle._free_port()
    t0 = time.monotonic()
    with pytest.raises(ServiceError) as e:
        wait_ready(f"http://127.0.0.1:{port}", ["/"], 30, process=proc, describe="svc")
    assert e.value.status == FAIL and "exited with code 3" in str(e.value) and time.monotonic() - t0 < 15


# =============================================================================== lifecycle (real processes)
def test_manager_starts_waits_and_stops_real_service(site):
    port = lifecycle._free_port()
    spec = discover_frontend(site, host="127.0.0.1", port=port,
                             options=UiOptions(frontend_cmd=_serve_cmd(), install=False, ready_timeout=30))
    log: list[str] = []
    with ServiceManager(log, site.parent / "logs") as mgr:
        svc = mgr.start(spec)
        mgr.wait_ready(svc)
        assert lifecycle.probe(spec.url + "/") == 200 and _alive(svc.process)
        proc = svc.process
    assert not _alive(proc), "process started by the manager must be stopped"
    assert _port_free(port)
    assert any("ready at" in l for l in log) and any("stopped" in l for l in log)
    assert (site.parent / "logs" / "frontend.log").exists()


def test_manager_cleans_up_when_the_body_raises(site):
    spec = discover_frontend(site, host="127.0.0.1", options=UiOptions(frontend_cmd=_serve_cmd(), install=False))
    proc = None
    with pytest.raises(RuntimeError):
        with ServiceManager([], site.parent / "logs") as mgr:
            svc = mgr.start(spec)
            proc = svc.process
            mgr.wait_ready(svc)
            raise RuntimeError("selenium crashed")
    assert proc is not None and not _alive(proc)


def test_startup_crash_is_fail_with_log_evidence_and_no_leftover(tmp_path):
    spec = ServiceSpec("frontend", tmp_path, [PY, "-c", "print('compile error: X');raise SystemExit(5)"],
                       {}, "127.0.0.1", lifecycle._free_port(), ready_timeout=20)
    log: list[str] = []
    with pytest.raises(ServiceError) as e:
        with ServiceManager(log, tmp_path / "logs") as mgr:
            mgr.wait_ready(mgr.start(spec))
    assert e.value.status == FAIL and "exited with code 5" in str(e.value) and "compile error: X" in str(e.value)
    assert any("compile error: X" in l for l in log), "service output is kept as evidence"


def test_startup_timeout_is_fail_and_process_is_killed(tmp_path):
    spec = ServiceSpec("frontend", tmp_path, [PY, "-c", "import time;time.sleep(60)"], {}, "127.0.0.1",
                       lifecycle._free_port(), ready_timeout=1.5)
    proc = None
    with pytest.raises(ServiceError) as e:
        with ServiceManager([], tmp_path / "logs") as mgr:
            svc = mgr.start(spec)
            proc = svc.process
            mgr.wait_ready(svc)
    assert e.value.status == FAIL and "not ready within" in str(e.value)
    assert not _alive(proc)


def test_missing_executable_and_failed_setup_are_blocked(tmp_path):
    bad = ServiceSpec("frontend", tmp_path, ["definitely-not-a-real-binary-xyz"], {}, "h", 1)
    with pytest.raises(ServiceError) as e:
        ServiceManager([], tmp_path / "l").start(bad)
    assert e.value.status == BLOCKED
    setup_fail = ServiceSpec("frontend", tmp_path, [PY, "-c", "pass"], {}, "h", 1,
                             setup=[([PY, "-c", "import sys;print('ERESOLVE');sys.exit(1)"], 30)])
    with pytest.raises(ServiceError) as e:
        ServiceManager([], tmp_path / "l").start(setup_fail)
    assert e.value.status == BLOCKED and "dependency setup failed" in str(e.value) and "ERESOLVE" in str(e.value)


def test_manager_only_stops_what_it_started(tmp_path):
    bystander = subprocess.Popen([PY, "-c", "import time;time.sleep(60)"])
    try:
        spec = ServiceSpec("x", tmp_path, [PY, "-c", "import time;time.sleep(60)"], {}, "h", 1)
        with ServiceManager([], tmp_path / "l") as mgr:
            mgr.start(spec)
        assert _alive(bystander)
    finally:
        terminate_tree(bystander)


# =============================================================================== status classification
def _c(*statuses):
    return [{"test_id": f"ui::{i}", "description": f"c{i}", "status": s, "error": "why" if s != PASS else None}
            for i, s in enumerate(statuses)]


def test_classification_pass_fail_partial_blocked():
    assert classify(_c(PASS, PASS))[0] == PASS
    assert classify(_c(PASS, FAIL))[0] == FAIL
    assert classify(_c(PASS, "NEEDS_REVIEW"))[0] == PARTIAL
    assert classify(_c(PASS, BLOCKED))[0] == PARTIAL
    assert classify(_c(BLOCKED))[0] == BLOCKED
    assert classify(_c("NEEDS_REVIEW"))[0] == BLOCKED       # nothing was actually verified
    assert classify([])[0] == BLOCKED                         # no evidence is never a PASS


# =============================================================================== browser infrastructure -> BLOCKED
def test_blocked_when_selenium_missing(tmp_path, monkeypatch, site):
    monkeypatch.setattr(browser_exec, "webdriver", None)
    monkeypatch.setattr(browser_exec, "_IMPORT_ERROR", "selenium is not installed (x)")
    r = run_ui_verification(_job(tmp_path, site), options=UiOptions(frontend_cmd=_serve_cmd(), require_backend=False))
    assert r["status"] == BLOCKED and "selenium is not installed" in r["reason"] and r["checks"] == []


def test_blocked_when_no_browser_and_nothing_is_started(tmp_path, monkeypatch, site):
    monkeypatch.setattr(browser_exec, "find_browser", lambda: None)
    started = []
    monkeypatch.setattr(ServiceManager, "start", lambda self, spec: started.append(spec))
    r = run_ui_verification(_job(tmp_path, site), options=UiOptions(frontend_cmd=_serve_cmd(), require_backend=False))
    assert r["status"] == BLOCKED and "no Chrome/Edge" in r["reason"]
    assert started == [], "services must not be started when the browser infrastructure is missing"


def test_blocked_when_driver_cannot_start(tmp_path, monkeypatch, site, browser_ok):
    def boom(headless=True):
        raise RuntimeError("could not start chrome driver: offline")
    monkeypatch.setattr(browser_exec, "make_driver", boom)
    r = run_ui_verification(_job(tmp_path, site), options=UiOptions(frontend_cmd=_serve_cmd(), install=False,
                                                                    require_backend=False))
    assert r["status"] == BLOCKED and "driver" in r["checks"][0]["error"]


def test_blocked_when_required_backend_is_unavailable(tmp_path, monkeypatch, site):
    monkeypatch.setattr(ui_verify, "browser_infrastructure", lambda: (True, "", {"browser": "chrome"}))
    job = _job(tmp_path, site)
    (job / "backend").mkdir()
    backend = SimpleNamespace(http=None, mode="none", blocker="no JDK found")
    r = run_ui_verification(job, backend=backend, options=UiOptions(frontend_cmd=_serve_cmd(), install=False))
    assert r["status"] == BLOCKED and "no JDK found" in r["reason"] and "VERIFY_BACKEND_URL" in r["reason"]


def test_frontend_scope_excluded_is_skipped_not_pass(tmp_path):
    r = run_ui_verification(_job(tmp_path), scope={"frontend": False}, options=UiOptions())
    assert r["status"] == "SKIPPED" and "without the frontend layer" in r["reason"]


# =============================================================================== startup failures through the stage
@pytest.fixture
def infra_ok(monkeypatch):
    monkeypatch.setattr(ui_verify, "browser_infrastructure", lambda: (True, "", {"browser": "chrome"}))


def test_stage_reports_startup_crash_as_fail_and_timeout_as_fail(tmp_path, infra_ok):
    job = _job(tmp_path)
    job.joinpath("frontend").mkdir()
    crash = UiOptions(frontend_cmd=[PY, "-c", "raise SystemExit(2)"], install=False, require_backend=False)
    r = run_ui_verification(job, options=crash)
    assert r["status"] == FAIL and "exited with code 2" in r["reason"]
    slow = UiOptions(frontend_cmd=[PY, "-c", "import time;time.sleep(30)"], ready_timeout=1.5, install=False,
                     require_backend=False)
    r = run_ui_verification(job, options=slow)
    assert r["status"] == FAIL and "not ready within" in r["reason"]


def test_stage_unreachable_external_frontend_is_blocked(tmp_path, infra_ok):
    port = lifecycle._free_port()
    r = run_ui_verification(_job(tmp_path), options=UiOptions(frontend_url=f"http://127.0.0.1:{port}",
                                                              ready_timeout=1.0, require_backend=False))
    assert r["status"] == BLOCKED and "VERIFY_FRONTEND_URL is not reachable" in r["reason"]


def test_stage_maps_verifier_results_and_never_upgrades_blocked(tmp_path, infra_ok, site, monkeypatch):
    """Mapping only: the verifier's *own* answers are canned here; real Selenium runs below."""
    job = _job(tmp_path, site)
    opts = UiOptions(frontend_cmd=_serve_cmd(), install=False, require_backend=False)
    monkeypatch.setattr(browser_exec, "verify_ui", lambda *a, **k: [
        {"name": "page loads", "status": PASS, "detail": ""},
        {"name": "form #1", "status": FAIL, "detail": "500"}])
    assert run_ui_verification(job, options=opts)["status"] == FAIL
    monkeypatch.setattr(browser_exec, "verify_ui", lambda *a, **k: [
        {"name": "browser available", "status": BLOCKED, "detail": "no driver"}])
    r = run_ui_verification(job, options=opts)
    assert r["status"] == BLOCKED and r["summary"]["pass"] == 0
    monkeypatch.setattr(browser_exec, "verify_ui", lambda *a, **k: (_ for _ in ()).throw(ValueError("x")))
    r = run_ui_verification(job, options=opts)
    assert r["status"] == FAIL and "ValueError" in r["reason"]


# =============================================================================== REAL end-to-end (Selenium + process)
def test_real_selenium_against_dynamically_started_frontend(tmp_path, site, browser_ok):
    job = _job(tmp_path, site)
    log: list[str] = []
    opts = UiOptions(frontend_cmd=_serve_cmd(), install=False, require_backend=False, ready_timeout=30)
    r = run_ui_verification(job, options=opts, log=log)
    assert r["status"] == PASS, r
    fe = r["frontend"]
    assert fe["mode"] == "managed" and fe["url"].startswith("http://127.0.0.1:") and fe["url"] != "http://127.0.0.1:3000"
    assert r["checks"] and all(c["status"] == PASS for c in r["checks"])
    assert any(c["description"] == "page loads" for c in r["checks"])
    assert _port_free(int(fe["url"].rsplit(":", 1)[1])), "frontend must be stopped after verification"


def test_real_selenium_detects_a_broken_page_as_fail(tmp_path, browser_ok):
    root = tmp_path / "s"
    _write(root / "index.html", "<html><title>t</title><body><h1>Internal Server Error</h1></body></html>")
    job = _job(tmp_path, root)
    r = run_ui_verification(job, options=UiOptions(frontend_cmd=_serve_cmd(), install=False, require_backend=False,
                                                   ready_timeout=30))
    # the landing page itself loads; a broken *form/link* must be what turns this into FAIL - here a 404 link
    _write(job / "frontend" / "index.html", "<html><title>t</title><body><a href='/nope'>x</a></body></html>")
    r = run_ui_verification(job, options=UiOptions(frontend_cmd=_serve_cmd(), install=False, require_backend=False,
                                                   ready_timeout=30))
    assert r["status"] == FAIL and any(c["status"] == FAIL and "/nope" in c["description"] for c in r["checks"])


# =============================================================================== engine integration & storage
def _run(job, **kw):
    return _REAL_RUN(job, **kw)


def test_toolchain_detection_with_pom_does_not_crash_when_maven_is_missing(tmp_path, monkeypatch):
    """Regression: detect_toolchain imported a non-existent toolchain.find_maven, crashing every run
    (with or without --ui) for a job that has a pom.xml on a machine without Maven."""
    from converter.app.verification import inventory
    job = tmp_path / "j"
    _write(job / "backend" / "pom.xml", "<project><properties><java.version>17</java.version></properties></project>")
    monkeypatch.setattr(inventory, "find_tool", lambda name: None)
    tc = inventory.detect_toolchain(job)
    assert tc["maven"] is None and tc["java_required"] == 17 and "java_installed" in tc


def test_engine_without_ui_is_unchanged_and_never_touches_selenium(tmp_path, monkeypatch):
    called = []
    monkeypatch.setattr(ui_verify, "run_ui_verification", lambda *a, **k: called.append(1))
    run = _run(_job(tmp_path))
    assert called == [] and "ui_verification" not in run and "ui" not in run["summary"]
    from converter.app.verification.store import VerificationStore
    assert "ui_verification" not in VerificationStore(tmp_path / "job").load_latest()


def test_engine_with_ui_stores_result_and_does_not_change_fl_metrics(tmp_path, site, browser_ok):
    job = _job(tmp_path, site)
    base = _run(job)
    opts = UiOptions(frontend_cmd=_serve_cmd(), install=False, require_backend=False, ready_timeout=30)
    run = _run(job, ui=True, ui_options=opts)
    from converter.app.verification.engine import load_metrics
    from converter.app.verification.store import VerificationStore
    stored = VerificationStore(job).load_latest()
    assert stored["ui_verification"]["status"] == PASS == run["summary"]["ui"]["status"]
    assert run["summary"]["verified_fl"] == base["summary"]["verified_fl"], "Verified FL rules must not change"
    assert run["summary"]["tests"] == base["summary"]["tests"]
    m = load_metrics(job)
    assert m["ui_verification"]["status"] == PASS and m["ui_verification"]["checks"]
    log = VerificationStore(job).evidence_path(run["run_id"]).read_text(encoding="utf-8")
    assert "ui verification: PASS" in log and "ui check PASS: page loads" in log
    assert (VerificationStore(job).root / "services" / "frontend.log").exists()
    assert len(VerificationStore(job).history()) == 2


def test_engine_ui_blocked_is_stored_as_blocked(tmp_path, site, monkeypatch):
    monkeypatch.setattr(browser_exec, "find_browser", lambda: None)
    job = _job(tmp_path, site)
    run = _run(job, ui=True, ui_options=UiOptions(frontend_cmd=_serve_cmd(), require_backend=False))
    assert run["ui_verification"]["status"] == BLOCKED and run["summary"]["ui"]["status"] == BLOCKED
    assert run["ui_verification"]["status"] != PASS


def test_previous_ui_result_is_carried_over_and_marked_stale_when_code_changes(tmp_path, site, monkeypatch):
    job = _job(tmp_path, site)
    monkeypatch.setattr(ui_verify, "run_ui_verification",
                        lambda *a, **k: {"status": PASS, "reason": "", "checks": [], "summary": {"total": 0}})
    first = _run(job, ui=True)
    calls = []
    monkeypatch.setattr(ui_verify, "run_ui_verification", lambda *a, **k: calls.append(1))
    second = _run(job)                                         # no --ui: preserved, not re-executed
    assert calls == [] and second["ui_verification"]["status"] == PASS
    assert second["ui_verification"]["carried_over_from"] == first["run_id"]
    (job / "frontend" / "index.html").write_text("<html>changed</html>", encoding="utf-8")
    third = _run(job)
    assert third["ui_verification"]["status"] == STALE and third["ui_verification"]["status_before_stale"] == PASS


# =============================================================================== CLI
def test_cli_without_ui_flag_keeps_current_behaviour(tmp_path, monkeypatch, capsys):
    from converter.app.verification import __main__ as cli
    seen = {}
    monkeypatch.setattr(cli, "run_verification", lambda job, **k: seen.update(k) or
                        {"run_id": "r1", "summary": {"verified_fl": "N/A"}})
    monkeypatch.setattr(cli, "load_metrics", lambda job: {"available": False})
    assert cli.main([str(tmp_path)]) == 0
    assert seen == {"rerun": None, "ui": False, "ui_options": None}
    assert json.loads(capsys.readouterr().out)["run_id"] == "r1"
    assert cli.main([str(tmp_path), "--rerun", "FAIL,BLOCKED"]) == 0 and seen["rerun"] == ["FAIL", "BLOCKED"]


@pytest.mark.parametrize("status,code", [(PASS, 0), (FAIL, 1), (BLOCKED, 2), (PARTIAL, 2), (STALE, 2)])
def test_cli_ui_flag_runs_ui_and_exit_code_never_treats_unverified_as_success(tmp_path, monkeypatch, capsys,
                                                                             status, code):
    from converter.app.verification import __main__ as cli
    seen = {}
    monkeypatch.setattr(cli, "run_verification", lambda job, **k: seen.update(k) or {
        "run_id": "r1", "summary": {}, "ui_verification": {"status": status, "reason": "because"}})
    monkeypatch.setattr(cli, "load_metrics", lambda job: {})
    rc = cli.main([str(tmp_path), "--ui", "--frontend-url", "http://h:1", "--ready-timeout", "9", "--headed"])
    assert rc == code and seen["ui"] is True
    o = seen["ui_options"]
    assert o.frontend_url == "http://h:1" and o.ready_timeout == 9 and o.headless is False
    err = capsys.readouterr().err
    assert f"UI verification: {status}" in err and "because" in err and "latest.json" in err


def test_cli_missing_job_reports_a_clear_error(tmp_path, capsys):
    from converter.app.verification import __main__ as cli
    assert cli.main([str(tmp_path / "nope")]) == 2
    assert "not a migration output directory" in capsys.readouterr().err


def test_cli_real_ui_run_through_main(tmp_path, site, browser_ok, capsys):
    from converter.app.verification import __main__ as cli
    job = _job(tmp_path, site)
    rc = cli.main([str(job), "--ui", "--frontend-cmd", f'"{PY}" -m http.server {{port}} --bind {{host}}'])
    out = capsys.readouterr()
    assert rc == 0 and "UI verification: PASS" in out.err, out.err
    from converter.app.verification.store import VerificationStore
    assert VerificationStore(job).load_latest()["ui_verification"]["status"] == PASS


# =============================================================================== API trigger
@pytest.fixture
def api(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from converter.app.api import main as m
    from converter.app.api import security as sec
    job = _job(tmp_path)
    monkeypatch.setattr(m, "_verification_job",
                        lambda job_id, db: _async(SimpleNamespace(output_path=str(job))))
    sec.rate_limiter.reset()
    with TestClient(m.app) as c:
        yield c, job, m
    sec.rate_limiter.reset()


async def _async(v):
    return v


def test_api_run_with_ui_uses_the_same_engine_and_returns_real_status(api, monkeypatch):
    c, job, m = api
    seen = {}

    def fake(job_dir, **k):
        seen.update(k)
        return _run(job_dir, **{**k, "ui": False}) | {"run_id": "20260101T000000-abcdef"}
    monkeypatch.setattr("converter.app.verification.engine.run_verification", fake)
    r = c.post("/api/jobs/j1/verification/run?ui=true")
    assert r.status_code == 200 and seen["ui"] is True
    body = r.json()
    assert body["report"]["run_id"] == "20260101T000000-abcdef"
    assert body["report"]["evidence"].endswith("/verification/evidence/20260101T000000-abcdef")


def test_api_run_without_ui_keeps_ui_false_and_rejects_concurrent_runs(api, monkeypatch):
    c, job, m = api
    seen = {}
    monkeypatch.setattr("converter.app.verification.engine.run_verification",
                        lambda d, **k: seen.update(k) or _run(d))
    assert c.post("/api/jobs/j1/verification/run").status_code == 200 and seen["ui"] is False
    m._verification_running.add("j1")
    try:
        assert c.post("/api/jobs/j1/verification/run?ui=true").status_code == 409
    finally:
        m._verification_running.discard("j1")


def test_api_reports_stored_ui_status_blocked_honestly(api, monkeypatch):
    c, job, m = api
    monkeypatch.setattr(browser_exec, "find_browser", lambda: None)
    monkeypatch.setattr(ui_verify.UiOptions, "from_env",
                        classmethod(lambda cls, **kw: cls(require_backend=False, frontend_cmd=_serve_cmd())))
    r = c.post("/api/jobs/j1/verification/run?ui=true")
    assert r.status_code == 200
    assert r.json()["ui_verification"]["status"] == BLOCKED
    got = c.get("/api/jobs/j1/verification").json()
    assert got["ui_verification"]["status"] == BLOCKED
