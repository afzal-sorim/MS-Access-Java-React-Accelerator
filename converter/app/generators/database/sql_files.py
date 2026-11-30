"""Deterministic (no-LLM) generator for ``schema.sql`` and ``data.sql``.

Everything is derived dynamically from an existing PostgreSQL ``schema.sql``:

* ``schema.sql`` -> only DDL statements (CREATE / ALTER / COMMENT / INDEX ...).
* ``data.sql``   -> INSERT statements, per table, taken from (in priority order):
    1. seed DML already embedded in schema.sql (INSERT / COPY ...),
    2. real rows from the MS Access extraction (``extraction.json`` ->
       ``table_data``), cached in memory and on disk,
    3. synthetic rows generated from the column types / constraints.

Tables are ordered by foreign-key dependencies so the script loads cleanly.
"""
from __future__ import annotations

import datetime as _dt
import json
import re
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from ... import diagnostics
# ───────────────────────────── statement splitting ─────────────────────────────

_DDL_KEYWORDS = {"CREATE", "ALTER", "DROP", "COMMENT", "GRANT", "REVOKE", "SET"}
_DML_KEYWORDS = {"INSERT", "COPY", "UPDATE", "DELETE", "MERGE", "SELECT", "WITH"}


def split_statements(sql: str) -> list[str]:
    """Split SQL into statements, honouring quotes, comments and $tag$ bodies."""
    stmts: list[str] = []
    buf: list[str] = []
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""
        if ch == "-" and nxt == "-":
            j = sql.find("\n", i)
            j = n if j < 0 else j + 1
            buf.append(sql[i:j]); i = j; continue
        if ch == "/" and nxt == "*":
            j = sql.find("*/", i + 2)
            j = n if j < 0 else j + 2
            buf.append(sql[i:j]); i = j; continue
        if ch in ("'", '"'):
            j = i + 1
            while j < n:
                if sql[j] == ch:
                    if j + 1 < n and sql[j + 1] == ch:
                        j += 2; continue
                    break
                j += 1
            buf.append(sql[i:j + 1]); i = j + 1; continue
        if ch == "$":
            m = re.match(r"\$[A-Za-z_][A-Za-z_0-9]*\$|\$\$", sql[i:])
            if m:
                tag = m.group(0)
                j = sql.find(tag, i + len(tag))
                j = n if j < 0 else j + len(tag)
                buf.append(sql[i:j]); i = j; continue
        if ch == ";":
            buf.append(";")
            stmt = "".join(buf).strip()
            if stmt:
                stmts.append(stmt)
            buf = []; i += 1; continue
        buf.append(ch); i += 1
    tail = "".join(buf).strip()
    if tail:
        stmts.append(tail)
    return stmts


def _strip_comments(stmt: str) -> str:
    stmt = re.sub(r"/\*.*?\*/", " ", stmt, flags=re.S)
    return "\n".join(l for l in stmt.splitlines() if not l.strip().startswith("--")).strip()


def _first_keyword(stmt: str) -> str:
    m = re.match(r"\s*([A-Za-z]+)", _strip_comments(stmt))
    return m.group(1).upper() if m else ""


def _is_seed_comment_only(stmt: str) -> bool:
    return not _strip_comments(stmt)


# ───────────────────────────── schema model / parser ───────────────────────────

@dataclass
class Column:
    name: str
    type: str
    not_null: bool = False
    pk: bool = False
    unique: bool = False
    default: Optional[str] = None
    identity: bool = False
    fk: Optional[tuple[str, str]] = None  # (table, column)
    check_values: list[str] = field(default_factory=list)
    always: bool = False      # GENERATED ALWAYS AS IDENTITY
    computed: bool = False    # GENERATED ALWAYS AS (expr) STORED

    @property
    def base_type(self) -> str:
        t = self.type.lower().strip()
        return re.sub(r"\s*\(.*$", "", t).strip()

    def length(self) -> Optional[int]:
        m = re.search(r"\(\s*(\d+)", self.type)
        return int(m.group(1)) if m else None

    def numeric_ps(self) -> tuple[int, int]:
        m = re.search(r"\(\s*(\d+)\s*(?:,\s*(\d+))?\s*\)", self.type)
        if not m:
            return 10, 2
        return int(m.group(1)), int(m.group(2) or 0)


