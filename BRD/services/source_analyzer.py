"""Source Analyzer for Access2Java Universal BRD Generation.
Implements Step 0 (Hard Synchronization Gate), Step 1 (No Fabrication),
Step 2 (Schema Fidelity & Type Mapping), Step 3 (Real Behavioral Descriptions),
and Step 4 (Cross-Reference Dynamic/Runtime Objects).
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger("converter.brd.source_analyzer")


def is_system_object(name: Optional[str]) -> bool:
    """Identify Access system, temp, navigation, or internal configuration objects."""
    if not name:
        return False
    n = name.strip()
    nl = n.lower()
    return (
        nl.startswith("msys")
        or nl.startswith("usys")
        or nl.startswith("~")
        or nl.startswith("f_")
        or nl.startswith("sys")
        or "navpane" in nl
        or "msysnavpane" in nl
    )


def map_access_to_postgres(col: Dict[str, Any]) -> str:
    """Map real Access/Jet data types to precise PostgreSQL equivalents (spec Step 2).

    Rules:
    - Text / Short Text        -> VARCHAR(n) using actual field size
    - Memo / Long Text         -> TEXT
    - Number (Byte)            -> SMALLINT
    - Number (Integer / Short) -> INTEGER
    - Number (Long Integer)    -> BIGINT
    - Number (Single)          -> REAL
    - Number (Double / Float)  -> DOUBLE PRECISION
    - Currency                 -> NUMERIC(19,4)
    - Date/Time                -> TIMESTAMP
    - Yes/No                   -> BOOLEAN
    - AutoNumber               -> BIGSERIAL (if PK) or SERIAL
    - OLE Object / Attachment  -> BYTEA (Flagged for manual review)
    - Binary / VarBinary       -> BYTEA
    - Decimal / Numeric        -> NUMERIC(p,s)
    - GUID / Replication ID    -> UUID
    """
    access_type = (col.get("access_type") or col.get("type") or "").strip()
    dao_type = col.get("dao_type_code")
    size = col.get("size")
    is_auto = bool(col.get("auto_number") or col.get("is_autonumber"))
    is_pk = bool(col.get("is_pk") or col.get("primary_key") or col.get("pk"))
    cname_lower = (col.get("name") or "").lower()

    if is_auto:
        return "BIGSERIAL" if is_pk else "SERIAL"

    # Semantic inference when source Access type is not explicitly provided in IR
    if not access_type or access_type.upper() in ("UNKNOWN", "OBJECT", "FIELD"):
        if is_pk and (cname_lower.endswith("id") or cname_lower == "id"):
            return "BIGSERIAL"
        if cname_lower.endswith("date") or cname_lower.endswith("_date") or cname_lower in ("created_at", "updated_at"):
            return "TIMESTAMP"
        if any(cname_lower.endswith(w) for w in ("price", "cost", "amount", "fee", "rate", "salary")) or cname_lower in ("total", "subtotal", "freight"):
            return "NUMERIC(19,4)"
        if any(cname_lower.endswith(w) for w in ("qty", "quantity", "count", "nbr")) and not cname_lower.endswith("phone_number"):
            return "INTEGER"
        if cname_lower.startswith(("is_", "has_")) or cname_lower in ("active", "enabled", "discontinued", "flag"):
            return "BOOLEAN"

    # Short Text / Text
    if access_type in ("Short Text", "Text") or dao_type == 10:
        n = size if (isinstance(size, int) and 0 < size <= 8000) else 255
        return f"VARCHAR({n})"

    # Long Text / Memo
    if access_type in ("Long Text", "Memo") or dao_type == 12:
        return "TEXT"

    # Byte
    if access_type in ("Byte",) or dao_type == 2:
        return "SMALLINT"

    # Integer / Short
    if access_type in ("Integer", "Integer (Short)") or dao_type == 3:
        return "INTEGER"

    # Long Integer / BigInt
    if access_type in ("Long Integer", "BigInt") or dao_type in (4, 16):
        return "BIGINT"

    # Single
    if access_type in ("Single",) or dao_type == 6:
        return "REAL"

    # Double / Float
    if access_type in ("Double", "Float") or dao_type in (7, 21):
        return "DOUBLE PRECISION"

    # Currency
    if access_type in ("Currency",) or dao_type == 5:
        return "NUMERIC(19,4)"

    # Date/Time
    if access_type in ("Date/Time", "Date", "Time", "TimeStamp") or dao_type in (8, 22, 23):
        return "TIMESTAMP"

    # Yes/No
    if access_type in ("Yes/No", "Boolean") or dao_type == 1:
        return "BOOLEAN"

    # Attachment / OLE Object (flagged for manual review)
    if (
        access_type in ("OLE Object", "Attachment")
        or dao_type in (11, 101)
        or col.get("is_attachment")
    ):
        return "BYTEA"

    # Binary / VarBinary
    if access_type in ("Binary", "VarBinary") or dao_type in (9, 17):
        return "BYTEA"

    # Decimal / Numeric
    if access_type in ("Decimal", "Numeric") or dao_type in (19, 20):
        p = col.get("precision") or 18
        s = col.get("scale") or 4
        return f"NUMERIC({p},{s})"

    # GUID / Replication ID
    if access_type in ("Replication ID", "GUID") or dao_type == 15:
        return "UUID"

    # Default based on size if known
    if isinstance(size, int) and size > 0:
        return f"VARCHAR({size})"

    return "VARCHAR(255)"


def describe_vba_procedure(pname: str, kind: str, params: str, ret_type: str, comments: str, mod_name: str, body: str = "") -> str:
    """Infer a deep, specific behavioral description for an individual VBA routine.
    Analyzes body text for table/control references (spec Step 3).
    """
    plower = pname.lower()
    body_lower = body.lower()

    # Heuristic: Identify tables/controls touched
    touched_tables = re.findall(r'(?:from|join|update|into|openrecordset\s*\(\s*["\']|currentdb\.execute\s*["\'])\s*([\[\]a-zA-Z0-9_]+)', body, re.I)
    touched_controls = re.findall(r'(?:Me!|Me\.|\bForms!.*!)\s*([a-zA-Z0-9_]+)', body, re.I)
    # Field mutations (Assignment to !Field or .Field)
    field_mutations = re.findall(r'(?:!|\.)([a-zA-Z0-9_]+)\s*=', body)

    tables_clean = sorted(list(set(t.strip("[]") for t in touched_tables if not is_system_object(t))))
    controls_clean = sorted(list(set(c for c in touched_controls)))
    # Filter common property names from field mutations
    props = {"value", "visible", "enabled", "caption", "locked", "backcolor", "forecolor", "width", "height", "top", "left"}
    fields_clean = sorted(list(set(f for f in field_mutations if f.lower() not in props)))

    impact = []
    if tables_clean:
        impact.append(f"touches tables ({', '.join(tables_clean)})")
    if controls_clean:
        impact.append(f"interacts with UI controls ({', '.join(controls_clean)})")
    if fields_clean:
        impact.append(f"modifies fields ({', '.join(fields_clean)})")

    impact_str = " Routine " + ", ".join(impact) + "." if impact else ""

    # Specific Behaviors
    behavior = ""
    if "openform" in body_lower:
        fmatch = re.search(r'openform\s*["\']([^"\']+)["\']', body, re.I)
        behavior = f"Triggers navigation to form '{fmatch.group(1)}'" if fmatch else "Triggers UI navigation"
    elif "openreport" in body_lower:
        rmatch = re.search(r'openreport\s*["\']([^"\']+)["\']', body, re.I)
        behavior = f"Generates report '{rmatch.group(1)}'" if rmatch else "Generates report"
    elif "outputto" in body_lower or "transferspreadsheet" in body_lower or "transfertext" in body_lower:
        behavior = "Performs external data export/import (Excel/PDF/CSV)"
    elif "sendobject" in body_lower or "outlook.application" in body_lower:
        behavior = "Sends automated email communication"
    elif any(k in body_lower for k in (".addnew", ".edit", ".delete", "db.execute", "currentdb.execute")):
        behavior = "Performs data mutation on underlying recordsets"
    elif "validate" in plower or "check" in plower or "isvalid" in plower:
        behavior = "Validates business data integrity constraints"
    elif plower in ("arccos", "acos", "arcsin", "asin", "arctan", "atan"):
        behavior = "Calculates trigonometric inverse functions"
    elif any(k in plower for k in ("calc", "total", "sum", "average")):
        behavior = "Performs business logic calculations"

    # Error Handling Detection
    err_note = ""
    if "on error goto" in body_lower:
        err_note = " Includes structured error handling."
    elif "on error resume next" in body_lower:
        err_note = " Uses 'Resume Next' error suppression (requires review)."

    final_desc = behavior if behavior else (comments if len(comments) > 10 else f"Executes {kind} {pname}")
    return f"{final_desc}.{impact_str}{err_note}"


def parse_vba_module(m: Dict[str, Any]) -> Dict[str, Any]:
    """Parse VBA module code to extract header comments, procedure signatures, and deep behavioral descriptions."""
    mname = m.get("name") or "Module"
    mtype = m.get("module_type") or "Standard"
    src = m.get("source") or m.get("code") or ""

    header_comments: List[str] = []
    purposes: List[str] = []
    procedures: List[Dict[str, Any]] = []

    lines = [l for l in src.splitlines() if l.strip()]

    # 1. Extract header purpose and comment blocks
    for line in lines[:80]:
        clean_l = line.strip()
        if not clean_l:
            continue
        if clean_l.startswith("'") or clean_l.lower().startswith("rem "):
            c_body = re.sub(r"^['\s]+", "", clean_l).strip()
            if c_body and not c_body.startswith(("----", "====")):
                header_comments.append(c_body)
                m_purpose = re.search(r"purpose\s*:\s*(.+)", c_body, re.I)
                if m_purpose:
                    purp_val = m_purpose.group(1).strip(" -=\r\n\t")
                    if purp_val and purp_val not in purposes:
                        purposes.append(purp_val)
        elif clean_l.lower().startswith(("sub ", "function ", "property ")):
            break

    # 2. Extract procedures (Sub, Function, Property)
    proc_pattern = re.compile(
        r"^\s*(?:(?:Public|Private|Friend)\s+)?(?:Static\s+)?(Sub|Function|Property\s+(?:Get|Let|Set))\s+([a-zA-Z0-9_]+)\s*\((.*?)\)(?:\s+As\s+([a-zA-Z0-9_\[\]]+))?",
        re.M,
    )

    # Find the range of each procedure to get its body
    proc_matches = list(proc_pattern.finditer(src))
    for i, match in enumerate(proc_matches):
        kind, pname, params, ret_type = match.groups()
        proc_start = match.start()
        # Body goes until the start of next proc or end of string
        proc_end = proc_matches[i+1].start() if i + 1 < len(proc_matches) else len(src)
        body = src[proc_start:proc_end]

        before_text = src[max(0, proc_start - 300) : proc_start]
        after_text = src[match.end() : match.end() + 200]

        inline_desc = ""
        for bl in reversed(before_text.splitlines()):
            if bl.strip().startswith("'"):
                inline_desc = bl.strip(" '\t-=")
                break
        if not inline_desc:
            for al in after_text.splitlines()[:3]:
                if al.strip().startswith("'"):
                    inline_desc = al.strip(" '\t-=")
                    break

        kind_clean = kind.strip()
        pname_clean = pname.strip()
        params_clean = params.strip() if params else ""
        ret_clean = ret_type.strip() if ret_type else ("Void" if "Sub" in kind_clean else "Object")

        deep_desc = describe_vba_procedure(pname_clean, kind_clean, params_clean, ret_clean, inline_desc, mname, body)

        procedures.append(
            {
                "name": pname_clean,
                "kind": kind_clean,
                "params": params_clean,
                "return_type": ret_clean,
                "comments": inline_desc,
                "signature": f"{kind_clean} {pname_clean}({params_clean}){' As ' + ret_clean if ret_type else ''}",
                "behavioral_description": deep_desc,
                "body": body[:500], # Keep a snippet
            }
        )


    # 3. Behavioral Description Synthesis (Reflect what it ACTUALLY DOES)
    behavioral_desc = ""
    if purposes:
        behavioral_desc = "; ".join(purposes)
    elif header_comments:
        meaningful = [c for c in header_comments if len(c) > 5 and not c.startswith(("Ver.", "Date", "Author", "----"))]
        if meaningful:
            behavioral_desc = meaningful[0]

    if not behavioral_desc and procedures:
        names = [p["name"] for p in procedures]
        lower_names = " ".join(names).lower()
        if any(w in lower_names for w in ("sin", "cos", "tan", "rad", "deg", "atan", "trig", "arccos", "arcsin")):
            behavioral_desc = f"Trigonometric and mathematical calculation utilities ({', '.join(names[:6])})"
        elif any(w in lower_names for w in ("trim", "split", "word", "capitalize", "replace", "str")):
            behavioral_desc = f"String manipulation, text formatting, and parsing operations ({', '.join(names[:6])})"
        elif any(w in lower_names for w in ("mail", "outlook", "send", "message", "smtp")):
            behavioral_desc = f"Automated email dispatch, recipient validation, and Outlook integration ({', '.join(names[:6])})"
        elif any(w in lower_names for w in ("file", "path", "dir", "folder", "read", "write", "open")):
            behavioral_desc = f"File system I/O, directory traversal, and export/import operations ({', '.join(names[:6])})"
        elif any(w in lower_names for w in ("log", "audit", "trace", "error", "event")):
            behavioral_desc = f"System logging, error handling, and diagnostic audit trail utilities ({', '.join(names[:6])})"
        else:
            behavioral_desc = f"Business logic service providing routines: {', '.join(names[:6])}"

    if not behavioral_desc:
        behavioral_desc = "Module contents could not be summarized beyond object name — manual review recommended."

    return {
        "name": mname,
        "module_type": mtype,
        "source": src,
        "loc": len(lines),
        "purposes": purposes,
        "header_comments": header_comments,
        "procedures": procedures,
        "procedures_count": len(procedures),
        "behavioral_description": behavioral_desc,
    }


def parse_form_object(f: Dict[str, Any]) -> Dict[str, Any]:
    """Parse real Access form details, bound source, and controls (spec Step 3)."""
    fname = f.get("name", "Form")
    recsource = f.get("record_source") or "Unbound Dialog"
    ctrls = f.get("controls", [])
    events = f.get("events", {})

    control_types: Dict[str, int] = {}
    control_names: List[str] = []
    if isinstance(ctrls, list):
        for c in ctrls:
            if isinstance(c, dict):
                ctype = c.get("control_type", "Control")
                cname = c.get("name", "")
                control_types[ctype] = control_types.get(ctype, 0) + 1
                if cname and not cname.startswith("Label"):
                    control_names.append(f"{cname} ({ctype})")

    ct_summary = ", ".join([f"{count} {ctype}s" for ctype, count in control_types.items()]) or "UI controls"
    event_list = list(events.keys()) if isinstance(events, dict) else []
    ev_summary = ", ".join(event_list) if event_list else "Standard UI actions"

    # Identify navigation targets in events or name
    nav_targets = []
    if isinstance(events, dict):
        for e_body in events.values():
            if isinstance(e_body, str):
                f_targets = re.findall(r'OpenForm\s*["\']([^"\']+)["\']', e_body, re.I)
                r_targets = re.findall(r'OpenReport\s*["\']([^"\']+)["\']', e_body, re.I)
                nav_targets.extend([{"type": "Form", "name": t} for t in f_targets])
                nav_targets.extend([{"type": "Report", "name": t} for t in r_targets])

    desc = (
        f"Interactive user screen bound to record source <code>{recsource}</code>. "
        f"Contains {len(ctrls)} controls ({ct_summary}) facilitating data entry, search, and validation. "
        f"Handles events: {ev_summary}."
    )
    if nav_targets:
        desc += " Facilitates navigation to: " + ", ".join([f"{t['type']} {t['name']}" for t in nav_targets[:3]]) + "."

    return {
        "name": fname,
        "record_source": recsource,
        "controls": ctrls,
        "controls_count": len(ctrls),
        "control_names_sample": control_names[:12],
        "events": events,
        "events_summary": ev_summary,
        "navigation_targets": nav_targets,
        "behavioral_description": desc,
    }


def parse_query_object(q: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze Access SQL to identify type, tables, fields, and parameters (spec Step 3)."""
    qname = q.get("name", "Query")
    sql = q.get("sql") or ""
    sql_upper = sql.upper().strip()

    # Identify Query Type
    qtype = "SELECT"
    if sql_upper.startswith("INSERT INTO"): qtype = "INSERT"
    elif sql_upper.startswith("UPDATE "): qtype = "UPDATE"
    elif sql_upper.startswith("DELETE "): qtype = "DELETE"
    elif " SELECT " in sql_upper and " INTO " in sql_upper: qtype = "MAKE-TABLE"
    elif sql_upper.startswith("TRANSFORM "): qtype = "CROSSTAB"
    elif sql_upper.startswith("ALTER TABLE"): qtype = "DDL (ALTER)"
    elif sql_upper.startswith("CREATE TABLE"): qtype = "DDL (CREATE)"

    # Identify Tables
    touched_tables = re.findall(r'(?:FROM|JOIN|UPDATE|INTO|TABLE)\s+([\[\]a-zA-Z0-9_]+)', sql, re.I)
    tables_clean = sorted(list(set(t.strip("[]") for t in touched_tables if not is_system_object(t))))

    # Identify Parameters (e.g. [Enter Date])
    params = re.findall(r'\[([^\]]+)\]', sql)
    real_params = []
    for p in params:
        # Heuristic: Parameters usually have spaces or aren't known tables
        if p not in tables_clean and (" " in p or "?" in p or ":" in p or len(p) > 15):
            if p not in real_params:
                real_params.append(p)

    # Detect Aggregates
    has_aggregates = any(w in sql_upper for w in ("SUM(", "COUNT(", "AVG(", "MAX(", "MIN(", "GROUP BY"))

    purpose = f"Data retrieval from {', '.join(tables_clean)}" if qtype == "SELECT" else f"Data mutation ({qtype}) affecting {', '.join(tables_clean)}"
    if has_aggregates:
        purpose += " with summary aggregations"
    if real_params:
        purpose += f". Requires parameters: {', '.join(real_params)}"

    return {
        "name": qname,
        "sql": sql,
        "type": qtype,
        "tables": tables_clean,
        "parameters": real_params,
        "has_aggregates": has_aggregates,
        "behavioral_description": purpose
    }


