"""Dynamic functionality discovery + metadata-driven test planning.

Functionality is discovered from three real sources, never from a hardcoded
list:

* the SOURCE Access metadata (``application_ir.json``): tables, columns,
  keys, defaults, validation rules, relationships, queries, forms, VBA, macros
* the TARGET database, introspected through a ``DatabaseAdapter`` after the
  generated ``schema.sql`` was applied to an isolated database
* the generated backend/frontend projects (controller routes, pages)

Each functionality carries a *plan*: a list of test specs (plain dicts) that
the executors interpret.  Nothing here knows a table, column, form, endpoint
or application name.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Optional

from .adapters import SchemaMeta, TableMeta
from .models import BLOCKED, NEEDS_REVIEW, NOT_TESTED, Functionality
from .util import norm


def spec(case: str, description: str, op: str, **params: Any) -> dict[str, Any]:
    return {"case": case, "description": description, "op": op, "params": params}


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def find_target_table(meta: Optional[SchemaMeta], name: str) -> Optional[TableMeta]:
    if not meta:
        return None
    key = norm(name)
    for t in meta.tables.values():
        if norm(t.name) == key:
            return t
    return None


def _col_flags(c: dict) -> dict[str, Any]:
    """Same predicates as coverage_engine.score_database so refs line up."""
    return {
        "required": bool(c.get("required") and not c.get("primary_key") and not c.get("auto_number")),
        "unique": bool(c.get("unique") and not c.get("primary_key")),
        "default": str(c.get("default_value") or "").strip(),
        "rule": c.get("validation_rule"),
        "calculated": (c.get("calculated_expression") or "").strip(),
    }


def find_tool(name: str) -> Optional[str]:
    """Locate an executable: PATH first, then JAVA_HOME / MAVEN_HOME / M2_HOME and any
    tool folders listed in VERIFY_TOOLS_DIR (os.pathsep separated; each may hold <tool>/bin)."""
    import os
    import shutil
    exts = ["", ".exe", ".cmd", ".bat"] if os.name == "nt" else [""]
    for ext in exts:
        hit = shutil.which(name + ext)
        if hit:
            return hit
    roots: list[Path] = []
    for var in ("JAVA_HOME", "MAVEN_HOME", "M2_HOME"):
        if os.environ.get(var):
            roots.append(Path(os.environ[var]))
    for d in filter(None, os.environ.get("VERIFY_TOOLS_DIR", "").split(os.pathsep)):
        base = Path(d)
        if base.is_dir():
            roots.append(base)
            roots.extend(p for p in sorted(base.iterdir()) if p.is_dir())
    for root in roots:
        for ext in exts:
            cand = root / "bin" / (name + ext)
            if cand.is_file():
                return str(cand)
    return None


def _auto_maven(job):
    """Download Maven (SHA-512 verified) when a backend needs it and none is installed."""
    if job is None or not (Path(job) / "backend" / "pom.xml").exists():
        return None
    from .provision import ensure_maven
    return ensure_maven()[0]


def detect_toolchain(job: Optional[Path] = None) -> dict[str, Any]:
    """Tools available here.  With a job, the JDK is chosen to satisfy that project's own pom.xml."""
    import importlib.util
    import shutil
    tc = {
        "java": find_tool("java"),
        "maven": find_tool("mvn") or _auto_maven(job),
        "gradle": shutil.which("gradle") or shutil.which("gradle.bat"),
        "node": shutil.which("node"),
        "npm": shutil.which("npm") or shutil.which("npm.cmd"),
        "playwright": bool(importlib.util.find_spec("playwright")),
    }
    pom = Path(job) / "backend" / "pom.xml" if job else None
    if pom is not None and pom.exists():
        from .toolchain import java_assessment
        ja = java_assessment(pom)           # Maven was already located above by find_tool("mvn")
        tc["java_required"], tc["java_installed"] = ja["required"], ja["installed"]
        tc["java_blocker"] = ja["blocker"]
        if ja["selected"]:
            tc["java"], tc["java_home"], tc["java_version"] = (ja["selected"]["java"], ja["selected"]["home"],
                                                              ja["selected"]["major"])
    return tc


def _backend_blocker(tc: dict[str, Any], project: Path) -> str:
    """Why generated Java code cannot be executed here ('' when it can)."""
    if not (project / "backend").exists():
        return "no backend project was generated for this job"
    missing = []
    if not tc.get("java"):
        missing.append("a JDK (java)")
    if not (tc.get("maven") or tc.get("gradle")):
        missing.append("a build tool (Maven or Gradle)")
    if missing:
        return ("generated Spring backend cannot be built or started: missing "
                + " and ".join(missing) + " on this machine")
    if tc.get("java_blocker"):
        return "generated Spring backend cannot be built: " + tc["java_blocker"]
    return ""


