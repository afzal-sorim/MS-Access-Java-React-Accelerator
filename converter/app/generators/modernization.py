"""Modernization artifacts derived dynamically from the analysed Access file.

Everything here is computed from the ApplicationIR of the uploaded database —
nothing is hard-coded per application. Produces:

* VBA → Java translation coverage with a per-procedure confidence score,
  computed from the statement-level AST (``analyzers.vba_ast``), not regex.
* Access SQL → PostgreSQL translation of every saved query (IIf, Nz, Switch,
  DLookup/DCount/DSum..., date functions, TOP, wildcards), with blockers.
* Form → React page and report → JasperReports (``.jrxml``) / PDF mapping.
* Flyway migrations, a Liquibase changelog and a data-validation kit
  (row counts + per-table checksums, Access vs PostgreSQL).
* A manual-review report listing everything not converted automatically,
  with effort estimates (JSON + CSV).
* JUnit 5 tests for every generated JPA entity.
"""
from __future__ import annotations

import csv
import io
import json
from typing import Any, Optional

from ..analyzers.vba_ast import (
    ForEach, ForNext, DoLoop, IfBlock, Node, RawStatement, SelectCase,
    SeqNode, SingleLineIf, WithBlock, parse_procedure,
)
from ..naming import to_camel, to_pascal, to_snake
from ..reporting.sql_translate import translate_access_sql

SKIP_ROLES = {"SYSTEM", "INTERNAL"}

# Effort model (hours) used by the manual-review report.
EFFORT = {
    "VBA_STATEMENT": 0.25,      # per unparsed VBA statement
    "VBA_COM": 6.0,             # per COM / Declare dependency
    "QUERY_BLOCKER": 1.5,       # per SQL blocker
    "CROSSTAB": 6.0,
    "FORM_EVENT": 0.5,          # per form event handler needing review
    "FORM_CODE": 2.0,           # form with code-behind
    "REPORT_GROUP": 1.0,        # per report group level
    "REPORT_BASE": 3.0,
    "MACRO_ACTION": 0.5,
    "EXTERNAL": 8.0,
}

PG_TYPES = {
    "short text": "varchar(255)", "text": "varchar(255)", "long text": "text",
    "memo": "text", "byte": "integer", "integer": "integer",
    # Java maps these to Integer -> integer keeps Hibernate validate exact.
    "integer (short)": "integer", "long integer": "bigint", "long": "bigint",
    "bigint": "bigint", "single": "real", "double": "double precision",
    "currency": "numeric(19,4)", "decimal": "numeric", "numeric": "numeric",
    "date/time": "timestamp", "date/time extended": "timestamp",
    "yes/no": "boolean", "boolean": "boolean", "binary": "bytea",
    "ole object": "bytea", "attachment": "bytea", "hyperlink": "text",
    "replication id": "varchar(38)", "autonumber": "bigint",
}


def _role(t) -> str:
    r = getattr(t, "role", "ENTITY")
    return getattr(r, "value", r) or "ENTITY"


def _status_val(s) -> str:
    return getattr(s, "value", s) or ""


def _pg_type(col) -> str:
    if getattr(col, "sql_type", None):
        return col.sql_type
    key = (col.access_type or "").strip().lower()
    base = PG_TYPES.get(key, "text")
    if base == "varchar(255)" and col.size:
        return f"varchar({int(col.size)})"
    return base


def _q(name: str) -> str:
    return f'"{to_snake(name)}"'