@dataclass
class Table:
    name: str            # as written (may be schema-qualified / quoted)
    columns: list[Column] = field(default_factory=list)

    @property
    def key(self) -> str:
        return norm_ident(self.name)

    def col(self, name: str) -> Optional[Column]:
        k = norm_ident(name)
        return next((c for c in self.columns if norm_ident(c.name) == k), None)


def unquote(ident: str) -> str:
    ident = ident.strip()
    if ident.startswith('"') and ident.endswith('"'):
        return ident[1:-1].replace('""', '"')
    return ident


def norm_ident(name: str) -> str:
    """Normalised key: last path part, unquoted, lower-case, alnum only."""
    last = re.split(r'\.(?=(?:[^"]*"[^"]*")*[^"]*$)', name.strip())[-1]
    return re.sub(r"[^a-z0-9]", "", unquote(last).lower())


def _split_top_level(body: str) -> list[str]:
    parts, depth, buf, q = [], 0, [], None
    for ch in body:
        if q:
            buf.append(ch)
            if ch == q:
                q = None
            continue
        if ch in ("'", '"'):
            q = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append("".join(buf).strip()); buf = []; continue
        buf.append(ch)
    if "".join(buf).strip():
        parts.append("".join(buf).strip())
    return parts


def _paren_body(text: str, start: int) -> tuple[str, int]:
    """Return content of the balanced parenthesis starting at text[start]=='('."""
    depth, q = 0, None
    for j in range(start, len(text)):
        ch = text[j]
        if q:
            if ch == q:
                q = None
            continue
        if ch in ("'", '"'):
            q = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[start + 1:j], j
    return text[start + 1:], len(text)


_IDENT = r'(?:"(?:[^"]|"")+"|[A-Za-z_][\w$]*)'
_QNAME = rf"{_IDENT}(?:\s*\.\s*{_IDENT})?"
_COL_STOP = re.compile(
    r"\s+(?=(?:NOT\s+NULL|NULL|DEFAULT|PRIMARY|REFERENCES|UNIQUE|CHECK|CONSTRAINT|GENERATED|COLLATE)\b)",
    re.I)


def _cols_list(text: str) -> list[str]:
    return [unquote(c) for c in _split_top_level(text)]


def parse_schema(sql: str) -> dict[str, Table]:
    tables: dict[str, Table] = {}
    for stmt in split_statements(sql):
        clean = _strip_comments(stmt)
        m = re.match(rf"CREATE\s+(?:(?:GLOBAL|LOCAL)\s+)?(?:TEMP(?:ORARY)?\s+|UNLOGGED\s+)?TABLE\s+"
                     rf"(?:IF\s+NOT\s+EXISTS\s+)?({_QNAME})\s*\(", clean, re.I)
        if m:
            body, _ = _paren_body(clean, m.end() - 1)
            tbl = Table(name=re.sub(r"\s+", "", m.group(1)))
            table_pk: list[str] = []
            table_fks: list[tuple[list[str], str, list[str]]] = []
            table_uq: list[str] = []
            for item in _split_top_level(body):
                head = item.split(None, 1)[0].upper() if item.split() else ""
                if head in ("CONSTRAINT", "PRIMARY", "FOREIGN", "UNIQUE", "CHECK", "EXCLUDE", "LIKE"):
                    _parse_table_constraint(item, table_pk, table_fks, table_uq, tbl)
                    continue
                tbl.columns.append(_parse_column(item))
            _apply_constraints(tbl, table_pk, table_fks, table_uq)
            tables[tbl.key] = tbl
            continue
        m = re.match(rf"ALTER\s+TABLE\s+(?:ONLY\s+)?(?:IF\s+EXISTS\s+)?({_QNAME})\s+(.*)$", clean, re.I | re.S)
        if m:
            tbl = tables.get(norm_ident(re.sub(r"\s+", "", m.group(1))))
            if not tbl:
                continue
            for action in _split_top_level(m.group(2)):
                am = re.match(r"ADD\s+(?!COLUMN\b)(.*)$", action.strip(), re.I | re.S)
                if am:
                    pk, fks, uq = [], [], []
                    _parse_table_constraint(am.group(1), pk, fks, uq, tbl)
                    _apply_constraints(tbl, pk, fks, uq)
                cm = re.match(r"ADD\s+COLUMN\s+(?:IF\s+NOT\s+EXISTS\s+)?(.*)$", action.strip(), re.I | re.S)
                if cm:
                    tbl.columns.append(_parse_column(cm.group(1)))
    return tables


