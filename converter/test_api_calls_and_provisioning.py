"""API-call capture, report rendering and Maven provisioning switches (no browser, no network)."""
from __future__ import annotations

import json

from converter.app.verification import browser_exec, provision, report_html
from converter.app.verification.models import FAIL, PASS
from converter.app.verification.store import VerificationStore


def _log(method, params):
    return {"message": json.dumps({"message": {"method": method, "params": params}})}


class FakeDriver:
    def __init__(self, entries):
        self.entries = entries

    def get_log(self, kind):
        assert kind == "performance"
        return self.entries


def test_drain_api_calls_records_status_and_ignores_non_xhr_and_preflight():
    entries = [
        _log("Network.requestWillBeSent", {"requestId": "1", "type": "XHR", "request": {"method": "GET", "url": "http://h/api/a"}}),
        _log("Network.responseReceived", {"requestId": "1", "response": {"status": 200}}),
        _log("Network.requestWillBeSent", {"requestId": "2", "type": "Fetch", "request": {"method": "POST", "url": "http://h/api/b"}}),
        _log("Network.responseReceived", {"requestId": "2", "response": {"status": 500}}),
        _log("Network.requestWillBeSent", {"requestId": "3", "type": "Fetch", "request": {"method": "GET", "url": "http://h/api/c"}}),
        _log("Network.loadingFailed", {"requestId": "3", "errorText": "net::ERR_CONNECTION_REFUSED"}),
        _log("Network.requestWillBeSent", {"requestId": "4", "type": "Document", "request": {"method": "GET", "url": "http://h/"}}),
        _log("Network.requestWillBeSent", {"requestId": "5", "type": "Fetch", "request": {"method": "OPTIONS", "url": "http://h/api/a"}}),
    ]
    sink: list = []
    browser_exec.drain_api_calls(FakeDriver(entries), sink)
    assert [(c["method"], c["status"], c["result"]) for c in sink] == [("GET", 200, PASS), ("POST", 500, FAIL), ("GET", 0, FAIL)]
    assert sink[2]["error"] == "net::ERR_CONNECTION_REFUSED"


def test_drain_is_a_noop_without_sink_or_driver():
    browser_exec.drain_api_calls(None, [])
    browser_exec.drain_api_calls(FakeDriver([]), None)


def test_provisioning_can_be_disabled(monkeypatch, tmp_path):
    monkeypatch.setenv("VERIFY_TOOLS_DIR", str(tmp_path))
    monkeypatch.setenv("VERIFY_AUTO_PROVISION", "0")
    path, why = provision.ensure_maven()
    assert path is None and "disabled" in why


def test_api_calls_are_rendered_escaped(tmp_path):
    ui = {"status": FAIL, "run_id": "r", "checks": [], "api_summary": {"total": 1, "passed": 0, "failed": 1},
          "api_calls": [{"method": "GET", "url": "http://h/<script>", "status": 500, "result": FAIL, "error": "HTTP 500"}]}
    html = report_html._ui_section(ui, VerificationStore(tmp_path), "r")
    assert "API calls: 0 succeeded, 1 failed of 1" in html and "<script>" not in html and "&lt;script&gt;" in html
