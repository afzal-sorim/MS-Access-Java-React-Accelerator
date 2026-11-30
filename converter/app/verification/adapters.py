"""Database adapters for the verification engine.

The common engine never contains dialect-specific SQL.  Everything that
depends on the target database (creating an isolated database, catalog
introspection, error classification, identifier quoting) lives behind
``DatabaseAdapter``.  Adapters are looked up by the dialect detected from the
generated schema script, so SQL Server / Oracle / MySQL adapters can be
plugged in with ``register_adapter`` without touching the engine.

If no usable adapter exists for the detected dialect the engine reports the
affected tests as BLOCKED with the reason - it never fabricates a result.
"""
from __future__ import annotations

import re
import shutil
import tempfile
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

# Normalised error classes returned by DatabaseAdapter.classify_error
ERR_NOT_NULL = "not_null"
ERR_UNIQUE = "unique"
ERR_FOREIGN_KEY = "foreign_key"
ERR_CHECK = "check"
ERR_DATA = "data"          # type / length / range problem in the supplied data
ERR_OTHER = "other"

# Normalised column type classes used by the dynamic value generator
T_INT, T_NUM, T_BOOL, T_STR, T_DATE, T_TIME, T_UUID, T_BIN, T_UNKNOWN = (
    "int", "number", "bool", "string", "datetime", "time", "uuid", "binary", "unknown")


@dataclass
class ColumnMeta:
    name: str
    type_class: str
    native_type: str
    nullable: bool
    default: Optional[str]
    max_length: Optional[int] = None
    generated: bool = False          # identity / serial / generated column
    int_max: Optional[int] = None
    precision: Optional[int] = None  # numeric precision / scale (None = unbounded)
    scale: Optional[int] = None


@dataclass
class ConstraintMeta:
    kind: str                        # pk | unique | fk | check
    name: str
    columns: list[str]
    ref_table: Optional[str] = None
    ref_columns: list[str] = field(default_factory=list)
    definition: str = ""


@dataclass
class TableMeta:
    name: str
    columns: list[ColumnMeta] = field(default_factory=list)
    constraints: list[ConstraintMeta] = field(default_factory=list)

    def column(self, name: str) -> Optional[ColumnMeta]:
        return next((c for c in self.columns if c.name == name), None)

    @property
    def pk(self) -> list[str]:
        return next((c.columns for c in self.constraints if c.kind == "pk"), [])


@dataclass
class SchemaMeta:
    tables: dict[str, TableMeta] = field(default_factory=dict)
    views: list[str] = field(default_factory=list)


class AdapterUnavailable(RuntimeError):
    """Raised when an adapter cannot run here (missing driver/server)."""


@dataclass
class ScriptResult:
    """Outcome of applying a schema script statement by statement."""
    total: int = 0
    applied: int = 0
    errors: list[dict] = field(default_factory=list)   # {line, error, statement}

    @property
    def failed(self) -> int:
        return len(self.errors)


class DatabaseAdapter(ABC):
    dialect: str = "generic"
    framework: str = "database"

    # -- detection / availability ---------------------------------------
    @classmethod
    @abstractmethod
    def matches(cls, schema_sql: str) -> bool: ...

    @classmethod
    def availability(cls) -> tuple[bool, str]:
        return True, ""

    # -- lifecycle ---------------------------------------------------------
    @abstractmethod
    def open(self) -> None: ...

    @abstractmethod
    def close(self) -> None: ...

    @abstractmethod
    def execute_script(self, sql: str) -> "ScriptResult": ...

    @abstractmethod
    def introspect(self) -> SchemaMeta: ...

    # -- statements --------------------------------------------------------
    @abstractmethod
    def quote(self, ident: str) -> str: ...

    @abstractmethod
    def begin(self) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...

    @abstractmethod
    def savepoint(self) -> str: ...

    @abstractmethod
    def rollback_to(self, sp: str) -> None: ...

    @abstractmethod
    def release(self, sp: str) -> None: ...

    @abstractmethod
    def run(self, sql: str, params: Optional[list] = None) -> list[tuple]:
        """Execute one statement; return fetched rows ([] if none)."""

    @abstractmethod
    def rowcount(self) -> int: ...

    @abstractmethod
    def classify_error(self, exc: Exception) -> str: ...

    @abstractmethod
    def describe_error(self, exc: Exception) -> str: ...

    @abstractmethod
    def evaluate(self, expr: str) -> Any:
        """Evaluate a scalar SQL expression on the target engine."""

    def table_ref(self, name: str) -> str:
        return self.quote(name)

    placeholder = "%s"

    @abstractmethod
    def insert(self, table: str, values: dict[str, Any]) -> dict[str, Any]:
        """Insert one row and return the stored row (all columns) as a dict."""

    def select_rows(self, table: str, columns: list[str], where: dict[str, Any]) -> list[dict[str, Any]]:
        cond = " and ".join(f"{self.quote(k)} = {self.placeholder}" for k in where) or "1=1"
        cols = ", ".join(self.quote(c) for c in columns)
        rows = self.run(f"select {cols} from {self.table_ref(table)} where {cond}", list(where.values()))
        return [dict(zip(columns, r)) for r in rows]

    def update_rows(self, table: str, values: dict[str, Any], where: dict[str, Any]) -> int:
        sets = ", ".join(f"{self.quote(k)} = {self.placeholder}" for k in values)
        cond = " and ".join(f"{self.quote(k)} = {self.placeholder}" for k in where)
        self.run(f"update {self.table_ref(table)} set {sets} where {cond}", list(values.values()) + list(where.values()))
        return self.rowcount()

    def delete_rows(self, table: str, where: dict[str, Any]) -> int:
        cond = " and ".join(f"{self.quote(k)} = {self.placeholder}" for k in where)
        self.run(f"delete from {self.table_ref(table)} where {cond}", list(where.values()))
        return self.rowcount()


