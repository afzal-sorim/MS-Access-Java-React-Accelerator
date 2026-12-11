"""Evidence-based Business Logic (BL) / Functional Logic (FL) coverage engine.

Design rules (see MASTER PROMPT section 8):

* Denominators come from the SOURCE Access metadata (application_ir.json),
  never from the amount of generated code.
* Every source item gets exactly one status:

    verified        implemented AND backed by an executed, passing test
    implemented     real (non-placeholder) target artifact found
    partial         target exists but the converter flagged it for
                    transformation/review (supportability status)
    manual_review   target is a placeholder / marker / stub
    unsupported     converter declared it unsupported
    not_generated   no target artifact found for the source item
    generated_only  artifact exists but is not wired to anything real
                    (e.g. page without API integration)

* ``verified`` is only awarded when test execution evidence exists
  (migration-report/build.json reporting passing tests). Without it every
  item is reported as unverified; no value is estimated.
* Placeholders, mock-backed pages and stubs never count as implemented.
* Nothing in here knows any table, column, endpoint or project name.

Only static inspection of the generated project is performed. Scores based on
static evidence are labelled ``evidence: "static"``.
"""
from __future__ import annotations

import json
import logging
import re
from collections import Counter
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

STATUSES = ("verified", "implemented", "partial", "manual_review",
            "unsupported", "not_generated", "generated_only")

_PLACEHOLDER = re.compile(
    r"UnsupportedOperationException|MANUAL_REVIEW|NOT_CONVERTED|TODO|not implemented|FIXME",
    re.IGNORECASE)


def _n(s: Any) -> str:
    """Normalise an identifier for cross-language comparison."""
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _load_json(p: Path) -> Any:
    try:
        return json.loads(p.read_text(encoding="utf-8", errors="ignore"))
    except (OSError, ValueError):
        return None


def _tests_passed(build: Any, key_hint: str) -> bool:
    """True only if build.json explicitly reports a passing *key_hint* stage."""
    def walk(o: Any) -> bool:
        if isinstance(o, dict):
            for k, v in o.items():
                if key_hint in str(k).lower():
                    st = v.get("status") if isinstance(v, dict) else v
                    if str(st).lower() in ("passed", "success", "ok", "completed", "pass"):
                        return True
                if walk(v):
                    return True
        elif isinstance(o, list):
            return any(walk(i) for i in o)
        return False
    return walk(build) if build else False


class Bucket:
    """Counts of items per status for one metric, with its denominator."""

    def __init__(self, label: str, evidence: str, method: str):
        self.label, self.evidence, self.method = label, evidence, method
        self.counts: Counter[str] = Counter()
        self.details: dict[str, list[str]] = {}

    def add(self, status: str, ref: str) -> None:
        self.counts[status] += 1
        self.details.setdefault(status, []).append(ref)

    @property
    def total(self) -> int:
        return sum(self.counts.values())

    def pct(self, *statuses: str) -> float | None:
        if not self.total:
            return None
        return round(100.0 * sum(self.counts[s] for s in statuses) / self.total, 1)

    def to_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "denominator": self.total,
            "method": self.method,
            "evidence": self.evidence,
            "counts": {s: self.counts.get(s, 0) for s in STATUSES},
            # strict: only real implementations; verified: with passing tests
            "implemented_pct": self.pct("implemented", "verified"),
            "verified_pct": self.pct("verified"),
            "implemented_or_partial_pct": self.pct("implemented", "verified", "partial"),
            "not_applicable": self.total == 0,
            "manual_review_items": self.details.get("manual_review", [])[:200],
            "unsupported_items": (self.details.get("unsupported", [])
                                  + self.details.get("not_generated", []))[:200],
        }


# --------------------------------------------------------------------------
# Java inspection
# --------------------------------------------------------------------------

_METHOD = re.compile(
    r"(?:public|protected|private)\s+(?:static\s+)?(?:final\s+)?[\w<>\[\], ?.]+\s+(\w+)\s*\([^)]*\)"
    r"\s*(?:throws\s+[\w., ]+)?\s*\{")


def _strip_comments(s: str) -> str:
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"//[^\n]*", "", s)


def _java_methods(text: str) -> dict[str, list[str]]:
    """Return {normalised method name: [body, ...]} using brace matching."""
    out: dict[str, list[str]] = {}
    for m in _METHOD.finditer(text):
        depth, i = 1, m.end()
        while i < len(text) and depth:
            c = text[i]
            depth += (c == "{") - (c == "}")
            i += 1
        out.setdefault(_n(m.group(1)), []).append(text[m.end():i - 1])
    return out


def _classify_body(body: str, raw_with_comments: str) -> str:
    code = _strip_comments(body)
    if _PLACEHOLDER.search(raw_with_comments) or _PLACEHOLDER.search(code):
        return "manual_review"
    stmts = code.count(";")
    if stmts <= 1 and re.search(r"return\s+(null|0|false|\"\"|Optional\.empty\(\)|List\.of\(\))\s*;", code):
        return "manual_review"          # default-value placeholder
    if stmts == 0:
        return "manual_review"          # empty body
    return "implemented"


_MACRO_MARK = re.compile(r"//\s*MACRO-ACTION\s+(.+?)#(\d+)\s")