def _parse_column(item: str) -> Column:
    m = re.match(rf"\s*({_IDENT})\s+(.*)$", item, re.S)
    if not m:
        return Column(name=item.strip(), type="text")
    name, rest = unquote(m.group(1)), m.group(2)
    parts = _COL_STOP.split(rest, maxsplit=1)
    ctype = parts[0].strip()
    opts = rest[len(parts[0]):] if len(parts) > 1 else ""
    up = opts.upper()
    col = Column(name=name, type=ctype)
    col.not_null = "NOT NULL" in up
    col.pk = "PRIMARY KEY" in up
    col.unique = bool(re.search(r"\bUNIQUE\b", up))
    col.identity = ("GENERATED" in up and "IDENTITY" in up) or ctype.lower() in ("serial", "bigserial", "smallserial", "serial4", "serial8", "serial2")
    col.always = bool(re.search(r"GENERATED\s+ALWAYS\s+AS\s+IDENTITY", up))
    col.computed = bool(re.search(r"GENERATED\s+ALWAYS\s+AS\s*\(", up))
    dm = re.search(r"\bDEFAULT\s+(.+?)(?=\s+(?:NOT\s+NULL|NULL|PRIMARY|REFERENCES|UNIQUE|CHECK|CONSTRAINT|GENERATED)\b|$)", opts, re.I | re.S)
    if dm:
        col.default = dm.group(1).strip()
        if "nextval(" in col.default.lower():
            col.identity = True
    rm = re.search(rf"REFERENCES\s+({_QNAME})\s*(?:\(\s*({_IDENT})\s*\))?", opts, re.I)
    if rm:
        col.fk = (re.sub(r"\s+", "", rm.group(1)), unquote(rm.group(2)) if rm.group(2) else "")
    _parse_check_in(opts, col)
    return col


def _parse_check_in(text: str, col: Column) -> None:
    cm = re.search(r"CHECK\s*\(\s*\(?\s*\"?[\w]+\"?\s*\)?\s*(?:::\w+\s*)?IN\s*\(([^)]*)\)", text, re.I)
    if not cm:
        cm = re.search(r"=\s*ANY\s*\(\s*\(?\s*ARRAY\s*\[([^\]]*)\]", text, re.I)
    if cm:
        col.check_values = re.findall(r"'((?:[^']|'')*)'", cm.group(1)) or \
            [v.strip() for v in cm.group(1).split(",") if v.strip()]


def _parse_table_constraint(item, pk, fks, uq, tbl: Table) -> None:
    body = re.sub(rf"^\s*CONSTRAINT\s+{_IDENT}\s+", "", item, flags=re.I)
    m = re.match(r"PRIMARY\s+KEY\s*\((.*?)\)", body, re.I | re.S)
    if m:
        pk.extend(_cols_list(m.group(1))); return
    m = re.match(rf"FOREIGN\s+KEY\s*\((.*?)\)\s*REFERENCES\s+({_QNAME})\s*(?:\((.*?)\))?", body, re.I | re.S)
    if m:
        fks.append((_cols_list(m.group(1)), re.sub(r"\s+", "", m.group(2)),
                    _cols_list(m.group(3)) if m.group(3) else [])); return
    m = re.match(r"UNIQUE\s*\((.*?)\)", body, re.I | re.S)
    if m:
        uq.extend(_cols_list(m.group(1))); return
    m = re.match(rf"CHECK\s*\(\s*\(?\s*({_IDENT})", body, re.I)
    if m:
        c = tbl.col(unquote(m.group(1)))
        if c:
            _parse_check_in(body, c)


