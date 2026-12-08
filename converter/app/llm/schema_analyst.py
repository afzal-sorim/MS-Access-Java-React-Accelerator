"""LLM-assisted schema reconciliation: Access metadata + saved queries + forms
+ VBA AST evidence -> schema analysis JSON, PostgreSQL DDL, review report.

The prompt is the versioned ``prompts/schema/migration_analyst`` template. All
of its inputs are built here from the ApplicationIR of the analysed database;
VBA evidence comes from walking the statement-level AST
(``analyzers.vba_ast``), never from regex over source text.

The LLM output is untrusted. It is validated against the source inventory
(no invented tables/columns, no destructive SQL, every authoritative table
present, confidences in range) and re-prompted once with the errors. When the
LLM is unavailable or still invalid, a deterministic analysis built from the
authoritative schema is returned instead, so the pipeline never depends on it.

Disable the LLM step with ``CONVERTER_LLM_SCHEMA=0``.
"""
from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Optional

from ..analyzers.vba_ast import (
    Assignment, CallStatement, DoLoop, ForEach, IfBlock, Node, ReturnAssignment,
    SelectCase, SingleLineIf, WithBlock, parse_procedure,
)
from ..naming import to_snake

logger = logging.getLogger("converter.llm.schema_analyst")

PROMPT_ID = "schema/migration_analyst"
SYSTEM_PROMPT_ID = "schema/system"
TASK = "schema_analysis"

MARK_JSON = "=== SCHEMA_ANALYSIS_JSON ==="
MARK_DDL = "=== POSTGRESQL_DDL ==="
MARK_REPORT = "=== MIGRATION_REVIEW_REPORT ==="

STATUSES = {"AUTHORITATIVE", "CONFIRMED", "INFERRED", "REVIEW_REQUIRED"}
DOMAIN_FUNCS = {"dlookup", "dcount", "dsum", "davg", "dmin", "dmax", "dfirst", "dlast", "dstdev", "dvar"}
SQL_VERBS = ("SELECT", "INSERT", "UPDATE", "DELETE")
FORBIDDEN_SQL = ("DROP", "TRUNCATE", "DELETE")
MAX_SECTION_CHARS = 60_000


# =================================================================== VBA AST

def _children(node: Node) -> Iterable[Node]:
    for attr in ("then_stmts", "else_stmts", "body", "stmts"):
        for c in getattr(node, attr, None) or []:
            if isinstance(c, Node):
                yield c
    if isinstance(node, IfBlock):
        for _, stmts in node.elseifs:
            yield from (s for s in stmts if isinstance(s, Node))
    if isinstance(node, SelectCase):
        for _, stmts in node.cases:
            yield from (s for s in stmts if isinstance(s, Node))


def _walk(nodes: Iterable[Node]) -> Iterable[Node]:
    for n in nodes:
        yield n
        yield from _walk(_children(n))


def _expressions(node: Node) -> list[str]:
    """Expression strings carried by an AST node."""
    out: list[str] = []
    if isinstance(node, Assignment):
        out += [node.target, node.value]
    elif isinstance(node, ReturnAssignment):
        out.append(node.value)
    elif isinstance(node, CallStatement):
        out.append(node.expression)
    elif isinstance(node, (IfBlock, SingleLineIf, DoLoop)):
        out.append(node.condition)
        if isinstance(node, IfBlock):
            out += [c for c, _ in node.elseifs]
    elif isinstance(node, SelectCase):
        out.append(node.subject_expr)
    elif isinstance(node, WithBlock):
        out.append(node.object_expr)
    elif isinstance(node, ForEach):
        out.append(node.collection_expr)
    return [e for e in out if e]


def _ident_char(ch: str) -> bool:
    return ch.isalnum() or ch in "_."


def _scan(expr: str) -> list[tuple[str, Any]]:
    """Tokenise a VBA expression into ('str', text) | ('id', name) | ('sym', ch).

    String literals honour VBA's doubled-quote escape; nothing inside a
    literal is ever treated as code.
    """
    toks: list[tuple[str, Any]] = []
    i, n = 0, len(expr)
    while i < n:
        ch = expr[i]
        if ch == '"':
            j, buf = i + 1, []
            while j < n:
                if expr[j] == '"':
                    if j + 1 < n and expr[j + 1] == '"':
                        buf.append('"')
                        j += 2
                        continue
                    break
                buf.append(expr[j])
                j += 1
            toks.append(("str", "".join(buf)))
            i = j + 1
        elif ch.isalpha() or ch == "_" or ch == "[":
            if ch == "[":
                j = expr.find("]", i)
                j = n if j < 0 else j + 1
            else:
                j = i
                while j < n and _ident_char(expr[j]):
                    j += 1
            toks.append(("id", expr[i:j]))
            i = j
        elif ch.isspace():
            i += 1
        else:
            toks.append(("sym", ch))
            i += 1
    return toks


def _split_args(toks: list[tuple[str, Any]], start: int) -> tuple[list[list[tuple[str, Any]]], int]:
    """Split the argument list beginning after '(' at *start*; returns (args, end)."""
    args, cur, depth, i = [], [], 1, start
    while i < len(toks):
        kind, val = toks[i]
        if kind == "sym" and val == "(":
            depth += 1
        elif kind == "sym" and val == ")":
            depth -= 1
            if depth == 0:
                args.append(cur)
                return args, i
        elif kind == "sym" and val == "," and depth == 1:
            args.append(cur)
            cur = []
            i += 1
            continue
        cur.append(toks[i])
        i += 1
    args.append(cur)
    return args, i


def _render(toks: list[tuple[str, Any]]) -> str:
    """Render tokens as a SQL-ish fragment: literal text kept, '&' joins
    dropped, any non-literal operand shown as a ``<expr:...>`` placeholder."""
    parts: list[str] = []
    for kind, val in toks:
        if kind == "str":
            parts.append(val)
        elif kind == "id":
            parts.append(f"<expr:{val}>")
        elif val not in "&+":
            parts.append(val)
    return "".join(parts).strip()