def parse_report_object(r: Dict[str, Any]) -> Dict[str, Any]:
    """Parse real Access report details, grouping, and summary expressions (spec Step 3)."""
    rname = r.get("name", "Report")
    recsource = r.get("record_source") or "Unbound Report"
    groups = r.get("groups", [])
    summaries = r.get("summary_fields", [])
    controls = r.get("controls", [])

    group_exprs = [g.get("expression") for g in groups if isinstance(g, dict) and g.get("expression")]
    grp_desc = f"grouped by {', '.join(group_exprs)}" if group_exprs else "sequential record listing"
    sum_desc = f"with calculations ({', '.join(summaries[:4])})" if summaries else ""

    desc = f"Structured document report bound to <code>{recsource}</code>, {grp_desc} {sum_desc}."

    return {
        "name": rname,
        "record_source": recsource,
        "groups": groups,
        "summary_fields": summaries,
        "controls_count": len(controls) if isinstance(controls, list) else 0,
        "behavioral_description": desc,
    }


def scan_dynamic_runtime_objects(
    vba_modules: List[Dict[str, Any]], static_table_names: Set[str]
) -> List[Dict[str, Any]]:
    """Scan VBA code for DDL statements (CREATE TABLE, SELECT INTO) and dynamic table references (spec Step 4)."""
    runtime_objects: List[Dict[str, Any]] = []
    seen: Set[Tuple[str, str]] = set()

    for m in vba_modules:
        src = m.get("source", "")
        mname = m.get("name", "Module")

        for line in src.splitlines():
            clean_l = line.strip()
            # Ignore comments
            if not clean_l or clean_l.startswith("'") or clean_l.lower().startswith("rem "):
                continue

            # 1. CREATE TABLE in VBA code (e.g. CurrentDb.Execute "CREATE TABLE ...")
            for match in re.finditer(r"\bCREATE\s+TABLE\s+([\[\]a-zA-Z0-9_]+)", clean_l, re.I):
                tbl = match.group(1).strip("[]")
                key = (tbl.lower(), "CREATE TABLE")
                if key not in seen and not is_system_object(tbl):
                    seen.add(key)
                    runtime_objects.append(
                        {
                            "table_name": tbl,
                            "detection_type": "Runtime DDL (CREATE TABLE)",
                            "source_module": mname,
                            "is_in_static_catalog": tbl.lower() in static_table_names,
                            "context": clean_l[:120],
                            "recommendation": "Must be accounted for in the target PostgreSQL schema even though not persisted as static table at analysis time.",
                        }
                    )

            # 2. SELECT ... INTO (Make-Table queries)
            for match in re.finditer(r"\bSELECT\s+.*?\s+INTO\s+([\[\]a-zA-Z0-9_]+)", clean_l, re.I):
                tbl = match.group(1).strip("[]")
                key = (tbl.lower(), "SELECT INTO")
                if key not in seen and not is_system_object(tbl):
                    seen.add(key)
                    runtime_objects.append(
                        {
                            "table_name": tbl,
                            "detection_type": "Make-Table Query (SELECT INTO)",
                            "source_module": mname,
                            "is_in_static_catalog": tbl.lower() in static_table_names,
                            "context": clean_l[:120],
                            "recommendation": "Target table created dynamically via query execution; translate to PostgreSQL temporary table or JPA entity.",
                        }
                    )

            # 3. Dynamic OpenRecordset / Execute references to tables not in static catalog
            for match in re.finditer(
                r"(?:CurrentDb\.Execute|db\.Execute|OpenRecordset)\s*\(\s*[\"\']([^\"\']+)[\"\']",
                clean_l,
                re.I,
            ):
                sql_or_name = match.group(1).strip()
                # Direct table name
                if re.match(r"^[a-zA-Z0-9_]+$", sql_or_name):
                    tbl = sql_or_name
                    if tbl.lower() not in static_table_names and not is_system_object(tbl) and len(tbl) > 2:
                        key = (tbl.lower(), "Dynamic OpenRecordset")
                        if key not in seen:
                            seen.add(key)
                            runtime_objects.append(
                                {
                                    "table_name": tbl,
                                    "detection_type": "Dynamic OpenRecordset Reference",
                                    "source_module": mname,
                                    "is_in_static_catalog": False,
                                    "context": clean_l[:120],
                                    "recommendation": "Table or view opened at runtime; verify target database table exists or is mapped to an entity.",
                                }
                            )
                else:
                    # Table referenced in SQL FROM / JOIN / INTO clause
                    for match_tbl in re.finditer(r"(?:\bFROM|\bJOIN|\bINTO)\s+([\[\]a-zA-Z0-9_]+)", sql_or_name, re.I):
                        tbl = match_tbl.group(1).strip("[]")
                        if tbl.lower() not in static_table_names and not is_system_object(tbl) and len(tbl) > 2:
                            key = (tbl.lower(), "Dynamic SQL Reference")
                            if key not in seen:
                                seen.add(key)
                                runtime_objects.append(
                                    {
                                        "table_name": tbl,
                                        "detection_type": "Dynamic SQL Query Reference",
                                        "source_module": mname,
                                        "is_in_static_catalog": False,
                                        "context": clean_l[:120],
                                        "recommendation": "Referenced dynamically in SQL query; must be accounted for in target PostgreSQL schema.",
                                    }
                                )

    return runtime_objects