def _apply_constraints(tbl: Table, pk, fks, uq) -> None:
    for name in pk:
        c = tbl.col(name)
        if c:
            c.pk = True; c.not_null = True
    for name in uq:
        c = tbl.col(name)
        if c:
            c.unique = True
    for cols, ref_tbl, ref_cols in fks:
        for idx, name in enumerate(cols):
            c = tbl.col(name)
            if c:
                c.fk = (ref_tbl, ref_cols[idx] if idx < len(ref_cols) else "")


# ───────────────────────────── value formatting ───────────────────────────────

_INT_TYPES = {"int", "integer", "int4", "bigint", "int8", "smallint", "int2", "serial", "bigserial",
              "smallserial", "serial2", "serial4", "serial8"}
_FLOAT_TYPES = {"real", "float4", "double precision", "float8", "float"}
_NUM_TYPES = {"numeric", "decimal", "money"}
_BOOL_TYPES = {"boolean", "bool"}
_DATE_TYPES = {"date"}
_TS_TYPES = {"timestamp", "timestamptz", "timestamp without time zone", "timestamp with time zone"}
_TIME_TYPES = {"time", "timetz", "time without time zone", "time with time zone"}


def sql_literal(value: Any, col: Optional[Column] = None) -> str:
    if value is None:
        return "NULL"
    bt = col.base_type if col else ""
    if bt in _BOOL_TYPES:
        if isinstance(value, str):
            return "TRUE" if value.strip().lower() in ("true", "t", "yes", "y", "1", "-1", "on") else "FALSE"
        return "TRUE" if value else "FALSE"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if bt in _INT_TYPES:
        try:
            return str(int(float(value)))
        except (TypeError, ValueError):
            return "NULL"
    if bt in _NUM_TYPES | _FLOAT_TYPES:
        try:
            return repr(float(value)) if bt in _FLOAT_TYPES else str(value if not isinstance(value, float) else round(value, 10))
        except (TypeError, ValueError):
            return "NULL"
    if isinstance(value, (int, float)) and not bt:
        return str(value)
    if isinstance(value, (dict, list)):
        value = json.dumps(value)
    text = str(value)
    if col and bt in ("varchar", "character varying", "char", "character") and col.length():
        text = text[: col.length()]
    return "'" + text.replace("'", "''") + "'"


# ───────────────────────────── synthetic data ─────────────────────────────────

_FIRST = ["James", "Mary", "John", "Linda", "Robert", "Patricia", "Michael", "Susan", "David", "Karen"]
_LAST = ["Smith", "Johnson", "Brown", "Taylor", "Miller", "Wilson", "Moore", "Clark", "Lewis", "Walker"]
_CITY = ["New York", "Chicago", "Boston", "Seattle", "Denver", "Austin", "Miami", "Phoenix", "Dallas", "Atlanta"]
_STREET = ["Main St", "Oak Ave", "Pine Rd", "Maple Dr", "Cedar Ln", "Elm St", "Park Ave", "Lake Rd"]
_STATUS = ["Active", "Pending", "Closed", "Open", "Inactive"]
_BASE_DATE = _dt.date(2024, 1, 1)


