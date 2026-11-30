"""Evidence-based analysis of compiled (.accde/.mde) Access applications.

Compiled files carry no VBA source. This module never invents code: it
only cross-references metadata that was actually extracted (forms, reports,
controls, event properties, macros, queries, tables) and classifies every
finding with a provenance status.

Provenance statuses
    EXTRACTED     read directly from the database
    OBSERVED      seen through runtime behaviour (set by runtime probes)
    RECONSTRUCTED derived from sufficient extracted evidence (e.g. a macro
                  whose actions are fully known)
    PARTIAL       some facts known, behaviour incomplete
    NOT_EVIDENCED required information is unavailable (e.g. stripped VBA)
"""
from __future__ import annotations

import re
from typing import Any

EXTRACTED = "EXTRACTED"
OBSERVED = "OBSERVED"
RECONSTRUCTED = "RECONSTRUCTED"
PARTIAL = "PARTIAL"
NOT_EVIDENCED = "NOT_EVIDENCED"

COMPILED_EXTENSIONS = (".accde", ".mde")

_TABLE_REF = re.compile(r"\b(?:FROM|JOIN|INTO|UPDATE)\s+(\[[^\]]+\]|[A-Za-z_][\w$]*)", re.I)
_MACRO_ACTION = re.compile(r'Action\s*=\s*"([^"]+)"', re.I)
_MACRO_ARG = re.compile(r'Argument\s*=\s*"([^"]*)"', re.I)
_FUNC_CALL = re.compile(r"^=?\s*([A-Za-z_]\w*)\s*\(", re.I)
_BUILTINS = {"sum", "count", "avg", "min", "max", "iif", "nz", "dlookup", "dcount", "dsum",
             "format", "date", "now", "left", "right", "mid", "len", "trim", "cstr", "clng",
             "cdbl", "int", "round", "abs", "year", "month", "day", "isnull", "datediff",
             "dateadd", "dmax", "dmin", "davg", "first", "last", "switch", "choose"}


def is_compiled(path: str) -> bool:
    return str(path).lower().endswith(COMPILED_EXTENSIONS)


def referenced_objects(sql_or_name: str | None) -> list[str]:
    """Names of tables/queries referenced by a RecordSource/RowSource/SQL string."""
    if not sql_or_name:
        return []
    text = sql_or_name.strip()
    found = [m.strip("[]") for m in _TABLE_REF.findall(text)]
    if not found and re.fullmatch(r"\[?[\w \-$]+\]?", text):
        found = [text.strip("[]")]  # bare table/query name
    return sorted(set(found))


def _macro_actions(source: str | None) -> list[dict]:
    if not source:
        return []
    actions, args = [], _MACRO_ARG.findall(source)
    for idx, action in enumerate(_MACRO_ACTION.findall(source)):
        actions.append({"action": action, "argument": args[idx] if idx < len(args) else None})
    return actions


def _classify_handler(handler: str, macros: dict[str, dict], module_names: set[str]) -> dict:
    """Classify one event-property value without guessing the behaviour."""
    h = handler.strip()
    if h.lower() == "[event procedure]":
        return {"kind": "event_procedure", "status": NOT_EVIDENCED,
                "missing": "VBA body of this procedure is stripped from the compiled file"}
    if h.startswith("="):
        m = _FUNC_CALL.match(h)
        fn = m.group(1) if m else None
        in_project = bool(fn) and any(fn.lower() == n.lower() for n in module_names)
        return {"kind": "function_call", "function": fn, "status": PARTIAL,
                "missing": f"body of function {fn or h} is not available"}
    macro = macros.get(h.lower())
    if macro is not None:
        actions = _macro_actions(macro.get("source"))
        if actions:
            return {"kind": "macro", "macro": macro["name"], "actions": actions,
                    "status": RECONSTRUCTED}
        return {"kind": "macro", "macro": macro["name"], "status": PARTIAL,
                "missing": "macro definition could not be read"}
    return {"kind": "unknown", "value": h, "status": NOT_EVIDENCED,
            "missing": "handler target not found among extracted macros"}


