"""Real test execution against an isolated database.

Interprets the test plans produced by ``inventory.discover``.  Every result is
the outcome of statements actually executed on the target database through a
``DatabaseAdapter``; an unexpected exception can only ever become BLOCKED -
never PASS.  All data changes happen inside a transaction that is rolled back,
and the whole database is dropped by the adapter afterwards.
"""
from __future__ import annotations

import re
import time
import uuid
from datetime import date, datetime, time as dtime, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable, Optional

from .adapters import (DatabaseAdapter, ERR_CHECK, ERR_FOREIGN_KEY, ERR_NOT_NULL, ERR_UNIQUE, ColumnMeta,
                       SchemaMeta, TableMeta, T_BIN, T_BOOL, T_DATE, T_INT, T_NUM, T_STR, T_TIME, T_UNKNOWN, T_UUID)
from .inventory import find_target_table
from .models import BLOCKED, FAIL, NEEDS_REVIEW, NOT_TESTED, PASS, Functionality, TestResult
from .util import norm

NOT_APPLICABLE = "N/A"          # internal: the check does not apply -> dropped from the plan
OMIT = object()                  # override marker: leave the column out of the INSERT

_DB_OPS = {"crud_insert", "crud_select", "crud_update", "crud_delete", "pk_duplicate", "required_null",
           "unique_duplicate", "default_omitted", "rule_boundary", "map_columns", "map_types", "map_pk",
           "fk_exists", "fk_orphan", "fk_valid", "view_select"}


class Blocked(Exception):
    """The test cannot proceed (environment, dependency or unusable test data)."""


# Access type -> acceptable target type classes
_SRC_CLASS: dict[str, set[str]] = {
    "short text": {T_STR}, "text": {T_STR}, "long text": {T_STR}, "memo": {T_STR}, "hyperlink": {T_STR},
    "byte": {T_INT}, "integer": {T_INT}, "long integer": {T_INT}, "autonumber": {T_INT},
    "single": {T_NUM}, "double": {T_NUM}, "currency": {T_NUM}, "decimal": {T_NUM}, "number": {T_INT, T_NUM},
    "yes/no": {T_BOOL}, "date/time": {T_DATE}, "date": {T_DATE, T_DATE},
    "replication id": {T_UUID, T_STR}, "guid": {T_UUID, T_STR}, "ole object": {T_BIN, T_STR},
}


def _nv(v: Any) -> Any:
    """Normalise a value for expected/actual comparison."""
    if v is None or isinstance(v, (bool, int)):
        return v
    if isinstance(v, (float, Decimal)):
        return round(float(v), 6)
    if isinstance(v, (datetime, date, dtime)):
        return v.isoformat()
    if isinstance(v, (bytes, memoryview, bytearray)):
        return bytes(v).hex()
    return str(v)


def _fmt(d: dict) -> str:
    return "{" + ", ".join(f"{k}={_nv(v)!r}" for k, v in d.items()) + "}"