def _clean_name(raw: str) -> str:
    return raw.strip().strip("[]").strip()


@dataclass
class VbaEvidence:
    module: str
    procedure: str
    domain_calls: list[dict] = field(default_factory=list)
    sql_strings: list[str] = field(default_factory=list)
    executes: list[str] = field(default_factory=list)
    recordsets: list[dict] = field(default_factory=list)
    recordset_fields: list[dict] = field(default_factory=list)
    references_tables: list[str] = field(default_factory=list)

    def empty(self) -> bool:
        return not (self.domain_calls or self.sql_strings or self.executes
                    or self.recordsets or self.recordset_fields)

    def as_dict(self) -> dict:
        d = {k: v for k, v in self.__dict__.items() if v}
        return d


def _evidence_from_expression(expr: str, ev: VbaEvidence, rs_vars: dict[str, str],
                              set_target: Optional[str] = None) -> None:
    toks = _scan(expr)
    # SQL string literals (concatenated pieces rendered with placeholders).
    if any(k == "str" and v.lstrip().upper().startswith(SQL_VERBS) for k, v in toks):
        frag = _render(toks)
        if frag and frag not in ev.sql_strings:
            ev.sql_strings.append(frag[:600])
    for i, (kind, val) in enumerate(toks):
        if kind != "id":
            continue
        low = val.lower()
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        is_call = nxt == ("sym", "(")
        base = low.rsplit(".", 1)[-1]
        if is_call and base in DOMAIN_FUNCS:
            args, _ = _split_args(toks, i + 2)
            domain = _render(args[1]) if len(args) > 1 else ""
            ev.domain_calls.append({
                "function": val.rsplit(".", 1)[-1],
                "expression": _render(args[0]) if args else "",
                "domain": _clean_name(domain),
                "criteria": _render(args[2]) if len(args) > 2 else "",
            })
        elif is_call and base == "openrecordset":
            args, _ = _split_args(toks, i + 2)
            src = _render(args[0]) if args else ""
            entry = {"source": _clean_name(src)}
            if set_target:
                entry["variable"] = set_target
                rs_vars[set_target.lower()] = entry["source"]
            ev.recordsets.append(entry)
        elif is_call and base in ("execute", "runsql"):
            args, _ = _split_args(toks, i + 2)
            if args and args[0]:
                ev.executes.append(_render(args[0])[:600])
        elif is_call and low.endswith(".fields") and low.split(".")[0] in rs_vars:
            args, _ = _split_args(toks, i + 2)
            if args and args[0] and args[0][0][0] == "str":
                ev.recordset_fields.append({"recordset": low.split(".")[0],
                                            "source": rs_vars[low.split(".")[0]],
                                            "field": args[0][0][1]})
        # rs!Field  (bang access)
        if nxt == ("sym", "!") and low in rs_vars and i + 2 < len(toks) and toks[i + 2][0] == "id":
            ev.recordset_fields.append({"recordset": low, "source": rs_vars[low],
                                        "field": _clean_name(toks[i + 2][1])})


def _call_without_parens(expr: str, ev: VbaEvidence) -> None:
    """`CurrentDb.Execute "..."` / `DoCmd.RunSQL strSQL` (no parentheses)."""
    toks = _scan(expr)
    if not toks or toks[0][0] != "id":
        return
    base = toks[0][1].lower().rsplit(".", 1)[-1]
    if base in ("execute", "runsql") and (len(toks) < 2 or toks[1] != ("sym", "(")):
        rest, depth = [], 0
        for t in toks[1:]:
            if t == ("sym", "(" ):
                depth += 1
            elif t == ("sym", ")"):
                depth -= 1
            elif t == ("sym", ",") and depth == 0:
                break
            rest.append(t)
        frag = _render(rest)
        if frag:
            ev.executes.append(frag[:600])


def extract_vba_evidence(app_ir) -> list[VbaEvidence]:
    """Walk every procedure's AST and collect database evidence."""
    out: list[VbaEvidence] = []
    for mod in getattr(app_ir, "vba_modules", []) or []:
        for proc in mod.procedures:
            ast = parse_procedure(proc.name, proc.parameters, proc.return_type, proc.kind, proc.body or "")
            ev = VbaEvidence(mod.name, proc.name, references_tables=list(proc.references_tables or []))
            rs_vars: dict[str, str] = {}
            for node in _walk(ast.body):
                if isinstance(node, Assignment) and node.target.count('"') % 2 == 1:
                    # The parser split a statement on an '=' inside a string
                    # literal (e.g. CurrentDb.Execute "UPDATE t SET a=1 ...").
                    # Re-read the node's full source line as one statement.
                    line = node.source_line or f"{node.target}={node.value}"
                    _evidence_from_expression(line, ev, rs_vars)
                    _call_without_parens(line, ev)
                    continue
                target = None
                if isinstance(node, Assignment):
                    t = node.target.strip()
                    if t.lower().startswith("set "):
                        target = t[4:].strip()
                    elif node.is_set:
                        target = t
                for expr in _expressions(node):
                    _evidence_from_expression(expr, ev, rs_vars, set_target=target)
                if isinstance(node, CallStatement):
                    _call_without_parens(node.expression, ev)
            if not ev.empty():
                out.append(ev)
    return out


# =================================================================== inventory

def _role(t) -> str:
    r = getattr(t, "role", "ENTITY")
    return getattr(r, "value", r) or "ENTITY"


def _source_tables(app_ir) -> list:
    return [t for t in app_ir.tables if _role(t) != "SYSTEM" and not t.name.lower().startswith("msys")]


@dataclass
class Inventory:
    authoritative: dict[str, Any]                 # lower name -> TableIR
    referenced_only: dict[str, list[str]]         # lower name -> evidence refs
    unresolved: list[str]
    names: dict[str, str]                         # lower -> display name

    def known(self, name: str) -> bool:
        low = (name or "").lower()
        return low in self.authoritative or low in self.referenced_only


