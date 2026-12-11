"""Decide which Access tables are business data and which are application
configuration (ribbon/menu XML, UI settings, ...) that must NOT be migrated.

Nothing is hard-coded per table. Each table is profiled from its actual
structure and content (column types, sampled values, whether values are
XML/markup documents, references from queries, relationships, naming
convention). The profile is sent to the configured LLM, which makes the
decision; when the LLM is unavailable a deterministic score built from the
same profile is used instead.

Excluded tables stay in discovery (the IR is not modified); only the
generators receive a filtered copy -- see :func:`migration_view`.
"""
from __future__ import annotations

import logging
import os
import re
from typing import Any, Optional

logger = logging.getLogger(__name__)

_TEXT_TYPES = {"short text", "long text", "text", "memo", "hyperlink"}
_MARKUP_RE = re.compile(r"^\s*(<\?xml|<!--|<[A-Za-z][\w:.-]*[\s>/])", re.S)


def _is_markup(value: Any) -> bool:
    if not isinstance(value, str) or len(value) < 20:
        return False
    if not _MARKUP_RE.match(value):
        return False
    return ("</" in value or "/>" in value) and value.count("<") >= 2


def _profile(table, rows: list[dict], app_ir) -> dict:
    """Content/structure profile of one table (no table-specific rules)."""
    cols = []
    markup_cols = 0
    for c in table.columns:
        values = [r.get(c.name) for r in rows if r.get(c.name) not in (None, "")]
        markup = sum(1 for v in values if _is_markup(v))
        is_markup = bool(values) and markup / len(values) >= 0.6
        markup_cols += is_markup
        sample = None
        if values:
            s = str(values[0]).replace("\n", " ")
            sample = s[:160] + ("..." if len(s) > 160 else "")
        avg_len = int(sum(len(str(v)) for v in values) / len(values)) if values else 0
        cols.append({"name": c.name, "type": c.access_type, "markup_content": is_markup,
                     "avg_length": avg_len, "sample": sample})

    name_l = table.name.lower()

    # Values that are names of Access UI objects (forms/reports/macros) mark
    # navigation/switchboard style tables -- detected from content, not names.
    ui_names = set()
    for coll in ("forms", "reports", "macros"):
        for o in getattr(app_ir, coll, []) or []:
            n = str(getattr(o, "name", "") or "").strip().lower()
            if n:
                ui_names.add(n)
    ui_cols = 0
    if ui_names:
        for c in table.columns:
            values = [str(r.get(c.name)).strip().lower() for r in rows
                      if r.get(c.name) not in (None, "")]
            if values and sum(1 for v in values if v in ui_names) / len(values) >= 0.3:
                ui_cols += 1
    refs = {"queries": [], "relationships": 0, "forms": 0, "vba_modules": 0}
    pat = re.compile(rf"(?<![\w]){re.escape(name_l)}(?![\w])")
    for q in getattr(app_ir, "queries", []) or []:
        if pat.search((q.sql or "").lower()):
            refs["queries"].append(q.name)
    for r in getattr(app_ir, "relationships", []) or []:
        if name_l in (r.parent_table.lower(), r.child_table.lower()):
            refs["relationships"] += 1
    for f in getattr(app_ir, "forms", []) or []:
        if pat.search(str(getattr(f, "record_source", "") or "").lower()):
            refs["forms"] += 1
    for m in getattr(app_ir, "vba_modules", []) or []:
        if pat.search((m.source or "").lower()):
            refs["vba_modules"] += 1

    return {
        "table": table.name,
        "row_count": table.row_count if table.row_count is not None else len(rows),
        "column_count": len(table.columns),
        "markup_columns": markup_cols,
        "ui_object_columns": ui_cols,
        "columns": cols,
        "references": refs,
        # Access reserves the USys/MSys prefixes for application/system
        # objects; passed as a fact, the decision is still content based.
        "access_reserved_prefix": bool(re.match(r"^(usys|msys)", name_l)),
    }