def _synthetic_text(col: Column, table: Table, i: int) -> str:
    n = col.name.lower()
    tname = unquote(table.name.split(".")[-1])
    k = (i - 1) % 10
    if "email" in n:
        v = f"{_FIRST[k].lower()}.{_LAST[(k + 3) % 10].lower()}{i}@example.com"
    elif "phone" in n or "mobile" in n or "fax" in n or n.endswith("tel"):
        v = f"555-{100 + i % 900:03d}-{1000 + (i * 37) % 9000:04d}"
    elif "first" in n and "name" in n:
        v = _FIRST[k]
    elif ("last" in n or "sur" in n) and "name" in n:
        v = _LAST[k]
    elif n in ("name", "fullname", "full_name", "contact_name", "customer_name", "employee_name"):
        v = f"{_FIRST[k]} {_LAST[(k + 3) % 10]}"
    elif "city" in n or "town" in n:
        v = _CITY[k]
    elif "address" in n or "street" in n:
        v = f"{100 + i} {_STREET[i % len(_STREET)]}"
    elif "zip" in n or "postal" in n:
        v = f"{10000 + i * 137 % 89999:05d}"
    elif "country" in n:
        v = "USA"
    elif "state" in n or "region" in n:
        v = ["NY", "CA", "TX", "WA", "IL"][i % 5]
    elif "status" in n:
        v = _STATUS[i % len(_STATUS)]
    elif "code" in n or n.endswith("_cd"):
        v = f"{tname[:3].upper()}{i:04d}"
    elif "url" in n or "website" in n or "link" in n:
        v = f"https://example.com/{tname.lower()}/{i}"
    elif "user" in n or "login" in n:
        v = f"user{i}"
    elif "password" in n or "pwd" in n:
        v = f"changeme{i}"
    elif "desc" in n or "note" in n or "comment" in n or "remark" in n:
        v = f"Sample {col.name} for {tname} #{i}"
    elif "title" in n:
        v = f"{tname} {i}"
    else:
        v = f"{col.name} {i}"
    ln = col.length()
    if ln:
        if col.unique and len(v) > ln:
            v = f"{i}"[-ln:] if ln < 4 else (v[: ln - len(str(i))] + str(i))
        v = v[:ln]
    return v


def _synthetic_value(col: Column, table: Table, i: int, fk_pool: dict[str, list[Any]]) -> Any:
    if col.fk:
        pool = fk_pool.get(norm_ident(col.fk[0]) + "." + norm_ident(col.fk[1] or ""), []) \
            or fk_pool.get(norm_ident(col.fk[0]) + ".", [])
        if pool:
            return pool[(i - 1) % len(pool)]
        return None if not col.not_null else i
    if col.check_values:
        return col.check_values[(i - 1) % len(col.check_values)]
    bt = col.base_type
    if bt.endswith("[]") or col.type.strip().endswith("]"):
        return "{}"
    if bt in _INT_TYPES:
        if col.pk or col.unique:
            return i
        if bt in ("smallint", "int2"):
            return (i * 3) % 100 + 1
        return (i * 7) % 1000 + 1
    if bt in _NUM_TYPES:
        p, s = col.numeric_ps()
        limit = 10 ** max(p - s, 1) - 1
        val = round(min(i * 12.5 + 10, limit) if not col.pk else i, s)
        return f"{val:.{s}f}"
    if bt in _FLOAT_TYPES:
        return round(i * 1.5, 2)
    if bt in _BOOL_TYPES:
        return i % 2 == 1
    if bt in _DATE_TYPES:
        return (_BASE_DATE + _dt.timedelta(days=i * 3)).isoformat()
    if bt in _TS_TYPES:
        return (_dt.datetime(2024, 1, 1, 9, 0) + _dt.timedelta(days=i, hours=i % 8)).isoformat(sep=" ")
    if bt in _TIME_TYPES:
        return f"{8 + i % 10:02d}:{(i * 15) % 60:02d}:00"
    if bt == "interval":
        return f"{i} days"
    if bt == "uuid":
        return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{table.name}.{col.name}.{i}"))
    if bt in ("json", "jsonb"):
        return json.dumps({"id": i})
    if bt in ("inet", "cidr"):
        return f"10.0.0.{i % 254 + 1}"
    if bt == "macaddr":
        return f"08:00:2b:01:02:{i % 256:02x}"
    if bt == "bytea":
        return None if not col.not_null else "\\x00"
    if bt in ("xml",):
        return f"<item id=\"{i}\"/>"
    if bt in ("varchar", "character varying", "text", "char", "character", "citext", "bpchar", "name") or not bt:
        return _synthetic_text(col, table, i)
    return None if not col.not_null else _synthetic_text(col, table, i)