def build_inventory(app_ir, vba: list[VbaEvidence]) -> Inventory:
    auth = {t.name.lower(): t for t in _source_tables(app_ir)}
    queries = {q.name.lower() for q in app_ir.queries}
    names = {t.name.lower(): t.name for t in _source_tables(app_ir)}
    refs: dict[str, list[str]] = {}

    def add(name: Optional[str], ref: str) -> None:
        name = _clean_name(name or "")
        low = name.lower()
        if not name or low in auth or low in queries or low.startswith("msys") or "<expr" in low:
            return
        if " " in name.strip() and not name.startswith("["):
            # A sentence/SQL fragment, not an object name.
            if any(name.upper().startswith(v) for v in SQL_VERBS):
                return
        names.setdefault(low, name)
        refs.setdefault(low, []).append(ref)

    for q in app_ir.queries:
        # Pass-through SQL runs on a remote server (T-SQL etc.): its names are
        # server objects, aliases or functions, never Access tables.
        if str(getattr(q.kind, "value", q.kind)).upper() in ("PASS_THROUGH", "DDL"):
            continue
        for t in q.references_tables or []:
            add(t, f"SAVED_QUERY:{q.name}")
    for kind, objs in (("FORM", app_ir.forms), ("REPORT", app_ir.reports)):
        for o in objs:
            if (o.record_source_kind or "").upper() == "TABLE":
                add(o.record_source, f"FORM_REPORT:{kind}:{o.name}")
    for ev in vba:
        for t in ev.references_tables:
            add(t, f"VBA_AST:{ev.module}.{ev.procedure}")
        for d in ev.domain_calls:
            add(d["domain"], f"VBA_AST:{ev.module}.{ev.procedure}:{d['function']}")
        for r in ev.recordsets:
            src = r.get("source", "")
            if src and not src.upper().startswith(SQL_VERBS):
                add(src, f"VBA_AST:{ev.module}.{ev.procedure}:OpenRecordset")

    # A reference seen only once in VBA is unresolved, not a table candidate.
    referenced, unresolved = {}, []
    for low, ev_refs in refs.items():
        if any(not r.startswith("VBA_AST") for r in ev_refs) or len(ev_refs) > 1:
            referenced[low] = ev_refs
        else:
            unresolved.append(names[low])
    return Inventory(auth, referenced, sorted(unresolved), names)


def migration_mode(app_ir, inv: Inventory) -> str:
    if not inv.authoritative:
        return "vba-inference-only"
    if inv.referenced_only:
        return "hybrid"
    return "schema-first"


# =================================================================== inputs

def _schema_input(app_ir) -> str:
    tables = []
    for t in _source_tables(app_ir):
        tables.append({
            "table": t.name, "linked": t.is_linked or None, "external_kind": t.external_kind,
            "row_count": t.row_count,
            "columns": [{k: v for k, v in {
                "name": c.name, "access_type": c.access_type, "size": c.size,
                "precision": c.precision, "scale": c.scale, "required": c.required or None,
                "allow_null": c.allow_null, "primary_key": c.primary_key or None,
                "auto_number": c.auto_number or None, "unique": c.unique or None,
                "default": c.default_value, "validation_rule": c.validation_rule,
                "ole": c.is_ole or None, "attachment": c.is_attachment or None,
                "hyperlink": c.is_hyperlink or None, "calculated": c.calculated_expression,
                "multivalue": c.is_multivalue or None,
            }.items() if v is not None} for c in t.columns],
            "indexes": [{"name": i.name, "columns": i.columns, "primary": i.primary, "unique": i.unique}
                        for i in t.indexes],
        })
    rels = [{"name": r.name, "parent_table": r.parent_table, "parent_columns": r.parent_columns,
             "child_table": r.child_table, "child_columns": r.child_columns,
             "enforce_integrity": r.enforce_integrity, "cascade_update": r.cascade_update,
             "cascade_delete": r.cascade_delete}
            for r in app_ir.relationships]
    if not tables:
        return "(none — no authoritative Access schema is available)"
    return json.dumps({"tables": tables, "relationships": rels}, indent=1, default=str)


def _queries_input(app_ir) -> str:
    qs = [{"name": q.name, "kind": getattr(q.kind, "value", q.kind), "sql": q.sql,
           "parameters": q.parameters or None, "references_tables": q.references_tables or None,
           "access_functions": q.access_functions or None}
          for q in app_ir.queries if (q.sql or "").strip()]
    return json.dumps(qs, indent=1, default=str) if qs else "(none)"


def _forms_input(app_ir) -> str:
    out = []
    for kind, objs in (("FORM", app_ir.forms), ("REPORT", app_ir.reports)):
        for o in objs:
            bound = [{"control": c.name, "type": c.control_type, "control_source": c.control_source,
                      "row_source": c.row_source, "row_source_kind": c.row_source_kind}
                     for c in o.controls if c.control_source or c.row_source]
            if o.record_source or bound:
                out.append({"kind": kind, "name": o.name, "record_source": o.record_source,
                            "record_source_kind": o.record_source_kind, "bound_controls": bound})
    return json.dumps(out, indent=1, default=str) if out else "(none)"


def _vba_input(vba: list[VbaEvidence]) -> str:
    if not vba:
        return "(no database evidence found in VBA procedures)"
    return json.dumps([e.as_dict() for e in vba], indent=1, default=str)


def _profile_input(app_ir) -> str:
    prof = [{"table": t.name, "row_count": t.row_count} for t in _source_tables(app_ir)
            if t.row_count is not None]
    return json.dumps(prof, indent=1) if prof else "(no CSV/import data profile supplied)"


def _cap(text: str) -> str:
    if len(text) <= MAX_SECTION_CHARS:
        return text
    return text[:MAX_SECTION_CHARS] + "\n... (truncated; remaining evidence omitted for size)"