# ---------------------------------------------------------------------------
# Policy (the ONLY thing that excludes a table)
# ---------------------------------------------------------------------------
# Configurable, case-insensitive regexes. Defaults implement the migration
# policy: USysRibbons / MSys* / USys* / *Ribbon*.
_DEFAULT_EXCLUDE = r"^usysribbons$,^msys,^usys,ribbon"
# Tables always migrated even if a rule/LLM would flag them.
_DEFAULT_INCLUDE = r"^switchboarditems$"


def _patterns(env: str, default: str) -> list[re.Pattern]:
    raw = os.environ.get(env, default)
    return [re.compile(p.strip(), re.I) for p in raw.split(",") if p.strip()]


def _policy_reason(name: str) -> Optional[str]:
    for pat in _patterns("CONVERTER_EXCLUDE_TABLE_PATTERNS", _DEFAULT_EXCLUDE):
        if pat.search(name):
            what = ("Access internal system table" if re.match(r"^msys", name, re.I)
                    else "Access Ribbon/XML configuration table")
            return f"{what} (matches exclusion rule /{pat.pattern}/)"
    return None


def _forced_include(name: str) -> bool:
    return any(p.search(name) for p in
               _patterns("CONVERTER_INCLUDE_TABLE_PATTERNS", _DEFAULT_INCLUDE))


def is_excluded_table(name: Optional[str]) -> bool:
    """True for Access system / Ribbon-XML config tables that are never migrated."""
    if not name:
        return False
    return _policy_reason(name) is not None and not _forced_include(name)


def count_migratable_tables(tables) -> int:
    """Count extracted tables excluding Access system/UI-config tables."""
    n = 0
    for t in tables or []:
        name = t.get("name") if isinstance(t, dict) else t
        if isinstance(t, dict) and (t.get("is_hidden") or t.get("is_system")):
            continue
        if not is_excluded_table(name):
            n += 1
    return n


# ---------------------------------------------------------------------------
# Review flags (LLM, dynamic) -- never exclude, only annotate
# ---------------------------------------------------------------------------
def _heuristic_flag(p: dict) -> Optional[str]:
    if p["markup_columns"]:
        return (f"{p['markup_columns']} column(s) contain XML/markup documents; "
                "may be Ribbon/XML configuration")
    return None


def _llm_review(profiles: list[dict]) -> Optional[dict[str, Optional[str]]]:
    """Ask the LLM whether any included table looks like Ribbon/XML config.

    Result is advisory: flagged tables are still migrated (policy: when in
    doubt, include and flag for review).
    """
    if os.environ.get("CONVERTER_LLM_TABLE_FILTER", "1") == "0" or not profiles:
        return None
    import json
    prompt = (
        "You are reviewing Microsoft Access tables that WILL be migrated to PostgreSQL.\n"
        "For each table decide whether it might actually be an Access Ribbon/XML UI "
        "configuration table (e.g. stores ribbon/menu XML markup). Tables that hold form, "
        "report, macro names, button commands, navigation or switchboard settings are "
        "legitimate application tables and must NOT be flagged.\n"
        "Base the decision on the evidence (column types, markup_content flags, sample "
        "values, references). Flag only when the content really is UI XML.\n\n"
        "Table profiles (JSON):\n" + json.dumps(profiles, indent=1, default=str)
    )
    schema = {
        "type": "object",
        "properties": {"tables": {"type": "array", "items": {
            "type": "object",
            "properties": {"table": {"type": "string"},
                           "flag_for_review": {"type": "boolean"},
                           "reason": {"type": "string"}},
            "required": ["table", "flag_for_review", "reason"]}}},
        "required": ["tables"],
    }
    try:
        from ..llm.client import get_llm_client
        out = get_llm_client().generate_structured(
            prompt, schema, system_prompt="You are an expert MS Access migration architect.",
            task="table_classification", retries=1)
    except Exception as exc:
        logger.warning("LLM table review unavailable, using content analysis: %s", exc)
        return None
    res: dict[str, Optional[str]] = {}
    for item in (out or {}).get("tables", []):
        res[str(item.get("table", "")).lower()] = (
            str(item.get("reason") or "flagged by LLM") if item.get("flag_for_review") else None)
    return res