def _frontend_blocker(tc: dict[str, Any], project: Path, backend_blocker: str) -> str:
    if not (project / "frontend").exists():
        return "no frontend project was generated for this job"
    reasons = []
    if backend_blocker:
        reasons.append("the backend the pages call cannot be started (" + backend_blocker + ")")
    if not tc.get("playwright"):
        reasons.append("no browser automation runtime (Playwright) is installed")
    if not tc.get("node"):
        reasons.append("Node.js is not installed")
    return "; ".join(reasons)


def _required_input_column(table: dict) -> str:
    """First NOT NULL column without default that a client must supply (never a key/identity column)."""
    for c in table.get("columns", []) or []:
        fl = _col_flags(c)
        if fl["required"] and not fl["default"] and not c.get("primary_key") and not c.get("auto_increment"):
            return c.get("name", "")
    return ""


def route_table_index(funcs: list[Functionality]) -> list[dict]:
    """[{verb, path, table}] of every discovered, entity-resolved route (input of http_exec.index_routes)."""
    out = []
    for f in funcs:
        for s in f.plan:
            p = s.get("params", {})
            if s.get("op") == "backend_call" and p.get("table") and not p.get("omit"):
                out.append({"verb": p["verb"], "path": p["path"], "table": p["table"]})
    return out


def _spring_routes(project: Path) -> list[tuple[str, str, str]]:
    """[(verb, path, controller)] from the generated controllers (reuses ContractValidator)."""
    try:
        from ..validation.contract import ContractValidator
    except ImportError:  # pragma: no cover
        return []
    java: dict[str, str] = {}
    base = project / "backend"
    if base.exists():
        for p in base.rglob("*.java"):
            try:
                java[str(p.relative_to(project)).replace("\\", "/")] = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
    try:
        routes = ContractValidator._spring_routes(java)
    except Exception:  # noqa: BLE001
        return []
    return sorted((v, p, info.get("controller", "")) for (v, p), info in routes.items())


# --------------------------------------------------------------------------
# discovery
# --------------------------------------------------------------------------