@dataclass
class AnalysisContext:
    app_ir: Any
    region: str
    target_schema: str
    postgres_version: str
    timestamp: str
    vba: list[VbaEvidence]
    inventory: Inventory
    mode: str

    @property
    def suffix(self) -> str:
        return f"_{self.region}" if self.region else ""

    def target_table(self, source: str) -> str:
        return f"{to_snake(source)}{self.suffix}"


def build_context(app_ir, *, region: Optional[str] = None, target_schema: Optional[str] = None,
                  postgres_version: str = "16", timestamp: Optional[str] = None,
                  mode: Optional[str] = None) -> AnalysisContext:
    vba = extract_vba_evidence(app_ir)
    inv = build_inventory(app_ir, vba)
    return AnalysisContext(
        app_ir=app_ir, region=(region or "").strip().lower(),
        target_schema=(target_schema or "public").strip().lower() or "public",
        postgres_version=postgres_version,
        timestamp=timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        vba=vba, inventory=inv, mode=mode or migration_mode(app_ir, inv),
    )


def render_prompt(ctx: AnalysisContext, template: str) -> str:
    values = {
        "application_name": ctx.app_ir.application_name,
        "region": ctx.region or "(none)",
        "table_suffix": ctx.suffix or "(no suffix)",
        "postgres_version": ctx.postgres_version,
        "target_schema": ctx.target_schema,
        "generation_timestamp": ctx.timestamp,
        "migration_mode": ctx.mode,
        "access_schema_ddl_or_metadata": _cap(_schema_input(ctx.app_ir)),
        "access_saved_queries": _cap(_queries_input(ctx.app_ir)),
        "forms_and_reports_metadata": _cap(_forms_input(ctx.app_ir)),
        "vba_ast_analysis": _cap(_vba_input(ctx.vba)),
        "data_profile": _profile_input(ctx.app_ir),
    }
    out = template
    for k, v in values.items():
        out = out.replace("{{" + k + "}}", str(v))
    return out


# =================================================================== parsing / validation

@dataclass
class SchemaAnalysisResult:
    analysis: dict
    ddl: str
    report: str
    generator: str                     # "llm" | "deterministic"
    errors: list[str] = field(default_factory=list)
    prompt_ref: Optional[str] = None


def split_sections(text: str) -> tuple[str, str, str]:
    from .tuning import clean_llm_text
    t = clean_llm_text(text or "")

    def strip_fence(s: str) -> str:
        s = s.strip()
        if s.startswith("```"):
            s = s.split("\n", 1)[1] if "\n" in s else ""
        if s.endswith("```"):
            s = s[:-3]
        return s.strip()

    i, j, k = t.find(MARK_JSON), t.find(MARK_DDL), t.find(MARK_REPORT)
    if i >= 0 and j >= 0 and k >= 0 and (i < j < k):
        return (
            strip_fence(t[i + len(MARK_JSON):j]),
            strip_fence(t[j + len(MARK_DDL):k]),
            strip_fence(t[k + len(MARK_REPORT):])
        )

    # Fallback to flexible regex search if exact string match fails
    import re
    m_json = re.search(r"===?\s*SCHEMA_ANALYSIS_JSON\s*===?", t, re.IGNORECASE)
    m_ddl = re.search(r"===?\s*POSTGRESQL_DDL\s*===?", t, re.IGNORECASE)
    m_rep = re.search(r"===?\s*MIGRATION_REVIEW_REPORT\s*===?", t, re.IGNORECASE)

    if m_json and m_ddl and m_rep:
        i, j, k = m_json.start(), m_ddl.start(), m_rep.start()
        i_end, j_end, k_end = m_json.end(), m_ddl.end(), m_rep.end()
        if i < j < k:
            return (
                strip_fence(t[i_end:j]),
                strip_fence(t[j_end:k]),
                strip_fence(t[k_end:])
            )

    raise ValueError(f"response must contain the three section markers in order: {MARK_JSON}, {MARK_DDL}, {MARK_REPORT}")


def _sql_code_words(ddl: str) -> list[str]:
    """Upper-cased words of the DDL outside comments and string literals."""
    words, buf, i, n = [], [], 0, len(ddl)
    while i < n:
        ch = ddl[i]
        if ddl.startswith("--", i):
            nl = ddl.find("\n", i)
            i = n if nl < 0 else nl
            continue
        if ddl.startswith("/*", i):
            end = ddl.find("*/", i + 2)
            i = n if end < 0 else end + 2
            continue
        if ch == "'":
            end = i + 1
            while end < n:
                if ddl[end] == "'" and not (end + 1 < n and ddl[end + 1] == "'"):
                    break
                end += 2 if ddl[end] == "'" else 1
            i = end + 1
            continue
        if ch.isalnum() or ch == "_":
            buf.append(ch)
        elif buf:
            words.append("".join(buf).upper())
            buf = []
        i += 1
    if buf:
        words.append("".join(buf).upper())
    return words