class DbExecutor:
    def __init__(self, adapter: Optional[DatabaseAdapter], meta: Optional[SchemaMeta], ir: dict,
                 log: list[str], db_blocker: str = "",
                 script_errors: Optional[list[dict]] = None, api=None) -> None:
        self.api = api                      # http_exec.RouteRunner when a backend is reachable
        self.a, self.meta, self.ir = adapter, meta, ir
        self.log = log
        self.db_blocker = db_blocker
        self.script_errors = script_errors or []
        self.ir_tables = {norm(t.get("name")): t for t in ir.get("tables", []) or []}
        self._n = 0
        self.ev: list[str] = []
        self.framework = adapter.framework if adapter else "environment-check"

    # ------------------------------------------------------------------ utils
    def _idx(self) -> int:
        self._n += 1
        return self._n

    def _sql(self, sql: str, params: Optional[list] = None) -> list[tuple]:
        line = f"{sql}  -- params={[_nv(p) for p in params] if params else []}"
        self.ev.append(line)
        self.log.append(line)
        return self.a.run(sql, params)

    def _tbl(self, name: str) -> Optional[TableMeta]:
        return find_target_table(self.meta, name)

    @staticmethod
    def _col(tm: TableMeta, name: str) -> Optional[ColumnMeta]:
        key = norm(name)
        return next((c for c in tm.columns if norm(c.name) == key), None)

    def value(self, col: ColumnMeta) -> Any:
        i = self._idx()
        tc = col.type_class
        if tc == T_INT:
            v = 1000 + i
            if col.int_max and v > col.int_max:
                v = i % col.int_max
            return v
        if tc == T_NUM:
            base = 100 + i
            if col.precision is not None and col.scale is not None:
                room = 10 ** max(col.precision - col.scale, 1) - 1
                base = base % room + 1
            if col.native_type == "numeric":
                sc = col.scale
                if sc == 0:
                    return Decimal(base)
                return Decimal(f"{base}.5") if sc == 1 else Decimal(f"{base}.25")
            return float(base) + 0.25
        if tc == T_BOOL:
            return i % 2 == 0
        if tc == T_STR:
            n = min(col.max_length or 10, 10)
            plain = "v" + str(i)
            if len(plain) <= n:
                return plain
            # too short for the readable form: a fixed-width base-36 code keeps every index distinct
            # (truncating would repeat values and break UNIQUE / key columns)
            digits, code, k = "0123456789abcdefghijklmnopqrstuvwxyz", "", i % (36 ** n)
            for _ in range(n):
                code, k = digits[k % 36] + code, k // 36
            return code
        if tc == T_DATE:
            if col.native_type == "date":
                return date(2020, 1, 1) + timedelta(days=i)
            return datetime(2020, 1, 1, 12, 0, 0) + timedelta(days=i)
        if tc == T_TIME:
            return dtime(i % 24, 0, 0)
        if tc == T_UUID:
            return uuid.UUID(int=1000 + i)
        if tc == T_BIN:
            return bytes([i % 256, 1, 2, 3])
        raise Blocked(f"cannot generate test data for column type '{col.native_type}'")

    def missing_value(self, col: ColumnMeta) -> Any:
        """A value that cannot exist in the referenced parent table."""
        tc = col.type_class
        if tc == T_INT:
            return col.int_max or 2_000_000_000
        if tc == T_NUM:
            return Decimal("99999") if col.native_type == "numeric" else 99999.5
        if tc == T_STR:
            return "zz_missing"[: col.max_length or 10]
        if tc == T_UUID:
            return uuid.UUID(int=2 ** 100 + 7)
        if tc == T_DATE:
            return date(1900, 1, 2) if col.native_type == "date" else datetime(1900, 1, 2)
        raise Blocked(f"cannot build a non-existent reference value for type '{col.native_type}'")

    # ------------------------------------------------------------------ rows
    def build_row(self, tm: TableMeta, overrides: Optional[dict] = None, stack: tuple = ()) -> dict[str, Any]:
        overrides = overrides or {}
        fk_by_col: dict[str, tuple] = {}
        for con in tm.constraints:
            if con.kind == "fk":
                for c, rc in zip(con.columns, con.ref_columns):
                    fk_by_col[c] = (con, rc)
        values: dict[str, Any] = {}
        parents: dict[str, dict] = {}
        for col in tm.columns:
            if col.name in overrides:
                if overrides[col.name] is not OMIT:
                    values[col.name] = overrides[col.name]
                continue
            if col.name in fk_by_col:
                con, rc = fk_by_col[col.name]
                ptm = self.meta.tables.get(con.ref_table) if self.meta else None
                if ptm is None or ptm.name == tm.name or ptm.name in stack:
                    if col.nullable:
                        continue
                    raise Blocked(f"non-nullable foreign key {tm.name}.{col.name} -> {con.ref_table} "
                                  "is circular; cannot build a valid parent row")
                if con.name not in parents:
                    parents[con.name] = self.insert_row(ptm, stack=stack + (tm.name,))
                values[col.name] = parents[con.name][rc]
                continue
            if col.generated:
                continue
            try:
                values[col.name] = self.value(col)
            except Blocked:
                if col.nullable or col.default is not None:
                    continue
                raise
        return values

    def insert_row(self, tm: TableMeta, overrides: Optional[dict] = None, stack: tuple = ()) -> dict[str, Any]:
        values = self.build_row(tm, overrides, stack)
        self.ev.append(f"INSERT INTO {tm.name} {_fmt(values)}")
        self.log.append(self.ev[-1])
        return self.a.insert(tm.name, values)

    def attempt(self, tm: TableMeta, values: dict[str, Any]) -> tuple[bool, str, str, Optional[dict]]:
        """Try an INSERT that may be rejected: (accepted, error_class, error_text, row)."""
        sp = self.a.savepoint()
        self.ev.append(f"ATTEMPT INSERT INTO {tm.name} {_fmt(values)}")
        self.log.append(self.ev[-1])
        try:
            row = self.a.insert(tm.name, values)
            self.a.release(sp)
            return True, "", "", row
        except Exception as exc:  # noqa: BLE001
            self.a.rollback_to(sp)
            self.a.release(sp)
            cls, txt = self.a.classify_error(exc), self.a.describe_error(exc)
            self.ev.append(f"  -> rejected: {txt}")
            self.log.append(self.ev[-1])
            return False, cls, txt, None

    def _where(self, tm: TableMeta, row: dict[str, Any]) -> dict[str, Any]:
        if tm.pk:
            return {c: row[c] for c in tm.pk}
        keyable = {T_INT, T_STR, T_BOOL, T_UUID, T_DATE, T_TIME}
        return {c.name: row[c.name] for c in tm.columns if c.type_class in keyable and row.get(c.name) is not None}

    # ------------------------------------------------------------------ driver
    def run_functionality(self, func: Functionality) -> None:
        results: list[TestResult] = []
        ctx: dict[str, Any] = {}
        uses_db = any(s["op"] in _DB_OPS for s in func.plan)
        in_tx = False
        if uses_db and self.a:
            try:
                self.a.begin()
                in_tx = True
            except Exception as exc:  # noqa: BLE001
                self.db_blocker = f"cannot open a transaction: {exc}"
        try:
            for sp in func.plan:
                op, params = sp["op"], sp["params"]
                t0 = time.perf_counter()
                self.ev = []
                handler: Optional[Callable] = getattr(self, f"_op_{op}", None)
                try:
                    if handler is None:
                        raise Blocked(f"no executor for test operation '{op}'")
                    if op in _DB_OPS and (not self.a or not self.meta):
                        raise Blocked(self.db_blocker or "database is not available")
                    savepoint = self.a.savepoint() if (op in _DB_OPS and self.a) else None
                    try:
                        status, expected, actual, err = handler(params, ctx)
                        if savepoint:
                            self.a.release(savepoint)
                    except Exception:
                        if savepoint:
                            self.a.rollback_to(savepoint)
                            self.a.release(savepoint)
                        raise
                except Blocked as b:
                    status, expected, actual, err = BLOCKED, sp["description"], "", str(b)
                except Exception as exc:  # noqa: BLE001
                    detail = self.a.describe_error(exc) if self.a else str(exc)
                    status, expected, actual = BLOCKED, sp["description"], ""
                    err = f"test could not be executed: {type(exc).__name__}: {detail}"
                if status == NOT_APPLICABLE:
                    func.notes.append(f"{sp['case']}: not applicable - {err}")
                    continue
                results.append(TestResult(
                    test_id=f"{func.id}::{sp['case']}", functionality_id=func.id,
                    description=sp["description"], expected=str(expected), actual=str(actual),
                    status=status, framework=(self.framework if op in _DB_OPS else
                                         "HTTP/JSON (urllib) against the running backend" if op == "backend_call"
                                         else "environment-check"),
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                    error=err or None, evidence="\n".join(self.ev)[:4000]))
        finally:
            if in_tx:
                try:
                    self.a.rollback()
                except Exception:  # noqa: BLE001
                    pass
        # de-duplicate by test id (a plan can never inflate coverage)
        uniq: dict[str, TestResult] = {}
        for r in results:
            uniq.setdefault(r.test_id, r)
        func.tests = list(uniq.values())

    # ------------------------------------------------------------------ CRUD
    def _create_failure(self, name: str) -> str:
        """The schema statement that failed while creating *name* ('' when none did)."""
        key = norm(name)
        for e in self.script_errors:
            head = re.match(r"\s*create\s+(?:unlogged\s+|temporary\s+)?table\s+(?:if\s+not\s+exists\s+)?"
                            r"((?:\"[^\"]+\"|\w+)(?:\.(?:\"[^\"]+\"|\w+))?)", e["statement"], re.I)
            if head and norm(head.group(1).split(".")[-1].strip('"')) == key:
                return f"schema.sql line {e['line']}: {e['error']}"
        return ""

    def _need_table(self, name: str) -> TableMeta:
        tm = self._tbl(name)
        if tm is None:
            why = self._create_failure(name)
            if why:
                raise Blocked(f"table '{name}' could not be created by the generated schema ({why})")
            raise Blocked(f"table '{name}' does not exist in the generated schema (nothing to test)")
        return tm

    def _op_crud_insert(self, p, ctx):
        tm = self._tbl(p["table"])
        if tm is None:
            why = self._create_failure(p["table"])
            if why:
                raise Blocked(f"table '{p['table']}' could not be created by the generated schema ({why})")
            return NOT_TESTED, "row inserted", "", f"target table for '{p['table']}' was not generated"
        values = self.build_row(tm)
        self.ev.append(f"INSERT INTO {tm.name} {_fmt(values)}")
        self.log.append(self.ev[-1])
        try:
            row = self.a.insert(tm.name, values)
        except Exception as exc:  # noqa: BLE001
            raise Blocked("generated test row was rejected by the target table: "
                          + self.a.describe_error(exc)) from exc
        ctx.update(tm=tm, values=values, row=row)
        return PASS, "1 row inserted", f"1 row inserted; stored {_fmt({k: row[k] for k in list(row)[:6]})}", None

    def _need_row(self, ctx):
        if "row" not in ctx:
            raise Blocked("previous step (insert) did not succeed, so this step cannot run")
        return ctx["tm"], ctx["row"]

    def _op_crud_select(self, p, ctx):
        tm, row = self._need_row(ctx)
        where = self._where(tm, row)
        cols = [c for c in ctx["values"]]
        got = self.a.select_rows(tm.name, cols, where)
        self.ev.append(f"SELECT {cols} FROM {tm.name} WHERE {_fmt(where)} -> {len(got)} row(s)")
        self.log.append(self.ev[-1])
        exp = {c: _nv(ctx["values"][c]) for c in cols}
        if len(got) != 1:
            return FAIL, f"1 row equal to {exp}", f"{len(got)} row(s) returned", "inserted row could not be read back"
        act = {c: _nv(got[0][c]) for c in cols}
        if exp == act:
            return PASS, str(exp), str(act), None
        diff = {c: (exp[c], act[c]) for c in cols if exp[c] != act[c]}
        return FAIL, str(exp), str(act), f"stored values differ from inserted values: {diff}"

    def _op_crud_update(self, p, ctx):
        tm, row = self._need_row(ctx)
        fk_cols = {c for con in tm.constraints if con.kind == "fk" for c in con.columns}
        cand = next((c for c in tm.columns if c.name not in tm.pk and not c.generated
                     and c.name not in fk_cols and c.type_class != T_UNKNOWN and c.name in ctx["values"]), None)
        if cand is None:
            return NOT_APPLICABLE, "", "", "table has no updatable non-key column"
        new = self.value(cand)
        for _ in range(3):
            if _nv(new) != _nv(ctx["values"][cand.name]):
                break
            new = self.value(cand)
        where = self._where(tm, row)
        n = self.a.update_rows(tm.name, {cand.name: new}, where)
        self.ev.append(f"UPDATE {tm.name} SET {cand.name}={_nv(new)!r} WHERE {_fmt(where)} -> {n} row(s)")
        self.log.append(self.ev[-1])
        got = self.a.select_rows(tm.name, [cand.name], where)
        act = _nv(got[0][cand.name]) if got else None
        ctx["values"][cand.name] = new
        row[cand.name] = new
        if n == 1 and act == _nv(new):
            return PASS, f"{cand.name}={_nv(new)!r}", f"{cand.name}={act!r}", None
        return FAIL, f"1 row updated, {cand.name}={_nv(new)!r}", f"{n} row(s) updated, {cand.name}={act!r}", "update not persisted"

    def _op_crud_delete(self, p, ctx):
        tm, row = self._need_row(ctx)
        where = self._where(tm, row)
        n = self.a.delete_rows(tm.name, where)
        left = self.a.select_rows(tm.name, list(where), where)
        self.ev.append(f"DELETE FROM {tm.name} WHERE {_fmt(where)} -> {n} row(s); remaining {len(left)}")
        self.log.append(self.ev[-1])
        if n == 1 and not left:
            return PASS, "1 row deleted and not readable", "1 row deleted; 0 remain", None
        return FAIL, "1 row deleted and not readable", f"{n} deleted; {len(left)} remain", "delete did not remove the row"

    # ------------------------------------------------------------------ constraints
    def _expect_reject(self, tm, values, expected_cls: set, what: str):
        ok, cls, txt, _ = self.attempt(tm, values)
        if ok:
            return FAIL, f"{what} rejected", f"{what} ACCEPTED", f"constraint not enforced: {what} was stored"
        if cls in expected_cls:
            return PASS, f"{what} rejected", f"rejected: {txt}", None
        raise Blocked(f"insert failed for a different reason than the one under test ({cls}): {txt}")

    def _op_pk_duplicate(self, p, ctx):
        tm = self._tbl(p["table"])
        if tm is None:
            return NOT_TESTED, "", "", f"target table for '{p['table']}' was not generated"
        if not tm.pk:
            return FAIL, "target table has a primary key", "no primary key", "source defines a primary key; target has none"
        r1 = self.insert_row(tm)
        v2 = self.build_row(tm, {c: r1[c] for c in tm.pk})
        return self._expect_reject(tm, v2, {ERR_UNIQUE}, f"duplicate primary key {tuple(_nv(r1[c]) for c in tm.pk)}")

    def _resolve(self, p):
        tm = self._tbl(p["table"])
        if tm is None:
            raise Blocked(f"target table for '{p['table']}' was not generated")
        col = self._col(tm, p["column"])
        return tm, col

    def _op_required_null(self, p, ctx):
        tm, col = self._resolve(p)
        if col is None:
            return FAIL, "required column exists", "column missing", f"column '{p['column']}' not generated"
        v = self.build_row(tm, {col.name: None})
        return self._expect_reject(tm, v, {ERR_NOT_NULL}, f"NULL in required column {tm.name}.{col.name}")

    def _op_unique_duplicate(self, p, ctx):
        tm, col = self._resolve(p)
        if col is None:
            return FAIL, "unique column exists", "column missing", f"column '{p['column']}' not generated"
        r1 = self.insert_row(tm)
        v2 = self.build_row(tm, {col.name: r1[col.name]})
        return self._expect_reject(tm, v2, {ERR_UNIQUE}, f"duplicate value {_nv(r1[col.name])!r} in {tm.name}.{col.name}")

    @staticmethod
    def _parse_default(src: str, col: ColumnMeta):
        t = src.strip()
        if re.fullmatch(r"-?\d+(\.\d+)?", t):
            n = float(t)
            if col.type_class == T_BOOL:
                return ("value", n != 0)
            return ("value", int(n) if col.type_class == T_INT and n == int(n) else n)
        m = re.fullmatch(r'"(.*)"', t, re.S) or re.fullmatch(r"'(.*)'", t, re.S)
        if m:
            return ("value", m.group(1))
        if t.lower() in ("true", "yes", "on"):
            return ("value", True)
        if t.lower() in ("false", "no", "off"):
            return ("value", False)
        if re.fullmatch(r"=?\s*(now|date|time)\s*\(\s*\)", t, re.I):
            return ("nonnull", None)
        return None

    def _op_default_omitted(self, p, ctx):
        tm, col = self._resolve(p)
        if col is None:
            return FAIL, "column exists", "column missing", f"column '{p['column']}' not generated"
        parsed = self._parse_default(p["source_default"], col)
        v = self.build_row(tm, {col.name: OMIT})
        ok, cls, txt, row = self.attempt(tm, v)
        if not ok:
            if cls == ERR_NOT_NULL:
                return FAIL, f"default {p['source_default']!r} applied", f"insert without the column failed: {txt}", \
                    "source default is not applied by the target column"
            raise Blocked(f"insert failed for another reason ({cls}): {txt}")
        actual = row.get(col.name)
        if parsed is None:
            return NEEDS_REVIEW, f"source default {p['source_default']!r}", f"target produced {_nv(actual)!r}", \
                "Access default expression cannot be evaluated automatically"
        mode, expected = parsed
        if mode == "nonnull":
            good = actual is not None
            return (PASS if good else FAIL), "non-null current date/time", repr(_nv(actual)), \
                None if good else "no default produced a value"
        good = _nv(actual) == _nv(expected) or (isinstance(expected, str) and str(actual) == expected)
        return (PASS if good else FAIL), repr(_nv(expected)), repr(_nv(actual)), \
            None if good else f"target default {_nv(actual)!r} != source default {p['source_default']!r}"

    _CMP = {">=": lambda x, n: x >= n, "<=": lambda x, n: x <= n, "<>": lambda x, n: x != n,
            ">": lambda x, n: x > n, "<": lambda x, n: x < n, "=": lambda x, n: x == n}

    def _parse_rule(self, rule: str):
        r = rule.strip()
        if re.fullmatch(r"(is\s+)?not\s+null", r, re.I):
            return "notnull", []
        m = re.fullmatch(r"between\s+(-?\d+(?:\.\d+)?)\s+and\s+(-?\d+(?:\.\d+)?)", r, re.I)
        if m:
            return "num", [(">=", Decimal(m.group(1))), ("<=", Decimal(m.group(2)))]
        parts = re.split(r"\s+and\s+", r, flags=re.I)
        parsed = []
        for part in parts:
            pm = re.fullmatch(r"(>=|<=|<>|>|<|=)\s*(-?\d+(?:\.\d+)?)", part.strip())
            if not pm:
                return None
            parsed.append((pm.group(1), Decimal(pm.group(2))))
        return "num", parsed

    def _op_rule_boundary(self, p, ctx):
        tm, col = self._resolve(p)
        if col is None:
            return FAIL, "column exists", "column missing", f"column '{p['column']}' not generated"
        parsed = self._parse_rule(p["rule"])
        if parsed is None or (parsed[0] == "num" and col.type_class not in (T_INT, T_NUM)):
            return NEEDS_REVIEW, f"rule {p['rule']!r} enforced", "", \
                "validation rule is not a simple numeric/not-null comparison; expected behaviour needs human approval"
        kind, parts = parsed
        accepted_bad: list[str] = []
        if kind == "notnull":
            ok, cls, txt, _ = self.attempt(tm, self.build_row(tm, {col.name: None}))
            if ok:
                return FAIL, "NULL rejected", "NULL accepted", "rule 'Is Not Null' not enforced"
            if cls not in (ERR_NOT_NULL, ERR_CHECK):
                raise Blocked(f"insert failed for another reason ({cls}): {txt}")
            return PASS, "NULL rejected", f"rejected: {txt}", None
        points: set[Decimal] = set()
        for _, n in parts:
            points |= {n - 1, n, n + 1}

        def conv(x: Decimal):
            if col.type_class == T_INT:
                if x != x.to_integral_value():
                    raise Blocked("fractional boundary for an integer column")
                v = int(x)
                if col.int_max and abs(v) > col.int_max:
                    return None
                return v
            return x if col.native_type == "numeric" else float(x)

        sat = lambda x: all(self._CMP[op](x, n) for op, n in parts)  # noqa: E731
        valid = [x for x in sorted(points) if sat(x) and conv(x) is not None]
        bad = [x for x in sorted(points) if not sat(x) and conv(x) is not None]
        if not valid or not bad:
            return NEEDS_REVIEW, f"rule {p['rule']!r}", "", "could not derive both valid and invalid boundary values"
        ok, cls, txt, _ = self.attempt(tm, self.build_row(tm, {col.name: conv(valid[0])}))
        if not ok:
            if cls == ERR_CHECK:
                return FAIL, f"{_nv(conv(valid[0]))!r} accepted", f"rejected: {txt}", "valid value rejected by the target rule"
            raise Blocked(f"insert of a valid value failed for another reason ({cls}): {txt}")
        for x in bad:
            ok, cls, txt, _ = self.attempt(tm, self.build_row(tm, {col.name: conv(x)}))
            if ok:
                accepted_bad.append(str(x))
            elif cls != ERR_CHECK:
                raise Blocked(f"insert of value {x} failed for another reason ({cls}): {txt}")
        exp = f"valid {_nv(conv(valid[0]))!r} accepted; invalid {[str(x) for x in bad]} rejected"
        if accepted_bad:
            return FAIL, exp, f"invalid values ACCEPTED: {accepted_bad}", "validation rule is not enforced"
        return PASS, exp, "valid accepted; all invalid rejected by CHECK", None

    # ------------------------------------------------------------------ source -> target mapping
    def _ir_table(self, name: str) -> dict:
        return self.ir_tables.get(norm(name)) or {}

    def _op_map_columns(self, p, ctx):
        tm = self._tbl(p["table"])
        src_cols = [c.get("name", "") for c in self._ir_table(p["table"]).get("columns", [])]
        if tm is None:
            return FAIL, f"table '{p['table']}' with {len(src_cols)} columns", "table missing in target", \
                "source table has no counterpart in the generated schema"
        missing = [c for c in src_cols if self._col(tm, c) is None]
        self.ev.append(f"catalog columns of {tm.name}: {[c.name for c in tm.columns]}")
        if missing:
            return FAIL, f"all {len(src_cols)} source columns present", f"missing: {missing}", \
                f"{len(missing)} source column(s) not generated"
        return PASS, f"all {len(src_cols)} source columns present", f"{len(tm.columns)} target columns", None

    def _op_map_types(self, p, ctx):
        tm = self._tbl(p["table"])
        if tm is None:
            raise Blocked("target table missing (see column mapping)")
        bad, review = [], []
        for c in self._ir_table(p["table"]).get("columns", []):
            tc = self._col(tm, c.get("name", ""))
            if tc is None:
                continue
            want = _SRC_CLASS.get(str(c.get("access_type", "")).strip().lower())
            if want is None or tc.type_class == T_UNKNOWN:
                review.append(f"{c.get('name')}: {c.get('access_type')} -> {tc.native_type}")
            elif tc.type_class not in want:
                bad.append(f"{c.get('name')}: {c.get('access_type')} -> {tc.native_type}")
        if bad:
            return FAIL, "target types compatible with Access types", f"incompatible: {bad}", "type mapping mismatch"
        if review:
            return NEEDS_REVIEW, "target types compatible with Access types", f"unclassified: {review}", \
                "type pairs outside the known mapping table need human confirmation"
        return PASS, "target types compatible with Access types", "all column types compatible", None

    def _op_map_pk(self, p, ctx):
        tm = self._tbl(p["table"])
        if tm is None:
            raise Blocked("target table missing (see column mapping)")
        irt = self._ir_table(p["table"])
        src = {norm(c.get("name")) for c in irt.get("columns", []) if c.get("primary_key")}
        for ix in irt.get("indexes", []) or []:
            if isinstance(ix, dict) and ix.get("primary"):
                src |= {norm(c) for c in ix.get("columns", [])}
        tgt = {norm(c) for c in tm.pk}
        if not src:
            if tgt:
                return PASS, "no source key -> synthetic surrogate key allowed", f"target PK {sorted(tm.pk)}", None
            return FAIL, "a primary key", "none", "neither source nor target defines a primary key"
        if src == tgt:
            return PASS, f"PK {sorted(src)}", f"PK {sorted(tgt)}", None
        return FAIL, f"PK {sorted(src)}", f"PK {sorted(tgt)}", "primary key columns differ between source and target"

    # ------------------------------------------------------------------ relationships
    def _rel(self, rel: dict):
        child = self._tbl(rel.get("child_table", ""))
        parent = self._tbl(rel.get("parent_table", ""))
        if child is None or parent is None:
            raise Blocked("child or parent table of the relationship does not exist in the target")
        ccols = [self._col(child, c) for c in rel.get("child_columns", [])]
        pcols = [self._col(parent, c) for c in rel.get("parent_columns", [])]
        if not ccols or not pcols or any(c is None for c in ccols + pcols):
            raise Blocked("relationship columns do not exist in the target tables")
        return child, parent, ccols, pcols

    def _op_fk_exists(self, p, ctx):
        rel = p["relationship"]
        child, parent, ccols, _ = self._rel(rel)
        want = {norm(c.name) for c in ccols}
        for con in child.constraints:
            if con.kind == "fk" and norm(con.ref_table) == norm(parent.name) and {norm(c) for c in con.columns} == want:
                return PASS, f"FOREIGN KEY {child.name}({sorted(want)}) -> {parent.name}", con.definition or con.name, None
        return FAIL, f"FOREIGN KEY {child.name}({sorted(want)}) -> {parent.name}", "no matching constraint", \
            "relationship is not enforced by a foreign key in the target"

    def _op_fk_orphan(self, p, ctx):
        child, parent, ccols, _ = self._rel(p["relationship"])
        bad = {c.name: self.missing_value(c) for c in ccols}
        return self._expect_reject(child, self.build_row(child, bad), {ERR_FOREIGN_KEY},
                                   f"orphan {child.name} row referencing missing {parent.name} {_fmt(bad)}")

    def _op_fk_valid(self, p, ctx):
        child, parent, ccols, pcols = self._rel(p["relationship"])
        prow = self.insert_row(parent)
        ov = {c.name: prow[pc.name] for c, pc in zip(ccols, pcols)}
        ok, cls, txt, _ = self.attempt(child, self.build_row(child, ov))
        if ok:
            return PASS, "child row with existing parent accepted", f"accepted ({_fmt(ov)})", None
        raise Blocked(f"valid child row was rejected ({cls}): {txt}")

    # ------------------------------------------------------------------ queries / non-DB checks
    def _op_view_select(self, p, ctx):
        if not p.get("view"):
            reason = p.get("blocker") or "query has no database view; it is implemented in generated Java"
            return (BLOCKED if p.get("blocker") else NOT_TESTED), "query executes", "", reason
        sp = self.a.savepoint()
        try:
            rows = self._sql(f"select * from {self.a.quote(p['view'])}")
            self.a.release(sp)
        except Exception as exc:  # noqa: BLE001
            self.a.rollback_to(sp)
            self.a.release(sp)
            return FAIL, "view executes", "error", "view fails against the live schema: " + self.a.describe_error(exc)
        return PASS, "view parses and executes against the live schema", f"executed; {len(rows)} row(s) on the empty schema", None

    def _op_needs_review(self, p, ctx):
        return NEEDS_REVIEW, "automatically derivable expected behaviour", "", p.get("reason", "needs human review")

    def _op_backend_call(self, p, ctx):
        what = f"{p.get('verb')} {p.get('path')} behaves as specified"
        if p.get("blocker"):
            return BLOCKED, what, "", p["blocker"]
        if self.api is None:
            return BLOCKED, what, "", "no HTTP execution adapter is attached to this run"
        return self.api.run(p)

    def _op_frontend_run(self, p, ctx):
        if p.get("blocker"):
            return BLOCKED, "page behaves as the Access form", "", p["blocker"]
        return NOT_TESTED, "page behaves as the Access form", "", \
            "frontend toolchain present but no browser test has been run for this job yet"
