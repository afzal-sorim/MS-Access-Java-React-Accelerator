"""PostgreSQL Schema Generator - generates schema.sql from IR tables.

Spec section 15: Deterministic type mapping from Access to PostgreSQL.
Spec section 44: Use snake_case, explicit PKs, FKs, indexes, constraints.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


# Access type to PostgreSQL type mapping (spec section 15)
TYPE_MAP = {
    "Short Text": "VARCHAR",
    "Long Text": "TEXT",
    "Byte": "SMALLINT",
    "Integer (Short)": "SMALLINT",
    "Integer": "INTEGER",
    "Long Integer": "BIGINT",
    "BigInt": "BIGINT",
    "Single": "REAL",
    "Double": "DOUBLE PRECISION",
    "Currency": "NUMERIC(19,4)",
    "Decimal": "DECIMAL",
    "Numeric": "NUMERIC",
    "Date/Time": "TIMESTAMP",
    "Yes/No": "BOOLEAN",
    "Binary": "BYTEA",
    "VarBinary": "BYTEA",
    "Char": "CHAR",
    "Float": "DOUBLE PRECISION",
    "Time": "TIME",
    "TimeStamp": "TIMESTAMP",
    "Replication ID": "UUID",
    "Hyperlink": "TEXT",
    # Special types handled separately
    "Attachment": None,  # Unsupported
    "OLE Object": "BYTEA",  # With warning
    # Complex (multi-value) types — stored as JSONB arrays
    "Complex Byte": None,
    "Complex Integer": None,
    "Complex Long": None,
    "Complex Single": None,
    "Complex Double": None,
    "Complex Decimal": None,
    "Complex Text": None,
}


@dataclass
class ColumnSpec:
    """Specification for a database column."""
    name: str
    sql_type: str
    nullable: bool = True
    default: Optional[str] = None
    check_constraint: Optional[str] = None
    is_primary_key: bool = False
    is_unique: bool = False
    is_foreign_key: bool = False
    fk_table: Optional[str] = None
    fk_column: Optional[str] = None
    comment: Optional[str] = None


# PostgreSQL reserved words that cannot be used as bare (unquoted) identifiers.
# Identifiers are emitted without double quotes; these are the only exception
# so the generated script still executes.
_PG_RESERVED = {
    "all", "analyse", "analyze", "and", "any", "array", "as", "asc", "asymmetric",
    "both", "case", "cast", "check", "collate", "column", "constraint", "create",
    "current_catalog", "current_date", "current_role", "current_time",
    "current_timestamp", "current_user", "default", "deferrable", "desc",
    "distinct", "do", "else", "end", "except", "false", "fetch", "for", "foreign",
    "from", "grant", "group", "having", "in", "initially", "intersect", "into",
    "lateral", "leading", "limit", "localtime", "localtimestamp", "not", "null",
    "offset", "on", "only", "or", "order", "placing", "primary", "references",
    "returning", "select", "session_user", "some", "symmetric", "table", "then",
    "to", "trailing", "true", "union", "unique", "user", "using", "variadic",
    "when", "where", "window", "with",
}


class PostgresSchemaGenerator:
    """Generates PostgreSQL schema from ApplicationIR tables.

    Optional naming settings (from the Strategy page):
      * ``schema_name`` - when given, ``CREATE SCHEMA IF NOT EXISTS <schema>;`` is
        emitted at the top of the file and every table is qualified as
        ``<schema>.<table>``.
      * ``region`` - appended to every table/view name as ``<table>_<region>``
        (e.g. ``username_eoc``) and recorded in the header comment.
    When neither is set the output follows the normal (unqualified) flow.
    """

    def __init__(self, app_ir, *, schema_name: Optional[str] = None, region: Optional[str] = None,
                 include_views: Optional[bool] = None, include_foreign_keys: Optional[bool] = None):
        import os
        self.app = app_ir
        self.include_views = (os.environ.get("CONVERTER_DDL_VIEWS", "0") == "1"
                              if include_views is None else include_views)
        self.include_foreign_keys = (os.environ.get("CONVERTER_DDL_FOREIGN_KEYS", "1") == "1"
                                     if include_foreign_keys is None else include_foreign_keys)
        self.schema_name = self._clean_name(schema_name)
        self.region = self._clean_name(region)
        self.statements: list[str] = []
        self.warnings: list[str] = []
        self._pk_map: dict[str, list[str]] = {}  # table -> list of pk columns
        self._fk_map: dict[str, list[dict]] = {}  # table -> list of FKs
        self._emitted_fk_cols: set[tuple[str, str]] = set()  # (table, column) -> avoid duplicate FK constraints

    def generate(self) -> str:
        """Generate the complete schema.sql content."""
        self.statements = []
        self.warnings = []
        self._emitted_fk_cols = set()

        # Header: CREATE SCHEMA must be the very first statement of the file
        if self.schema_name:
            self.statements.append(f"CREATE SCHEMA IF NOT EXISTS {self._ident(self.schema_name)};")
            self.statements.append("")

        self.statements.append("-- Generated PostgreSQL Schema")
        self.statements.append(f"-- Source: {self.app.source_file}")
        self.statements.append(f"-- Application: {self.app.application_name}")
        if self.region:
            self.statements.append(f"-- Region: {self.region}")
        self.statements.append("")
        self.statements.append(f"SET search_path TO {self._ident(self.schema_name or 'public')};")
        self.statements.append("")

        excluded = getattr(self.app, "_excluded_tables", None) or {}
        if excluded:
            self.statements.append(f"-- Excluded Access objects ({len(excluded)}), not migrated:")
            for name, reason in excluded.items():
                self.statements.append(f"--   {name}: {reason}")
            self.statements.append("")

        # Analyze primary keys and foreign keys
        self._analyze_keys()

        # Generate table statements
        for table in self.app.tables:
            if table.role == "SYSTEM":  # Skip system tables
                continue
            self._generate_table(table)

        # Generate indexes
        for table in self.app.tables:
            if table.role == "SYSTEM":
                continue
            for index in table.indexes:
                if not index.primary:  # Primary indexes already created
                    self._generate_index(table.name, index)

        # Foreign keys / saved-query views are opt-in (schema-only by default:
        # CREATE SCHEMA, CREATE TABLE, primary keys, indexes, comments).
        if self.include_foreign_keys:
            for table in self.app.tables:
                if table.role == "SYSTEM":
                    continue
                for fk in self._fk_map.get(table.name, []):
                    self._generate_fk_constraint(table.name, fk)

        if self.include_views:
            self._generate_views()

        # Seed data is NOT written to schema.sql (DDL only). Row data is
        # produced separately in data.sql by generators/database/sql_files.py.

        return "\n".join(self.statements)

    def _analyze_keys(self) -> None:
        """Analyze primary keys and foreign keys from relationships."""
        # Find primary keys from indexes — store all columns for composite PK support
        for table in self.app.tables:
            for idx in table.indexes:
                if idx.primary and idx.columns:
                    self._pk_map[table.name] = list(idx.columns)
                    break
            if table.name not in self._pk_map:
                auto_cols = [c.name for c in table.columns if getattr(c, "auto_number", False)]
                if auto_cols:
                    self._pk_map[table.name] = [auto_cols[0]]
                else:
                    tname_clean = table.name[3:].lower() if table.name.lower().startswith("tbl") else table.name.lower()
                    id_cols = [c.name for c in table.columns if c.name.lower() in ("id", f"{tname_clean}id", f"{table.name.lower()}id") or c.name.lower().endswith("id")]
                    if id_cols:
                        self._pk_map[table.name] = [id_cols[0]]

        # Build foreign key map from relationships
        for rel in self.app.relationships:
            child_table = rel.child_table
            if child_table not in self._fk_map:
                self._fk_map[child_table] = []

            for i, col in enumerate(rel.child_columns):
                self._fk_map[child_table].append({
                    "column": col,
                    "parent_table": rel.parent_table,
                    "parent_column": rel.parent_columns[i] if i < len(rel.parent_columns) else rel.parent_columns[0],
                    "constraint_name": rel.name,
                    "cascade_update": rel.cascade_update,
                    "cascade_delete": rel.cascade_delete,
                })

    def _generate_table(self, table) -> None:
        """Generate CREATE TABLE statement."""
        self.statements.append(f"-- Table: {table.name}")

        if table.description:
            self.statements.append(f"-- {table.description}")

        self.statements.append(f"CREATE TABLE IF NOT EXISTS {self._table_ref(table.name)} (")

        columns_sql = []
        pk_columns = self._pk_map.get(table.name)  # list of PK column names, or None
        is_composite_pk = pk_columns is not None and len(pk_columns) > 1

        # If no primary key defined, add a synthetic surrogate PK
        if pk_columns is None:
            columns_sql.append('generated_id BIGSERIAL PRIMARY KEY')
            self.warnings.append(
                f"Table {table.name} has no primary key — synthetic 'generated_id' added"
            )

        for col in table.columns:
            col_spec = self._column_spec(col, table.name, pk_columns, is_composite_pk)
            columns_sql.append(self._format_column(col_spec))

        # Add composite primary key constraint as a table constraint
        if is_composite_pk:
            pk_col_list = ", ".join(self._ident(c) for c in pk_columns)
            columns_sql.append(f"PRIMARY KEY ({pk_col_list})")

        self.statements.append(",\n".join(f"    {c}" for c in columns_sql))
        self.statements.append(");")
        self.statements.append("")

        # Add comment on table
        if table.description:
            table_desc = str(table.description).replace("'", "''")
            self.statements.append(
                f"COMMENT ON TABLE {self._table_ref(table.name)} IS '{table_desc}';"
            )

        # Add column comments
        for col in table.columns:
            if col.description:
                col_desc = str(col.description).replace("'", "''")
                self.statements.append(
                    f"COMMENT ON COLUMN {self._table_ref(table.name)}."
                    f"{self._ident(col.name)} IS '{col_desc}';"
                )

        self.statements.append("")

    def _column_spec(self, col, table_name: str, pk_columns: Optional[list[str]], is_composite_pk: bool = False) -> ColumnSpec:
        """Build column specification from IR column."""
        # Map Access type to PostgreSQL type
        sql_type = self._map_type(col.access_type, col)

        # Determine if primary key — any column in the PK index is a PK,
        # regardless of whether it is auto-number
        is_pk = pk_columns is not None and col.name in pk_columns

        # For composite PKs, PRIMARY KEY is emitted as a table constraint,
        # so individual columns should NOT be marked inline
        is_pk_inline = is_pk and not is_composite_pk

        # Handle auto-number (serial/identity)
        if col.auto_number and is_pk:
            sql_type = "BIGSERIAL" if "BIGINT" in sql_type else "SERIAL"

        # Default value
        default = None
        if col.default_value:
            default = self._convert_default(col.default_value, col.access_type)

        # Check constraint from validation rule
        check = None
        if col.validation_rule:
            check = self._convert_validation(col.validation_rule)

        # Check if foreign key
        is_fk = False
        fk_table = None
        fk_column = None
        fks = self._fk_map.get(table_name, [])
        for fk in fks:
            if fk["column"] == col.name:
                is_fk = True
                fk_table = fk["parent_table"]
                fk_column = fk["parent_column"]
                break

        return ColumnSpec(
            name=self._to_snake(col.name),
            sql_type=sql_type,
            nullable=col.allow_null and not is_pk,
            default=default,
            check_constraint=check,
            is_primary_key=is_pk_inline,
            is_unique=col.unique,
            is_foreign_key=is_fk,
            fk_table=fk_table,
            fk_column=fk_column,
            comment=col.description,
        )

    def _map_type(self, access_type: str, col) -> str:
        """Map Access type to PostgreSQL type."""
        base_type = TYPE_MAP.get(access_type)

        if base_type is None:
            # Handle special/unsupported types
            if access_type == "Attachment":
                self.warnings.append(
                    f"Column {col.name}: Attachment type not supported, using JSONB"
                )
                return "JSONB"
            if access_type == "OLE Object":
                self.warnings.append(
                    f"Column {col.name}: OLE Object stored as BYTEA"
                )
                return "BYTEA"
            if access_type.startswith("Complex"):
                self.warnings.append(
                    f"Column {col.name}: multi-value {access_type} stored as JSONB array"
                )
                return "JSONB"

            # Default fallback
            self.warnings.append(f"Unknown type '{access_type}' for column {col.name}, using TEXT")
            return "TEXT"

        # Add size for VARCHAR
        if base_type == "VARCHAR" and col.size:
            if col.size > 0:
                return f"VARCHAR({col.size})"

        # Add precision/scale for NUMERIC
        if base_type.startswith("NUMERIC") or base_type.startswith("DECIMAL"):
            precision, scale = self._normalize_numeric(col.precision, col.scale, col.name)
            if precision and scale is not None:
                return f"NUMERIC({precision},{scale})"
            elif precision:
                return f"NUMERIC({precision})"

        return base_type

    def _normalize_numeric(self, precision, scale, col_name: str = "") -> tuple[Optional[int], Optional[int]]:
        """Derive a valid (precision, scale) pair from the source metadata.

        Access DECIMAL precision is 1..28. Some sources return precision and scale
        concatenated (e.g. "1033" meaning 10,3) or as "10,3" strings; recover them.
        """
        import re

        def _to_int(value):
            if value is None or value == "":
                return None
            try:
                return int(float(value))
            except (TypeError, ValueError):
                return None

        # Handle "10,3" / "10.3" / "(10, 3)" style strings
        if isinstance(precision, str):
            parts = re.findall(r"\d+", precision)
            if len(parts) >= 2:
                precision = parts[0]
                if scale in (None, ""):
                    scale = parts[1]
            elif parts:
                precision = parts[0]

        p = _to_int(precision)
        s = _to_int(scale)
        if not p or p < 1:
            return None, None

        max_access_precision = 28
        if p > max_access_precision:
            digits = str(p)
            split_p = None
            for i in range(len(digits) - 1, 0, -1):
                candidate = int(digits[:i])
                if 1 <= candidate <= max_access_precision:
                    split_p = candidate
                    rest = digits[i:]
                    break
            if split_p is not None:
                if s is None or s > split_p:
                    s = None
                    for j in range(len(rest), 0, -1):
                        candidate_s = int(rest[:j])
                        if candidate_s <= split_p:
                            s = candidate_s
                            break
                self.warnings.append(
                    f"Column {col_name}: invalid precision {p} interpreted as NUMERIC({split_p},{s or 0})"
                )
                p = split_p
            else:
                p = min(p, 1000)

        if s is not None:
            s = max(0, min(s, p))
        return p, s

    def _convert_default(self, default: str, access_type: str) -> Optional[str]:
        """Convert Access default value to PostgreSQL.

        Delegates to the shared expression engine.
        """
        from ...expressions import translate_postgres_default

        if not default:
            return None

        result = translate_postgres_default(default, access_type)
        if result is not None and (access_type or "").lower() in ("yes/no", "boolean"):
            b = result.strip().strip("'").strip().lower()
            if b in ("yes", "true", "-1", "1", "on"):
                result = "TRUE"
            elif b in ("no", "false", "0", "off"):
                result = "FALSE"
        if result is None and default.strip().startswith("="):
            self.warnings.append(
                f"Access default expression '{default}' could not be converted to PostgreSQL; omitted"
            )
        return result

    def _convert_validation(self, rule: str) -> Optional[str]:
        """Convert Access validation rule to PostgreSQL CHECK constraint."""
        if not rule:
            return None

        # Remove null characters
        rule = rule.replace("\x00", "").strip()

        # Common patterns
        # "Is Null Or Like '*@*'" -> CHECK (column IS NULL OR column LIKE '%@%')
        if "Like" in rule:
            rule = rule.replace("*", "%").replace("?", "_")

        return rule

    def _format_column(self, spec: ColumnSpec) -> str:
        """Format column specification for CREATE TABLE."""
        parts = [self._ident(spec.name), spec.sql_type]

        if not spec.nullable:
            parts.append("NOT NULL")

        if spec.is_primary_key:
            parts.append("PRIMARY KEY")

        if spec.default:
            parts.append(f"DEFAULT {spec.default}")

        if spec.check_constraint:
            parts.append(f"CHECK ({spec.check_constraint})")

        if spec.is_unique and not spec.is_primary_key:
            parts.append("UNIQUE")

        return " ".join(parts)

    def _generate_index(self, table_name: str, index) -> None:
        """Generate CREATE INDEX statement."""
        if not index.columns:
            return

        # PostgreSQL index names are unique per schema, while Access index
        # names are only unique per table -> prefix with the table name.
        base = f"ix_{self._to_snake(table_name)}_{self._to_snake(index.name)}"
        idx_name = self._ident(self._regionize(base)[:63])
        table = self._table_ref(table_name)
        cols = ", ".join(self._ident(c) for c in index.columns)

        unique = "UNIQUE " if index.unique else ""

        self.statements.append(
            f'CREATE {unique}INDEX IF NOT EXISTS {idx_name} ON {table} ({cols});'
        )

    def _generate_fk_constraint(self, table_name: str, fk: dict) -> None:
        """Generate ALTER TABLE for foreign key constraint."""
        table = self._table_ref(table_name)
        constraint = self._to_snake(fk["constraint_name"])
        col = self._ident(fk["column"])
        parent = self._table_ref(fk["parent_table"])
        parent_col = self._ident(fk["parent_column"])

        # Prevent duplicate FK constraints on the same (table, column) pair.
        # A single Access relationship with multiple child columns produces
        # multiple entries in _fk_map with the same constraint_name, and
        # keying on (table, constraint_name) wrongly deduplicates them.
        fk_key = (table, col)
        if fk_key in self._emitted_fk_cols:
            return
        self._emitted_fk_cols.add(fk_key)

        self.statements.append(
            f"ALTER TABLE {table} "
            f"ADD CONSTRAINT {self._ident(constraint + '_' + self._to_snake(fk['column']))} "
            f"FOREIGN KEY ({col}) "
            f"REFERENCES {parent} ({parent_col})"
        )

        actions = []
        if fk.get("cascade_update"):
            actions.append("ON UPDATE CASCADE")
        if fk.get("cascade_delete"):
            actions.append("ON DELETE CASCADE")

        if actions:
            self.statements[-1] += " " + " ".join(actions)

        self.statements[-1] += ";"

    def _generate_views(self) -> None:
        """Translate every Access saved query into PostgreSQL.

        * SELECT / UNION / parameter queries  -> CREATE OR REPLACE VIEW
        * DELETE / UPDATE / INSERT / make-table -> CREATE OR REPLACE FUNCTION ... RETURNS void
        * Forms!X!Y references and query parameters -> current_setting('app.<name>')
          (the application runs ``SET app.<name> = '...'`` before using the view)
        Views are emitted in dependency order so nested queries resolve.
        """
        if not hasattr(self.app, 'queries') or not self.app.queries:
            return

        import re
        from ...reporting.sql_translate import translate_access_sql

        known_tables = {t.name for t in self.app.tables if t.role != "SYSTEM"}
        known_queries = {q.name for q in self.app.queries}

        translated: dict[str, tuple] = {}  # snake -> (query, kind, sql|None, result)
        for query in self.app.queries:
            raw = (query.sql or "").strip()
            if not raw or query.name.startswith("~"):
                continue
            body = re.sub(r"^\s*PARAMETERS\s+.*?;", "", raw, flags=re.I | re.S).lstrip().upper()
            if body.startswith(("DELETE", "UPDATE", "INSERT")):
                kind = "ACTION"
            elif body.startswith("SELECT") and re.search(r"\bINTO\b\s+\S+\s.*\bFROM\b", body, re.S):
                kind = "MAKETABLE"
            elif body.startswith(("TRANSFORM",)):
                kind = "CROSSTAB"
            else:
                kind = "VIEW"
            result = translate_access_sql(
                raw, known_tables=known_tables, known_queries=known_queries,
                declared_parameters=query.parameters, database_mode=True)
            sql = None
            if result.ok:
                sql = result.sql
                for p in result.parameters:
                    cast = f"::{p.sql_type}" if p.sql_type and p.sql_type != "text" else ""
                    setting = f"NULLIF(current_setting('app.{self._to_snake(p.access_name)}', true), ''){cast}"
                    sql = re.sub(rf":{re.escape(p.bind_name)}\b", setting, sql)
                if kind == "MAKETABLE":
                    # SELECT ... INTO t FROM ...  ->  CREATE TABLE t AS SELECT ... FROM ...
                    m = re.search(r"\bINTO\s+(\"?[\w]+\"?)\s+", sql, re.I)
                    if m:
                        target = m.group(1).strip('"')
                        sql = (f"DROP TABLE IF EXISTS {self._qualify(target)}; "
                               f"CREATE TABLE {self._qualify(target)} AS "
                               + sql[:m.start()] + sql[m.end():])
                sql = self._requalify_sql(sql, known_tables, known_queries)
                sql = self._fix_boolean_compares(sql)
            translated[self._to_snake(query.name)] = (query, kind, sql, result)

        # Dependency order (views referencing other views must come after them).
        def deps(snake: str) -> set[str]:
            sql = translated[snake][2] or translated[snake][0].sql or ""
            low = sql.lower()
            return {o for o in translated if o != snake and re.search(rf"(?<![\w]){re.escape(o)}(?![\w])", low)}

        order, state = [], {}

        def visit(k: str) -> None:
            if state.get(k):
                return
            state[k] = 1
            for d in deps(k):
                visit(d)
            order.append(k)

        for k in translated:
            visit(k)

        failed: set[str] = set()
        self.statements.append("")
        self.statements.append("-- Views and functions (from Access saved queries)")
        self.statements.append("-- Each object is created inside a guarded block: if one cannot be")
        self.statements.append("-- created, a WARNING is raised and the rest of the script continues.")
        for snake in order:
            query, kind, sql, result = translated[snake]
            broken_deps = sorted(d for d in deps(snake) if d in failed)
            name = self._view_ref(query.name)
            origin = "rule-based translator"
            if (not sql) and not broken_deps:
                sql = self._llm_translate_query(query, kind, result.blockers, translated)
                if sql:
                    origin = "LLM (rule-based translation was blocked)"
            if sql and not broken_deps:
                self.statements.append(f"-- Access query: {query.name} ({kind.lower()}) via {origin}")
                if kind in ("ACTION", "MAKETABLE"):
                    body = "\n".join(f"    {s.strip().rstrip(';')};" for s in
                                     re.split(r";\s*(?=\S)", sql.strip().rstrip(";")) if s.strip())
                    ddl = (f"CREATE OR REPLACE FUNCTION {name}() RETURNS void LANGUAGE sql AS $fn$\n"
                           f"{body}\n$fn$")
                else:
                    ddl = f"CREATE OR REPLACE VIEW {name} AS\n    {sql.strip().rstrip(';')}"
                self.statements.append(self._guarded(ddl, f"{kind.lower()} {query.name}"))
                for note in result.notes:
                    self.statements.append(f"-- NOTE: {note}")
            else:
                failed.add(snake)
                self.statements.append(f"-- TODO: Access query \"{query.name}\" needs manual conversion:")
                for blocker in result.blockers:
                    self.statements.append(f"--   BLOCKER: {blocker}")
                for d in broken_deps:
                    self.statements.append(f"--   BLOCKER: depends on query {d} which could not be converted")
                self.statements.append("-- Original Access SQL:")
                for line in (query.sql or "").strip().splitlines():
                    self.statements.append(f"--   {line}")
            self.statements.append("")

    @staticmethod
    def _guarded(ddl: str, label: str) -> str:
        """Wrap DDL so a failure raises a WARNING instead of aborting the script."""
        tag = "$ddl$"
        n = 0
        while tag in ddl:
            n += 1
            tag = f"$ddl{n}$"
        safe_label = label.replace("'", "''")
        return (f"DO $guard$\nBEGIN\n    EXECUTE {tag}\n{ddl}\n{tag};\n"
                f"EXCEPTION WHEN others THEN\n"
                f"    RAISE WARNING 'Skipped {safe_label}: %', SQLERRM;\n"
                f"END\n$guard$;")

    # ------------------------------------------------------------ LLM fallback
    _llm_disabled = False

    def _llm_translate_query(self, query, kind: str, blockers: list[str], translated: dict) -> Optional[str]:
        """Ask the configured LLM to convert a query the rule engine refused.

        The prompt is built dynamically from the real migrated schema (tables,
        columns, types, region/schema-qualified names, already-converted
        views), so nothing is hard-coded per database. Output is validated and
        then emitted inside a guarded block, so a wrong answer can never break
        the schema script. Disable with CONVERTER_LLM_SQL=0.
        """
        import os
        import re
        if PostgresSchemaGenerator._llm_disabled or os.environ.get("CONVERTER_LLM_SQL", "1") == "0":
            return None
        raw = (query.sql or "").strip()
        if not raw:
            return None

        # Only describe the tables/views this query actually references.
        low_sql = raw.lower()
        table_lines = []
        for t in self.app.tables:
            if t.role == "SYSTEM" or t.name.lower() not in low_sql:
                continue
            cols = ", ".join(f"{self._to_snake(c.name)} {self._map_type(c.access_type, c)}"
                             f" /* Access: {c.name} */" for c in t.columns)
            table_lines.append(f"- Access [{t.name}] -> {self._table_ref(t.name)} ({cols})")
        view_lines = [f"- Access query [{q.name}] -> {self._view_ref(q.name)}"
                      for k, (q, _kind, s, _r) in translated.items()
                      if s and q.name.lower() in low_sql and q is not query]
        target = ("a single PostgreSQL SELECT statement (it becomes CREATE VIEW ... AS <sql>)"
                  if kind in ("VIEW", "CROSSTAB") else
                  "one or more PostgreSQL data-modifying statements separated by ';' "
                  "(they become the body of a LANGUAGE sql function)")
        prompt = (
            f"Convert this Microsoft Access query to {target}.\n\n"
            f"Access query name: {query.name}\nAccess SQL:\n{raw}\n\n"
            f"Why automatic conversion failed:\n" + "\n".join(f"- {b}" for b in blockers) + "\n\n"
            "Migrated PostgreSQL objects (use EXACTLY these qualified names and snake_case columns):\n"
            + "\n".join(table_lines + view_lines) + "\n\n"
            "Rules:\n"
            "- Output valid PostgreSQL only; no Access syntax ([ ], !, IIf, Nz, DateDiff, #dates#, *, ? wildcards).\n"
            "- Access Yes/No columns are BOOLEAN: compare with TRUE/FALSE, never -1/0.\n"
            "- Forms!Form!Control or prompt parameters -> NULLIF(current_setting('app.<snake_name>', true), '') "
            "with an explicit cast when needed.\n"
            "- Access system tables (MSys*) -> use information_schema / pg_catalog equivalents.\n"
            "- A VBA user function with no PostgreSQL equivalent -> reproduce its intent with built-in "
            "PostgreSQL functions if it is obvious from its name, otherwise return an empty string for \"sql\".\n"
            "- No comments, no markdown."
        )
        schema = {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]}
        try:
            from ...llm.client import get_llm_client
            out = get_llm_client().generate_structured(
                prompt, schema,
                system_prompt="You are an expert database engineer migrating MS Access to PostgreSQL.",
                task="sql_translation", retries=1)
        except Exception as exc:
            # Unreachable/unauthorised LLM: stop trying for the rest of this run.
            PostgresSchemaGenerator._llm_disabled = True
            self.warnings.append(f"LLM query conversion unavailable: {exc}")
            return None
        sql = str((out or {}).get("sql") or "").strip().rstrip(";").strip()
        sql = re.sub(r"^```(?:sql)?|```$", "", sql, flags=re.I).strip()
        if not sql:
            return None
        head = sql.lstrip("(").split(None, 1)[0].upper() if sql else ""
        allowed = ("SELECT", "WITH") if kind in ("VIEW", "CROSSTAB") else \
                  ("INSERT", "UPDATE", "DELETE", "WITH", "DROP", "CREATE", "TRUNCATE")
        bad = re.search(r"\[[^\]]+\]|!\w|\b(iif|nz|datediff|dateadd|dlookup|msysobjects)\s*\(?",
                        sql, re.I)
        if head not in allowed or bad:
            self.warnings.append(f"LLM output for {query.name} rejected (invalid PostgreSQL shape)")
            return None
        return self._fix_boolean_compares(sql)

    def _generate_seed_data(self) -> None:
        """Generate INSERT statements for seed data from extracted table data."""
        if not hasattr(self.app, "_raw_data"):
            return

        table_data = self.app._raw_data.get("table_data", {})
        if not table_data:
            return

        for table_name, rows in table_data.items():
            if not rows:
                continue

            table = self._table_ref(table_name)
            self.statements.append(f"-- Seed data for {table_name}")

            for row in rows:
                columns = []
                values = []
                for col_name, value in row.items():
                    columns.append(self._ident(col_name))
                    values.append(self._format_value(value))

                if columns:
                    self.statements.append(
                        f'INSERT INTO {table} ({", ".join(columns)}) '
                        f'VALUES ({", ".join(values)});'
                    )

            self.statements.append("")

    def _format_value(self, value) -> str:
        """Format a value for SQL INSERT."""
        if value is None:
            return "NULL"
        if isinstance(value, bool):
            return "TRUE" if value else "FALSE"
        if isinstance(value, (int, float)):
            return str(value)
        if isinstance(value, str):
            # Escape single quotes
            escaped = value.replace("'", "''")
            return f"'{escaped}'"
        # Default: stringify
        return f"'{str(value).replace(chr(39), chr(39)+chr(39))}'"

    @staticmethod
    def _to_snake(name: str) -> str:
        from ...naming import to_snake
        return to_snake(name)

    @staticmethod
    def _clean_name(value: Optional[str]) -> Optional[str]:
        """Normalise a user-supplied schema/region name to a safe snake_case token."""
        if not value or not str(value).strip():
            return None
        import re
        cleaned = re.sub(r"[^a-z0-9_]+", "_", str(value).strip().lower()).strip("_")
        return cleaned or None

    def _ident(self, name: str) -> str:
        """Render an identifier without double quotes (quoted only if unavoidable)."""
        import re
        snake = self._to_snake(name) if not re.fullmatch(r"[a-z_][a-z0-9_]*", name or "") else name
        if snake in _PG_RESERVED or not re.fullmatch(r"[a-z_][a-z0-9_]*", snake or ""):
            return f'"{snake}"'
        return snake

    def _regionize(self, snake_name: str) -> str:
        """Append the Strategy-page region as a suffix: ``table`` -> ``table_<region>``."""
        if not self.region or not snake_name:
            return snake_name
        suffix = f"_{self.region}"
        if snake_name.endswith(suffix):
            return snake_name
        return f"{snake_name}{suffix}"

    def _qualify(self, snake_name: str) -> str:
        ident = self._ident(self._regionize(snake_name))
        return f"{self._ident(self.schema_name)}.{ident}" if self.schema_name else ident

    def _table_ref(self, table_name: str) -> str:
        """Table reference: [schema.]table[_region]."""
        return self._qualify(self._to_snake(table_name))

    def _view_ref(self, query_name: str) -> str:
        return self._qualify(self._to_snake(query_name))

    def _fix_boolean_compares(self, sql: str) -> str:
        """Access stores Yes/No as -1/0; PostgreSQL BOOLEAN needs TRUE/FALSE."""
        import re
        bool_cols = set()
        for t in self.app.tables:
            for c in t.columns:
                try:
                    if self._map_type(c.access_type, c).upper().startswith("BOOL"):
                        bool_cols.add(self._to_snake(c.name))
                except Exception:
                    pass
        for col in bool_cols:
            sql = re.sub(
                rf'("?{re.escape(col)}"?\)*)\s*(=|!=|<>)\s*(-1|1|0)(?!\d)',
                lambda m: f"{m.group(1)} {m.group(2)} {'FALSE' if m.group(3) == '0' else 'TRUE'}",
                sql)
        return sql

    def _requalify_sql(self, sql: str, known_tables: set, known_queries: set) -> str:
        """Point translated view SQL at the schema/region-qualified table names."""
        if not self.schema_name and not self.region:
            return sql
        import re
        names = {self._to_snake(n) for n in known_tables | known_queries}
        if not names:
            return sql
        pattern = re.compile(
            r'(?<![\w."])"?(' + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r')"?(?=\s|$|\)|,|;|\()',
        )

        def repl(m: "re.Match") -> str:
            # Only rewrite names in a source/target position (FROM, JOIN,
            # comma-separated FROM list, UPDATE, INSERT INTO, SELECT INTO).
            before = sql[:m.start()].rstrip()
            after = sql[m.end():]
            is_into = bool(re.search(r"(?i)\binto$", before))
            if re.match(r"\s*\(", after) and not is_into:
                return m.group(0)  # a function call, not a table
            if not (re.search(r"(?i)\b(from|join|update|into)\s*\(*$", before) or before.endswith(",")):
                return m.group(0)
            # A comma also separates select-list columns: only treat it as a
            # FROM-list comma when a FROM appears earlier in the same clause.
            if before.endswith(",") and not re.search(r"(?is)\bfrom\b(?:(?!\b(?:select|where)\b).)*$", before):
                return m.group(0)
            bare = m.group(1)
            qualified = self._qualify(bare)
            if qualified == bare:
                return m.group(0)
            # Keep the original name usable as a qualifier (tbl.col) by aliasing.
            has_alias = re.match(
                r'\s+(?:AS\s+)?(?!(?:WHERE|INNER|LEFT|RIGHT|FULL|CROSS|JOIN|ON|GROUP|ORDER|'
                r'HAVING|UNION|SET|LIMIT|VALUES|SELECT|AND|OR)\b)"?[A-Za-z_]', after, re.I)
            if has_alias or is_into:
                return qualified
            return f'{qualified} AS "{bare}"'

        return pattern.sub(repl, sql)

    def write(self, output_path: str | Path) -> None:
        """Write the generated schema to a file."""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.generate(), encoding="utf-8")


def generate_schema(
    app_ir,
    output_path: Optional[str | Path] = None,
    *,
    schema_name: Optional[str] = None,
    region: Optional[str] = None,
    include_views: Optional[bool] = None,
    include_foreign_keys: Optional[bool] = None,
) -> str:
    """Entry point to generate PostgreSQL schema."""
    generator = PostgresSchemaGenerator(app_ir, schema_name=schema_name, region=region,
                                        include_views=include_views,
                                        include_foreign_keys=include_foreign_keys)
    schema = generator.generate()

    if output_path:
        generator.write(output_path)

    return schema