def validate(ctx: AnalysisContext, analysis: Any, ddl: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(analysis, dict):
        return ["SCHEMA_ANALYSIS_JSON must be a JSON object"]
    tables = analysis.get("tables")
    if not isinstance(tables, list):
        return ["SCHEMA_ANALYSIS_JSON.tables must be a list"]
    inv = ctx.inventory
    seen = set()
    for t in tables:
        if not isinstance(t, dict):
            errors.append("each table entry must be an object")
            continue
        src = str(t.get("sourceTable") or "")
        low = src.lower()
        seen.add(low)
        if not inv.known(src):
            errors.append(f"table '{src}' is not in the source inventory (invented tables are not allowed)")
            continue
        status = str(t.get("status") or "")
        if status not in STATUSES:
            errors.append(f"table '{src}': invalid status '{status}'")
        conf = t.get("confidence")
        if not isinstance(conf, (int, float)) or not 0 <= conf <= 1:
            errors.append(f"table '{src}': confidence must be a number between 0 and 1")
        if low in inv.authoritative:
            src_cols = {c.name.lower() for c in inv.authoritative[low].columns}
            for c in t.get("columns") or []:
                name = str((c or {}).get("sourceColumn") or "")
                if name.lower() not in src_cols and (c or {}).get("status") == "AUTHORITATIVE":
                    errors.append(f"column '{src}.{name}' is marked AUTHORITATIVE but is not in the Access schema")
        elif status == "AUTHORITATIVE":
            errors.append(f"table '{src}' has no Access definition and cannot be AUTHORITATIVE")
    missing = [inv.authoritative[k].name for k in inv.authoritative if k not in seen]
    if missing:
        errors.append("authoritative tables missing from the analysis: " + ", ".join(missing[:20]))

    words = _sql_code_words(ddl)
    # "ON DELETE CASCADE" in a foreign key is not a destructive statement.
    bad = sorted({w for k, w in enumerate(words)
                  if w in FORBIDDEN_SQL and not (w == "DELETE" and k and words[k - 1] == "ON")})
    if bad:
        errors.append(f"POSTGRESQL_DDL contains forbidden destructive statements: {', '.join(bad)}")
    if "CREATE SCHEMA IF NOT EXISTS" not in " ".join(words):
        errors.append("POSTGRESQL_DDL must contain CREATE SCHEMA IF NOT EXISTS")
    if not ddl.lstrip().startswith("-- schema.sql"):
        errors.append("POSTGRESQL_DDL must start with the required '-- schema.sql' header")
    return errors


# =================================================================== deterministic analysis

def _type_for(col) -> tuple[str, Optional[dict]]:
    """Return (postgres type, review item or None) per the prompt's mapping."""
    t = (col.access_type or "").strip().lower()
    if col.is_ole or t in ("ole object", "binary", "long binary"):
        return "BYTEA", {"severity": "HIGH", "issue": "OLE Object column",
                         "action": "Decide storage (BYTEA vs object storage) and extract embedded files", "hours": 4}
    if col.is_attachment or t == "attachment":
        return "BYTEA", {"severity": "HIGH", "issue": "Attachment column",
                         "action": "Model attachments as a child table or object storage", "hours": 6}
    if col.is_multivalue:
        return "TEXT", {"severity": "HIGH", "issue": "Multi-value field",
                        "action": "Normalise into a junction table", "hours": 4}
    if col.auto_number and t in ("long", "long integer", "autonumber", "integer", ""):
        return "INTEGER GENERATED BY DEFAULT AS IDENTITY", None
    if col.is_replication_id or t in ("guid", "replication id", "replicationid"):
        return "UUID", None
    if col.is_hyperlink or t == "hyperlink":
        return "TEXT", {"severity": "LOW", "issue": "Hyperlink column stored as TEXT",
                        "action": "Confirm display#address#subaddress parsing", "hours": 0.5}
    mapping = {
        "byte": "SMALLINT", "integer": "SMALLINT", "integer (short)": "SMALLINT",
        "long": "INTEGER", "long integer": "INTEGER", "single": "REAL",
        "double": "DOUBLE PRECISION", "currency": "NUMERIC(19,4)",
        "yes/no": "BOOLEAN", "yesno": "BOOLEAN", "boolean": "BOOLEAN",
        "date/time": "TIMESTAMP", "datetime": "TIMESTAMP", "date/time extended": "TIMESTAMP",
        "memo": "TEXT", "long text": "TEXT", "longtext": "TEXT", "bigint": "BIGINT",
    }
    if t in mapping:
        return mapping[t], None
    if t in ("decimal", "numeric"):
        if col.precision:
            return f"NUMERIC({col.precision},{col.scale or 0})", None
        return "NUMERIC", {"severity": "LOW", "issue": "Decimal precision/scale unknown",
                           "action": "Confirm precision and scale", "hours": 0.25}
    if t in ("text", "short text", "char"):
        return f"VARCHAR({int(col.size)})" if col.size else "VARCHAR(255)", None
    return "TEXT", {"severity": "MEDIUM", "issue": f"Unrecognised Access type '{col.access_type}'",
                    "action": "Confirm the target type", "hours": 0.5}


def _default_for(raw: Optional[str], pg_type: str) -> tuple[Optional[str], bool]:
    """Translate an Access default; returns (sql_default, needs_review)."""
    if raw is None or not str(raw).strip():
        return None, False
    v = str(raw).strip()
    low = v.lower().rstrip(";")
    if low in ("now()", "=now()"):
        return "CURRENT_TIMESTAMP", False
    if low in ("date()", "=date()"):
        return "CURRENT_DATE", False
    if low in ("true", "yes", "-1") and pg_type == "BOOLEAN":
        return "TRUE", False
    if low in ("false", "no", "0") and pg_type == "BOOLEAN":
        return "FALSE", False
    num = v[1:] if v.startswith("-") else v
    if num.replace(".", "", 1).isdigit() and pg_type != "BOOLEAN":
        return v, False
    if len(v) >= 2 and v[0] == v[-1] == '"':
        return "'" + v[1:-1].replace("'", "''") + "'", False
    return None, True


def _q(ident: str) -> str:
    return '"' + ident.replace('"', '""') + '"'


def _lit(text: str) -> str:
    return "'" + str(text).replace("'", "''") + "'"


def deterministic_analysis(ctx: AnalysisContext) -> SchemaAnalysisResult:
    """Analysis, DDL and report built only from authoritative metadata."""
    app, inv = ctx.app_ir, ctx.inventory
    review: list[dict] = []
    decisions: list[dict] = []
    tables_json: list[dict] = []
    fk_by_child: dict[str, list] = {}
    for r in app.relationships:
        if r.parent_table.lower() in inv.authoritative and r.child_table.lower() in inv.authoritative:
            fk_by_child.setdefault(r.child_table.lower(), []).append(r)

    def add_review(sev, obj, issue, reason, action, hours):
        review.append({"severity": sev, "object": obj, "issue": issue, "reason": reason,
                       "recommendedAction": action, "estimatedEffortHours": hours})

    for low, t in inv.authoritative.items():
        target = ctx.target_table(t.name)
        cols = []
        pk_cols = [c.name for c in t.columns if c.primary_key]
        if not pk_cols:
            for idx in t.indexes:
                if idx.primary:
                    pk_cols = list(idx.columns)
        for c in t.columns:
            pg, rv = _type_for(c)
            if rv:
                add_review(rv["severity"], f"{t.name}.{c.name}", rv["issue"],
                           f"Access type {c.access_type}", rv["action"], rv["hours"])
            default, dreview = _default_for(c.default_value, pg)
            if dreview:
                add_review("LOW", f"{t.name}.{c.name}", "Default not converted",
                           f"Access default {c.default_value!r} has no unambiguous PostgreSQL equivalent",
                           "Translate the default manually", 0.5)
            if c.validation_rule:
                add_review("MEDIUM", f"{t.name}.{c.name}", "Validation rule not converted to CHECK",
                           f"Access rule: {c.validation_rule}", "Write an equivalent CHECK constraint", 1)
            if c.calculated_expression:
                add_review("MEDIUM", f"{t.name}.{c.name}", "Calculated column",
                           f"Expression: {c.calculated_expression}",
                           "Use a generated column or compute in a view", 1)
            nullable = bool(c.allow_null) and not c.required and c.name not in pk_cols
            cols.append({
                "sourceColumn": c.name, "targetColumn": to_snake(c.name),
                "sourceType": c.access_type, "targetType": pg, "nullable": nullable,
                "default": default, "status": "AUTHORITATIVE", "confidence": 1.0,
                "evidence": [{"sourceType": "ACCESS_DDL", "reference": f"{t.name}.{c.name}"}],
            })
        if not pk_cols:
            add_review("MEDIUM", t.name, "No primary key", "The Access table defines no primary key",
                       "Choose a key before migration (do not assume a column named ID)", 1)
        if t.is_linked:
            add_review("HIGH", t.name, "Linked table",
                       f"Data lives in an external source ({t.external_kind or 'unknown'})",
                       "Migrate or federate the external source", 4)
        fks = [{
            "name": r.name, "columns": [to_snake(c) for c in r.child_columns],
            "referencesTable": ctx.target_table(r.parent_table),
            "referencesColumns": [to_snake(c) for c in r.parent_columns],
            "onDelete": "CASCADE" if r.cascade_delete else "NO ACTION",
            "onUpdate": "CASCADE" if r.cascade_update else "NO ACTION",
            "status": "AUTHORITATIVE", "confidence": 1.0,
            "evidence": [{"sourceType": "ACCESS_DDL", "reference": f"Relationship {r.name}"}],
        } for r in fk_by_child.get(low, [])]
        tables_json.append({
            "sourceTable": t.name, "targetTable": target, "status": "AUTHORITATIVE", "confidence": 1.0,
            "evidence": [{"sourceType": "ACCESS_DDL", "reference": t.name}],
            "columns": cols,
            "primaryKey": {"columns": [to_snake(c) for c in pk_cols],
                           "status": "AUTHORITATIVE" if pk_cols else "REVIEW_REQUIRED",
                           "confidence": 1.0 if pk_cols else 0.0,
                           "evidence": [{"sourceType": "ACCESS_DDL", "reference": f"{t.name} primary key"}] if pk_cols else []},
            "foreignKeys": fks,
            "indexes": [{"name": i.name, "columns": [to_snake(c) for c in i.columns], "unique": i.unique}
                        for i in t.indexes if not i.primary],
        })

    for low, refs in inv.referenced_only.items():
        add_review("HIGH", inv.names[low], "Referenced table has no Access definition",
                   "Referenced by " + ", ".join(sorted(set(refs))[:5]),
                   "Locate the source definition (linked back-end or deleted table)", 2)
    for name in inv.unresolved:
        add_review("LOW", name, "Unresolved VBA reference",
                   "Seen in a single VBA procedure only; not treated as a table",
                   "Confirm whether this is a table, query or variable", 0.25)
    for q in app.queries:
        if str(getattr(q.kind, "value", q.kind)).upper() == "PASS_THROUGH":
            add_review("MEDIUM", q.name, "Pass-through query",
                       "SQL runs on an external server; its objects are not part of the Access schema",
                       "Re-implement against PostgreSQL or keep the external source", 2)
    for r in app.relationships:
        if r.parent_table.lower() not in inv.authoritative or r.child_table.lower() not in inv.authoritative:
            add_review("MEDIUM", r.name, "Relationship not created",
                       f"{r.child_table} -> {r.parent_table}: one side has no authoritative table",
                       "Create the foreign key after the missing table is migrated", 0.5)

    if ctx.mode == "vba-inference-only":
        completeness = "PROVISIONAL"
    elif inv.referenced_only:
        completeness = "PARTIAL"
    else:
        completeness = "COMPLETE"
    decisions.append({"decision": "Deterministic analysis from authoritative Access metadata only",
                      "reason": "LLM reconciliation not used or not accepted"})
    analysis = {
        "application": app.application_name, "targetDatabase": "PostgreSQL",
        "targetSchema": ctx.target_schema, "migrationMode": ctx.mode,
        "overallCompleteness": completeness,
        "sourceInventory": {
            "authoritativeTables": [t.name for t in inv.authoritative.values()],
            "referencedOnlyTables": [inv.names[k] for k in inv.referenced_only],
            "unresolvedReferences": inv.unresolved,
        },
        "tables": tables_json, "decisions": decisions, "reviewRequired": review,
        "validationPlan": {
            "expectedTables": [t["targetTable"] for t in tables_json],
            "rowCountChecks": [{"sourceTable": t.name, "targetTable": ctx.target_table(t.name),
                                "expectedRows": t.row_count}
                               for t in inv.authoritative.values()],
            "checksumStrategy": "Canonical sort by primary key; normalize NULL, timestamps, decimals, "
                                "and boolean values before hashing.",
        },
    }
    ddl = _ddl_from_analysis(ctx, analysis)
    report = _report_from_analysis(ctx, analysis)
    return SchemaAnalysisResult(analysis, ddl, report, "deterministic")


def _ddl_from_analysis(ctx: AnalysisContext, a: dict) -> str:
    s = ctx.target_schema
    lines = [
        "-- schema.sql : DDL generated deterministically from reconciled migration analysis",
        f"-- Application: {a['application']}",
        f"-- Region: {ctx.region or '(none)'}",
        f"-- Migration mode: {a['migrationMode']}",
        f"-- Completeness: {a['overallCompleteness']}",
        f"-- Generated at: {ctx.timestamp}",
        "",
        f"CREATE SCHEMA IF NOT EXISTS {_q(s)};",
        f"SET search_path TO {_q(s)};",
        "",
    ]
    if a["overallCompleteness"] == "PROVISIONAL":
        lines.insert(6, "-- PROVISIONAL INFERRED SCHEMA — NOT A COMPLETE MIGRATION.")
    tables = [t for t in a["tables"] if t["status"] in ("AUTHORITATIVE", "CONFIRMED")
              or (t["status"] == "INFERRED" and t["confidence"] >= 0.70)]
    # Dependency order: parents before children.
    by_target = {t["targetTable"]: t for t in tables}
    ordered, visiting, done = [], set(), set()

    def visit(name):
        if name in done or name not in by_target or name in visiting:
            return
        visiting.add(name)
        for fk in by_target[name]["foreignKeys"]:
            visit(fk["referencesTable"])
        visiting.discard(name)
        done.add(name)
        ordered.append(by_target[name])

    for t in tables:
        visit(t["targetTable"])

    for t in ordered:
        cols = []
        for c in t["columns"]:
            parts = [_q(c["targetColumn"]), c["targetType"]]
            if c.get("default") is not None:
                parts.append(f"DEFAULT {c['default']}")
            if not c.get("nullable", True):
                parts.append("NOT NULL")
            cols.append("    " + " ".join(parts))
        pk = t["primaryKey"]["columns"]
        if pk:
            cols.append(f"    CONSTRAINT {_q('pk_' + t['targetTable'])} PRIMARY KEY ("
                        + ", ".join(_q(c) for c in pk) + ")")
        lines.append(f"CREATE TABLE IF NOT EXISTS {_q(t['targetTable'])} (")
        lines.append(",\n".join(cols))
        lines.append(");")
        if t["sourceTable"] != t["targetTable"]:
            lines.append(f"COMMENT ON TABLE {_q(t['targetTable'])} IS {_lit('Access table: ' + t['sourceTable'])};")
        for c in t["columns"]:
            note = []
            if c["sourceColumn"] != c["targetColumn"]:
                note.append(f"Access column: {c['sourceColumn']}")
            if c["status"] != "AUTHORITATIVE":
                note.append(f"{c['status']} (confidence {c['confidence']:.2f})")
            if c["targetType"] == "BYTEA" and str(c.get("sourceType", "")).lower() in ("ole object", "attachment"):
                note.append("REVIEW_REQUIRED: binary content")
            if note:
                lines.append(f"COMMENT ON COLUMN {_q(t['targetTable'])}.{_q(c['targetColumn'])} "
                             f"IS {_lit('; '.join(note))};")
        lines.append("")
    for t in ordered:
        for fk in t["foreignKeys"]:
            if fk.get("confidence", 0) < 0.90 or fk["referencesTable"] not in by_target:
                continue
            name = _q(("fk_" + t["targetTable"] + "_" + to_snake(fk["name"]))[:63])
            lines.append(
                f"ALTER TABLE {_q(t['targetTable'])} ADD CONSTRAINT {name} FOREIGN KEY ("
                + ", ".join(_q(c) for c in fk["columns"]) + f") REFERENCES {_q(fk['referencesTable'])} ("
                + ", ".join(_q(c) for c in fk["referencesColumns"])
                + f") ON UPDATE {fk['onUpdate']} ON DELETE {fk['onDelete']};")
    for t in ordered:
        for idx in t["indexes"]:
            if not idx["columns"]:
                continue
            name = _q(("ix_" + t["targetTable"] + "_" + to_snake(idx["name"]))[:63])
            lines.append(f"CREATE {'UNIQUE ' if idx.get('unique') else ''}INDEX IF NOT EXISTS {name} ON "
                         f"{_q(t['targetTable'])} (" + ", ".join(_q(c) for c in idx["columns"]) + ");")
    for t in ordered:
        for c in t["columns"]:
            if "IDENTITY" in c["targetType"]:
                tbl, col = _q(t["targetTable"]), _q(c["targetColumn"])
                lines.append(
                    f"SELECT setval(pg_get_serial_sequence({_lit(s + '.' + t['targetTable'])}, "
                    f"{_lit(c['targetColumn'])}), COALESCE((SELECT MAX({col}) FROM {tbl}), 0) + 1, false);")
    return "\n".join(lines).rstrip() + "\n"


def _verdict(review: list[dict]) -> str:
    if any(r.get("severity") == "HIGH" for r in review):
        return "NOT READY FOR MIGRATION"
    if review:
        return "READY WITH REVIEW ITEMS"
    return "READY FOR MIGRATION"


def _report_from_analysis(ctx: AnalysisContext, a: dict) -> str:
    inv = a["sourceInventory"]
    review = a["reviewRequired"]
    hours = sum(float(r.get("estimatedEffortHours") or 0) for r in review)
    out = [
        f"# Migration review — {a['application']}",
        "",
        "## 1. Conversion summary",
        f"- Mode: **{a['migrationMode']}** · Completeness: **{a['overallCompleteness']}**",
        f"- Target: PostgreSQL {ctx.postgres_version}, schema `{a['targetSchema']}`"
        + (f", table suffix `{ctx.suffix}`" if ctx.suffix else ""),
        f"- Authoritative tables: {len(inv['authoritativeTables'])} · referenced-only: "
        f"{len(inv['referencedOnlyTables'])} · unresolved references: {len(inv['unresolvedReferences'])}",
        f"- VBA procedures with database evidence (AST): {len(ctx.vba)}",
        "",
        "## 2. Table-by-table reconciliation",
        "| Source table | Target table | Status | Confidence | Columns | PK |",
        "|---|---|---|---|---|---|",
    ]
    for t in a["tables"]:
        out.append(f"| {t['sourceTable']} | {t['targetTable']} | {t['status']} | {t['confidence']:.2f} | "
                   f"{len(t['columns'])} | {', '.join(t['primaryKey']['columns']) or '—'} |")
    out += ["", "## 3. Missing source tables or columns"]
    out += [f"- {n}" for n in inv["referencedOnlyTables"]] or ["- None"]
    out += ["", "## 4. Inferred objects and their confidence"]
    inferred = [t for t in a["tables"] if t["status"] != "AUTHORITATIVE"]
    out += [f"- {t['sourceTable']}: {t['status']} ({t['confidence']:.2f})" for t in inferred] or ["- None"]
    out += ["", "## 5. Relationships not created automatically"]
    rel = [r for r in review if r["issue"] == "Relationship not created"]
    out += [f"- {r['object']}: {r['reason']}" for r in rel] or ["- None"]
    out += ["", "## 6. Data migration validation checks",
            "| Target table | Expected rows |", "|---|---|"]
    for c in a["validationPlan"]["rowCountChecks"]:
        out.append(f"| {c['targetTable']} | {c['expectedRows'] if c['expectedRows'] is not None else 'unknown'} |")
    out += ["",
            "- Primary-key uniqueness: `SELECT pk, COUNT(*) FROM t GROUP BY pk HAVING COUNT(*) > 1` returns no rows.",
            "- Foreign-key orphans: every child key exists in its parent (LEFT JOIN … WHERE parent IS NULL returns no rows).",
            "- Nullability: NOT NULL columns contain no NULLs after load.",
            f"- Checksums: {a['validationPlan']['checksumStrategy']}",
            "", "## 7. Required manual actions",
            "| Severity | Object | Issue | Action | Hours |", "|---|---|---|---|---|"]
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    for r in sorted(review, key=lambda r: order.get(r.get("severity"), 3)):
        out.append(f"| {r['severity']} | {r['object']} | {r['issue']} | {r['recommendedAction']} | "
                   f"{r['estimatedEffortHours']} |")
    if not review:
        out.append("| — | — | None | — | 0 |")
    out += [f"", f"**Total estimated effort: {hours:g} hours**", "",
            "## 8. Final statement", f"**{_verdict(review)}**", ""]
    return "\n".join(out)


# =================================================================== entry point

_llm_disabled = False


def _llm_enabled() -> bool:
    return not _llm_disabled and os.environ.get("CONVERTER_LLM_SCHEMA", "1") != "0"


def run_llm_analysis(ctx: AnalysisContext, client=None, *, retries: int = 1) -> SchemaAnalysisResult:
    """Ask the LLM; validate; re-prompt once with the errors. Raises on failure."""
    from .prompts import get_prompt
    from .client import get_llm_client

    client = client or get_llm_client()
    prompt = get_prompt(PROMPT_ID)
    system = get_prompt(SYSTEM_PROMPT_ID)
    ref = f"{prompt.id}@{prompt.version}+{system.id}@{system.version}"
    base = render_prompt(ctx, prompt.text)
    current, errors = base, ["no response"]
    for attempt in range(retries + 1):
        resp = client.generate_for_task(TASK, current, system.text, prompt_ref=ref,
                                        use_cache=attempt == 0)
        try:
            js, ddl, report = split_sections(resp.content)
            from .tuning import extract_json
            analysis = extract_json(js)
            errors = validate(ctx, analysis, ddl)
        except ValueError as exc:
            errors = [str(exc)]
        if not errors:
            return SchemaAnalysisResult(analysis, ddl.rstrip() + "\n", report.strip() + "\n",
                                        "llm", prompt_ref=ref)
        logger.info("Schema analysis attempt %d rejected: %s", attempt + 1, errors[:5])
        current = (f"{base}\n\nYour previous response was rejected for these reasons:\n"
                   + "\n".join(f"- {e}" for e in errors[:30])
                   + "\nReturn the three sections again, corrected, using only the supplied evidence.")
    raise ValueError("LLM schema analysis failed validation: " + "; ".join(errors[:10]))


def analyse_schema(app_ir, *, region: Optional[str] = None, target_schema: Optional[str] = None,
                   postgres_version: str = "16", timestamp: Optional[str] = None,
                   use_llm: Optional[bool] = None, client=None) -> SchemaAnalysisResult:
    """Run the schema analysis, preferring the LLM and falling back safely."""
    global _llm_disabled
    ctx = build_context(app_ir, region=region, target_schema=target_schema,
                        postgres_version=postgres_version, timestamp=timestamp)
    want_llm = _llm_enabled() if use_llm is None else use_llm
    errors: list[str] = []
    if want_llm:
        try:
            return run_llm_analysis(ctx, client)
        except Exception as exc:  # unavailable, unauthorised or invalid output
            errors.append(f"{type(exc).__name__}: {exc}"[:500])
            if client is None and "validation" not in str(exc):
                _llm_disabled = True  # don't wait on a dead LLM for every job
            logger.warning("LLM schema analysis not used: %s", errors[-1])
    result = deterministic_analysis(ctx)
    result.errors = errors
    return result


def output_files(result: SchemaAnalysisResult) -> dict[str, str]:
    """Relative path -> content for the generated project."""
    meta = {"generator": result.generator, "prompt": result.prompt_ref, "llm_errors": result.errors or None}
    analysis = {**result.analysis, "_generation": {k: v for k, v in meta.items() if v}}
    return {
        "migration/schema-analysis.json": json.dumps(analysis, indent=2, default=str),
        "database/schema-reconciled.sql": result.ddl,
        "migration/migration-review.md": result.report,
    }