# ───────────────────────────── Access data cache ──────────────────────────────

_CACHE_LOCK = threading.Lock()
_ACCESS_CACHE: dict[str, tuple[float, dict[str, list[dict]]]] = {}
_RESULT_CACHE: dict[tuple, dict[str, str]] = {}


def load_access_table_data(extraction_path: Optional[Path]) -> dict[str, list[dict]]:
    """Load MS Access row data (``table_data``) with memory + on-disk caching."""
    if not extraction_path or not Path(extraction_path).exists():
        return {}
    path = Path(extraction_path)
    mtime = path.stat().st_mtime
    key = str(path.resolve())
    with _CACHE_LOCK:
        hit = _ACCESS_CACHE.get(key)
        if hit and hit[0] == mtime:
            return hit[1]
    disk_cache = path.with_name("table_data.cache.json")
    data: dict[str, list[dict]] = {}
    try:
        if disk_cache.exists() and disk_cache.stat().st_mtime >= mtime:
            data = json.loads(disk_cache.read_text(encoding="utf-8"))
        else:
            payload = json.loads(path.read_text(encoding="utf-8"))
            data = payload.get("table_data") or {}
            try:
                disk_cache.write_text(json.dumps(data, default=str), encoding="utf-8")
            except OSError as exc:
                diagnostics.record("sql_files.load_access_table_data.cache_write", exc)
    except Exception as exc:
        # Previously swallowed: corrupt/unreadable Access data silently became
        # "no data". Now logged and counted in the coverage report.
        diagnostics.record("sql_files.load_access_table_data.read", exc, severity="error")
        data = {}
    with _CACHE_LOCK:
        _ACCESS_CACHE[key] = (mtime, data)
    return data


# ───────────────────────────── public API ─────────────────────────────────────

def _topo_order(tables: dict[str, Table]) -> list[Table]:
    order, state = [], {}

    def visit(k: str):
        if state.get(k) == 2:
            return
        if state.get(k) == 1:
            return  # cycle: break it
        state[k] = 1
        for c in tables[k].columns:
            if c.fk:
                ref = norm_ident(c.fk[0])
                if ref in tables and ref != k:
                    visit(ref)
        state[k] = 2
        order.append(tables[k])

    for k in tables:
        visit(k)
    return order


def _match_access_table(tbl: Table, access: dict[str, list[dict]],
                        region: Optional[str] = None) -> Optional[list[dict]]:
    """Exact match of a Postgres table to its Access source table.

    Handles snake_case conversion and an optional ``_<region>`` suffix. No
    fuzzy/prefix matching, so rows can never land in the wrong table.
    Returns ``[]`` for a known-but-empty table, ``None`` if not found.
    """
    key = tbl.key
    candidates = {key}
    if region:
        rk = norm_ident(region)
        if rk and key.endswith(rk):
            candidates.add(key[: -len(rk)])
    for name, rows in access.items():
        if norm_ident(name) in candidates:
            return rows
    return None


def extract_ddl(schema_sql: str) -> str:
    out = []
    for stmt in split_statements(schema_sql):
        kw = _first_keyword(stmt)
        if kw in _DML_KEYWORDS:
            continue
        if _is_seed_comment_only(stmt):
            continue
        out.append(stmt)
    return "\n\n".join(out) + "\n"