def analyze_compiled(payload: dict) -> dict:
    """Build the evidence model for a compiled application from extracted metadata."""
    macros = {(m.get("name") or "").lower(): m for m in payload.get("macros", [])}
    tables = {t["name"].lower() for t in payload.get("tables", [])}
    queries = {q["name"].lower(): q for q in payload.get("queries", [])}
    module_names = {m.get("name", "") for m in payload.get("modules", [])}

    def resolve(dep: str) -> dict:
        key = dep.lower()
        if key in tables:
            return {"name": dep, "type": "TABLE"}
        if key in queries:
            return {"name": dep, "type": "QUERY",
                    "depends_on": referenced_objects(queries[key].get("sql"))}
        return {"name": dep, "type": "UNRESOLVED"}

    events: list[dict] = []
    rules: list[dict] = []
    navigation: list[dict] = []
    dependencies: list[dict] = []
    limitations: list[dict] = []
    logic: list[dict] = []

    for kind, key in (("FORM", "forms"), ("REPORT", "reports")):
        for obj in payload.get(key, []):
            owner = obj["name"]
            if obj.get("record_source"):
                dependencies.append({
                    "owner": owner, "owner_type": kind, "property": "RecordSource",
                    "targets": [resolve(d) for d in referenced_objects(obj["record_source"])],
                    "status": EXTRACTED})
            if obj.get("extraction_mode") == "runtime":
                limitations.append({"owner": owner, "owner_type": kind, "status": PARTIAL,
                                    "detail": "design view unavailable; runtime properties only"})
            if obj.get("extraction_mode") == "none":
                limitations.append({"owner": owner, "owner_type": kind, "status": NOT_EVIDENCED,
                                    "detail": "object could not be opened in design or runtime view"})
            for ev, handler in (obj.get("events") or {}).items():
                c = _classify_handler(handler, macros, module_names)
                events.append({"owner": owner, "owner_type": kind, "control": None, "event": ev,
                               "handler": handler, **c})
            for ctl in obj.get("controls", []):
                cname = ctl.get("name")
                if ctl.get("control_source"):
                    cs = ctl["control_source"]
                    if cs.startswith("="):
                        logic.append({"owner": owner, "control": cname, "type": "CALCULATION",
                                      "expression": cs, "status": EXTRACTED})
                if ctl.get("validation_rule"):
                    rules.append({"owner": owner, "owner_type": kind, "control": cname,
                                  "rule": ctl["validation_rule"],
                                  "text": ctl.get("validation_text"), "status": EXTRACTED})
                if ctl.get("row_source"):
                    dependencies.append({
                        "owner": owner, "owner_type": kind, "control": cname,
                        "property": "RowSource",
                        "targets": [resolve(d) for d in referenced_objects(ctl["row_source"])],
                        "status": EXTRACTED})
                if ctl.get("source_object"):
                    navigation.append({"from": owner, "control": cname, "type": "SUBFORM",
                                       "to": ctl["source_object"],
                                       "link_child": ctl.get("link_child_fields"),
                                       "link_master": ctl.get("link_master_fields"),
                                       "status": EXTRACTED})
                for ev, handler in (ctl.get("events") or {}).items():
                    c = _classify_handler(handler, macros, module_names)
                    events.append({"owner": owner, "owner_type": kind, "control": cname,
                                   "event": ev, "handler": handler, **c})
                if ctl.get("extraction_error"):
                    limitations.append({"owner": owner, "owner_type": kind, "control": cname,
                                        "control_type": ctl.get("control_type"),
                                        "status": PARTIAL, "detail": ctl["extraction_error"]})

    # Macro actions: navigation and data operations that are fully evidenced.
    for ev in events:
        if ev["kind"] != "macro":
            continue
        for act in ev.get("actions", []):
            name = act["action"].lower()
            if name in ("openform", "openreport", "openquery"):
                navigation.append({"from": ev["owner"], "control": ev["control"],
                                   "event": ev["event"], "type": act["action"],
                                   "to": act["argument"], "status": RECONSTRUCTED})
            elif name in ("runsql", "setvalue", "applyfilter", "gotorecord", "deleterecord"):
                logic.append({"owner": ev["owner"], "control": ev["control"], "event": ev["event"],
                              "type": f"MACRO_{act['action'].upper()}",
                              "detail": act["argument"], "status": RECONSTRUCTED})
            else:
                logic.append({"owner": ev["owner"], "control": ev["control"], "event": ev["event"],
                              "type": f"MACRO_{act['action'].upper()}",
                              "detail": act["argument"], "status": PARTIAL})

    for ev in events:
        if ev["status"] in (PARTIAL, NOT_EVIDENCED):
            logic.append({"owner": ev["owner"], "control": ev["control"], "event": ev["event"],
                          "type": "EVENT_HANDLER", "status": ev["status"],
                          "missing": ev.get("missing")})

    original_vba = [m for m in payload.get("modules", [])
                    if (m.get("source") or "").strip()
                    and m.get("extraction_strategy") != "SynthesizedFromCompiled"]
    summary: dict[str, int] = {}
    for item in logic:
        summary[item["status"]] = summary.get(item["status"], 0) + 1

    operations = reconstruct_operations(payload, resolve, queries)
    for item in logic:
        _attach(item, "event/macro/control metadata", "metadata-cross-reference")
    for coll, src, method in ((events, "event property", "COM property read"),
                              (rules, "ValidationRule property", "COM property read"),
                              (navigation, "subform link / macro action", "metadata-cross-reference"),
                              (dependencies, "RecordSource/RowSource property", "COM property read"),
                              (limitations, "extraction attempt", "COM automation")):
        for item in coll:
            _attach(item, src, method)
    for op in operations:
        summary[op["status"]] = summary.get(op["status"], 0) + 1

    return {
        "compiled": True,
        "vba_source": {
            "status": EXTRACTED if original_vba else NOT_EVIDENCED,
            "original_modules_recovered": len(original_vba),
            "note": ("Original VBA source was recovered for some modules."
                     if original_vba else
                     "Compiled database: original VBA source is not available and was NOT "
                     "recovered. Nothing in this analysis is original VBA."),
        },
        "events": events,
        "validation_rules": rules,
        "navigation": navigation,
        "dependencies": dependencies,
        "business_logic": logic,
        "operations": operations,
        "business_logic_summary": summary,
        "limitations": limitations,
        "runtime_observations": [],
    }