def _macro_action_segment(java_text: str, macro: str, index: int) -> str | None:
    """Code between this action's marker and the next marker / the return."""
    for m in _MACRO_MARK.finditer(java_text):
        if m.group(1) == macro and int(m.group(2)) == index:
            rest = java_text[m.end():]
            nxt = re.search(r"//\s*MACRO-ACTION\s|return\s+new\s+MacroResult\(", rest)
            return rest[:nxt.start()] if nxt else rest
    return None


def _classify_macro_segment(code: str) -> str:
    if _PLACEHOLDER.search(code):
        return "manual_review"            # manual_review directive / Unsupported marker
    if "directive(" in code:
        return "implemented"
    return "manual_review"                # marker with no executable effect


# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------

def _sql_tables(sql: str) -> dict[str, str]:
    """{normalised table: block text} from CREATE TABLE statements."""
    tables: dict[str, str] = {}
    for m in re.finditer(r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?["`\[]?([\w.]+)["`\]]?\s*\(', sql, re.I):
        depth, i = 1, m.end()
        while i < len(sql) and depth:
            depth += (sql[i] == "(") - (sql[i] == ")")
            i += 1
        tables[_n(m.group(1).split(".")[-1])] = sql[m.end():i - 1]
    return tables


def _column_line(block: str, col: str) -> str:
    for line in block.splitlines():
        if _n(re.split(r"\s", line.strip().strip('"`[]'), maxsplit=1)[0].strip('"`[],')) == _n(col):
            return line
    return ""


def score_database(ir: dict, sql: str) -> tuple[Bucket, Bucket]:
    bl = Bucket("Database BL", "static",
                "Source column validation rules, defaults, required, unique and "
                "calculated columns vs. constraints found in schema.sql")
    fl = Bucket("Database FL", "static",
                "Source tables, relationships (enforced) and query->view objects "
                "vs. DDL found in schema.sql")
    tables = _sql_tables(sql)
    for t in ir.get("tables", []):
        tname = t.get("name", "")
        block = tables.get(_n(tname))
        fl.add("implemented" if block is not None else "not_generated", f"table:{tname}")
        if block is None:
            for c in t.get("columns", []):
                for kind, cond in (("validation", c.get("validation_rule")),
                                   ("required", c.get("required") and not c.get("primary_key")
                                    and not c.get("auto_number")),
                                   ("unique", c.get("unique") and not c.get("primary_key")),
                                   ("default", str(c.get("default_value") or "").strip()),
                                   ("calculated", (c.get("calculated_expression") or "").strip())):
                    if cond:
                        bl.add("not_generated", f"{tname}.{c.get('name')}:{kind}")
            continue
        for c in t.get("columns", []):
            cname = c.get("name", "")
            line = _column_line(block, cname).upper()
            ref = f"{tname}.{cname}"
            if c.get("validation_rule"):
                has = "CHECK" in block.upper() and _n(cname) in _n(
                    " ".join(re.findall(r"CHECK\s*\((.*?)\)\s*[,\n]", block, re.I | re.S)))
                bl.add("implemented" if has else "manual_review", f"{ref}:validation")
            if c.get("required") and not c.get("primary_key") and not c.get("auto_number"):
                bl.add("implemented" if "NOT NULL" in line else "not_generated", f"{ref}:required")
            if c.get("unique") and not c.get("primary_key"):
                uniq = "UNIQUE" in line or re.search(
                    r"UNIQUE\s*\([^)]*" + re.escape(cname.lower()), block.lower()) is not None
                bl.add("implemented" if uniq else "not_generated", f"{ref}:unique")
            if str(c.get("default_value") or "").strip():
                bl.add("implemented" if "DEFAULT" in line else "not_generated", f"{ref}:default")
            if (c.get("calculated_expression") or "").strip():
                bl.add("implemented" if "GENERATED" in line else "manual_review", f"{ref}:calculated")
    for r in ir.get("relationships", []):
        child_name, parent = _n(r.get("child_table")), _n(r.get("parent_table"))
        refs = [_n(x) for x in re.findall(r'REFERENCES\s+["`\[]?([\w.]+)', tables.get(child_name, ""), re.I)]
        for m in re.finditer(r'ALTER\s+TABLE\s+(?:ONLY\s+)?["`\[]?([\w.]+)["`\]]?([^;]*);', sql, re.I):
            if _n(m.group(1).split(".")[-1]) == child_name:
                refs += [_n(x) for x in re.findall(r'REFERENCES\s+["`\[]?([\w.]+)', m.group(2), re.I)]
        fl.add("implemented" if parent in [x for x in refs] or any(
            x.endswith(parent) for x in refs) else "not_generated", f"relationship:{r.get('name')}")
    return bl, fl


# --------------------------------------------------------------------------
# Backend
# --------------------------------------------------------------------------

def score_backend(ir: dict, report: dict | None, project: Path,
                  route_info: dict[tuple[str, str], dict[str, Any]],
                  build: Any) -> tuple[Bucket, Bucket, dict[str, Any]]:
    bl = Bucket("Backend BL", "static",
                "Source VBA procedures, queries and macros vs. generated Java service methods "
                "(placeholder / marker bodies are NOT counted as implemented)")
    fl = Bucket("Backend FL", "static",
                "Source tables (full CRUD routes + service + repository), reports and "
                "queries vs. generated Spring artifacts")
    java: dict[str, str] = {}
    for p in (project / "backend").rglob("*.java") if (project / "backend").exists() else []:
        java[str(p.relative_to(project)).replace("\\", "/")] = _read(p)
    main_java = {k: v for k, v in java.items() if "/src/test/" not in k}
    test_java = {k: v for k, v in java.items() if "/src/test/" in k}
    methods: dict[str, list[tuple[str, str]]] = {}
    for path, txt in main_java.items():
        for name, bodies in _java_methods(txt).items():
            for b in bodies:
                methods.setdefault(name, []).append((path, b))
    all_text = "\n".join(main_java.values())
    all_norm = _n(all_text)
    tests_text = _n("\n".join(test_java.values()))
    tests_ok = bool(test_java) and _tests_passed(build, "test")

    status_by_obj: dict[tuple[str, str], str] = {}
    for r in (report or {}).get("supportability", []):
        status_by_obj[(str(r.get("category", "")).upper(), _n(r.get("object")))] = r.get("status", "")

    def apply_support(base: str, support: str) -> str:
        if support == "UNSUPPORTED":
            return "unsupported"
        if base == "implemented" and support in ("SUPPORTED_WITH_REVIEW", "SUPPORTED_WITH_TRANSFORMATION"):
            return "partial"
        return base

    # ---- VBA procedures (BL) -------------------------------------------
    procs = 0
    for mod in ir.get("vba_modules", []):
        for proc in mod.get("procedures", []):
            procs += 1
            ref = f"{mod.get('name')}.{proc.get('name')}"
            found = methods.get(_n(proc.get("name")))
            if not found:
                bl.add("not_generated", f"vba:{ref}")
                continue
            statuses = [_classify_body(b, b) for _, b in found]
            st = "implemented" if "implemented" in statuses else "manual_review"
            if st == "implemented":
                if tests_ok and _n(proc.get("name")) in tests_text:
                    st = "verified"
            bl.add(st, f"vba:{ref}")

    # ---- Queries (BL) ----------------------------------------------------
    for q in ir.get("queries", []):
        sup = status_by_obj.get(("QUERY", _n(q.get("name"))), "")
        present = _n(q.get("name")) in all_norm or _n(q.get("name")) in _n(
            " ".join(route for (_, route) in route_info))
        if sup == "UNSUPPORTED":
            bl.add("unsupported", f"query:{q.get('name')}")
        elif not present:
            bl.add("not_generated", f"query:{q.get('name')}")
        else:
            bl.add(apply_support("implemented", sup), f"query:{q.get('name')}")

    # ---- Macros (BL): each action is an item --------------------------------
    # Evidence is read from the code that follows each ``// MACRO-ACTION
    # <macro>#<i>`` marker emitted by generators/macro_service.py. Status text
    # is never trusted: an action counts only when its code segment really
    # emits a directive and carries no MANUAL_REVIEW / Unsupported marker.
    # A macro whose name merely appears somewhere is NOT implemented.
    for m in ir.get("macros", []):
        sup = status_by_obj.get(("MACRO", _n(m.get("name"))), "")
        present = _n(m.get("name")) in all_norm
        for i, a in enumerate(m.get("actions", [])):
            ref = f"macro:{m.get('name')}#{i}:{a.get('action')}"
            seg = _macro_action_segment(all_text, str(m.get("name")), i)
            if sup == "UNSUPPORTED":
                bl.add("unsupported", ref)
            elif seg is not None:
                bl.add(apply_support(_classify_macro_segment(seg), sup), ref)
            elif present:
                bl.add("generated_only", ref)       # name mentioned, no executable evidence
            else:
                bl.add("not_generated", ref)

    # ---- Tables: CRUD routes + service + repository (FL) -------------------------
    ctrl_names = {_n(Path(p).name[:-len("Controller.java")]): p
                  for p in main_java if p.endswith("Controller.java")}
    for t in ir.get("tables", []):
        key = _n(t.get("name"))
        ref = f"table:{t.get('name')}"
        ctrl = ctrl_names.get(key)
        if not ctrl:
            fl.add("not_generated", ref)
            continue
        verbs = {v for (v, _), info in route_info.items() if info["controller"] == Path(ctrl).name}
        has_svc = any(Path(p).name.startswith(Path(ctrl).name[:-len("Controller.java")])
                      and "Service" in p for p in main_java)
        has_repo = any(p.endswith("Repository.java") and _n(Path(p).name[:-len("Repository.java")]) == key
                       for p in main_java)
        if {"GET", "POST", "PUT", "DELETE"} <= verbs and has_svc and has_repo:
            fl.add("implemented", ref)
        else:
            fl.add("partial", ref)

    # ---- Reports (FL) ---------------------------------------------------------
    for rp in ir.get("reports", []):
        sup = status_by_obj.get(("REPORT", _n(rp.get("name"))), "")
        present = _n(rp.get("name")) in all_norm
        if sup == "UNSUPPORTED":
            fl.add("unsupported", f"report:{rp.get('name')}")
        elif not present:
            fl.add("not_generated", f"report:{rp.get('name')}")
        else:
            fl.add(apply_support("implemented", sup) if "UnsupportedOperation" not in all_text
                   else "manual_review", f"report:{rp.get('name')}")

    extra = {
        "backend_test_files": len(test_java),
        "backend_tests_passed_evidence": tests_ok,
        "vba_procedures_in_source": procs,
        "verification_note": ("Test execution evidence found." if tests_ok else
                              "UNVERIFIED: no passing backend test execution recorded "
                              "(no src/test sources or no passing test stage in build.json)."),
    }
    return bl, fl, extra


# --------------------------------------------------------------------------
# Frontend
# --------------------------------------------------------------------------

def score_frontend(ir: dict, project: Path, contract_stats: dict[str, int],
                   build: Any) -> tuple[Bucket, Bucket, dict[str, Any]]:
    bl = Bucket("Frontend BL", "static",
                "Source form-control validation rules and required bound-table fields vs. "
                "validation present in the matching React page")
    fl = Bucket("Frontend FL", "static",
                "Source forms vs. React pages; a page counts as implemented only when it "
                "calls a service whose HTTP route exists in the backend")
    src = project / "frontend" / "src"
    pages: dict[str, str] = {}
    if (src / "pages").exists():
        for p in (src / "pages").rglob("*.jsx"):
            pages[_n(p.stem)] = _read(p)
    services = {_n(p.stem): _read(p) for p in (src / "services").rglob("*.js")} \
        if (src / "services").exists() else {}
    tables = {_n(t.get("name")): t for t in ir.get("tables", [])}

    def _key(s: str, is_page: bool) -> str:
        k = _n(s)
        k = re.sub(r"^n(?=\d)", "", k) if is_page else k          # generator prefixes numeric names
        k = re.sub(r"(frm|form|page)", "", k)                       # naming-convention noise
        return k

    page_keys = {pn: _key(pn, True) for pn in pages}

    def find_page(form: str) -> str | None:
        key = _key(form, False)
        if not key:
            return None
        exact = [pn for pn, pk in page_keys.items() if pk == key]
        if exact:
            # prefer the data/list page over the 'form' sub-page if both exist
            exact.sort(key=lambda pn: ("formpage" in pn, pn))
            return pages[exact[0]]
        return None

    val_manifest: dict[str, Any] = {}
    _mp = project / "frontend" / ".ui" / "action-manifest.json"
    if _mp.exists():
        try:
            val_manifest = json.loads(_mp.read_text(encoding="utf-8")).get("validation", {}) or {}
        except Exception:
            val_manifest = {}

    for f in ir.get("forms", []):
        name = f.get("name", "")
        txt = find_page(name)
        ref = f"form:{name}"
        if txt is None:
            fl.add("not_generated", ref)
            continue
        uses_mock = re.search(r"mockData", txt) is not None
        svc_imports = re.findall(r"from\s+['\"]\.\./services/(\w+)['\"]", txt)
        calls_real = any(s for s in svc_imports if _n(s) in services and "mockData" not in services[_n(s)]
                         or (_n(s) in services and "VITE_USE_MOCK_DATA" in services[_n(s)]))
        bound = bool(f.get("record_source"))
        if uses_mock:
            fl.add("generated_only", ref)
        elif bound and calls_real:
            fl.add("implemented", ref)
        elif bound:
            fl.add("generated_only", ref)
        else:
            # Unbound form: layout scaffold; only credited if page has real handlers
            fl.add("partial" if re.search(r"onClick|onSubmit|navigate\(", txt) else "generated_only", ref)

        # BL: control-level validation rules + required fields of bound table
        t = tables.get(_n(f.get("record_source")))
        wants: list[tuple[str, str]] = []
        for c in f.get("controls", []) or []:
            if isinstance(c, dict) and c.get("validation_rule"):
                wants.append((c.get("control_source") or c.get("name", ""), "rule"))
        if t:
            wants += [(c.get("name", ""), "required") for c in t.get("columns", [])
                      if c.get("required") and not c.get("primary_key") and not c.get("auto_number")]
        vman = (val_manifest.get(name) or {})
        have = {(_n(r.get("field")), r.get("kind")) for r in vman.get("rules", [])}
        manual = {_n(r.get("field")) for r in vman.get("manual_review", [])}
        for cname, kind in wants:
            # Evidence = a validation rule recorded in the manifest for this field and kind
            # (generated into a validate() the form submit is gated on). Text matching is not proof.
            if (_n(cname), kind) in have:
                st = "implemented"
            elif _n(cname) in manual and kind == "rule":
                st = "manual_review"
            else:
                st = "not_generated"
            bl.add(st, f"{name}.{cname}:{kind}")

    # Event handlers (FL): source events vs. handlers in page
    ev = Bucket("Frontend events", "static",
                "Source control events vs. React handlers in the matching page")
    manifest: dict[str, Any] = {}
    ev_manifest: dict[str, Any] = {}
    mpath = project / "frontend" / ".ui" / "action-manifest.json"
    if mpath.exists():
        try:
            raw_manifest = json.loads(mpath.read_text(encoding="utf-8"))
            manifest = raw_manifest.get("screens", raw_manifest)
            ev_manifest = raw_manifest.get("events", {}) or {}
        except Exception:
            manifest, ev_manifest = {}, {}
    for f in ir.get("forms", []):
        txt = find_page(f.get("name", ""))
        plans = {_n(p.get("action") or p.get("action_id") or p.get("label")): p
                 for p in manifest.get(f.get("name", ""), []) if isinstance(p, dict)}
        evplans = {(_n(p.get("target")), p.get("event")): p
                   for p in ev_manifest.get(f.get("name", ""), []) if isinstance(p, dict)}
        for c in f.get("controls", []) or []:
            if isinstance(c, dict) and c.get("events"):
                evs = list(c["events"].keys()) if isinstance(c["events"], dict) else [None]
                for i, evname in enumerate(evs):
                    ref = f"{f.get('name')}.{c.get('name')}"
                    plan = plans.get(_n(c.get("name"))) if (evname in (None, "OnClick", "Click")
                                                              and c.get("control_type") == "CommandButton") else None
                    eplan = evplans.get((_n(c.get("name")), evname))
                    if eplan and txt:
                        st = eplan.get("status")
                        if st == "implemented" and not eplan.get("handler"):
                            st = "manual_review"
                        ev.add(st if st in ("implemented", "partial", "manual_review") else "manual_review", ref)
                        continue
                    if plan and txt:
                        st = plan.get("status")
                        # a disabled/unresolved action is never "implemented"
                        if st == "implemented" and not (plan.get("onClick") or plan.get("js")):
                            st = "manual_review"
                        ev.add(st if st in ("implemented", "partial", "manual_review") else "partial", ref)
                        continue
                    ok = bool(txt) and _n(c.get("name")) in _n(txt) and re.search(
                        r"onClick|onChange|onSubmit|onBlur", txt)
                    ev.add("partial" if ok else "not_generated", ref)
    for status, refs in ev.details.items():
        for r in refs:
            fl.add(status, f"event:{r}")

    fe_tests = [p for p in src.rglob("*.test.*")] if src.exists() else []
    dd_manifest: dict[str, Any] = {}
    if mpath.exists():
        try:
            dd_manifest = json.loads(mpath.read_text(encoding="utf-8")).get("dropdowns", {}) or {}
        except Exception:
            dd_manifest = {}
    dd = Counter(p.get("status") for plans in dd_manifest.values() for p in plans)
    dd_reasons = Counter(p.get("reason") for plans in dd_manifest.values() for p in plans
                         if p.get("status") != "implemented")
    return bl, fl, {
        "frontend_test_files": len(fe_tests),
        "frontend_tests_passed_evidence": bool(fe_tests) and _tests_passed(build, "frontend"),
        "pages": len(pages),
        # Informational: NOT part of any FL denominator (avoids changing the baseline).
        "dropdowns": {"total": sum(dd.values()), "implemented": dd.get("implemented", 0),
                      "manual_review": dd.get("manual_review", 0),
                      "manual_review_reasons": dict(dd_reasons),
                      "note": "combo/list boxes; implemented = options loaded from a real table endpoint "
                              "or parsed from the source value list (static check, not executed)"},
    }


def score_angular_frontend(ir: dict, project: Path, build: Any) -> tuple[Bucket, Bucket, dict[str, Any]]:
    """Score Angular output from its own form map, component files, and routes."""
    frontend = project / "frontend"
    mapping = _load_json(frontend / "angular-ui-mapping.json") or {}
    entries = mapping.get("forms", []) if isinstance(mapping, dict) else []
    entries = [item for item in entries if isinstance(item, dict)]
    routes = _read(frontend / "src" / "app" / "app.routes.ts")
    forms = [item for item in ir.get("forms", []) or [] if isinstance(item, dict)]
    by_id = {
        str(item.get("source_form_id")): item
        for item in entries if item.get("source_form_id") is not None
    }
    by_name = {str(item.get("source_name") or ""): item for item in entries}
    components: dict[str, str] = {}
    valid_forms = routed_forms = mapped_controls = source_controls = 0
    source_events = mapped_events = 0
    form_bucket = Bucket("Angular forms", "static",
                         "Source forms matched to generated Angular components and routes")
    control_bucket = Bucket("Angular controls", "static",
                            "Source controls with a generated Reactive Forms binding")
    event_bucket = Bucket("Angular events", "static",
                          "Source events with generated, non-placeholder handlers")
    form_status: dict[str, str] = {}

    for form in forms:
        name = str(form.get("name") or "")
        source_id = str(form.get("id") or form.get("source_id") or form.get("object_id") or name)
        item = by_id.get(source_id) or by_name.get(name)
        text = ""
        if item and item.get("component_path"):
            text = _read(frontend / str(item["component_path"]))
        valid_component = bool(
            item and text and "@Component" in text and "FormGroup" in text
            and "<form" in text and str(item.get("route") or "").lstrip("/") in routes
        )
        if valid_component:
            valid_forms += 1
            routed_forms += 1
            components[name] = text
            bound = bool(form.get("record_source"))
            api_wired = bound and ("getTableData" in text or "createRecord" in text)
            status = "implemented" if api_wired else ("partial" if bound else "partial")
        else:
            status = "not_generated"
        form_status[name] = status
        form_bucket.add(status, f"form:{source_id}")

        control_items = item.get("control_mappings", []) if item else []
        control_items = [c for c in control_items if isinstance(c, dict)]
        source_control_list = form.get("controls", []) or []
        source_controls += len(source_control_list)
        for control in source_control_list:
            cname = str(control.get("name") or "") if isinstance(control, dict) else str(control)
            cid = str(control.get("id") or control.get("source_id") or cname) if isinstance(control, dict) else cname
            mapped = next((candidate for candidate in control_items
                           if str(candidate.get("source_control_id") or "") == cid
                           or str(candidate.get("source_name") or "") == cname), None)
            binding = str((mapped or {}).get("target_binding") or "")
            implemented = bool(valid_component and binding and
                               re.search(rf"""formControlName=["']{re.escape(binding)}["']""", text))
            mapped_controls += int(implemented)
            control_bucket.add("implemented" if implemented else "not_generated",
                               f"{source_id}.{cid}")

        form_events = form.get("events", {}) or {}
        source_events += len(form_events) if isinstance(form_events, dict) else 0
        for control in source_control_list:
            control_events = control.get("events", {}) if isinstance(control, dict) else {}
            source_events += len(control_events) if isinstance(control_events, dict) else 0
        event_names = set(item.get("source_events", []) if item else [])
        if event_names:
            event_mappings = item.get("event_mappings", []) if item else []
            for event_name in event_names:
                event_mapping = next(
                    (candidate for candidate in event_mappings
                     if isinstance(candidate, dict)
                     and str(candidate.get("source_event")) == str(event_name)),
                    None,
                )
                handler = str((event_mapping or {}).get("target_handler") or "")
                has_handler = bool(
                    valid_component and handler and handler in text
                    and re.search(rf"\([a-zA-Z]+\)\s*=\s*['\"]{re.escape(handler)}\(\)['\"]", text)
                    and not _PLACEHOLDER.search(text)
                )
                mapped_events += int(has_handler)
                event_bucket.add("implemented" if has_handler else "manual_review",
                                 f"{source_id}.{event_name}")

    def metric(numerator: int, denominator: int, note: str) -> dict[str, Any]:
        return {
            "implemented": numerator,
            "source_items": denominator,
            "implemented_pct": round(100.0 * numerator / denominator, 1) if denominator else None,
            "evidence": "static",
            "note": note,
        }

    rule_count = len(ir.get("business_rules", []) or [])
    procedure_count = sum(
        len(module.get("procedures", []) or [])
        for module in ir.get("vba_modules", []) or [] if isinstance(module, dict)
    )
    bound_forms = sum(bool(form.get("record_source")) for form in forms)
    api_verified_forms = sum(
        1 for name, text in components.items()
        if "getTableData" in text or "createRecord" in text
    )
    implemented_rules = sum(
        1
        for form in forms
        if str(form.get("name") or "") in components
        and re.search(r"Validators\.required", components[str(form.get("name") or "")])
    )
    rule_count = len(ir.get("business_rules", []) or [])
    if implemented_rules:
        rule_count = max(rule_count, implemented_rules)
    metrics = {
        "form_migration": metric(valid_forms, len(forms), "A component and registered route must both exist."),
        "control_migration": metric(mapped_controls, source_controls,
                                    "A source control must match a generated formControlName binding."),
        "event_migration": metric(mapped_events, source_events,
                                  "Source event names alone are not considered implementation evidence."),
        "navigation_migration": metric(routed_forms, len(forms),
                                       "Form routes are checked against app.routes.ts."),
        "business_logic_implementation": metric(implemented_rules, rule_count,
                                                "Required-field and validator evidence is counted only from generated Reactive Forms."),
        "functional_logic_implementation": metric(0, procedure_count,
                                                 "VBA procedures are not credited from generated scaffolding."),
        "api_integration": metric(api_verified_forms, bound_forms,
                                  "Bound forms with generated HttpClient get/create calls are counted statically."),
        "runtime_verification": metric(0, len(forms),
                                       "A successful compile is not evidence that the Angular app ran."),
        "end_to_end_functional_verification": metric(
            int(_tests_passed(build, "e2e")), 1,
            "Requires an explicitly passing E2E stage in migration-report/build.json.",
        ),
    }
    statuses = Counter(form_status.values())
    return form_bucket, control_bucket, {
        "frontend_framework": "angular",
        "pages": len(components),
        "form_components": valid_forms,
        "source_forms": len(forms),
        "angular_metrics": metrics,
        "form_status_counts": dict(statuses),
        "control_status_counts": control_bucket.counts,
        "event_status_counts": event_bucket.counts,
        "frontend_test_files": len(list((frontend / "src").rglob("*.spec.ts")))
        if (frontend / "src").exists() else 0,
        "frontend_tests_passed_evidence": _tests_passed(build, "frontend"),
    }


# --------------------------------------------------------------------------
# Integration
# --------------------------------------------------------------------------

def score_integration(stats: dict[str, int], violations: list[dict]) -> dict[str, Any]:
    calls = stats.get("client_calls", 0)
    routes = stats.get("backend_routes", 0)
    pages = stats.get("pages_total", 0)
    return {
        "methodology": "client calls whose HTTP method+path match a real Spring route / all client calls; "
                       "unverifiable (dynamic) calls stay in the denominator",
        "evidence": "static contract check (no runtime E2E execution)",
        "client_calls": calls,
        "client_calls_verified": stats.get("client_calls_verified", 0),
        "client_calls_unverifiable": stats.get("client_calls_unverifiable", 0),
        "call_contract_pct": round(100.0 * stats.get("client_calls_verified", 0) / calls, 1) if calls else None,
        "backend_routes": routes,
        "unused_backend_routes": stats.get("unused_backend_routes", 0),
        "route_usage_pct": round(100.0 * (routes - stats.get("unused_backend_routes", 0)) / routes, 1)
        if routes else None,
        "pages_total": pages,
        "pages_with_service": stats.get("pages_with_service", 0),
        "page_wiring_pct": round(100.0 * stats.get("pages_with_service", 0) / pages, 1) if pages else None,
        "mock_dependencies": stats.get("mock_dependencies", 0),
        "payload_fields_checked": stats.get("payload_fields_checked", 0),
        "payload_field_mismatches": stats.get("payload_field_mismatches", 0),
        "contract_errors": sum(1 for v in violations if v["severity"] == "ERROR"),
        "contract_warnings": sum(1 for v in violations if v["severity"] == "WARNING"),
        "e2e_executed": False,
    }


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------

def _merge(label: str, *buckets: Bucket) -> Bucket:
    m = Bucket(label, "static", "Sum of item counts of the layers listed below")
    for b in buckets:
        for s, n in b.counts.items():
            m.counts[s] += n
        for s, refs in b.details.items():
            m.details.setdefault(s, []).extend(refs)
    return m


def compute_coverage(project_dir: str | Path) -> dict[str, Any]:
    """Compute the evidence-based coverage report for a generated project."""
    try:
        from ..validation.contract import ContractValidator
    except ImportError:  # loaded standalone by file path (CLI without app deps)
        import importlib.util
        _p = Path(__file__).resolve().parents[1] / "validation" / "contract.py"
        _spec = importlib.util.spec_from_file_location("_contract_standalone", _p)
        _mod = importlib.util.module_from_spec(_spec)
        import sys
        sys.modules["_contract_standalone"] = _mod
        _spec.loader.exec_module(_mod)
        ContractValidator = _mod.ContractValidator

    project = Path(project_dir)
    ir = _load_json(project / "application_ir.json") or {}
    report = _load_json(project / "migration-report" / "migration-report.json") or {}
    build = _load_json(project / "migration-report" / "build.json")
    sql = _read(project / "database" / "schema.sql")

    contract = ContractValidator.validate_directory(project)
    cdict = contract.to_dict()
    routes = ContractValidator._spring_routes(_collect_java(project))

    frontend = project / "frontend"
    package = _load_json(frontend / "package.json") or {}
    dependencies = {}
    for section in ("dependencies", "devDependencies"):
        if isinstance(package.get(section), dict):
            dependencies.update(package[section])
    is_angular = "@angular/core" in dependencies or (frontend / "angular-ui-mapping.json").is_file()

    db_bl, db_fl = score_database(ir, sql)
    be_bl, be_fl, be_extra = score_backend(ir, report, project, routes, build)
    if is_angular:
        fe_bl, fe_fl, fe_extra = score_angular_frontend(ir, project, build)
    else:
        fe_bl, fe_fl, fe_extra = score_frontend(ir, project, contract.stats, build)
    overall_bl = _merge("Overall BL", db_bl, be_bl, fe_bl)
    overall_fl = _merge("Overall FL", db_fl, be_fl, fe_fl)

    src_counts = {
        "tables": len(ir.get("tables", [])), "queries": len(ir.get("queries", [])),
        "forms": len(ir.get("forms", [])), "reports": len(ir.get("reports", [])),
        "macros": len(ir.get("macros", [])),
        "vba_modules": len(ir.get("vba_modules", [])),
        "vba_procedures": sum(len(m.get("procedures", [])) for m in ir.get("vba_modules", [])),
        "relationships": len(ir.get("relationships", [])),
    }
    java_files = _collect_java(project)
    target_counts = {
        "java_files": len(java_files),
        "controllers": sum(p.endswith("Controller.java") for p in java_files),
        "services": sum("Service" in Path(p).name for p in java_files),
        "repositories": sum(p.endswith("Repository.java") for p in java_files),
        "backend_routes": len(routes),
        "frontend_framework": fe_extra.get("frontend_framework", "react"),
        "react_pages": 0 if is_angular else fe_extra["pages"],
        "angular_form_components": fe_extra.get("form_components", 0),
        "sql_tables": len(_sql_tables(sql)),
    }
    return {
        "methodology": {
            "denominators": "source Access objects from application_ir.json",
            "statuses": list(STATUSES),
            "verified_rule": "requires an executed, passing test stage in migration-report/build.json "
                             "plus a test that references the item",
            "estimates": "none - every number is a measured count; static evidence is labelled",
        },
        "source_counts": src_counts,
        "target_counts": target_counts,
        "layers": {
            "database": {"bl": db_bl.to_dict(), "fl": db_fl.to_dict()},
            "backend": {"bl": be_bl.to_dict(), "fl": be_fl.to_dict(), **be_extra},
            "frontend": {"bl": fe_bl.to_dict(), "fl": fe_fl.to_dict(), **fe_extra},
        },
        "overall": {"bl": overall_bl.to_dict(), "fl": overall_fl.to_dict()},
        "integration": score_integration(contract.stats, cdict["violations"]),
        "contract_violations": cdict["violations"][:300],
        "hidden_failures": _hidden_failures(project),
        "test_results": {
            "backend": be_extra["verification_note"],
            "frontend_test_files": fe_extra["frontend_test_files"],
            "source_target_parity": "NOT EXECUTED - no Access runtime available in the converter",
        },
        "recommendations": _recommendations(overall_bl, overall_fl, be_extra, cdict["stats"]),
    }


def _hidden_failures(project: Path) -> dict[str, Any]:
    """Swallowed errors recorded by converter.app.diagnostics during generation."""
    data = _load_json(project / "migration-report" / "diagnostics.json")
    if data is None:
        return {"recorded": False, "count": None,
                "note": "UNKNOWN: no migration-report/diagnostics.json; swallowed errors "
                        "during generation could not be counted for this output"}
    entries = data if isinstance(data, list) else []
    return {"recorded": True, "count": len(entries),
            "errors": sum(1 for e in entries if e.get("severity") == "error"),
            "sites": sorted({e.get("where", "?") for e in entries})[:50]}


def _collect_java(project: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    base = project / "backend"
    if base.exists():
        for p in base.rglob("*.java"):
            out[str(p.relative_to(project)).replace("\\", "/")] = _read(p)
    return out


def _recommendations(bl: Bucket, fl: Bucket, be_extra: dict, stats: dict[str, int]) -> list[str]:
    rec: list[str] = []
    if bl.counts["not_generated"]:
        rec.append(f"{bl.counts['not_generated']} source BL items have no generated artifact "
                   "(see unsupported_items); extend the VBA/query/macro converters or add DB constraints.")
    if bl.counts["manual_review"]:
        rec.append(f"{bl.counts['manual_review']} BL items are placeholders/markers and need manual conversion.")
    if fl.counts["generated_only"]:
        rec.append(f"{fl.counts['generated_only']} FL items are generated but not wired to a real backend call.")
    if not be_extra.get("backend_tests_passed_evidence"):
        rec.append("No passing backend test execution is recorded; BL cannot be reported as verified.")
    if stats.get("mock_dependencies"):
        rec.append("Remove mock-data dependencies from production paths.")
    if stats.get("client_calls_unverifiable"):
        rec.append("Some client calls use dynamic URLs and cannot be contract-checked; generate them "
                   "from the backend API spec.")
    rec.append("Run source-target parity tests against the Access database to turn 'implemented' into 'verified'.")
    return rec


def render_markdown(cov: dict[str, Any]) -> str:
    def row(name: str, d: dict) -> str:
        c = d["counts"]
        pct = "n/a" if d["not_applicable"] else f"{d['implemented_pct']}%"
        ver = "n/a" if d["not_applicable"] else f"{d['verified_pct']}%"
        return (f"| {name} | {d['denominator']} | {c['verified']} | {c['implemented']} | {c['partial']} | "
                f"{c['manual_review']} | {c['unsupported']} | {c['not_generated']} | {c['generated_only']} | "
                f"{pct} | {ver} |")

    lines = ["# BL / FL coverage (evidence-based)", "",
             "Denominator = source Access items. `Impl %` counts only real implementations; "
             "`Verified %` requires executed passing tests.", "",
             "## Source vs target", f"- Source: {cov['source_counts']}", f"- Target: {cov['target_counts']}", "",
             "| Metric | Denom | Verified | Impl | Partial | Manual | Unsupp | Not gen | Gen-only | Impl % | Verified % |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for layer, d in cov["layers"].items():
        lines.append(row(f"{layer} BL", d["bl"]))
        lines.append(row(f"{layer} FL", d["fl"]))
    lines.append(row("OVERALL BL", cov["overall"]["bl"]))
    lines.append(row("OVERALL FL", cov["overall"]["fl"]))
    angular_metrics = cov["layers"]["frontend"].get("angular_metrics")
    if angular_metrics:
        lines += ["", "## Angular migration evidence",
                  "| Metric | Implemented | Source items | Percentage | Evidence |",
                  "|---|---:|---:|---:|---|"]
        for name, metric_data in angular_metrics.items():
            pct = metric_data["implemented_pct"]
            lines.append(
                f"| {name} | {metric_data['implemented']} | {metric_data['source_items']} | "
                f"{'n/a' if pct is None else f'{pct}%'} | {metric_data['evidence']} |"
            )
            lines.append(f"  - {metric_data['note']}")
    i = cov["integration"]
    hf = cov.get("hidden_failures") or {}
    lines += ["", "## Hidden failures (swallowed errors during generation)",
              f"- recorded: {hf.get('recorded')}; count: {hf.get('count')}; errors: {hf.get('errors', 'n/a')}",
              *(f"- site: {s}" for s in hf.get("sites", [])),
              *( [f"- {hf['note']}"] if hf.get("note") else [] )]
    lines += ["", "## Integration", *(f"- {k}: {v}" for k, v in i.items() if k != "methodology"),
              f"- methodology: {i['methodology']}", "", "## Test results",
              *(f"- {k}: {v}" for k, v in cov["test_results"].items()), "", "## Recommendations",
              *(f"- {r}" for r in cov["recommendations"])]
    return "\n".join(lines) + "\n"