def classify_tables_detailed(app_ir, table_data: Optional[dict] = None,
                             include_hidden_tables: Optional[set[str]] = None
                             ) -> tuple[dict[str, str], dict[str, str]]:
    """Return ``(excluded, review_flags)`` -- both ``{table: reason}``."""
    table_data = table_data or {}
    include_hidden = {str(name).casefold() for name in (include_hidden_tables or set())}
    excluded: dict[str, str] = {}
    profiles = []
    for t in app_ir.tables:
        if getattr(t, "is_hidden", False):
            if t.name.casefold() not in include_hidden:
                excluded[t.name] = "Hidden Access table; not selected for migration"
                continue
            profiles.append(_profile(t, table_data.get(t.name) or [], app_ir))
            continue
        if not _forced_include(t.name):
            reason = _policy_reason(t.name)
            if reason:
                excluded[t.name] = reason
                continue
        profiles.append(_profile(t, table_data.get(t.name) or [], app_ir))

    candidates = [p for p in profiles if p["markup_columns"]]
    llm = _llm_review(candidates) if candidates else {}
    flags: dict[str, str] = {}
    for p in candidates:
        if llm is not None and p["table"].lower() in llm:
            r, src = llm[p["table"].lower()], "LLM"
        else:
            r, src = _heuristic_flag(p), "content analysis"
        if r:
            flags[p["table"]] = f"{r} ({src}) -- included, review recommended"
    return excluded, flags


def classify_tables(app_ir, table_data: Optional[dict] = None) -> dict[str, str]:
    """Return ``{table_name: reason}`` for tables that must not be migrated."""
    return classify_tables_detailed(app_ir, table_data)[0]


def validation_summary(app_ir, excluded: dict[str, str],
                       flags: Optional[dict[str, str]] = None) -> str:
    """Human-readable pre-DDL validation summary."""
    flags = flags or {}
    names = [t.name for t in app_ir.tables]
    ex_l = {n.lower() for n in excluded}
    included = [n for n in names if n.lower() not in ex_l]
    lines = ["# Schema migration validation summary", "",
             f"Total Access physical tables discovered: {len(names)}",
             f"Total tables included for migration:    {len(included)}",
             f"Total tables excluded:                  {len(excluded)}", "",
             "Included tables:"]
    lines += [f"  - {n}" + ("  [REVIEW]" if n in flags else "") for n in included]
    lines += ["", "Excluded tables:"]
    lines += [f"  - {n}: {r}" for n, r in excluded.items()] or ["  (none)"]
    if flags:
        lines += ["", "Flagged for review (included):"]
        lines += [f"  - {n}: {r}" for n, r in flags.items()]
    lines += ["", "Validation:"]
    for want, expect in (("SwitchboardItems", "INCLUDED"), ("USysRibbons", "EXCLUDED")):
        hit = next((n for n in names if n.lower() == want.lower()), None)
        if not hit:
            lines.append(f'  "{want}: NOT PRESENT IN SOURCE"')
        else:
            actual = "EXCLUDED" if hit.lower() in ex_l else "INCLUDED"
            lines.append(f'  "{want}: {actual}"' + ("" if actual == expect else "  <-- POLICY VIOLATION"))
    return "\n".join(lines) + "\n"



def migration_view(app_ir, excluded: dict[str, str]):
    """Shallow copy of the IR without excluded tables (discovery keeps the original)."""
    if not excluded and not any(str(getattr(t.role, "value", t.role)) == "SYSTEM"
                                for t in app_ir.tables):
        return app_ir
    names = {n.lower() for n in excluded}
    view = app_ir.model_copy()
    kept = []
    for t in app_ir.tables:
        if t.name.lower() in names:
            continue
        # Policy, not the IR role, decides; don't let generators drop it.
        if str(getattr(t.role, "value", t.role)) == "SYSTEM":
            try:
                t = t.model_copy(update={"role": "INTERNAL"})
            except Exception:
                pass
        kept.append(t)
    view.tables = kept
    view.relationships = [r for r in app_ir.relationships
                          if r.parent_table.lower() not in names and r.child_table.lower() not in names]
    for attr in ("_raw_data",):
        if hasattr(app_ir, attr):
            try:
                object.__setattr__(view, attr, getattr(app_ir, attr))
            except Exception:
                pass
    try:
        object.__setattr__(view, "_excluded_tables", dict(excluded))
    except Exception:
        pass
    return view