# ---------------------------------------------------------------- evidence

_CONFIDENCE = {EXTRACTED: 0.95, OBSERVED: 0.9, RECONSTRUCTED: 0.7, PARTIAL: 0.4, NOT_EVIDENCED: 0.0}


def _attach(item: dict, source: str, method: str) -> None:
    """Give every finding the same evidence envelope (source/method/confidence/limits/ref)."""
    status = item.get("status", NOT_EVIDENCED)
    owner = item.get("owner") or item.get("from")
    comp = ".".join(str(x) for x in (owner, item.get("control"), item.get("event")) if x) or None
    item.setdefault("evidence", {
        "source": source,
        "method": method,
        "confidence": _CONFIDENCE.get(status, 0.0),
        "limitations": item.get("missing") or item.get("detail_limit")
        or ("derived from metadata; original VBA not available" if status == RECONSTRUCTED else None),
        "component": comp,
        "reference": f"{owner or 'database'}#{item.get('control') or item.get('event') or item.get('property') or item.get('type') or ''}",
    })


def evidence(status: str, source: str, method: str, component: str, reference: str,
             limitations: str | None = None, timestamp: str | None = None) -> dict:
    ev = {"source": source, "method": method, "confidence": _CONFIDENCE.get(status, 0.0),
          "limitations": limitations, "component": component, "reference": reference}
    if timestamp:
        ev["timestamp"] = timestamp
    return ev