def _embedded_dml(schema_sql: str) -> dict[str, list[str]]:
    by_table: dict[str, list[str]] = {}
    for stmt in split_statements(schema_sql):
        if _first_keyword(stmt) not in _DML_KEYWORDS:
            continue
        clean = _strip_comments(stmt)
        m = re.match(rf"(?:INSERT\s+INTO|COPY|UPDATE|DELETE\s+FROM|MERGE\s+INTO)\s+({_QNAME})", clean, re.I)
        by_table.setdefault(norm_ident(re.sub(r"\s+", "", m.group(1))) if m else "", []).append(clean)
    return by_table


def _insert(tbl: Table, cols: list[Column], rows: list[list[Any]]) -> list[str]:
    if not cols or not rows:
        return []
    overriding = " OVERRIDING SYSTEM VALUE" if any(c.always for c in cols) else ""
    col_list = ", ".join(f'"{c.name}"' if not re.fullmatch(r"[a-z_][a-z0-9_]*", c.name) else c.name for c in cols)
    lines_out: list[str] = []
    batch = 1000
    for start in range(0, len(rows), batch):
        chunk = rows[start:start + batch]
        vals = [f"    ({', '.join(sql_literal(v, c) for v, c in zip(r, cols))})" for r in chunk]
        lines_out.append(f"INSERT INTO {tbl.name} ({col_list}){overriding} VALUES\n"
                         + ",\n".join(vals) + ";")
    return lines_out


def generate_data_sql(schema_sql: str, access_data: Optional[dict[str, list[dict]]] = None,
                      sample_rows: int = 5) -> str:
    tables = parse_schema(schema_sql)
    embedded = _embedded_dml(schema_sql)
    access_data = access_data or {}
    fk_pool: dict[str, list[Any]] = {}
    out: list[str] = [
        "-- data.sql : generated deterministically from schema.sql (no LLM)",
        f"-- Generated at {_dt.datetime.now().isoformat(timespec='seconds')}",
        "BEGIN;", "",
    ]
    for stmt in split_statements(schema_sql):
        if _first_keyword(stmt) == "SET":
            out.append(_strip_comments(stmt))
    out.append("")
    stats = {"embedded": 0, "access": 0, "synthetic": 0, "empty": 0, "missing": 0}
    region_m = re.search(r"^--\s*Region:\s*(\S+)", schema_sql, re.M)
    region = region_m.group(1) if region_m else None
    total_rows = 0

    for tbl in _topo_order(tables):
        pk_cols = [c for c in tbl.columns if c.pk] or [c for c in tbl.columns if c.unique]
        rows_values: list[list[Any]] = []
        cols: list[Column] = []
        source = ""
        if embedded.get(tbl.key):
            out.append(f"-- {tbl.name}: seed data from schema.sql")
            out.extend(s.rstrip(";") + ";" for s in embedded.pop(tbl.key))
            stats["embedded"] += 1
            source = "embedded"
        else:
            access_rows = _match_access_table(tbl, access_data, region)
            if access_rows:
                mapped = {}
                for k in access_rows[0].keys():
                    c = tbl.col(k)
                    if c is None:
                        try:
                            from ...naming import to_snake
                            c = tbl.col(to_snake(k))
                        except Exception:
                            c = None
                    if c and not c.computed and all(c is not x for x in mapped.values()):
                        mapped[k] = c
                cols = list(mapped.values())
                keys = list(mapped.keys())
                rows_values = [[r.get(k) for k in keys] for r in access_rows]
                source = "access"
            # Real migration: when Access data is available NEVER invent rows.
            # Synthetic rows are only used when no extraction data exists at all.
            if not rows_values and sample_rows > 0 and not access_data:
                cols = [c for c in tbl.columns
                        if not (c.identity and not c.pk) and not c.computed]
                rows_values = [[_synthetic_value(c, tbl, i, fk_pool) for c in cols]
                               for i in range(1, sample_rows + 1)]
                source = "synthetic"
            if rows_values:
                out.append(f"-- {tbl.name}: {len(rows_values)} row(s) from "
                           f"{'MS Access database (cached)' if source == 'access' else 'type-driven synthetic generator'}")
                out.extend(_insert(tbl, cols, rows_values))
                stats[source] += 1
                if source == "access":
                    total_rows += len(rows_values)
            elif access_rows is not None:
                out.append(f"-- {tbl.name}: 0 rows in MS Access source (empty table)")
                stats["empty"] += 1
            else:
                out.append(f"-- WARNING {tbl.name}: no matching MS Access data found")
                stats["missing"] += 1
        # Record PK values so dependent tables can reference them.
        for pc in pk_cols:
            vals: list[Any] = []
            idx = next((j for j, c in enumerate(cols) if c is pc), -1)
            if rows_values and idx >= 0:
                vals = [r[idx] for r in rows_values if r[idx] is not None]
            if not vals and pc.base_type in _INT_TYPES:
                vals = list(range(1, max(sample_rows, 1) + 1))
            fk_pool[tbl.key + "." + norm_ident(pc.name)] = vals
            fk_pool.setdefault(tbl.key + ".", vals)
        # Re-sync sequences / identity columns.
        for c in tbl.columns:
            if c.identity and (source == "embedded" or any(c is x for x in cols)):
                qual = tbl.name.replace("'", "''")
                out.append(
                    f"SELECT setval(pg_get_serial_sequence('{qual}', '{c.name}'), "
                    f"COALESCE((SELECT MAX({c.name if re.fullmatch(r'[a-z_][a-z0-9_]*', c.name) else chr(34) + c.name + chr(34)}) FROM {tbl.name}), 0) + 1, false);"
                )
        out.append("")

    leftovers = [s for k, v in embedded.items() for s in v]
    if leftovers:
        out.append("-- Additional data statements from schema.sql")
        out.extend(s.rstrip(";") + ";" for s in leftovers)
        out.append("")
    out.append("COMMIT;")
    out.insert(2, f"-- Tables: {len(tables)} | from schema.sql: {stats['embedded']} | "
                  f"from MS Access: {stats['access']} ({total_rows} rows) | empty: {stats['empty']} | "
                  f"missing data: {stats['missing']} | synthetic: {stats['synthetic']}")
    return "\n".join(out) + "\n"


