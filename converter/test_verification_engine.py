"""Tests of the verification engine's own machinery (not migration verification results).

The HTTP adapter is exercised against a real in-process HTTP server so that the
adapter's PASS / FAIL / NEEDS_REVIEW decisions are themselves verified: a correct
server must pass, a deliberately faulty one must fail - proving the adapter cannot
report success without evidence.
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.verification.adapters import ColumnMeta, ConstraintMeta, SchemaMeta, TableMeta, T_INT, T_STR
from app.verification.dbexec import DbExecutor
from app.verification.http_exec import HttpBackend, RouteRunner, index_routes
from app.verification.metrics import compute_metrics
from app.verification.models import BLOCKED, FAIL, NEEDS_REVIEW, PASS
from app.verification.sqlscript import split_statements


# ------------------------------------------------------------------ SQL splitting
def test_apostrophe_in_comment_does_not_open_a_string():
    sql = "-- List of FCNA BC's\nCREATE TABLE a (x int);\nINSERT INTO a VALUES (1);"
    assert [s for _, s in split_statements(sql)] == ["CREATE TABLE a (x int)", "INSERT INTO a VALUES (1)"]


def test_escaped_quotes_semicolons_and_dollar_quotes_stay_inside_their_statement():
    sql = "INSERT INTO t VALUES ('it''s; fine');\nCREATE FUNCTION f() RETURNS int AS $$ select 1; $$ LANGUAGE sql;"
    stmts = [s for _, s in split_statements(sql)]
    assert len(stmts) == 2 and "it''s; fine" in stmts[0] and "select 1;" in stmts[1]


def test_statement_line_numbers_are_reported():
    sql = "CREATE TABLE a (x int);\n\n-- c\nCREATE TABLE b (y int);"
    assert [ln for ln, _ in split_statements(sql)] == [1, 4]


# ------------------------------------------------------------------ fake backends
def _meta() -> SchemaMeta:
    cols = [ColumnMeta("item_id", T_INT, "integer", False, None, generated=True, int_max=2**31 - 1),
            ColumnMeta("item_name", T_STR, "varchar", False, None, max_length=20)]
    t = TableMeta("items", cols, [ConstraintMeta("pk", "items_pk", ["item_id"])])
    return SchemaMeta({"items": t})


def _server(bug: str = ""):
    store: dict[int, dict] = {}
    seq = {"n": 0}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):  # silence
            pass

        def _send(self, code, obj=None):
            raw = json.dumps(obj).encode() if obj is not None else b""
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}")

        def do_GET(self):
            parts = self.path.strip("/").split("/")
            if parts == ["api", "items"]:
                return self._send(200, list(store.values()))
            rec = store.get(int(parts[-1]))
            return self._send(200, rec) if rec else self._send(404, {"message": "nf"})

        def do_POST(self):
            body = self._body()
            if not body.get("itemName") and bug != "no-validation":
                return self._send(400, {"message": "itemName required"})
            seq["n"] += 1
            rec = {"itemId": seq["n"], "itemName": body.get("itemName")}
            if bug != "not-persisted":
                store[seq["n"]] = rec
            return self._send(201, rec)

        def do_PUT(self):
            i = int(self.path.rsplit("/", 1)[1])
            body = self._body()
            if bug != "update-ignored":
                store[i] = {**store[i], **body}
            return self._send(200, store[i])

        def do_DELETE(self):
            i = int(self.path.rsplit("/", 1)[1])
            if bug != "delete-ignored":
                store.pop(i, None)
            return self._send(204)

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class _Ex:
    """Minimal stand-in for DbExecutor: the runner only needs meta, value(), ev and log."""
    def __init__(self):
        self.meta, self.ev, self.log = _meta(), [], []
        self._n = 0

    def value(self, col):
        self._n += 1
        return f"v{self._n}"


ROUTES = index_routes([
    {"verb": "GET", "path": "/items", "table": "items"}, {"verb": "GET", "path": "/items/{}", "table": "items"},
    {"verb": "POST", "path": "/items", "table": "items"}, {"verb": "PUT", "path": "/items/{}", "table": "items"},
    {"verb": "DELETE", "path": "/items/{}", "table": "items"}])


def _run(bug: str, **p):
    srv = _server(bug)
    try:
        runner = RouteRunner(HttpBackend(f"http://127.0.0.1:{srv.server_port}"), _Ex(), ROUTES)
        return runner.run({"table": "items", **p})
    finally:
        srv.shutdown()


@pytest.mark.parametrize("p", [
    dict(verb="GET", path="/items"), dict(verb="GET", path="/items/{}"), dict(verb="POST", path="/items"),
    dict(verb="POST", path="/items", omit="item_name"), dict(verb="PUT", path="/items/{}"),
    dict(verb="DELETE", path="/items/{}")])
def test_correct_backend_passes_every_scenario(p):
    status, exp, act, err = _run("", **p)
    assert status == PASS, (exp, act, err)


@pytest.mark.parametrize("bug,p", [
    ("not-persisted", dict(verb="POST", path="/items")),
    ("no-validation", dict(verb="POST", path="/items", omit="item_name")),
    ("update-ignored", dict(verb="PUT", path="/items/{}")),
    ("delete-ignored", dict(verb="DELETE", path="/items/{}"))])
def test_faulty_backend_is_reported_as_failure_not_success(bug, p):
    status, *_ = _run(bug, **p)
    assert status == FAIL


def test_unreachable_backend_is_blocked_never_passed():
    runner = RouteRunner(HttpBackend("http://127.0.0.1:9", timeout=1), _Ex(), ROUTES)
    status, *_ = runner.run({"verb": "GET", "path": "/items/{}", "table": "items"})
    assert status in (BLOCKED, FAIL) and status != PASS


def test_unknown_entity_needs_review_instead_of_guessing():
    status, *_ = _run("", verb="POST", path="/items", table="")
    assert status == NEEDS_REVIEW


# ------------------------------------------------------------------ metrics
def _f(fid, module, kind, tests, eligible=True):
    return {"id": fid, "module": module, "kind": kind, "eligible": eligible, "coverage_refs": [],
            "status": "PASS" if tests and all(t == "PASS" for t in tests) else "FAIL",
            "tests": [{"test_id": f"{fid}::{i}", "status": s} for i, s in enumerate(tests)]}


def test_functionality_and_test_level_coverage_are_separate_and_exclude_non_pass():
    run = {"run_id": "r", "functionalities": [
        _f("a", "database", "fl", ["PASS", "PASS"]),
        _f("b", "database", "fl", ["PASS", "BLOCKED"]),
        _f("c", "backend", "fl", ["BLOCKED"]),
        _f("d", "database", "fl", ["SKIPPED"], eligible=False)]}
    m = compute_metrics(run)["verified_fl"]
    assert m["eligible"] == 3 and m["verified"] == 1               # functionality level: only 'a'
    tl = m["test_level"]
    assert tl["applicable"] == 5 and tl["passed"] == 3 and tl["blocked"] == 2
    assert tl["verified_pct"] == 60.0                              # 3 / 5, blocked stays in the denominator


def test_duplicate_test_ids_cannot_inflate_coverage():
    f = _f("a", "database", "fl", ["PASS"])
    f["tests"] = f["tests"] * 3
    assert compute_metrics({"run_id": "r", "functionalities": [f]})["verified_fl"]["test_level"]["applicable"] == 1
