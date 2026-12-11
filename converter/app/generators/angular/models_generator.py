"""Generates TypeScript interfaces and models for Angular application."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple


def _to_pascal(name: str) -> str:
    parts = re.findall(r"[A-Za-z0-9]+", str(name or "Item"))
    pascal = "".join(p[:1].upper() + p[1:] for p in parts) or "Item"
    if pascal[0].isdigit():
        pascal = "Item" + pascal
    return pascal


def _map_ts_type(sql_or_access_type: str) -> str:
    t = str(sql_or_access_type or "").lower()
    if any(k in t for k in ("int", "long", "double", "float", "decimal", "numeric", "currency", "money", "number", "byte", "short")):
        return "number"
    if any(k in t for k in ("bool", "bit", "yes/no", "yesno")):
        return "boolean"
    return "string"


def _extract_table_schemas(ir_data: Dict[str, Any]) -> List[Tuple[str, List[Dict[str, Any]]]]:
    if not ir_data or not isinstance(ir_data, dict):
        return []
    raw_tables = ir_data.get("tables")
    result: List[Tuple[str, List[Dict[str, Any]]]] = []
    if isinstance(raw_tables, dict):
        for name, meta in raw_tables.items():
            cols = meta.get("columns", []) if isinstance(meta, dict) else []
            result.append((str(name), cols if isinstance(cols, list) else []))
    elif isinstance(raw_tables, list):
        for item in raw_tables:
            if isinstance(item, dict):
                name = str(item.get("name", "Table"))
                cols = item.get("columns", [])
                result.append((name, cols if isinstance(cols, list) else []))
            elif isinstance(item, str):
                result.append((item, []))
    if not result:
        for name in ir_data.get("table_names", []) or []:
            result.append((str(name), []))
    return result


def generate_angular_models(ir_data: Dict[str, Any]) -> str:
    """Generate TypeScript interfaces for tables, forms, and DTOs."""
    schemas = _extract_table_schemas(ir_data)
    seen_names: set[str] = set()
    table_interfaces: List[str] = []

    for t_name, cols in schemas:
        clean_name = _to_pascal(t_name)
        if clean_name in seen_names:
            continue
        seen_names.add(clean_name)

        field_lines: List[str] = []
        seen_fields: set[str] = set()
        for col in cols:
            if not isinstance(col, dict):
                continue
            raw_col = str(col.get("name", "")).strip()
            if not raw_col:
                continue
            safe_col = re.sub(r"[^A-Za-z0-9_]", "_", raw_col)
            if safe_col[0].isdigit():
                safe_col = "_" + safe_col
            if safe_col in seen_fields:
                continue
            seen_fields.add(safe_col)
            ts_type = _map_ts_type(col.get("sql_type") or col.get("access_type") or col.get("type") or "")
            optional = "" if col.get("primary_key") else "?"
            field_lines.append(f"  {safe_col}{optional}: {ts_type};")

        if not field_lines:
            field_lines.append("  id?: number | string;")

        fields_block = "\n".join(field_lines)
        table_interfaces.append(f"""export interface {clean_name} {{
{fields_block}
  [key: string]: any;
}}""")

    interfaces_str = "\n\n".join(table_interfaces)

    return f"""/**
 * Generated TypeScript Models and Interfaces for Access2Java Modernization Platform
 */

export interface AuthUser {{
  id?: string | number;
  username: string;
  email?: string;
  token?: string;
}}

export interface DashboardStats {{
  totalTables: number;
  totalForms: number;
  totalReports: number;
  totalQueries?: number;
  activeUsers?: number;
}}

export interface ApiResponse<T> {{
  success: boolean;
  message?: string;
  data: T;
}}

{interfaces_str}
"""