# --------------------------------------------------------------------------
# PostgreSQL
# --------------------------------------------------------------------------

_PG_INT_MAX = {"int2": 32000, "int4": 2_000_000_000, "int8": 9_000_000_000_000_000_000}
_PG_CLASS = {
    "int2": T_INT, "int4": T_INT, "int8": T_INT,
    "numeric": T_NUM, "float4": T_NUM, "float8": T_NUM, "money": T_NUM,
    "bool": T_BOOL,
    "varchar": T_STR, "text": T_STR, "bpchar": T_STR, "citext": T_STR, "name": T_STR,
    "timestamp": T_DATE, "timestamptz": T_DATE, "date": T_DATE,
    "time": T_TIME, "timetz": T_TIME,
    "uuid": T_UUID, "bytea": T_BIN,
}


class PostgresAdapter(DatabaseAdapter):
    """PostgreSQL via psycopg2.

    Uses an ephemeral embedded server (``pgserver``) unless the environment
    variable ``VERIFY_PG_ADMIN_URL`` points at a server on which throw-away
    databases may be created.  Verification always runs in a freshly created
    database that is dropped afterwards - never against an existing one.
    """
    dialect = "postgresql"
    framework = "PostgreSQL 16 + psycopg2 (isolated ephemeral database)"

    def __init__(self) -> None:
        self._srv = None
        self._tmpdir: Optional[str] = None
        self._admin_uri: Optional[str] = None
        self._db_name = f"verify_{uuid.uuid4().hex[:12]}"
        self._conn = None
        self._cur = None
        self._sp = 0
        self.server_version = ""

    @classmethod
    def matches(cls, schema_sql: str) -> bool:
        head = schema_sql[:400].lower()
        if "postgres" in head:
            return True
        low = schema_sql.lower()
        return any(t in low for t in ("bigserial", "set search_path", "double precision", "::"))

    @classmethod
    def availability(cls) -> tuple[bool, str]:
        try:
            import psycopg2  # noqa: F401
        except ImportError:
            return False, "psycopg2 is not installed (pip install psycopg2-binary)"
        import os
        if os.environ.get("VERIFY_PG_ADMIN_URL"):
            return True, ""
        try:
            import pgserver  # noqa: F401
        except ImportError:
            return False, ("no PostgreSQL server available: install 'pgserver' for an embedded "
                           "test server or set VERIFY_PG_ADMIN_URL")
        return True, ""

    def open(self) -> None:
        import os
        import psycopg2
        ok, why = self.availability()
        if not ok:
            raise AdapterUnavailable(why)
        admin = os.environ.get("VERIFY_PG_ADMIN_URL")
        if not admin:
            import pgserver
            # A reusable throw-away *cluster* (initdb is slow); every run still gets
            # its own freshly created database that is dropped afterwards.
            self._tmpdir = os.path.join(tempfile.gettempdir(), "access2java_verify_pg")
            self._srv = pgserver.get_server(self._tmpdir)
            admin = self._srv.get_uri()
        self._admin_uri = admin
        try:
            c = psycopg2.connect(admin)
            c.autocommit = True
            cur = c.cursor()
            cur.execute("select version()")
            self.server_version = cur.fetchone()[0].split(",")[0]
            cur.execute(f'create database "{self._db_name}"')
            c.close()
        except Exception as exc:  # noqa: BLE001
            raise AdapterUnavailable(f"cannot create isolated test database: {exc}") from exc
        base, _, _tail = admin.rpartition("/")
        self._conn = psycopg2.connect(f"{base}/{self._db_name}")
        self._conn.autocommit = True
        self._cur = self._conn.cursor()

    def close(self) -> None:
        import psycopg2
        try:
            if self._conn:
                self._conn.close()
            if self._admin_uri:
                c = psycopg2.connect(self._admin_uri)
                c.autocommit = True
                c.cursor().execute(f'drop database if exists "{self._db_name}" with (force)')
                c.close()
        except Exception:  # noqa: BLE001
            pass
        finally:
            self._conn = None
            if self._srv is not None:
                try:
                    self._srv.cleanup()
                except Exception:  # noqa: BLE001
                    pass

    def connection_info(self) -> tuple[Optional[dict], str]:
        """TCP connection details of the isolated database (for a managed backend), or (None, reason)."""
        from urllib.parse import parse_qs, urlparse
        if not self._admin_uri:
            return None, "database is not open"
        u = urlparse(self._admin_uri)
        host = (parse_qs(u.query).get("host") or [u.hostname or ""])[0]
        if not host or host.startswith("/") or "\\" in host or (len(host) > 1 and host[1] == ":"):
            return None, "the embedded PostgreSQL server is reachable only through a local socket (no TCP host/port)"
        return {"host": host, "port": u.port or 5432, "user": u.username or "postgres",
                "password": u.password or "", "dbname": self._db_name}, ""

    def execute_script(self, sql: str) -> "ScriptResult":
        """Apply the schema one statement at a time (see ``sqlscript``).

        A single bad statement no longer blocks the whole job: every failure is
        recorded with its line number and the dialect's own error text, and the
        statements that do apply are kept.  The engine decides what a failure
        means (only tests depending on the missing object become BLOCKED).
        """
        from .sqlscript import split_statements
        res = ScriptResult()
        for line, stmt in split_statements(sql):
            res.total += 1
            try:
                self._cur.execute(stmt)
                res.applied += 1
            except Exception as exc:  # noqa: BLE001
                res.errors.append({"line": line, "error": self.describe_error(exc),
                                   "statement": " ".join(stmt.split())[:240]})
        return res

    def database_target(self) -> dict:
        """How another process (the generated backend) can reach the isolated database."""
        base, _, _ = (self._admin_uri or "").rpartition("/")
        return {"dialect": self.dialect, "uri": f"{base}/{self._db_name}", "database": self._db_name}

    # -- transactions ---------------------------------------------------------
    def begin(self) -> None:
        self._cur.execute("begin")

    def rollback(self) -> None:
        self._cur.execute("rollback")

    def savepoint(self) -> str:
        self._sp += 1
        name = f"sp_{self._sp}"
        self._cur.execute(f"savepoint {name}")
        return name

    def rollback_to(self, sp: str) -> None:
        self._cur.execute(f"rollback to savepoint {sp}")

    def release(self, sp: str) -> None:
        self._cur.execute(f"release savepoint {sp}")

    # -- statements -------------------------------------------------------------
    def quote(self, ident: str) -> str:
        return '"' + ident.replace('"', '""') + '"'

    def run(self, sql: str, params: Optional[list] = None) -> list[tuple]:
        self._cur.execute(sql, params)
        if self._cur.description is None:
            return []
        return self._cur.fetchall()

    def rowcount(self) -> int:
        return self._cur.rowcount

    def evaluate(self, expr: str) -> Any:
        return self.run(f"select {expr}")[0][0]

    def insert(self, table: str, values: dict[str, Any]) -> dict[str, Any]:
        t = self.table_ref(table)
        if values:
            cols = ", ".join(self.quote(c) for c in values)
            ph = ", ".join([self.placeholder] * len(values))
            rows = self.run(f"insert into {t} ({cols}) values ({ph}) returning *", list(values.values()))
        else:
            rows = self.run(f"insert into {t} default values returning *")
        names = [d[0] for d in self._cur.description]
        return dict(zip(names, rows[0]))

    def classify_error(self, exc: Exception) -> str:
        code = getattr(exc, "pgcode", None) or ""
        return {"23502": ERR_NOT_NULL, "23505": ERR_UNIQUE, "23503": ERR_FOREIGN_KEY,
                "23514": ERR_CHECK}.get(code, ERR_DATA if code.startswith(("22", "42804")) else ERR_OTHER)

    def describe_error(self, exc: Exception) -> str:
        code = getattr(exc, "pgcode", None)
        return f"[{code}] {str(exc).strip().splitlines()[0]}" if code else str(exc).strip().splitlines()[0]

    # -- introspection ------------------------------------------------------------
    def introspect(self) -> SchemaMeta:
        meta = SchemaMeta()
        for (t,) in self.run(
                "select table_name from information_schema.tables "
                "where table_schema='public' and table_type='BASE TABLE' order by 1"):
            meta.tables[t] = TableMeta(t)
        for (t, col, udt, nullable, dflt, maxlen, ident, gen, nprec, nscale) in self.run(
                "select table_name, column_name, udt_name, is_nullable, column_default, "
                "character_maximum_length, is_identity, is_generated, numeric_precision, numeric_scale "
                "from information_schema.columns where table_schema='public' order by table_name, ordinal_position"):
            if t not in meta.tables:
                continue
            tc = _PG_CLASS.get(udt, T_UNKNOWN)
            meta.tables[t].columns.append(ColumnMeta(
                name=col, type_class=tc, native_type=udt, nullable=(nullable == "YES"),
                default=dflt, max_length=maxlen,
                generated=(ident == "YES" or gen == "ALWAYS"
                           or (dflt is not None and str(dflt).lower().startswith("nextval("))),
                int_max=_PG_INT_MAX.get(udt),
                precision=nprec if udt == "numeric" else None,
                scale=nscale if udt == "numeric" else None))
        rows = self.run("""
            select cl.relname, con.contype::text, con.conname,
              (select array_agg(a.attname::text order by k.ord)
                 from unnest(con.conkey) with ordinality k(attnum, ord)
                 join pg_attribute a on a.attrelid = con.conrelid and a.attnum = k.attnum),
              fcl.relname,
              (select array_agg(a.attname::text order by k.ord)
                 from unnest(con.confkey) with ordinality k(attnum, ord)
                 join pg_attribute a on a.attrelid = con.confrelid and a.attnum = k.attnum),
              pg_get_constraintdef(con.oid)
            from pg_constraint con
            join pg_class cl on cl.oid = con.conrelid
            join pg_namespace n on n.oid = cl.relnamespace
            left join pg_class fcl on fcl.oid = con.confrelid
            where n.nspname = 'public' and con.contype in ('p','u','f','c')
            order by cl.relname, con.conname""")
        kind_map = {"p": "pk", "u": "unique", "f": "fk", "c": "check"}
        for t, ct, name, cols, ref_t, ref_cols, definition in rows:
            if t in meta.tables:
                meta.tables[t].constraints.append(ConstraintMeta(
                    kind=kind_map[ct], name=name, columns=list(cols or []),
                    ref_table=ref_t, ref_columns=list(ref_cols or []), definition=definition or ""))
        meta.views = [v for (v,) in self.run(
            "select table_name from information_schema.views where table_schema='public' order by 1")]
        return meta