class ModernizationGenerator:
    """Builds modernization artifacts for one application."""

    def __init__(self, app_ir, spring_gen=None, *, base_package: str = "com.generated.app"):
        self.app = app_ir
        self.spring = spring_gen
        self.base_package = base_package
        self.package_path = base_package.replace(".", "/")
        self.tables = [t for t in app_ir.tables if _role(t) not in SKIP_ROLES]
        self._known_tables = {t.name for t in app_ir.tables}
        self._known_queries = {q.name for q in app_ir.queries}
        self.review_items: list[dict[str, Any]] = []
        from .access_system import handled_queries
        self._handled = handled_queries(app_ir)
        self.view_queries: list[tuple[str, str]] = []

    # ------------------------------------------------------------ public

    def generate(self) -> dict[str, str]:
        """Return relative path -> content for all modernization artifacts."""
        files: dict[str, str] = {}
        vba = self._vba_coverage()
        queries = self._query_translation()
        self._qcache = queries
        ui = self._ui_mapping()
        files["migration/vba-translation-confidence.json"] = json.dumps(vba, indent=2)
        files["migration/query-translation.json"] = json.dumps(queries, indent=2)
        files["migration/translated-queries.sql"] = self._queries_sql(queries)
        files["migration/ui-mapping.json"] = json.dumps(ui, indent=2)
        files.update(self._jasper_reports())
        files.update(self._data_migration())
        files.update(self._junit_tests())
        self._collect_macro_and_external_review()
        files.update(self._schema_analysis())
        files["migration/manual-review.json"] = json.dumps(self._review_summary(), indent=2)
        files["migration/manual-review.csv"] = self._review_csv()
        return files

    # ------------------------------------------------------------ VBA

    def _schema_analysis(self) -> dict[str, str]:
        """LLM-reconciled schema analysis (Access metadata + queries + forms +
        VBA AST evidence) with a validated, deterministic fallback."""
        from ..llm.schema_analyst import analyse_schema, output_files
        result = analyse_schema(
            self.app,
            region=getattr(self.spring, "db_region", None),
            target_schema=getattr(self.spring, "db_schema_name", None),
        )
        for r in result.analysis.get("reviewRequired", []):
            if r.get("severity") == "HIGH":
                self._add_review("SCHEMA", str(r.get("object", "")), str(r.get("issue", ""))[:400],
                                 float(r.get("estimatedEffortHours") or 0), "HIGH", [])
        files = output_files(result)
        for k in list(files):
            if k.endswith(".sql"):
                files[k] = ("-- REFERENCE ONLY (not executed). The authoritative runtime schema is\n"
                            "-- src/main/resources/db/migration (Flyway), matching the JPA entities.\n") + files[k]
        return files

    @staticmethod
    def _count_nodes(nodes: list[Node]) -> int:
        total = 0
        for n in nodes:
            total += 1
            for attr in ("then_stmts", "else_stmts", "body", "stmts"):
                child = getattr(n, attr, None)
                if isinstance(child, list):
                    total += ModernizationGenerator._count_nodes([c for c in child if isinstance(c, Node)])
            if isinstance(n, SelectCase):
                for _, stmts in n.cases:
                    total += ModernizationGenerator._count_nodes(stmts)
            if isinstance(n, IfBlock):
                for _, stmts in n.elseifs:
                    total += ModernizationGenerator._count_nodes(stmts)
        return total

    @staticmethod
    def _complexity(nodes: list[Node]) -> int:
        c = 1
        for n in nodes:
            if isinstance(n, (IfBlock, SingleLineIf, ForNext, ForEach, DoLoop, WithBlock)):
                c += 1
            if isinstance(n, SelectCase):
                c += max(1, len(n.cases))
            for attr in ("then_stmts", "else_stmts", "body", "stmts"):
                child = getattr(n, attr, None)
                if isinstance(child, list):
                    c += ModernizationGenerator._complexity([x for x in child if isinstance(x, Node)]) - 1
        return c

    def _vba_coverage(self) -> dict[str, Any]:
        modules_out = []
        total_stmts = total_unsup = 0
        for mod in self.app.vba_modules:
            com = list(mod.references_com or []) + list(mod.declares_api or []) + list(mod.uses_external or [])
            procs_out = []
            for proc in mod.procedures:
                ast = parse_procedure(proc.name, proc.parameters, proc.return_type, proc.kind, proc.body or "")
                stmts = max(1, self._count_nodes(ast.body))
                unsup = len(ast.unsupported_lines)
                raw_top = sum(1 for n in ast.body if isinstance(n, RawStatement))
                score = (stmts - unsup) / stmts
                if proc.uses_recordset:
                    score -= 0.10
                if any(c.split(".")[0].lower() in (proc.body or "").lower() for c in com if c):
                    score -= 0.20
                if not proc.body.strip():
                    score = 0.0
                score = round(max(0.0, min(1.0, score)), 2)
                level = "HIGH" if score >= 0.85 else "MEDIUM" if score >= 0.6 else "LOW"
                procs_out.append({
                    "procedure": proc.name, "kind": proc.kind,
                    "statements": stmts, "unsupported_statements": unsup,
                    "cyclomatic_complexity": self._complexity(ast.body),
                    "uses_recordset": proc.uses_recordset,
                    "confidence": score, "confidence_level": level,
                    "java_target": f"{to_pascal(mod.name)}Service.{to_camel(proc.name)}()",
                    "unsupported": ast.unsupported_lines[:25],
                })
                total_stmts += stmts
                total_unsup += unsup
                if unsup or level == "LOW":
                    self._add_review(
                        "VBA", f"{mod.name}.{proc.name}",
                        f"{unsup} statement(s) not translated (raw={raw_top}); confidence {score:.0%}",
                        unsup * EFFORT["VBA_STATEMENT"] + (2.0 if level == "LOW" else 0.0),
                        "HIGH" if level == "LOW" else "MEDIUM",
                        ast.unsupported_lines[:5],
                    )
            if com:
                self._add_review(
                    "VBA", mod.name,
                    "External COM / Win32 API dependencies: " + ", ".join(sorted(set(com)))[:300],
                    min(40.0, EFFORT["VBA_COM"] + len(set(com))), "HIGH", [],
                )
            avg = round(sum(p["confidence"] for p in procs_out) / len(procs_out), 2) if procs_out else 0.0
            modules_out.append({
                "module": mod.name, "type": mod.module_type,
                "procedures": len(procs_out), "average_confidence": avg,
                "external_dependencies": sorted(set(com)), "details": procs_out,
            })
        coverage = round((total_stmts - total_unsup) / total_stmts, 3) if total_stmts else 1.0
        return {
            "parser": "vba_ast statement-level AST",
            "total_statements": total_stmts,
            "translated_statements": total_stmts - total_unsup,
            "statement_coverage": coverage,
            "modules": modules_out,
        }

    # ------------------------------------------------------------ queries

    def _query_translation(self) -> list[dict[str, Any]]:
        out = []
        for q in self.app.queries:
            if not (q.sql or "").strip():
                continue
            kind = _status_val(q.kind)
            res = translate_access_sql(
                q.sql, known_tables=self._known_tables,
                known_queries=self._known_queries,
                declared_parameters=q.parameters, database_mode=True,
            )
            jet = sorted({f for f in (q.access_functions or [])})
            confidence = 0.0 if not res.ok else round(max(0.5, 1.0 - 0.05 * len(res.notes)), 2)
            item = {
                "query": q.name, "kind": kind, "access_sql": q.sql,
                "postgresql": res.sql if res.ok else None,
                "jet_functions": jet,
                "parameters": [p.bind_name for p in res.parameters],
                "notes": res.notes, "blockers": res.blockers,
                "confidence": confidence,
                "target": "PostgreSQL VIEW" if kind in ("SELECT", "UNION", "UNKNOWN", "") and not res.parameters
                          else "JPA @Query (native)" if kind in ("SELECT", "PARAMETER") else "Service method (native SQL)",
            }
            out.append(item)
            replacement = self._handled.get(q.name)
            if replacement:
                item["target"] = "Target-platform replacement"
                item["replacement"] = replacement
                item["postgresql"] = None
                continue
            if not res.ok:
                effort = EFFORT["CROSSTAB"] if kind == "CROSSTAB" else EFFORT["QUERY_BLOCKER"] * max(1, len(res.blockers))
                self._add_review("QUERY", q.name, "; ".join(res.blockers)[:400], effort,
                                 "HIGH" if kind == "CROSSTAB" else "MEDIUM", [q.sql[:300]])
        return out

    @staticmethod
    def _queries_sql(items: list[dict]) -> str:
        lines = ["-- Access queries translated to PostgreSQL (generated).", ""]
        for it in items:
            lines.append(f"-- {it['query']}  [{it['kind']}]  confidence={it['confidence']}")
            if it["postgresql"]:
                body = it["postgresql"].rstrip(";")
                if it["target"] == "PostgreSQL VIEW" and body.upper().startswith("SELECT"):
                    lines.append(f"CREATE OR REPLACE VIEW {_q(it['query'])} AS\n{body};")
                else:
                    lines.append(body + ";")
            else:
                if it.get("replacement"):
                    lines.append("-- REPLACED BY: " + it["replacement"])
                    lines.append("")
                    continue
                lines.append("-- NOT TRANSLATED: " + " | ".join(it["blockers"]))
            lines.append("")
        return "\n".join(lines)

    # ------------------------------------------------------------ forms / reports

    def _ui_mapping(self) -> dict[str, Any]:
        forms = []
        for f in self.app.forms:
            bound = [c for c in f.controls if c.control_source and not str(c.control_source).startswith("=")]
            events = sum(len(c.events) for c in f.controls) + len(f.events)
            kind = ("React Sub-Component" if f.is_subform
                    else "React Page + Form" if f.record_source and bound
                    else "React Dashboard Page" if not f.record_source
                    else "React Page + DataGrid")
            forms.append({
                "form": f.name, "target": kind,
                "react_page": f"src/pages/{to_pascal(f.name)}Page.jsx",
                "record_source": f.record_source, "bound_fields": len(bound),
                "controls": len(f.controls), "event_handlers": events,
            })
            if f.module_source.strip() or events:
                self._add_review(
                    "FORM", f.name,
                    f"{events} event handler(s){' + code-behind module' if f.module_source.strip() else ''} need behaviour review",
                    events * EFFORT["FORM_EVENT"] + (EFFORT["FORM_CODE"] if f.module_source.strip() else 0),
                    "MEDIUM", list(f.events.keys())[:10],
                )
        reports = []
        for r in self.app.reports:
            reports.append({
                "report": r.name, "target": "JasperReports (.jrxml) + PDF",
                "jrxml": f"src/main/resources/reports/{to_pascal(r.name)}.jrxml",
                "record_source": r.record_source, "groups": len(r.groups),
                "subreports": r.subreports,
            })
            if r.groups or r.subreports or r.module_source.strip():
                self._add_review(
                    "REPORT", r.name,
                    f"layout fidelity check: {len(r.groups)} group(s), {len(r.subreports)} subreport(s)",
                    EFFORT["REPORT_BASE"] + EFFORT["REPORT_GROUP"] * len(r.groups),
                    "LOW", [],
                )
        return {"forms": forms, "reports": reports}

    def _report_sql(self, r) -> Optional[str]:
        src = (r.record_source or "").strip()
        if not src:
            return None
        if src.lower() in {t.lower() for t in self._known_tables}:
            return f"SELECT * FROM {_q(src)}"
        q = self.app.query(src)
        sql = q.sql if q else src
        res = translate_access_sql(sql, known_tables=self._known_tables,
                                   known_queries=self._known_queries, database_mode=True)
        return res.sql if res.ok else None

    def _jasper_reports(self) -> dict[str, str]:
        files = {}
        for r in self.app.reports:
            fields = []
            for c in r.controls:
                src = (c.control_source or "").strip()
                if src and not src.startswith("=") and to_snake(src) not in fields:
                    fields.append(to_snake(src))
            sql = self._report_sql(r) or "SELECT 1 /* TODO: record source not translated */"
            name = to_pascal(r.name)
            fdecl = "\n".join(f'    <field name="{f}" class="java.lang.Object"/>' for f in fields)
            groups = "\n".join(
                f'    <group name="g{i}"><groupExpression><![CDATA[$F{{{to_snake(g.expression.strip("[]="))}}}]]></groupExpression></group>'
                for i, g in enumerate(r.groups) if to_snake(g.expression.strip("[]=")) in fields
            )
            width = max(1, len(fields))
            col_w = max(40, 555 // width)
            headers = "\n".join(
                f'        <staticText><reportElement x="{i * col_w}" y="0" width="{col_w}" height="20"/><text><![CDATA[{f}]]></text></staticText>'
                for i, f in enumerate(fields))
            cells = "\n".join(
                f'        <textField><reportElement x="{i * col_w}" y="0" width="{col_w}" height="18"/><textFieldExpression><![CDATA[$F{{{f}}}]]></textFieldExpression></textField>'
                for i, f in enumerate(fields))
            caption = (r.caption or r.name).replace("&", "&amp;").replace("<", "&lt;")
            files[f"src/main/resources/reports/{name}.jrxml"] = f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated from Access report {r.name}. -->
<jasperReport xmlns="http://jasperreports.sourceforge.net/jasperreports" name="{name}" pageWidth="595" pageHeight="842" columnWidth="555" leftMargin="20" rightMargin="20" topMargin="20" bottomMargin="20">
    <queryString><![CDATA[{sql}]]></queryString>
{fdecl}
{groups}
    <title><band height="30"><staticText><reportElement x="0" y="0" width="555" height="30"/><text><![CDATA[{caption}]]></text></staticText></band></title>
    <columnHeader><band height="20">
{headers}
    </band></columnHeader>
    <detail><band height="18">
{cells}
    </band></detail>
</jasperReport>
"""
        return files

    # ------------------------------------------------------------ data migration

    def _pk(self, t) -> Optional[str]:
        if self.spring is not None:
            return self.spring._pk_map.get(t.name)
        pk = next((c.name for c in t.columns if c.primary_key), None)
        return pk

    def _pk_cols(self, t) -> list[str]:
        """All primary-key columns (composite keys included)."""
        if self.spring is not None and getattr(self.spring, "_composite_pk", {}).get(t.name):
            return list(self.spring._composite_pk[t.name])
        pk = self._pk(t)
        return [pk] if pk else []

    # One naming rule for JPA + Flyway + views + validation.
    def _phys(self, name: str) -> str:
        return self.spring.physical_table(name) if self.spring is not None else to_snake(name)

    def _qt(self, name: str) -> str:
        return self.spring.qualified_table(name) if self.spring is not None else _q(name)

    @property
    def _schema(self) -> Optional[str]:
        return getattr(self.spring, "db_schema_name", None) if self.spring is not None else None

    def _qualify_sql(self, sql: str) -> str:
        """Point translated SQL at the physical (schema-qualified) tables."""
        import re
        for t in self.tables:
            sn = to_snake(t.name)
            sql = re.sub(rf'(?<![.\w"])"{re.escape(sn)}"(?!\w)', lambda _m, n=t.name: self._qt(n), sql)
        # Unquoted column after a qualifier (e.g. "t".DESC) -> quoted snake_case.
        sql = re.sub(r'"\.([A-Za-z_]\w*)\b', lambda m: f'"."{to_snake(m.group(1))}"', sql)
        return sql

    def _ddl(self) -> str:
        out = ["-- Flyway V1: schema generated from the Access database.",
               "-- Table/column names are produced by the SAME naming rule as the JPA",
               "-- entities (SpringBootGenerator.physical_table) so ddl-auto=validate passes.",
               "-- Idempotent: safe on a clean database and on re-runs (IF NOT EXISTS).", ""]
        if self._schema:
            out.append(f'CREATE SCHEMA IF NOT EXISTS "{self._schema}";\n')
        for t in self.tables:
            cols = []
            pks = self._pk_cols(t)
            pk = pks[0] if len(pks) == 1 else None
            if not pks:
                # Surrogate key, identical to the entity's @GeneratedValue generatedId.
                cols.append('    "generated_id" bigserial PRIMARY KEY')
            for c in t.columns:
                if c.auto_number and c.name == pk:
                    typ = "bigserial"
                else:
                    typ = _pg_type(c)
                line = f"    {_q(c.name)} {typ}"
                if c.name == pk:
                    line += " PRIMARY KEY"
                elif c.name in pks or not c.allow_null:
                    line += " NOT NULL"
                if c.unique and c.name not in pks:
                    line += " UNIQUE"
                cols.append(line)
            if len(pks) > 1:
                cols.append(f"    PRIMARY KEY ({', '.join(_q(c) for c in pks)})")
            out.append(f"CREATE TABLE IF NOT EXISTS {self._qt(t.name)} (\n" + ",\n".join(cols) + "\n);\n")
        names = {t.name for t in self.tables}
        for r in self.app.relationships:
            if r.parent_table in names and r.child_table in names and r.parent_columns and r.child_columns:
                cname = to_snake("fk_" + r.name)[:63]
                out.append(
                    f"DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = '{cname}') THEN "
                    f"ALTER TABLE {self._qt(r.child_table)} ADD CONSTRAINT \"{cname}\" "
                    f"FOREIGN KEY ({', '.join(_q(c) for c in r.child_columns)}) "
                    f"REFERENCES {self._qt(r.parent_table)} ({', '.join(_q(c) for c in r.parent_columns)})"
                    f"{' ON DELETE CASCADE' if r.cascade_delete else ''}; END IF; END $$;")
        return "\n".join(out) + "\n"

    def _liquibase(self) -> str:
        lines = ["databaseChangeLog:"]
        for t in self.tables:
            pk = self._pk(t)
            lines += [
                "  - changeSet:",
                f"      id: create-{to_snake(t.name)}",
                "      author: access2java",
                "      changes:",
                "        - createTable:",
                f"            tableName: {to_snake(t.name)}",
                "            columns:",
            ]
            if pk is None:
                lines += ["              - column:", "                  name: generated_id",
                          "                  type: bigint", "                  autoIncrement: true",
                          "                  constraints:", "                    primaryKey: true"]
            for c in t.columns:
                lines += ["              - column:", f"                  name: {to_snake(c.name)}",
                          f"                  type: {_pg_type(c)}"]
                if c.auto_number and c.name == pk:
                    lines.append("                  autoIncrement: true")
                cons = []
                if c.name == pk:
                    cons.append("primaryKey: true")
                elif not c.allow_null:
                    cons.append("nullable: false")
                if cons:
                    lines.append("                  constraints:")
                    lines += [f"                    {x}" for x in cons]
        return "\n".join(lines) + "\n"

    def _views_sql(self) -> str:
        self.view_queries = []
        lines = ["-- Flyway V2: Access SELECT queries as schema-qualified PostgreSQL views.", ""]
        for it in self._query_translation_cache():
            if it["target"] != "PostgreSQL VIEW" or not it["postgresql"]:
                continue
            body = self._qualify_sql(it["postgresql"].rstrip().rstrip(";"))
            if not body.upper().startswith("SELECT"):
                continue
            self.view_queries.append((it["query"], body))
            view = f'"{self._schema}".{_q(it["query"])}' if self._schema else _q(it["query"])
            lines.append(f"-- {it['query']}")
            lines.append(f"DROP VIEW IF EXISTS {view};")
            lines.append(f"CREATE VIEW {view} AS\n{body};\n")
        return "\n".join(lines) + "\n"

    def _data_migration(self) -> dict[str, str]:
        mig = "src/main/resources/db/migration"
        files = {
            f"{mig}/V1__create_schema.sql": self._ddl(),
            f"{mig}/V2__views.sql": self._views_sql(),
            # Deprecated duplicates kept only as pointers (Flyway is authoritative).
            "database/flyway/README.md": f"DEPRECATED: migrations moved to backend/{mig} (Flyway runs at startup).\n",
            "database/liquibase/README.md": "DEPRECATED: Liquibase is disabled (spring.liquibase.enabled=false); Flyway is authoritative.\n",
        }
        expected = {
            self._phys(t.name): {
                "access_table": t.name,
                "qualified_table": self._qt(t.name),
                "expected_rows": t.row_count,
                "primary_key": [to_snake(c) for c in self._pk_cols(t)] or ["generated_id"],
                "not_null": [to_snake(c.name) for c in t.columns
                             if not c.allow_null or c.name in self._pk_cols(t)],
                "order_by": [to_snake(c) for c in self._pk_cols(t)] or [to_snake(c.name) for c in t.columns][:3],
                "columns": [to_snake(c.name) for c in t.columns if not (c.is_ole or c.is_attachment)],
                "access_columns": [c.name for c in t.columns if not (c.is_ole or c.is_attachment)],
            }
            for t in self.tables
        }
        files["database/validation/expected-counts.json"] = json.dumps(expected, indent=2)
        checks = ["-- Post-migration validation: row counts, PK uniqueness, checksums.", ""]
        for name, meta in expected.items():
            cols = " || '|' || ".join(f'COALESCE("{c}"::text, \'\')' for c in meta["columns"]) or "''"
            order = ", ".join(f'"{c}"' for c in meta["order_by"]) or "1"
            pkc = ", ".join(f'"{c}"' for c in meta["primary_key"])
            exp = meta["expected_rows"] if meta["expected_rows"] is not None else "NULL"
            checks.append(
                f"SELECT '{name}' AS table_name, COUNT(*) AS actual_rows, {exp} AS expected_rows, "
                f"COUNT(*) - COUNT(DISTINCT ({pkc})) AS duplicate_keys, "
                f"md5(COALESCE(string_agg({cols}, E'\\n' ORDER BY {order}), '')) AS checksum FROM {meta['qualified_table']};")
        files["database/validation/validate_counts.sql"] = "\n".join(checks) + "\n"
        files["database/validation/validate_migration.py"] = VALIDATOR_SCRIPT
        if self.spring is not None and self.view_queries:
            files[f"src/main/java/{self.package_path}/controller/AccessQueryController.java"] = \
                self._query_controller()
        return files

    def _query_controller(self) -> str:
        """GET /api/queries/<query> for every translated SELECT query.

        Runs the translated SQL itself (not SELECT * FROM view) so the Access
        ORDER BY is guaranteed in the response.
        """
        from ..naming import to_kebab
        methods = []
        for name, sql in self.view_queries:
            methods.append(f"""
    /** Access query {name}. Also available as view {to_snake(name)}. */
    @GetMapping("/{to_kebab(name)}")
    public List<Map<String, Object>> {to_camel(name)}() {{
        return jdbc.queryForList(\"\"\"
            {sql}
            \"\"\");
    }}""")
        return f"""package {self.base_package}.controller;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

/** Translated Access SELECT queries (read-only). */
@RestController
@RequestMapping("/api/queries")
public class AccessQueryController {{

    private final JdbcTemplate jdbc;

    public AccessQueryController(JdbcTemplate jdbc) {{
        this.jdbc = jdbc;
    }}
{''.join(methods)}
}}
"""

    def _query_translation_cache(self) -> list[dict]:
        if not hasattr(self, "_qcache"):
            saved = list(self.review_items)
            self._qcache = self._query_translation()
            self.review_items = saved
        return self._qcache

    # ------------------------------------------------------------ JUnit

    @staticmethod
    def _sample(java_type: str, i: int) -> Optional[str]:
        return {
            "String": f'"value{i}"', "Integer": str(i + 1), "Long": f"{i + 1}L",
            "Float": f"{i + 1}.5f", "Double": f"{i + 1}.5", "Boolean": "Boolean.TRUE",
            "BigDecimal": f'new BigDecimal("{i + 1}.25")',
            "LocalDateTime": f"LocalDateTime.of(2024, 1, {min(28, i + 1)}, 10, 0)",
            "byte[]": "new byte[] {1, 2, 3}",
        }.get(java_type)

    def _junit_tests(self) -> dict[str, str]:
        if self.spring is None:
            return {}
        files = {}
        base = f"src/test/java/{self.package_path}"
        for t in self.tables:
            entity = to_pascal(t.name)
            fk_cols = {fk["column"] for fk in self.spring._fk_map.get(t.name, [])}
            asserts = []
            for i, c in enumerate(t.columns):
                if c.name in fk_cols:
                    continue
                jt = self.spring._map_java_type(c.access_type)
                val = self._sample(jt, i)
                if val is None:
                    continue
                prop = to_pascal(to_camel(c.name))
                var = f"v{i}"
                asserts.append(f"        {jt} {var} = {val};")
                asserts.append(f"        entity.set{prop}({var});")
                if jt == "byte[]":
                    asserts.append(f"        assertArrayEquals({var}, entity.get{prop}());")
                else:
                    asserts.append(f"        assertEquals({var}, entity.get{prop}());")
            body = "\n".join(asserts) or "        // No scalar fields to verify."
            files[f"{base}/entity/{entity}Test.java"] = f"""package {self.base_package}.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table {t.name}: verifies field mapping round-trips. */
class {entity}Test {{

    @Test
    void createsEmptyEntity() {{
        assertNotNull(new {entity}());
    }}

    @Test
    void fieldsRoundTrip() {{
        {entity} entity = new {entity}();
{body}
    }}
}}
"""
        return files

    # ------------------------------------------------------------ review

    def _add_review(self, category, obj, reason, hours, priority, evidence):
        self.review_items.append({
            "category": category, "object": obj, "reason": reason,
            "effort_hours": round(float(hours), 1), "priority": priority,
            "evidence": [str(e) for e in evidence],
        })

    def _collect_macro_and_external_review(self):
        for m in self.app.macros:
            risky = [a.action for a in m.actions if a.action.lower() in
                     ("runcode", "sendkeys", "transferspreadsheet", "transfertext", "runapp", "sendobject", "runsql")]
            if risky or (m.extraction_status or "").upper() in ("FAILED", "PARTIAL"):
                self._add_review("MACRO", m.name,
                                 f"actions need manual mapping: {', '.join(risky) or 'extraction incomplete'}",
                                 max(1, len(m.actions)) * EFFORT["MACRO_ACTION"], "MEDIUM", risky)
        for d in self.app.external_dependencies:
            self._add_review("EXTERNAL", d.target, f"{d.kind} dependency — strategy: {d.migration_strategy}",
                             EFFORT["EXTERNAL"], (d.risk or "MEDIUM").upper(), [])
        for s in self.app.supportability:
            if _status_val(s.status) in ("UNSUPPORTED", "FAILED_EXTRACTION") and \
                    not any(i["object"] == s.object for i in self.review_items):
                self._add_review(s.category, s.object, s.reason or "unsupported", 4.0, "HIGH", [])

    def _review_summary(self) -> dict[str, Any]:
        items = sorted(self.review_items, key=lambda i: ({"HIGH": 0, "MEDIUM": 1, "LOW": 2}.get(i["priority"], 3), -i["effort_hours"]))
        by_cat: dict[str, dict] = {}
        for i in items:
            c = by_cat.setdefault(i["category"], {"items": 0, "effort_hours": 0.0})
            c["items"] += 1
            c["effort_hours"] = round(c["effort_hours"] + i["effort_hours"], 1)
        total = round(sum(i["effort_hours"] for i in items), 1)
        return {
            "application": self.app.application_name,
            "total_items": len(items), "total_effort_hours": total,
            "total_effort_days": round(total / 8, 1),
            "by_category": by_cat, "items": items,
        }

    def _review_csv(self) -> str:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["priority", "category", "object", "effort_hours", "reason"])
        for i in self._review_summary()["items"]:
            w.writerow([i["priority"], i["category"], i["object"], i["effort_hours"], i["reason"]])
        return buf.getvalue()


VALIDATOR_SCRIPT = r'''"""Validate an Access -> PostgreSQL data migration (generated).

Compares row counts and per-table checksums between the source Access file
and the migrated PostgreSQL database.

    pip install pyodbc psycopg[binary]
    python validate_migration.py --access path/to/db.accdb --pg "postgresql://user:pw@host/db"
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path


def norm(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def checksum(rows):
    h = hashlib.md5()
    for r in sorted("|".join(norm(v) for v in row) for row in rows):
        h.update(r.encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--access", required=True)
    ap.add_argument("--pg", required=True)
    args = ap.parse_args()
    expected = json.loads((Path(__file__).parent / "expected-counts.json").read_text())

    import pyodbc
    import psycopg
    acc = pyodbc.connect(r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=" + args.access)
    pg = psycopg.connect(args.pg)
    failures = 0
    report = []
    for table, meta in expected.items():
        a_cols = ", ".join(f"[{c}]" for c in meta["access_columns"]) or "*"
        p_cols = ", ".join(f'"{c}"' for c in meta["columns"]) or "*"
        qt = meta.get("qualified_table") or f'"{table}"'
        a_rows = acc.cursor().execute(f"SELECT {a_cols} FROM [{meta['access_table']}]").fetchall()
        with pg.cursor() as cur:
            cur.execute(f"SELECT {p_cols} FROM {qt}")
            p_rows = cur.fetchall()
            pk = ", ".join(f'"{c}"' for c in meta.get("primary_key", []))
            dup = 0
            if pk:
                cur.execute(f"SELECT COUNT(*) - COUNT(DISTINCT ({pk})) FROM {qt}")
                dup = cur.fetchone()[0]
            nulls = {}
            for c in meta.get("not_null", []):
                cur.execute(f'SELECT COUNT(*) FROM {qt} WHERE "{c}" IS NULL')
                n = cur.fetchone()[0]
                if n:
                    nulls[c] = n
        exp = meta.get("expected_rows")
        ok_count = len(a_rows) == len(p_rows) and (exp is None or exp == len(p_rows))
        ok_sum = checksum(a_rows) == checksum(p_rows)
        ok = ok_count and ok_sum and not dup and not nulls
        status = "OK" if ok else "MISMATCH"
        failures += not ok
        report.append({"table": table, "access_table": meta["access_table"], "expected_rows": exp,
                       "access_rows": len(a_rows), "pg_rows": len(p_rows), "checksum_match": ok_sum,
                       "duplicate_keys": dup, "null_violations": nulls, "status": status})
        print(f"{status:9} {table:40} expected={exp} access={len(a_rows):>8} pg={len(p_rows):>8} "
              f"checksum={'match' if ok_sum else 'DIFF'} dupKeys={dup} nulls={nulls or 0}")
    (Path(__file__).parent / "validation-report.json").write_text(json.dumps(report, indent=2))
    print(f"\n{len(expected) - failures}/{len(expected)} tables validated (validation-report.json)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
'''


def generate_modernization(app_ir, spring_gen=None, **kwargs) -> dict[str, str]:
    return ModernizationGenerator(app_ir, spring_gen, **kwargs).generate()