def discover(ir: dict, project: Path, meta: Optional[SchemaMeta], scope: dict[str, bool],
             toolchain: dict[str, Any], db_blocker: str = "",
             backend_blocker: Optional[str] = None) -> list[Functionality]:
    out: list[Functionality] = []
    seen: set[str] = set()

    def add(f: Functionality) -> Functionality:
        if f.id in seen:               # duplicate prevention: one functionality per id
            return next(x for x in out if x.id == f.id)
        seen.add(f.id)
        out.append(f)
        return f

    tables = ir.get("tables", []) or []
    do_db = scope.get("database", True)

    # ---------------- DATABASE -------------------------------------------------
    if do_db:
        for t in tables:
            tname = t.get("name", "")
            tgt = find_target_table(meta, tname)
            tgt_name = tgt.name if tgt else ""
            excluded = ""
            if str(t.get("role", "")).upper() == "SYSTEM":
                excluded = "Access system table - intentionally not generated"
            cols = t.get("columns", []) or []
            crud = add(Functionality(
                id=f"db:crud:{tname}", module="database", kind="fl", category="table-crud",
                name=f"CRUD on {tname}", source=f"table:{tname}", target=tgt_name,
                eligible=not excluded, exclusion_reason=excluded,
                coverage_refs=[f"table:{tname}"]))
            crud.plan = [
                spec("insert", "Insert a generated row (all parent rows created first)", "crud_insert", table=tname),
                spec("select", "Read the inserted row back and compare every column", "crud_select", table=tname),
                spec("update", "Update one non-key column and read it back", "crud_update", table=tname),
                spec("delete", "Delete the row and confirm it is gone", "crud_delete", table=tname),
            ]
            mp = add(Functionality(
                id=f"db:map:{tname}", module="database", kind="fl", category="source-target-mapping",
                name=f"Source-to-target schema mapping of {tname}", source=f"table:{tname}",
                target=tgt_name, eligible=not excluded, exclusion_reason=excluded,
                coverage_refs=[f"table:{tname}"]))
            mp.plan = [
                spec("columns", "Every source column exists in the target table", "map_columns", table=tname),
                spec("types", "Target column types are compatible with the Access types", "map_types", table=tname),
                spec("pk", "Primary key of source equals primary key of target", "map_pk", table=tname),
            ]
            if any(c.get("primary_key") for c in cols) or (tgt and tgt.pk):
                pk = add(Functionality(
                    id=f"db:pk:{tname}", module="database", kind="bl", category="primary-key",
                    name=f"Primary key uniqueness on {tname}", source=f"table:{tname}", target=tgt_name,
                    eligible=not excluded, exclusion_reason=excluded))
                pk.plan = [spec("duplicate", "Inserting a duplicate primary key is rejected", "pk_duplicate", table=tname)]
            for c in cols:
                cname = c.get("name", "")
                fl = _col_flags(c)
                base = dict(module="database", kind="bl", source=f"{tname}.{cname}", target=tgt_name,
                            eligible=not excluded, exclusion_reason=excluded)
                if fl["required"]:
                    f = add(Functionality(id=f"db:required:{tname}.{cname}", category="required",
                                          name=f"NOT NULL on {tname}.{cname}",
                                          coverage_refs=[f"{tname}.{cname}:required"], **base))
                    f.plan = [spec("null", "Inserting NULL into a required column is rejected",
                                   "required_null", table=tname, column=cname)]
                if fl["unique"]:
                    f = add(Functionality(id=f"db:unique:{tname}.{cname}", category="unique",
                                          name=f"UNIQUE on {tname}.{cname}",
                                          coverage_refs=[f"{tname}.{cname}:unique"], **base))
                    f.plan = [spec("duplicate", "Inserting a duplicate value is rejected",
                                   "unique_duplicate", table=tname, column=cname)]
                if fl["default"]:
                    f = add(Functionality(id=f"db:default:{tname}.{cname}", category="default",
                                          name=f"DEFAULT on {tname}.{cname}",
                                          coverage_refs=[f"{tname}.{cname}:default"], **base))
                    f.plan = [spec("default", "Omitting the column yields the source default value",
                                   "default_omitted", table=tname, column=cname, source_default=fl["default"])]
                if fl["rule"]:
                    f = add(Functionality(id=f"db:rule:{tname}.{cname}", category="validation-rule",
                                          name=f"Validation rule on {tname}.{cname}",
                                          coverage_refs=[f"{tname}.{cname}:validation"], **base))
                    f.plan = [spec("rule", "Values violating the source validation rule are rejected, valid ones accepted",
                                   "rule_boundary", table=tname, column=cname, rule=str(fl["rule"]))]
                if fl["calculated"]:
                    f = add(Functionality(id=f"db:calc:{tname}.{cname}", category="calculated",
                                          name=f"Calculated column {tname}.{cname}",
                                          coverage_refs=[f"{tname}.{cname}:calculated"], **base))
                    f.plan = [spec("calculated", "Calculated value equals the Access expression result",
                                   "needs_review", reason=("Access expression semantics cannot be evaluated "
                                                           f"without the Access runtime: {fl['calculated']}"))]
        for r in ir.get("relationships", []) or []:
            rn = r.get("name", "")
            f = add(Functionality(
                id=f"db:fk:{rn}", module="database", kind="fl", category="relationship",
                name=f"Relationship {rn}: {r.get('parent_table')} -> {r.get('child_table')}",
                source=f"relationship:{rn}", target=r.get("child_table", ""),
                coverage_refs=[f"relationship:{rn}"]))
            f.plan = [
                spec("exists", "A foreign key constraint enforces the relationship in the target",
                     "fk_exists", relationship=r),
                spec("orphan", "A child row pointing at a missing parent is rejected", "fk_orphan", relationship=r),
                spec("valid", "A child row with an existing parent is accepted", "fk_valid", relationship=r),
            ]
        # target-only foreign keys (not described by an Access relationship)
        if meta:
            known = {(norm(r.get("child_table")), norm(r.get("parent_table")),
                      tuple(norm(x) for x in r.get("child_columns", []))) for r in ir.get("relationships", []) or []}
            src_tables = {norm(t.get("name")) for t in tables}
            for tm in meta.tables.values():
                if norm(tm.name) not in src_tables:
                    continue
                for con in tm.constraints:
                    if con.kind != "fk":
                        continue
                    key = (norm(tm.name), norm(con.ref_table), tuple(norm(x) for x in con.columns))
                    if key in known:
                        continue
                    rel = {"name": con.name, "child_table": tm.name, "parent_table": con.ref_table,
                           "child_columns": con.columns, "parent_columns": con.ref_columns}
                    f = add(Functionality(
                        id=f"db:fk:{con.name}", module="database", kind="fl", category="relationship",
                        name=f"Foreign key {con.name} (target-only)", source="(not in Access relationships)",
                        target=tm.name))
                    f.plan = [spec("orphan", "A child row pointing at a missing parent is rejected", "fk_orphan", relationship=rel),
                              spec("valid", "A child row with an existing parent is accepted", "fk_valid", relationship=rel)]

    # ---------------- BACKEND --------------------------------------------------
    tc = toolchain
    # An execution adapter (running backend) decides availability; the toolchain check is the fallback.
    be_block = backend_blocker if backend_blocker is not None else _backend_blocker(tc, project)
    do_be = scope.get("backend", True)
    if do_be and (project / "backend").exists():
        ir_by_key = {norm(t.get("name")): t.get("name", "") for t in tables}
        for verb, path, ctrl in _spring_routes(project):
            base = re.sub(r"Controller(\.java)?$", "", ctrl)
            entity = ir_by_key.get(norm(base), "")
            refs = [f"table:{entity}"] if entity else []
            f = add(Functionality(
                id=f"be:route:{verb} {path}", module="backend", kind="fl", category="api-endpoint",
                name=f"{verb} {path}", source=base, target=ctrl, coverage_refs=refs))
            f.plan = [spec("call", "Call the endpoint on the running backend and validate status/body/DB state",
                           "backend_call", verb=verb, path=path, table=entity, blocker=be_block)]
            if verb == "POST" and entity:
                req = _required_input_column(next((t for t in tables if t.get("name") == entity), {}))
                if req:
                    f.plan.append(spec("validation", f"Request without required column '{req}' is rejected (4xx)",
                                       "backend_call", verb=verb, path=path, table=entity, omit=req,
                                       blocker=be_block))
        for q in ir.get("queries", []) or []:
            qn = q.get("name", "")
            f = add(Functionality(
                id=f"be:query:{qn}", module="backend", kind="bl", category="query",
                name=f"Query {qn}", source=f"query:{qn}", coverage_refs=[f"query:{qn}"]))
            view = None
            if meta:
                view = next((v for v in meta.views if norm(v) == norm(qn)), None)
            f.target = view or ""
            f.plan = [spec("executes", "Query is valid and executes against the live schema", "view_select",
                           query=qn, view=view or "", blocker=be_block),
                      spec("parity", "Result rows equal the Access query result", "needs_review",
                           reason="no Access source data / approved result set is available to compare against")]
        for m in ir.get("vba_modules", []) or []:
            for p in m.get("procedures", []) or []:
                f = add(Functionality(
                    id=f"be:vba:{m.get('name')}.{p.get('name')}", module="backend", kind="bl", category="vba-procedure",
                    name=f"VBA {m.get('name')}.{p.get('name')}", source=f"vba:{m.get('name')}.{p.get('name')}",
                    coverage_refs=[f"vba:{m.get('name')}.{p.get('name')}"]))
                f.plan = [spec("behaviour", "Generated Java reproduces the VBA behaviour for approved inputs",
                               "needs_review",
                               reason=("no approved source behaviour (expected outputs) exists for this procedure"
                                       + ("; generated Java also cannot be executed: " + be_block if be_block else "")))]
        for mac in ir.get("macros", []) or []:
            for i, a in enumerate(mac.get("actions", []) or []):
                f = add(Functionality(
                    id=f"be:macro:{mac.get('name')}#{i}", module="backend", kind="bl", category="macro-action",
                    name=f"Macro {mac.get('name')} action {i} ({a.get('action')})",
                    source=f"macro:{mac.get('name')}#{i}:{a.get('action')}",
                    coverage_refs=[f"macro:{mac.get('name')}#{i}:{a.get('action')}"]))
                f.plan = [spec("behaviour", "Macro action produces the same effect in the migrated app", "needs_review",
                               reason="Access macro behaviour cannot be executed or approved automatically")]

    # ---------------- FRONTEND / INTEGRATION -----------------------------------
    forms = ir.get("forms", []) or []
    fe_block = _frontend_blocker(tc, project, be_block)
    if scope.get("frontend", True) and forms:
        for fm in forms:
            fname = fm.get("name", "")
            f = add(Functionality(
                id=f"fe:form:{fname}", module="frontend", kind="fl", category="form",
                name=f"Form {fname}", source=f"form:{fname}", coverage_refs=[f"form:{fname}"]))
            f.plan = [spec("interact", "Open the page, use its controls and verify rendered data / validation",
                           "frontend_run", form=fname, blocker=fe_block)]
            if fm.get("record_source"):
                w = add(Functionality(
                    id=f"int:workflow:{fname}", module="integration", kind="fl", category="workflow",
                    name=f"UI->API->DB workflow of {fname}", source=f"form:{fname}"))
                w.plan = [spec("workflow", "Enter data in the form, submit, verify HTTP response and stored row",
                               "frontend_run", form=fname, blocker=fe_block)]
    return out
