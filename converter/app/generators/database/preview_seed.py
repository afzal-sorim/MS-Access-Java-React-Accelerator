"""Dynamic, schema-driven preview seed data generator for empty tables.

Generates lightweight, temporary in-memory preview rows when an Access
database has schema-only (0-row) tables. Never modifies the source database
or persisted extraction files.
"""
from __future__ import annotations

import datetime as _dt
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


def _normalize_type(col: dict[str, Any]) -> str:
    raw = str(
        col.get("type")
        or col.get("data_type")
        or col.get("access_type")
        or col.get("sql_type")
        or "text"
    ).strip().lower()
    return raw


def _is_pk(col: dict[str, Any], table: dict[str, Any]) -> bool:
    if col.get("is_primary_key") or col.get("primary_key") or col.get("is_pk"):
        return True
    pks = table.get("primary_key") or table.get("primary_keys") or []
    return col.get("name") in pks


def _generate_value(col: dict[str, Any], row_idx: int, *, is_pk: bool = False) -> Any:
    col_name = str(col.get("name") or "col")
    dtype = _normalize_type(col)
    nullable = col.get("nullable", True) and not col.get("required", False) and not is_pk

    # Leave occasional optional fields null for realism, but keep row 0 populated
    if nullable and row_idx > 0 and (row_idx % 4 == 3):
        return None

    if any(k in dtype for k in ("bool", "bit", "yes/no", "yesno")):
        return row_idx % 2 == 0

    if any(k in dtype for k in ("int", "long", "short", "byte", "counter", "autonumber", "serial")):
        return row_idx + 1

    if any(k in dtype for k in ("currency", "money")):
        return round(25.0 * (row_idx + 1), 2)

    if any(k in dtype for k in ("float", "double", "single", "decimal", "numeric", "real")):
        return round(10.5 * (row_idx + 1), 2)

    if any(k in dtype for k in ("date", "time", "timestamp")):
        base = _dt.date(2025, 1, 10) + _dt.timedelta(days=row_idx * 7)
        if "time" in dtype and "date" not in dtype:
            return f"{9 + row_idx:02d}:00:00"
        return base.isoformat()

    if "guid" in dtype or "uuid" in dtype:
        return f"00000000-0000-4000-8000-{row_idx + 1:012d}"

    # Text / varchar / memo / default
    max_len = col.get("max_length") or col.get("size")
    label = col_name.replace("_", " ").strip() or "Item"
    val = f"{label} {row_idx + 1}"
    if isinstance(max_len, int) and max_len > 0:
        val = val[:max_len]
    return val


def generate_preview_seed_data(
    tables: list[dict[str, Any]],
    existing_data: Optional[dict[str, list[dict[str, Any]]]] = None,
    relationships: Optional[list[dict[str, Any]]] = None,
    *,
    rows_per_table: int = 5,
    max_tables: int = 100,
) -> dict[str, list[dict[str, Any]]]:
    """Return preview data for all tables, seeding empty tables dynamically.

    Existing non-empty table data is preserved as-is. Empty tables receive
    up to `rows_per_table` synthetic rows respecting primary keys, types,
    nullability, and foreign-key relationships.
    """
    result: dict[str, list[dict[str, Any]]] = {
        k: list(v) for k, v in (existing_data or {}).items() if v
    }

    if rows_per_table <= 0:
        return result

    # Build child -> parent FK map: {(child_table, child_col): (parent_table, parent_col)}
    fk_map: dict[tuple[str, str], tuple[str, str]] = {}
    for rel in relationships or []:
        pt = rel.get("parent_table") or rel.get("to_table") or rel.get("referenced_table")
        pc = rel.get("parent_column") or rel.get("to_column") or rel.get("referenced_column")
        ct = rel.get("child_table") or rel.get("from_table") or rel.get("table")
        cc = rel.get("child_column") or rel.get("from_column") or rel.get("column")
        if pt and pc and ct and cc:
            fk_map[(str(ct), str(cc))] = (str(pt), str(pc))

    # First pass: generate rows for tables without FKs (or all empty tables)
    # Second pass: align FK values with parent PK values when available
    target_tables = [t for t in tables[:max_tables] if t.get("name")]
    for table in target_tables:
        tname = str(table["name"])
        if result.get(tname):
            continue
        cols = table.get("columns") or []
        if not cols:
            result[tname] = []
            continue

        rows: list[dict[str, Any]] = []
        for idx in range(rows_per_table):
            row: dict[str, Any] = {}
            for col in cols:
                cname = str(col.get("name") or "")
                if not cname:
                    continue
                row[cname] = _generate_value(col, idx, is_pk=_is_pk(col, table))
            rows.append(row)
        result[tname] = rows
        logger.debug("Generated %d preview seed rows for empty table '%s'", len(rows), tname)

    # Align foreign key values to existing parent rows
    for (ct, cc), (pt, pc) in fk_map.items():
        parent_rows = result.get(pt) or []
        child_rows = result.get(ct) or []
        if not parent_rows or not child_rows:
            continue
        parent_vals = [r.get(pc) for r in parent_rows if r.get(pc) is not None]
        if not parent_vals:
            continue
        for idx, crow in enumerate(child_rows):
            if cc in crow:
                crow[cc] = parent_vals[idx % len(parent_vals)]

    return result