def _truthy(v: Any) -> bool | None:
    if v is None:
        return None
    return bool(v)


def reconstruct_operations(payload: dict, resolve, queries: dict) -> list[dict]:
    """Derive application operations (CRUD, lookup, report) strictly from extracted metadata.

    An operation is RECONSTRUCTED only when its data source resolves to a known
    table/query and the governing form properties were actually read. Anything
    else is PARTIAL/NOT_EVIDENCED with the missing information named. No logic
    is invented, and none of these are original VBA or runtime-verified.
    """
    ops: list[dict] = []

    def add(kind, owner, owner_type, status, target, missing=None, **extra):
        op = {"operation": kind, "owner": owner, "owner_type": owner_type, "status": status,
              "target": target, "missing": missing, **extra}
        op["evidence"] = evidence(status, "form/report properties + resolved data source",
                                  "metadata reconstruction", owner,
                                  f"{owner}#{kind}", missing)
        ops.append(op)

    for form in payload.get("forms", []):
        name, rs = form["name"], form.get("record_source")
        mode = form.get("extraction_mode")
        if not rs:
            add("DATA_BINDING", name, "FORM", NOT_EVIDENCED, None,
                "form has no RecordSource (unbound) or it could not be read")
            continue
        targets = [resolve(d) for d in referenced_objects(rs)]
        known = [t for t in targets if t["type"] != "UNRESOLVED"]
        if not known:
            add("DATA_BINDING", name, "FORM", NOT_EVIDENCED, rs,
                "RecordSource does not resolve to an extracted table or query")
            continue
        props = form.get("properties") or {}
        base = EXTRACTED if mode == "design" else PARTIAL
        add("READ", name, "FORM", RECONSTRUCTED if mode in ("design", "runtime") else PARTIAL,
            rs, None if mode in ("design", "runtime") else "form properties unavailable",
            columns=[c["name"] for c in form.get("controls", []) if c.get("control_source")
                     and not str(c["control_source"]).startswith("=")])
        for op_name, prop in (("CREATE", "AllowAdditions"), ("UPDATE", "AllowEdits"),
                              ("DELETE", "AllowDeletions")):
            flag = _truthy(props.get(prop))
            single_table = len(known) == 1 and known[0]["type"] == "TABLE"
            if flag is None:
                add(op_name, name, "FORM", NOT_EVIDENCED, rs,
                    f"{prop} property was not readable")
            elif not flag:
                add(op_name, name, "FORM", EXTRACTED, rs, "disallowed by form property", allowed=False)
            elif single_table:
                add(op_name, name, "FORM", RECONSTRUCTED, rs, allowed=True)
            else:
                add(op_name, name, "FORM", PARTIAL, rs,
                    "bound to a query; updatability and key columns not established", allowed=True)
        if props.get("Filter") or props.get("OrderBy"):
            add("FILTER_SORT", name, "FORM", EXTRACTED, rs,
                filter=props.get("Filter"), order_by=props.get("OrderBy"))
        for ctl in form.get("controls", []):
            if ctl.get("row_source"):
                deps = [resolve(d) for d in referenced_objects(ctl["row_source"])]
                ok = any(d["type"] != "UNRESOLVED" for d in deps)
                add("LOOKUP", name, "FORM", RECONSTRUCTED if ok else PARTIAL, ctl["row_source"],
                    None if ok else "RowSource not resolvable (value list or unknown source)",
                    control=ctl.get("name"), bound_column=ctl.get("bound_column"),
                    limit_to_list=ctl.get("limit_to_list"))
            if ctl.get("validation_rule"):
                add("VALIDATE", name, "FORM", EXTRACTED, ctl["validation_rule"],
                    control=ctl.get("name"), message=ctl.get("validation_text"))

    for rep in payload.get("reports", []):
        name, rs = rep["name"], rep.get("record_source")
        known = [t for t in (resolve(d) for d in referenced_objects(rs)) if t["type"] != "UNRESOLVED"]
        if not known:
            add("REPORT_RUN", name, "REPORT", NOT_EVIDENCED, rs,
                "RecordSource missing or not resolvable")
            continue
        complete = rep.get("extraction_mode") in ("design", "runtime") and bool(rep.get("sections"))
        add("REPORT_RUN", name, "REPORT", RECONSTRUCTED if complete else PARTIAL, rs,
            None if complete else "report sections could not be read",
            groups=[g.get("expression") for g in rep.get("groups", [])],
            calculated=[c["control_source"] for c in rep.get("controls", []) if c.get("is_expression")])
    return ops