def generate_schema_sql(schema_sql: str) -> str:
    tables = parse_schema(schema_sql)
    header = (
        "-- schema.sql : DDL only, generated deterministically from schema.sql (no LLM)\n"
        f"-- Tables: {len(tables)}\n"
        f"-- Generated at {_dt.datetime.now().isoformat(timespec='seconds')}\n\n"
    )
    return header + extract_ddl(schema_sql)


def build_sql_files(schema_path: Path, extraction_path: Optional[Path] = None,
                    sample_rows: int = 5) -> dict[str, str]:
    """Return {'schema.sql': ..., 'data.sql': ...}, cached by file mtimes."""
    schema_path = Path(schema_path)
    ext_m = Path(extraction_path).stat().st_mtime if extraction_path and Path(extraction_path).exists() else 0
    key = (str(schema_path.resolve()), schema_path.stat().st_mtime, str(extraction_path), ext_m, sample_rows)
    with _CACHE_LOCK:
        if key in _RESULT_CACHE:
            return _RESULT_CACHE[key]
    raw = schema_path.read_text(encoding="utf-8", errors="replace")
    import os
    if os.environ.get("CONVERTER_GENERATE_DATA_SQL", "0") == "1":
        data_sql = generate_data_sql(raw, load_access_table_data(extraction_path), sample_rows)
    else:
        # Schema-only migration: no INSERT / COPY / data-load statements.
        data_sql = ("-- data.sql : data loading is disabled (schema-only migration).\n"
                    "-- Set CONVERTER_GENERATE_DATA_SQL=1 to generate INSERT statements.\n")
    result = {
        "schema.sql": generate_schema_sql(raw),
        "data.sql": data_sql,
    }
    with _CACHE_LOCK:
        _RESULT_CACHE[key] = result
    return result