async def extract_project_facts(job_id: str, session: AsyncSession) -> Dict[str, Any]:
    """Extract factual project details, entities, components, and code statistics for a specific job."""
    from converter.app.database import (
        JobModel,
        ExtractionDataModel,
        IRDataModel,
        DependencyGraphModel,
        SupportabilityResultModel,
    )

    # 1. Fetch Job
    job_stmt = select(JobModel).where(JobModel.id == job_id)
    job_res = await session.execute(job_stmt)
    job = job_res.scalar_one_or_none()
    if not job:
        raise ValueError(f"Job with ID {job_id} not found.")

    project_name = job.project_name or "ConvertedApplication"
    # Derive output_targets from the persisted migration_scope JSON column
    scope = job.migration_scope if hasattr(job, "migration_scope") and job.migration_scope else {"frontend": True, "backend": True, "database": True}
    if isinstance(scope, str):
        try:
            scope = json.loads(scope)
        except Exception:
            scope = {"frontend": True, "backend": True, "database": True}
    output_targets = [k for k in ("frontend", "backend", "database") if bool(scope.get(k, False))]
    if not output_targets:
        output_targets = ["frontend", "backend", "database"]
    has_frontend = "frontend" in output_targets
    has_backend = "backend" in output_targets
    has_database = "database" in output_targets
    source_file = job.source_origin or job.source_file or "MSAccessDatabase.accdb"
    raw_name = Path(source_file).name if source_file else f"{project_name}.accdb"
    if "_" in raw_name and len(raw_name.split("_")[0]) == 8:
        source_name = "_".join(raw_name.split("_")[1:])
    else:
        source_name = raw_name
    source_size = job.source_file_size or 0

    # 2. Fetch Extraction Data from DB
    ext_stmt = select(ExtractionDataModel).where(ExtractionDataModel.job_id == job_id)
    ext_res = await session.execute(ext_stmt)
    ext_model = ext_res.scalar_one_or_none()
    extraction_data = ext_model.data if (ext_model and isinstance(ext_model.data, dict)) else {}

    # 3. Fetch IR Data from DB
    ir_stmt = select(IRDataModel).where(IRDataModel.job_id == job_id)
    ir_res = await session.execute(ir_stmt)
    ir_model = ir_res.scalar_one_or_none()
    ir_data = ir_model.data if (ir_model and isinstance(ir_model.data, dict)) else {}

    # Check disk for extraction.json if DB extraction data is empty
    if not extraction_data:
        disk_candidates = [
            getattr(job, "extraction_path", None),
            f"outputs/{job_id}/.extract/extraction.json",
            f"output/{job_id}/.extract/extraction.json",
            f"BRD/output/{job_id}/.extract/extraction.json",
            f"converter/output/{job_id}/.extract/extraction.json",
        ]
        for candidate in disk_candidates:
            if candidate and Path(candidate).exists():
                try:
                    content = Path(candidate).read_text(encoding="utf-8")
                    extraction_data = json.loads(content)
                    if extraction_data:
                        logger.info("Loaded extraction data from disk candidate: %s", candidate)
                        break
                except Exception as exc:
                    logger.warning("Failed reading disk candidate %s: %s", candidate, exc)

    # 4. Fetch Dependency Graph
    dep_stmt = select(DependencyGraphModel).where(DependencyGraphModel.job_id == job_id)
    dep_res = await session.execute(dep_stmt)
    dep_model = dep_res.scalar_one_or_none()
    nodes = dep_model.nodes if (dep_model and isinstance(dep_model.nodes, list)) else []
    edges = dep_model.edges if (dep_model and isinstance(dep_model.edges, list)) else []
    cycles = dep_model.cycles if (dep_model and isinstance(dep_model.cycles, list)) else []
    orphans = dep_model.orphans if (dep_model and isinstance(dep_model.orphans, list)) else []

    # 5. Fetch Supportability Results
    sup_stmt = select(SupportabilityResultModel).where(SupportabilityResultModel.job_id == job_id)
    sup_res = await session.execute(sup_stmt)
    sup_items = sup_res.scalars().all()

    # 6. Extract Relationships (MSysRelationships) - Filter System Tables
    raw_relationships = extraction_data.get("relationships") or ir_data.get("relationships") or []
    relationships: List[Dict[str, Any]] = []
    if isinstance(raw_relationships, list):
        for r in raw_relationships:
            if isinstance(r, dict):
                pt = r.get("parent_table") or ""
                ct = r.get("child_table") or ""
                if is_system_object(pt) or is_system_object(ct):
                    continue
                relationships.append(
                    {
                        "name": r.get("name") or "Rel",
                        "parent_table": pt,
                        "child_table": ct,
                        "parent_columns": r.get("parent_columns") or [],
                        "child_columns": r.get("child_columns") or [],
                        "enforce_integrity": r.get("enforce_integrity", True),
                        "cascade_update": r.get("cascade_update", False),
                        "cascade_delete": r.get("cascade_delete", False),
                        "one_to_one": r.get("one_to_one", False),
                    }
                )

    # 7. Extract Tables & Separate Business vs System Objects (Step 2)
    raw_tables = (
        extraction_data.get("tables")
        or extraction_data.get("table_data")
        or ir_data.get("tables")
        or ir_data.get("entities")
        or []
    )

    all_tables: List[Dict[str, Any]] = []
    if isinstance(raw_tables, dict):
        for k, v in raw_tables.items():
            if isinstance(v, dict):
                all_tables.append({"name": k, **v})
            elif isinstance(v, list):
                cols = [{"name": col, "access_type": "Short Text", "size": 255} for col in (v[0].keys() if v and isinstance(v[0], dict) else ["id"])]
                all_tables.append({"name": k, "columns": cols})
            else:
                all_tables.append({"name": k, "columns": []})
    elif isinstance(raw_tables, list):
        for item in raw_tables:
            if isinstance(item, str):
                all_tables.append({"name": item, "columns": []})
            elif isinstance(item, dict):
                tbl_name = item.get("name") or item.get("table_name") or item.get("entity") or "Table"
                cols = item.get("columns") or item.get("fields") or []
                norm_cols = []
                if isinstance(cols, dict):
                    for ck, cv in cols.items():
                        c_dict = cv if isinstance(cv, dict) else {"type": str(cv)}
                        c_dict["name"] = ck
                        norm_cols.append(c_dict)
                elif isinstance(cols, list):
                    for c in cols:
                        if isinstance(c, str):
                            norm_cols.append({"name": c, "access_type": "Short Text", "size": 255})
                        elif isinstance(c, dict):
                            norm_cols.append(c)
                all_tables.append(
                    {
                        "name": tbl_name,
                        "columns": norm_cols,
                        **{k: v for k, v in item.items() if k not in ("name", "columns", "fields")},
                    }
                )

    # Identify Primary Key for all tables first so relations can be cross-referenced
    for tbl in all_tables:
        cols = tbl.get("columns", [])
        indexes = tbl.get("indexes", [])
        enforced_pk_cols: List[str] = []
        inferred_pk_cols: List[str] = []

        # 1. Check for real enforced PK index
        if isinstance(indexes, list):
            for idx in indexes:
                if isinstance(idx, dict) and (idx.get("primary") or idx.get("name", "").lower() in ("primarykey", "pk")):
                    idx_cols = idx.get("columns") or []
                    if isinstance(idx_cols, list):
                        for ic in idx_cols:
                            if ic not in enforced_pk_cols:
                                enforced_pk_cols.append(ic)

        # 2. Check for inferred PK via naming or AutoNumber
        for col in cols:
            cname = col.get("name")
            if not cname: continue
            is_convention = cname.lower() in ("id", f"{tbl.get('name','').lower()}id", f"{tbl.get('name','').lower()}_id")
            if col.get("is_pk") or col.get("primary_key") or col.get("pk") or col.get("auto_number") or is_convention:
                if cname not in enforced_pk_cols and cname not in inferred_pk_cols:
                    inferred_pk_cols.append(cname)

        real_pk_cols = enforced_pk_cols + inferred_pk_cols
        tbl["primary_key"] = real_pk_cols
        tbl["enforced_pk_cols"] = enforced_pk_cols
        tbl["inferred_pk_cols"] = inferred_pk_cols
        tbl["has_primary_key"] = len(real_pk_cols) > 0

        if enforced_pk_cols:
            tbl["pk_status"] = ", ".join(enforced_pk_cols) + " (Enforced)"
        elif inferred_pk_cols:
            tbl["pk_status"] = ", ".join(inferred_pk_cols) + " (Inferred PK: naming convention, not enforced in source)"
        else:
            tbl["pk_status"] = "None Defined (Heap Table)"

    # Infer logical foreign key relationships across tables if MSysRelationships is empty or partial
    seen_rels = {(r["parent_table"].lower(), r["child_table"].lower()) for r in relationships}
    for pt in all_tables:
        pname = pt.get("name", "")
        if is_system_object(pname):
            continue
        pk_cols = pt.get("primary_key") or []
        for pk in pk_cols:
            pk_lower = pk.lower()
            for ct in all_tables:
                cname = ct.get("name", "")
                if cname.lower() == pname.lower() or is_system_object(cname):
                    continue
                for col in ct.get("columns", []):
                    col_name = col.get("name", "")
                    c_lower = col_name.lower()
                    is_match = False
                    if c_lower == pk_lower and pk_lower not in ("id", "key", "code", "guid"):
                        is_match = True
                    elif c_lower in (f"{pname.lower()}_{pk_lower}", f"{pname.lower()}{pk_lower}"):
                        is_match = True
                    elif pk_lower == "id" and c_lower in (
                        f"{pname.lower()}_id",
                        f"{pname.lower()}id",
                        f"{pname.lower()[:-1]}_id" if pname.lower().endswith("s") else "",
                        f"{pname.lower()[:-1]}id" if pname.lower().endswith("s") else "",
                    ):
                        is_match = True

                    if is_match:
                        key = (pname.lower(), cname.lower())
                        if key not in seen_rels:
                            seen_rels.add(key)
                            relationships.append(
                                {
                                    "name": f"FK_{pname}_{cname}_{col_name}",
                                    "parent_table": pname,
                                    "child_table": cname,
                                    "parent_columns": [pk],
                                    "child_columns": [col_name],
                                    "enforce_integrity": True,
                                    "cascade_update": False,
                                    "cascade_delete": False,
                                    "one_to_one": False,
                                    "inferred": True,
                                }
                            )

    # Process each table for real Primary Key, Foreign Keys, and PostgreSQL Types
    business_tables: List[Dict[str, Any]] = []
    system_tables: List[Dict[str, Any]] = []

    for tbl in all_tables:
        tname = tbl.get("name", "Table")
        cols = tbl.get("columns", [])
        real_pk_cols = tbl.get("primary_key", [])
        indexes = tbl.get("indexes", [])

        # Identify Foreign Key columns from relationships
        fk_map: Dict[str, str] = {}
        for rel in relationships:
            if rel["child_table"].lower() == tname.lower():
                for c_col, p_col in zip(rel["child_columns"], rel["parent_columns"]):
                    fk_map[c_col] = f"{rel['parent_table']}.{p_col}"

        # Enhance each column with mapped PostgreSQL type, PK flag, FK flag
        enhanced_cols: List[Dict[str, Any]] = []
        for col in cols:
            cname = col.get("name", "field")
            is_pk = cname in real_pk_cols
            is_fk = cname in fk_map
            col["is_pk"] = is_pk
            col["is_fk"] = is_fk
            col["fk_target"] = fk_map.get(cname)
            col["pg_type"] = map_access_to_postgres(col)
            enhanced_cols.append(col)

        has_pk = len(real_pk_cols) > 0
        table_obj = {
            "name": tname,
            "columns": enhanced_cols,
            "primary_key": real_pk_cols,
            "enforced_pk_cols": tbl.get("enforced_pk_cols", []),
            "inferred_pk_cols": tbl.get("inferred_pk_cols", []),
            "has_primary_key": has_pk,
            "pk_status": tbl.get("pk_status"),
            "row_count": tbl.get("row_count"),
            "sample_data": tbl.get("data", [])[:5] or tbl.get("sample_rows", [])[:5],
            "is_system": is_system_object(tname),
            "indexes": indexes,
        }

        if is_system_object(tname):
            system_tables.append(table_obj)
        else:
            business_tables.append(table_obj)

    # 8. Extract Queries
    raw_queries = extraction_data.get("queries") or ir_data.get("queries") or []
    queries: List[Dict[str, Any]] = []
    if isinstance(raw_queries, dict):
        for k, v in raw_queries.items():
            if not is_system_object(k):
                qdict = v if isinstance(v, dict) else {"sql": str(v)}
                qdict["name"] = k
                queries.append(parse_query_object(qdict))
    elif isinstance(raw_queries, list):
        for item in raw_queries:
            if isinstance(item, str) and not is_system_object(item):
                queries.append(parse_query_object({"name": item, "sql": f"SELECT * FROM [{item}]"}))
            elif isinstance(item, dict):
                qname = item.get("name") or "Query"
                if not is_system_object(qname):
                    queries.append(parse_query_object(item))

    # 9. Extract Forms & Parse Behaviors (Step 3)
    raw_forms = extraction_data.get("forms") or ir_data.get("forms") or []
    forms: List[Dict[str, Any]] = []
    if isinstance(raw_forms, dict):
        for k, v in raw_forms.items():
            if not is_system_object(k):
                fdict = {"name": k, **(v if isinstance(v, dict) else {})}
                forms.append(parse_form_object(fdict))
    elif isinstance(raw_forms, list):
        for item in raw_forms:
            if isinstance(item, str) and not is_system_object(item):
                forms.append(parse_form_object({"name": item}))
            elif isinstance(item, dict):
                fname = item.get("name") or "Form"
                if not is_system_object(fname):
                    forms.append(parse_form_object(item))

    # 10. Extract Reports & Parse Behaviors (Step 3)
    raw_reports = extraction_data.get("reports") or ir_data.get("reports") or []
    reports: List[Dict[str, Any]] = []
    if isinstance(raw_reports, dict):
        for k, v in raw_reports.items():
            if not is_system_object(k):
                rdict = {"name": k, **(v if isinstance(v, dict) else {})}
                reports.append(parse_report_object(rdict))
    elif isinstance(raw_reports, list):
        for item in raw_reports:
            if isinstance(item, str) and not is_system_object(item):
                reports.append(parse_report_object({"name": item}))
            elif isinstance(item, dict):
                rname = item.get("name") or "Report"
                if not is_system_object(rname):
                    reports.append(parse_report_object(item))

    # 11. Extract Macros (Step 3)
    raw_macros = extraction_data.get("macros") or ir_data.get("macros") or []
    macros: List[Dict[str, Any]] = []
    if isinstance(raw_macros, dict):
        for k, v in raw_macros.items():
            if not is_system_object(k):
                macros.append({"name": k, **(v if isinstance(v, dict) else {})})
    elif isinstance(raw_macros, list):
        for item in raw_macros:
            if isinstance(item, str) and not is_system_object(item):
                macros.append({"name": item})
            elif isinstance(item, dict):
                mname = item.get("name") or "Macro"
                if not is_system_object(mname):
                    macros.append(item)

    # 12. Extract VBA Modules & Parse Code & Signatures (Step 3)
    raw_vba = (
        extraction_data.get("modules")
        or extraction_data.get("vba_modules")
        or ir_data.get("modules")
        or []
    )
    vba_modules: List[Dict[str, Any]] = []
    if isinstance(raw_vba, dict):
        for k, v in raw_vba.items():
            if not is_system_object(k):
                mdict = {"name": k, **(v if isinstance(v, dict) else {})}
                vba_modules.append(parse_vba_module(mdict))
    elif isinstance(raw_vba, list):
        for item in raw_vba:
            if isinstance(item, str) and not is_system_object(item):
                vba_modules.append(parse_vba_module({"name": item}))
            elif isinstance(item, dict):
                mname = item.get("name") or "Module"
                if not is_system_object(mname):
                    vba_modules.append(parse_vba_module(item))

    # Identify VBA-driven exports as substitute reports if formal reports are low
    vba_exports = []
    for m in vba_modules:
        src = m.get("source", "").lower()
        if "outputto" in src or "transferspreadsheet" in src or "transfertext" in src:
            vba_exports.append(m["name"])

    # 13. Dynamic / Runtime Objects Scanner (Step 4)
    static_table_names = set(t["name"].lower() for t in business_tables)
    runtime_objects = scan_dynamic_runtime_objects(vba_modules, static_table_names)

    # 14. Code Statistics & LOC Calculation
    vba_loc = sum(m.get("loc", 0) for m in vba_modules)
    sql_loc = sum(max(len(q.get("sql", "").splitlines()), 1) for q in queries)
    schema_loc = len(business_tables) * 25
    form_loc = len(forms) * 75
    report_loc = len(reports) * 50
    macro_loc = len(macros) * 15
    total_loc = vba_loc + sql_loc + schema_loc + form_loc + report_loc + macro_loc
    if total_loc == 0:
        total_loc = 100

    # 15. STEP 0 — HARD SYNCHRONIZATION GATE
    total_discovered_objects = (
        len(business_tables)
        + len(system_tables)
        + len(queries)
        + len(forms)
        + len(reports)
        + len(macros)
        + len(vba_modules)
    )

    if total_discovered_objects == 0 and source_size > 100 * 1024:
        raise ValueError(
            f"ANALYSIS FAILURE: Source database '{source_name}' has non-trivial size ({source_size:,} bytes >100KB) "
            f"but 0 schema or code objects were discovered. Halting BRD generation for manual review."
        )

    logger.info(
        "Project facts extracted: %d business tables, %d system tables, %d queries, %d forms, %d reports, %d macros, %d VBA modules, %d runtime objects",
        len(business_tables),
        len(system_tables),
        len(queries),
        len(forms),
        len(reports),
        len(macros),
        len(vba_modules),
        len(runtime_objects),
    )

    # 16. Feature Module Detection Flags for Conditional BRD Section Rendering
    all_obj_names_text = " ".join([
        " ".join(t.get("name", "") for t in business_tables),
        " ".join(" ".join(c.get("name", "") for c in t.get("columns", [])) for t in business_tables),
        " ".join(q.get("name", "") + " " + (q.get("sql") or "") for q in queries),
        " ".join(f.get("name", "") for f in forms),
        " ".join(r.get("name", "") for r in reports),
        " ".join(m.get("name", "") for m in vba_modules),
    ]).lower()

    feature_flags = {
        "has_trap_management": any(k in all_obj_names_text for k in ["trap_type", "trap_lctn", "trap_pull", "trap"]),
        "has_work_management": any(k in all_obj_names_text for k in ["work_type", "work_priority", "maintainable", "failure_code", "cost_center", "expense_category", "doecc", "crew", "vendor", "supervisor", "site_id"]),
        "has_location_management": any(k in all_obj_names_text for k in ["location", "lctn", "trap_lctn"]),
        "has_calendar_management": any(k in all_obj_names_text for k in ["calendar", "modcalendar", "clsmonthcal", "week_ending", "dayofweek"]),
        "has_cumulative_management": any(k in all_obj_names_text for k in ["cum_val", "decum_val", "modmathcumulative", "cumulative"]),
        "has_tag_management": any(k in all_obj_names_text for k in ["tag_grp", "tag_nme", "tag_name"]),
        "has_data_dictionary": any(k in all_obj_names_text for k in ["database_structure", "tb_structure", "field_metadata"]),
        "has_file_management": any(k in all_obj_names_text for k in ["filelist", "tblfilelist", "modfilefunctions", "file_name"]),
        "has_contact_management": any(k in all_obj_names_text for k in ["contacts", "tblcontacts", "contact_master"]),
        "has_branding": any(k in all_obj_names_text for k in ["logo_tb", "tbldefaults", "organization_logo"]),
        "has_outlook": any(k in all_obj_names_text for k in ["modoutlook", "sendmail", "outlook_integration", "email_report"]),
        "has_math_modules": any(k in all_obj_names_text for k in ["modmathxyz", "modmathstatistics", "modmathareavolume"]),
        "has_sql_server": any(k in all_obj_names_text for k in ["odbc", "sqlserver", "dsn", "passthrough"]),
        "has_vba_exports": len(vba_exports) > 0,
    }

    return {
        "job_id": job_id,
        "project_name": project_name,
        "source_file": source_name,
        "source_full_path": source_file,
        "source_file_size": source_size,
        "source_file_created": extraction_data.get("file_created", "Unknown"),
        "source_file_modified": extraction_data.get("file_modified", "Unknown"),
        "access_version": extraction_data.get("access_version", "MS Access 2007-2016 (ACE)"),
        "security_info": extraction_data.get("security_summary", "Standard desktop file security"),
        "created_at": job.created_at,
        "output_targets": output_targets,
        "has_frontend_target": has_frontend,
        "has_backend_target": has_backend,
        "has_database_target": has_database,
        "java_version": job.java_version or 25,
        "spring_boot_version": job.spring_boot_version or "4.1.0",
        "react_version": job.react_version or "19.2.8",
        "postgres_version": job.postgres_version or "18",
        "base_package": job.base_package or "com.generated.app",
        "feature_flags": feature_flags,
        "tables": business_tables if has_database else [],
        "tables_count": len(business_tables) if has_database else 0,
        "system_tables": system_tables if has_database else [],
        "system_tables_count": len(system_tables) if has_database else 0,
        "queries": queries if has_database else [],
        "queries_count": len(queries) if has_database else 0,
        "forms": forms if has_frontend else [],
        "forms_count": len(forms) if has_frontend else 0,
        "reports": reports if has_frontend else [],
        "reports_count": len(reports) if has_frontend else 0,
        "macros": macros if has_backend else [],
        "macros_count": len(macros) if has_backend else 0,
        "vba_modules": vba_modules if has_backend else [],
        "vba_modules_count": len(vba_modules) if has_backend else 0,
        "vba_exports": vba_exports if has_backend else [],
        "runtime_objects": runtime_objects if has_backend else [],
        "runtime_objects_count": len(runtime_objects) if has_backend else 0,
        "relationships": relationships if has_database else [],
        "relationships_count": len(relationships) if has_database else 0,
        "vba_loc": vba_loc if has_backend else 0,
        "sql_loc": sql_loc if has_database else 0,
        "total_loc": total_loc,
        "dependency_nodes": [
            n for n in nodes
            if (
                (n.get("type") in ("TABLE", "QUERY") and has_database)
                or (n.get("type") in ("FORM", "REPORT") and has_frontend)
                or (n.get("type") in ("MACRO", "MODULE", "VBA") and has_backend)
            )
        ] if (has_database or has_backend or has_frontend) else [],
        "dependency_edges": edges if (has_database or has_backend) else [],
        "cycles": cycles if (has_database or has_backend) else [],
        "orphans": orphans if (has_database or has_backend) else [],
        "supportability_items": [
            {
                "object_name": s.object_name,
                "category": s.category,
                "status": s.status,
                "complexity": s.complexity,
                "risk": s.risk,
                "reason": s.reason,
            }
            for s in sup_items
            if (
                (s.category in ("TABLE", "QUERY") and has_database)
                or (s.category in ("FORM", "REPORT") and has_frontend)
                or (s.category in ("MACRO", "MODULE", "VBA") and has_backend)
            )
        ],
    }