# --------------------------------------------------------------------------
# Dialects without an installed adapter -> honest BLOCKED, never a fake pass
# --------------------------------------------------------------------------

class _MissingAdapter(DatabaseAdapter):
    needs = ""

    @classmethod
    def availability(cls) -> tuple[bool, str]:
        return False, (f"no verification adapter for {cls.dialect} is installed ({cls.needs}); "
                       "register one with converter.app.verification.adapters.register_adapter")

    def _no(self, *a, **k):  # pragma: no cover - never reached (availability gate)
        raise AdapterUnavailable(self.availability()[1])

    open = close = execute_script = introspect = quote = begin = rollback = savepoint = _no
    rollback_to = release = run = rowcount = classify_error = describe_error = evaluate = _no


class SqlServerAdapter(_MissingAdapter):
    dialect, needs = "sqlserver", "needs pyodbc and a SQL Server instance"

    @classmethod
    def matches(cls, s: str) -> bool:
        low = s.lower()
        return "sql server" in low[:400] or "nvarchar" in low or "identity(" in low


class OracleAdapter(_MissingAdapter):
    dialect, needs = "oracle", "needs oracledb and an Oracle instance"

    @classmethod
    def matches(cls, s: str) -> bool:
        low = s.lower()
        return "oracle" in low[:400] or "varchar2" in low


class MySqlAdapter(_MissingAdapter):
    dialect, needs = "mysql", "needs a MySQL driver and server"

    @classmethod
    def matches(cls, s: str) -> bool:
        low = s.lower()
        return "mysql" in low[:400] or "auto_increment" in low or bool(re.search(r"`\w+`", s))


# Order matters: specific dialects first, PostgreSQL last (it is the default).
_ADAPTERS: list[type[DatabaseAdapter]] = [SqlServerAdapter, OracleAdapter, MySqlAdapter, PostgresAdapter]


def register_adapter(adapter: type[DatabaseAdapter], first: bool = True) -> None:
    _ADAPTERS.insert(0, adapter) if first else _ADAPTERS.append(adapter)


def detect_adapter(schema_sql: str) -> Optional[type[DatabaseAdapter]]:
    """Adapter class for the dialect of *schema_sql* (None if nothing matches)."""
    head = schema_sql[:400].lower()
    for a in _ADAPTERS:                       # explicit header wins
        if a.dialect in head.replace(" ", ""):
            return a
    for a in _ADAPTERS:
        if a.matches(schema_sql):
            return a
    return None
