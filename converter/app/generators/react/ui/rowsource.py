"""Resolve Access ComboBox/ListBox row sources into generated React option loading.

Supported (everything else is ``manual_review`` with a specific reason):

* **Table** row source (``RowSource`` names a migrated table): options come from
  the table's real generated endpoint (``getAll`` of its service). Bound column /
  display column follow Access semantics:
    - columns are the table's fields in order; ``BoundColumn`` is 1-based (default 1)
    - the displayed column is the first column whose ``ColumnWidths`` entry is non-zero
      (hidden id columns have width 0); with no widths it is the bound column
* **Value List** row source: parsed from the source text only (``"a";"b"`` / ``1;2``),
  grouped by ``ColumnCount``; same bound/display rules.

Not converted (recorded): saved-query and SQL row sources (a query endpoint must be
proven to exist and its columns known), ``Field List`` type, parameterised /
form-referencing sources, foreign-key columns (serialised as nested objects), system
tables, value lists when ``ColumnCount`` was not captured (old IR), and non-numeric
bound-column values.

``LimitToList``: when true the selected stored value that is no longer in the options is
kept visible as an extra option, so editing an old record never silently drops data.

Nothing here knows any table, form, control or value.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class OptionsPlan:
    control: str
    field_key: str
    kind: str                      # table | value_list | unsupported
    status: str                    # implemented | manual_review
    reason: str = ""
    row_source: str = ""
    table: str = ""
    service: str = ""              # service module base name (e.g. PascalCase table)
    value_key: str = ""
    label_key: str = ""
    options: list = field(default_factory=list)       # value_list only: [{"value","label"}]
    bound_column: int = 1
    display_column: int = 1
    column_count: int = 1
    limit_to_list: Optional[bool] = None

    def to_dict(self) -> dict:
        d = {"control": self.control, "field_key": self.field_key, "kind": self.kind,
             "status": self.status, "reason": self.reason, "row_source": self.row_source,
             "bound_column": self.bound_column, "display_column": self.display_column,
             "column_count": self.column_count, "limit_to_list": self.limit_to_list}
        if self.kind == "table":
            d.update({"table": self.table, "service": self.service,
                      "value_key": self.value_key, "label_key": self.label_key})
        if self.kind == "value_list":
            d["option_count"] = len(self.options)
        return d


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


# ── value-list parsing ──────────────────────────────────────────────────

def parse_value_list(text: str) -> Optional[list[str]]:
    """Items of an Access value list, or None when the text is not a plain value list."""
    items: list[str] = []
    buf, in_q, i, quoted_now = [], False, 0, False
    s = text or ""
    while i < len(s):
        ch = s[i]
        if in_q:
            if ch == '"':
                if i + 1 < len(s) and s[i + 1] == '"':
                    buf.append('"'); i += 2; continue
                in_q = False
            else:
                buf.append(ch)
        elif ch == '"':
            if "".join(buf).strip():
                return None                      # text before an opening quote
            in_q, quoted_now, buf = True, True, []
        elif ch == ";":
            items.append(("".join(buf) if quoted_now else "".join(buf).strip()))
            buf, quoted_now = [], False
        else:
            if quoted_now and ch.strip():
                return None                      # text after a closing quote
            if not quoted_now:
                buf.append(ch)
        i += 1
    if in_q:
        return None                              # unterminated quote
    if buf or quoted_now:
        items.append("".join(buf) if quoted_now else "".join(buf).strip())
    return items


def _looks_like_value_list(text: str) -> bool:
    items = parse_value_list(text)
    if not items:
        return False
    # unquoted items must be plain numbers; otherwise it is an object name / SQL
    raw = [t.strip() for t in re.split(r";(?=(?:[^\"]*\"[^\"]*\")*[^\"]*$)", text)]
    return all(t.startswith('"') or re.fullmatch(r"-?\d+(?:\.\d+)?", t) for t in raw if t != "")


def parse_widths(text: Optional[str]) -> list[Optional[float]]:
    out: list[Optional[float]] = []
    for part in (text or "").split(";"):
        part = part.strip().lower()
        m = re.match(r"^(-?\d+(?:\.\d+)?)\s*(cm|in|pt|mm|twips)?$", part)
        out.append(float(m.group(1)) if m else None)   # '' / '-1' = auto
    return out


def _display_column(widths: list[Optional[float]], ncols: int, bound: int) -> int:
    if not widths:
        return bound
    for idx in range(ncols):
        w = widths[idx] if idx < len(widths) else None
        if w is None or w != 0:
            return idx + 1
    return bound


# ── public API ──────────────────────────────────────────────────────────

def resolve_options(
    field_, key: str, *,
    tables_by_norm: dict,
    to_pascal: Callable[[str], str],
    to_key: Callable[[str], str],
    fk_columns: Callable[[object], set],
) -> Optional[OptionsPlan]:
    """Plan for one SELECT field, or None when the control has no row source at all
    (nothing to migrate)."""
    rs = (field_.row_source or "").strip()
    if not rs:
        return None
    ctrl = field_.id

    def manual(reason: str, kind: str = "unsupported") -> OptionsPlan:
        return OptionsPlan(ctrl, key, kind, "manual_review", reason, rs)

    rtype = _norm(field_.row_source_type or "")
    if rtype == "fieldlist":
        return manual("RowSourceType 'Field List' lists a table's field names; no web equivalent generated")

    bound = field_.bound_column or 1
    ncols = field_.column_count
    ltl = field_.limit_to_list

    table = tables_by_norm.get(_norm(rs))
    is_value_list = rtype == "valuelist" or (
        rtype == "" and table is None and (field_.row_source_kind or "").upper() in ("UNKNOWN", "VALUE_LIST", "")
        and _looks_like_value_list(rs))

    if is_value_list:
        items = parse_value_list(rs)
        if items is None:
            return manual("value list could not be parsed (unbalanced quotes or mixed text)")
        if ncols is None:
            return manual("ColumnCount was not captured for this control (re-extract the Access "
                          "database with the current extractor); item grouping cannot be determined safely")
        if ncols < 1 or len(items) % ncols:
            return manual(f"value list has {len(items)} items, not a multiple of ColumnCount={ncols}")
        if bound < 1 or bound > ncols:
            return manual(f"BoundColumn={bound} is outside ColumnCount={ncols}")
        disp = _display_column(parse_widths(field_.column_widths), ncols, bound)
        rows = [items[i:i + ncols] for i in range(0, len(items), ncols)]
        opts = [{"value": r[bound - 1], "label": r[disp - 1]} for r in rows]
        return OptionsPlan(ctrl, key, "value_list", "implemented", "", rs, options=opts,
                           bound_column=bound, display_column=disp, column_count=ncols, limit_to_list=ltl)

    kind = (field_.row_source_kind or "").upper()
    if table is None:
        if kind in ("QUERY", "SQL") or rs.upper().startswith(("SELECT", "PARAMETERS")):
            what = "saved query" if kind == "QUERY" else "SQL statement"
            return manual(f"{what} row source: no proven backend endpoint/column list for it yet; "
                          "convert the query and expose it before wiring the dropdown")
        if "[" in rs and "forms!" in rs.lower():
            return manual("row source depends on another control's value (dependent dropdown) "
                          "- not converted yet")
        return manual("row source does not name a migrated table, a saved query, or a value list")

    if (getattr(table, "role", "") or "") in ("SYSTEM", "INTERNAL"):
        return manual(f"table '{table.name}' is a system/internal table with no generated endpoint")
    cols = list(table.columns)
    n = len(cols)
    if bound < 1 or bound > n:
        return manual(f"BoundColumn={bound} is outside the {n} columns of '{table.name}'")
    widths = parse_widths(field_.column_widths)
    disp = _display_column(widths, ncols or n, bound)
    if disp > n:
        return manual(f"display column {disp} is outside the {n} columns of '{table.name}'")
    fks = fk_columns(table)
    for label, idx in (("bound", bound), ("display", disp)):
        if cols[idx - 1].name in fks:
            return manual(f"{label} column '{cols[idx - 1].name}' is a foreign key (serialised as a nested "
                          "object); not supported as an option value/label")
    return OptionsPlan(ctrl, key, "table", "implemented", "", rs, table=table.name,
                       service=to_pascal(table.name),
                       value_key=to_key(cols[bound - 1].name), label_key=to_key(cols[disp - 1].name),
                       bound_column=bound, display_column=disp, column_count=ncols or n, limit_to_list=ltl)


def options_js(plans: list[OptionsPlan]) -> tuple[str, str]:
    """(imports, component-body JS) for the implemented plans of one screen.

    Table options are loaded once per mount through the real service, with
    loading/error state; value lists are static constants parsed from the source.
    Every control exposes ``optionsFor(key)`` -> [{value,label}] (the stored value is
    kept as an extra option when it is no longer in the list).
    """
    ok = [p for p in plans if p.status == "implemented"]
    if not ok:
        return "", ""
    imports, loaders, decls = [], [], []
    tables = {}
    for p in ok:
        if p.kind == "table":
            tables.setdefault(p.service, []).append(p)
    for svc in tables:
        imports.append(f"import {{ getAll as load{svc} }} from '../services/{svc}Service';")
    decls.append("    const [optionRows, setOptionRows] = useState({});")
    decls.append("    const [optionState, setOptionState] = useState({ loading: "
                 + ("true" if tables else "false") + ", error: null });")
    static = {p.field_key: p.options for p in ok if p.kind == "value_list"}
    decls.append(f"    const staticOptions = {json.dumps(static)};")
    spec = {p.field_key: {"service": p.service, "value": p.value_key, "label": p.label_key}
            for p in ok if p.kind == "table"}
    decls.append(f"    const optionSpec = {json.dumps(spec)};")
    if tables:
        loader_map = "{ " + ", ".join(f"{json.dumps(s)}: load{s}" for s in tables) + " }"
        loaders.append(
            "    useEffect(() => {\n"
            f"        const loaders = {loader_map};\n"
            "        let cancelled = false;\n"
            "        const services = [...new Set(Object.values(optionSpec).map((s) => s.service))];\n"
            "        Promise.all(services.map((s) => loaders[s]().then((rows) => [s, rows])))\n"
            "            .then((pairs) => { if (!cancelled) { setOptionRows(Object.fromEntries(pairs));\n"
            "                setOptionState({ loading: false, error: null }); } })\n"
            "            .catch((err) => { if (!cancelled) setOptionState({ loading: false,\n"
            "                error: err.response?.data?.message || err.message }); });\n"
            "        return () => { cancelled = true; };\n"
            "    }, []);")
    decls.append(
        "    const optionsFor = (key, current) => {\n"
        "        let opts = staticOptions[key];\n"
        "        if (!opts) {\n"
        "            const s = optionSpec[key];\n"
        "            opts = s ? (optionRows[s.service] || []).map((r) => ({ value: r[s.value], label: r[s.label] })) : [];\n"
        "        }\n"
        "        const has = current === undefined || current === null || current === '' ||\n"
        "            opts.some((o) => String(o.value) === String(current));\n"
        "        return has ? opts : [...opts, { value: current, label: String(current) }];\n"
        "    };")
    return "\n".join(imports) + "\n", "\n".join(decls) + "\n" + "\n".join(loaders) + "\n"
