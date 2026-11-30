"""Orchestrates one verification run for a generated migration job.

    discover -> generate plans -> prepare isolated environment -> execute ->
    compare expected/actual -> store evidence -> metrics

The engine is independent of the migration pipeline: it only reads the job
directory (``application_ir.json``, ``database/schema.sql``, ``backend/``,
``frontend/``) and writes into ``migration-report/verification``.
"""
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Optional

from .adapters import AdapterUnavailable, DatabaseAdapter, SchemaMeta, detect_adapter
from .dbexec import DbExecutor
from .http_exec import BackendHandle, RouteRunner, index_routes, resolve_backend
from .inventory import detect_toolchain, discover, route_table_index
from .metrics import aggregate_status, apply_staleness, compute_metrics
from .models import FAIL, NOT_TESTED, PARTIAL, PASS, STALE
from .store import VerificationStore
from .util import compute_fingerprints

logger = logging.getLogger(__name__)


def _read_scope(job_dir: Path) -> dict[str, bool]:
    scope = {"frontend": True, "backend": True, "database": True}
    try:
        data = json.loads((job_dir / ".scope.json").read_text(encoding="utf-8"))
        scope.update({k: bool(v) for k, v in data.items() if k in scope})
    except (OSError, ValueError):
        pass
    return scope


def run_verification(job_dir: str | Path, *, job_id: Optional[str] = None,
                     rerun: Optional[Iterable[str]] = None,
                     adapter_cls: Optional[type[DatabaseAdapter]] = None,
                     ui: bool = False, ui_options: Optional[Any] = None) -> dict[str, Any]:
    """Execute verification for *job_dir* and persist the run.

    ``rerun``: iterable of statuses (e.g. ``["FAIL", "BLOCKED"]``); only
    functionalities currently in one of these statuses (or STALE) are executed
    again, all other results are carried over from the latest run.

    ``ui``: also run the Selenium UI verification (see :mod:`.ui_verify`) once the backend is
    available; the outcome is stored as ``run["ui_verification"]``.  Without ``ui`` the workflow is
    unchanged and an earlier UI result is carried over (never dropped, never executed twice).
    """
    job = Path(job_dir)
    ir_path = job / "application_ir.json"
    if not ir_path.exists():
        raise FileNotFoundError(f"{ir_path} not found - not a migration output directory")
    ir = json.loads(ir_path.read_text(encoding="utf-8"))
    scope = _read_scope(job)
    schema_path = job / "database" / "schema.sql"
    sql = schema_path.read_text(encoding="utf-8", errors="ignore") if schema_path.exists() else ""
    store = VerificationStore(job)
    log: list[str] = []
    started = datetime.now(timezone.utc)
    run_id = f"{started:%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:6]}"      # known up front: UI evidence is stored under it
    log.append(f"-- verification run for job {job_id or job.name} started {started.isoformat()}")

    env: dict[str, Any] = {"scope": scope, "database": {}}
    meta: Optional[SchemaMeta] = None
    adapter: Optional[DatabaseAdapter] = None
    db_blocker = ""
    script_errors: list[dict] = []
    if not scope.get("database", True):
        db_blocker = "database layer is outside the selected migration scope"
    elif not sql.strip():
        db_blocker = "no database/schema.sql was generated for this job"
    else:
        cls = adapter_cls or detect_adapter(sql)
        if cls is None:
            db_blocker = "could not detect the SQL dialect of schema.sql"
        else:
            env["database"]["dialect"] = cls.dialect
            ok, why = cls.availability()
            if not ok:
                db_blocker = why
            else:
                adapter = cls()
                try:
                    adapter.open()
                    env["database"]["server"] = getattr(adapter, "server_version", "")
                    try:
                        script = adapter.execute_script(sql)
                        env["database"]["schema_statements"] = {
                            "total": script.total, "applied": script.applied, "failed": script.failed}
                        env["database"]["schema_errors"] = script.errors[:50]
                        env["database"]["schema_applied"] = script.failed == 0
                        script_errors = script.errors
                        meta = adapter.introspect()
                        env["database"]["tables_in_target"] = len(meta.tables)
                        log.append(f"-- schema.sql: {script.applied}/{script.total} statements applied "
                                   f"({script.failed} failed); {len(meta.tables)} tables, {len(meta.views)} views")
                        for e in script.errors[:50]:
                            log.append(f"-- schema.sql line {e['line']}: {e['error']} | {e['statement'][:120]}")
                        if script.applied == 0 and script.failed:
                            db_blocker = "no statement of schema.sql could be applied: " + script.errors[0]["error"]
                    except Exception as exc:  # noqa: BLE001
                        env["database"]["schema_applied"] = False
                        db_blocker = f"schema.sql failed to apply on {cls.dialect}: {adapter.describe_error(exc)}"
                        log.append("-- " + db_blocker)
                except AdapterUnavailable as exc:
                    db_blocker = str(exc)
                    adapter = None
                except Exception as exc:  # noqa: BLE001
                    db_blocker = f"database adapter failed to start: {type(exc).__name__}: {exc}"
                    adapter = None
    env["database"]["blocker"] = db_blocker
    toolchain = detect_toolchain(job)
    env["toolchain"] = toolchain

    # Backend execution adapter: a reachable backend (VERIFY_BACKEND_URL) or one started against the
    # isolated database.  When neither exists the backend tests are BLOCKED with the reason.
    if not scope.get("backend", True):
        backend = BackendHandle(blocker="backend layer is outside the selected migration scope")
    else:
        try:
            conn, conn_why = (adapter.connection_info() if adapter is not None
                              and hasattr(adapter, "connection_info") else (None, "no database adapter"))
            backend = resolve_backend(job, toolchain, conn, conn_why)
        except Exception as exc:  # noqa: BLE001
            backend = BackendHandle(blocker=f"backend execution adapter failed: {type(exc).__name__}: {exc}")
    env["backend"] = {**backend.detail, "mode": backend.mode, "blocker": backend.blocker}
    ex = None
    ui_result: Optional[dict[str, Any]] = None
    previous: Optional[dict[str, Any]] = None
    out: list[dict[str, Any]] = []

    try:
        funcs = discover(ir, job, meta, scope, toolchain, db_blocker, backend_blocker=backend.blocker)
        previous = store.load_latest() if rerun is not None else None
        fingerprints = compute_fingerprints(job)
        carried: dict[str, dict] = {}
        if previous:
            apply_staleness(previous, fingerprints)
            want = {s.upper() for s in rerun or []} | {STALE}
            for pf in previous.get("functionalities", []):
                if pf["status"] not in want and pf.get("tests"):
                    carried[pf["id"]] = pf

        ex = DbExecutor(adapter, meta, ir, log, db_blocker, script_errors)
        if backend.http is not None:
            ex.api = RouteRunner(backend.http, ex, index_routes(route_table_index(funcs)))
        for f in funcs:
            d = f.to_dict()
            d.pop("plan", None)
            if f.eligible and f.id in carried:
                d["tests"] = carried[f.id]["tests"]
                d["carried_over_from"] = previous.get("run_id")
            elif f.eligible:
                ex.run_functionality(f)
                d["tests"] = [t.to_dict() for t in f.tests]
                d["notes"] = f.notes
            for t in d["tests"]:
                t["log_ref"] = str(store.evidence_path("__RUN__").name).replace("__RUN__", "{run_id}")
            for t in d["tests"]:
                t["log_ref"] = str(store.evidence_path("__RUN__").name).replace("__RUN__", "{run_id}")
            d["status"], d["status_reason"] = (aggregate_status(d["tests"]) if f.eligible
                                              else (NOT_TESTED, f.exclusion_reason))
            out.append(d)
        if ui:
            ui_result = _run_ui_stage(job, backend, scope, ui_options, log, store, run_id)
    finally:
        if ex is not None and ex.api is not None:
            log.extend("-- " + n for n in ex.api.cleanup())
        backend.close()
        if adapter is not None:
            adapter.close()

    for d in out:
        for t in d["tests"]:
            t["log_ref"] = f"evidence/{run_id}.log"
    run: dict[str, Any] = {
        "run_id": run_id, "job_id": job_id or job.name, "generated_at": started.isoformat(),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "scope": scope, "environment": env, "fingerprints": fingerprints,
        "rerun_of": (previous or {}).get("run_id") if rerun is not None else None,
        "functionalities": out,
    }
    ui_section = _carry_ui(ui_result, store, rerun, fingerprints)
    if ui_section is not None:
        run["ui_verification"] = ui_section
    m = compute_metrics(run)
    run["summary"] = {"verified_fl": m["verified_fl"]["display"], "verified_bl": m["verified_bl"]["display"],
                      "tests": m["tests"]}
    if ui_section is not None:
        run["summary"]["ui"] = {"status": ui_section["status"], "checks": ui_section.get("summary", {}),
                                "carried_over_from": ui_section.get("carried_over_from")}
    store.save_run(run, log)
    logger.info("verification run %s for %s: FL %s, BL %s", run_id, run["job_id"],
                m["verified_fl"]["display"], m["verified_bl"]["display"])
    return run