def merge_observations(analysis: dict, probe: dict) -> dict:
    """Attach runtime-probe results; upgrade a finding to OBSERVED only with a matching observation."""
    analysis["runtime_probe"] = {k: v for k, v in probe.items() if k != "observations"}
    obs = probe.get("observations", [])
    analysis["runtime_observations"] = obs
    seen = {(o["owner"], o["operation"]): o for o in obs if o.get("success")}
    for op in analysis.get("operations", []):
        o = seen.get((op["owner"], op["operation"]))
        if o and op["status"] != NOT_EVIDENCED:
            op["status"] = OBSERVED
            op["evidence"] = evidence(OBSERVED, "runtime probe on isolated copy",
                                      "Access COM execution", op["owner"],
                                      o["reference"], o.get("limitations"), o.get("timestamp"))
    analysis["business_logic_summary"] = _recount(analysis)
    return analysis


def _recount(analysis: dict) -> dict:
    out: dict[str, int] = {}
    for item in list(analysis.get("business_logic", [])) + list(analysis.get("operations", [])):
        out[item["status"]] = out.get(item["status"], 0) + 1
    return out


def validate_extraction(payload: dict) -> dict:
    """Completeness check usable for every Access format (no format-specific assumptions).

    Adds query dependencies and reports anything unreadable instead of staying silent.
    """
    names = {t["name"].lower(): "TABLE" for t in payload.get("tables", [])}
    names.update({q["name"].lower(): "QUERY" for q in payload.get("queries", [])})
    issues: list[dict] = []
    for q in payload.get("queries", []):
        deps = referenced_objects(q.get("sql"))
        q["depends_on"] = [{"name": d, "type": names.get(d.lower(), "UNRESOLVED")} for d in deps]
        if not (q.get("sql") or "").strip():
            issues.append({"component": f"query:{q['name']}", "issue": "SQL not readable"})
        for d in q["depends_on"]:
            if d["type"] == "UNRESOLVED":
                issues.append({"component": f"query:{q['name']}",
                               "issue": f"references '{d['name']}' which was not extracted "
                                        "(linked/missing table or SQL keyword)"})
    for t in payload.get("tables", []):
        if t.get("schema_complete") is False:
            issues.append({"component": f"table:{t['name']}", "issue": "schema incomplete"})
        elif not t.get("columns") and not t["name"].startswith(("MSys", "USys")):
            issues.append({"component": f"table:{t['name']}", "issue": "no columns read"})
    for key in ("forms", "reports"):
        for o in payload.get(key, []):
            if o.get("extraction_mode") == "none":
                issues.append({"component": f"{key[:-1]}:{o['name']}",
                               "issue": "could not be opened in design or runtime view"})
            for c in o.get("unreadable_controls", []):
                issues.append({"component": f"{key[:-1]}:{o['name']}.{c.get('name') or c.get('index')}",
                               "issue": f"control unreadable: {c.get('error')}"})
    return {"complete": not issues, "issues": issues,
            "counts": {k: len(payload.get(k) or []) for k in
                       ("tables", "queries", "forms", "reports", "macros", "modules", "relationships")}}
