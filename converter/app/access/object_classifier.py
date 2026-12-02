"""Metadata-driven Access object discovery and classification helpers.

Provides deterministic, non-name-based classification for Access tables,
queries, forms, reports, macros, and VBA modules using MSysObjects.Type,
DAO Containers, and extraction evidence.
"""
from __future__ import annotations

import logging
from typing import Any, Iterable, Optional

logger = logging.getLogger(__name__)

# MSysObjects.Type codes
MSYS_TYPE_LOCAL_TABLE = 1
MSYS_TYPE_ODBC_TABLE = 4
MSYS_TYPE_QUERY = 5
MSYS_TYPE_LINKED_TABLE = 6
MSYS_TYPE_FORM = -32768
MSYS_TYPE_REPORT = -32764
MSYS_TYPE_MACRO = -32766
MSYS_TYPE_MODULE = -32761

VALID_TABLE_TYPES = {MSYS_TYPE_LOCAL_TABLE, MSYS_TYPE_ODBC_TABLE, MSYS_TYPE_LINKED_TABLE}

# DAO TableDefAttributes / MSysObjects.Flags system bit (0x80000000 / -2147483648)
DB_SYSTEM_OBJECT_FLAG = 0x80000000
DB_HIDDEN_OBJECT_FLAG = 0x00000001

MSYS_TYPE_TO_KIND: dict[int, str] = {
    MSYS_TYPE_LOCAL_TABLE: "TABLE",
    MSYS_TYPE_ODBC_TABLE: "TABLE",
    MSYS_TYPE_LINKED_TABLE: "TABLE",
    MSYS_TYPE_QUERY: "QUERY",
    MSYS_TYPE_FORM: "FORM",
    MSYS_TYPE_REPORT: "REPORT",
    MSYS_TYPE_MACRO: "MACRO",
    MSYS_TYPE_MODULE: "MODULE",
}

CONTAINER_TO_KIND: dict[str, str] = {
    "Tables": "TABLE",
    "Forms": "FORM",
    "Reports": "REPORT",
    "Scripts": "MACRO",
    "Modules": "MODULE",
}


def is_system_or_temp_table(
    name: str,
    *,
    attributes: Optional[int] = None,
    flags: Optional[int] = None,
) -> tuple[bool, str]:
    """Return (True, reason) if a table is an Access system or temporary object."""
    if not name:
        return True, "empty table name"
    if name.startswith("~"):
        return True, "temporary object prefix (~)"
    if name.startswith("MSys"):
        return True, "Access system table prefix (MSys)"
    if attributes is not None and (attributes & DB_SYSTEM_OBJECT_FLAG):
        return True, "DAO dbSystemObject attribute set"
    if flags is not None and (flags & DB_SYSTEM_OBJECT_FLAG):
        return True, "MSysObjects system flag set"
    return False, "valid user table"


def classify_access_object(
    *,
    msys_type: Optional[int] = None,
    container_name: Optional[str] = None,
    vbe_component_type: Optional[int] = None,
    has_macro_xml: Optional[bool] = None,
) -> tuple[str, str]:
    """Classify an Access object strictly from metadata and extraction evidence.

    Returns (kind, reason) where kind is one of:
    TABLE, QUERY, FORM, REPORT, MACRO, MODULE, UNKNOWN.
    """
    if msys_type is not None and msys_type in MSYS_TYPE_TO_KIND:
        return MSYS_TYPE_TO_KIND[msys_type], f"MSysObjects.Type={msys_type}"

    if container_name and container_name in CONTAINER_TO_KIND:
        return CONTAINER_TO_KIND[container_name], f"DAO Container={container_name}"

    if has_macro_xml is True:
        return "MACRO", "SaveAsText macro/script structure detected"

    if vbe_component_type is not None:
        return "MODULE", f"VBE VBComponent.Type={vbe_component_type}"

    return "UNKNOWN", "insufficient metadata"


def merge_discovered_names(
    primary: Iterable[str],
    secondary: Iterable[str],
    *,
    kind: str,
) -> list[str]:
    """Merge object names from multiple metadata sources without duplicates."""
    seen: set[str] = set()
    merged: list[str] = []
    for source_label, items in (("primary", primary), ("secondary", secondary)):
        for raw_name in items:
            name = str(raw_name).strip()
            if not name or name.startswith("~") or name.startswith("MSys"):
                logger.debug("Skipping %s %s from %s: system/temp", kind, name, source_label)
                continue
            key = name.casefold()
            if key in seen:
                continue
            seen.add(key)
            merged.append(name)
            logger.debug("Included %s '%s' from %s", kind, name, source_label)
    return merged