def _run_ui_stage(job: Path, backend: BackendHandle, scope: dict[str, bool], options: Optional[Any],
                  log: list[str], store: VerificationStore, run_id: str) -> dict[str, Any]:
    """Selenium UI verification; imported lazily so the plain workflow never depends on Selenium."""
    from .ui_verify import UiOptions, run_ui_verification
    opts = options if isinstance(options, UiOptions) else UiOptions.from_env()
    return run_ui_verification(job, backend=backend, scope=scope, options=opts, log=log, run_dir=store.root,
                               screenshot_dir=store.screenshot_dir(run_id), run_id=run_id)


def _carry_ui(ui_result: Optional[dict[str, Any]], store: VerificationStore, rerun: Optional[Iterable[str]],
              fingerprints: dict[str, str]) -> Optional[dict[str, Any]]:
    """The UI section to store: the fresh result, or the previous one carried over when ``--ui`` was not
    requested (so earlier evidence is preserved), marked STALE when the generated code changed since."""
    fresh = ui_result is not None
    if fresh:
        ui_result["fingerprints"] = {k: fingerprints.get(k) for k in ("backend", "frontend", "integration")}
        return ui_result
    prev = (store.load_latest() or {}).get("ui_verification")
    if not prev:
        return None
    prev = dict(prev)
    prev.setdefault("carried_over_from", (store.load_latest() or {}).get("run_id"))
    old = prev.get("fingerprints") or {}
    if prev.get("status") in (PASS, FAIL, PARTIAL) and any(
            old.get(k) is not None and fingerprints.get(k) != old.get(k) for k in ("backend", "frontend")):
        prev["status_before_stale"] = prev["status"]
        prev["status"] = STALE
        prev["reason"] = "generated code changed since the UI verification ran - rerun with --ui"
    return prev


def load_metrics(job_dir: str | Path, implementation: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Metrics from the latest stored run, with staleness evaluated against the files on disk."""
    job = Path(job_dir)
    run = VerificationStore(job).load_latest()
    if run:
        apply_staleness(run, compute_fingerprints(job))
    return compute_metrics(run, implementation)
