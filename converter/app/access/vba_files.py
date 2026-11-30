"""Extraction from standalone VBA source files (no MS Access required).

Accepts exported VBA components (``.bas``, ``.cls``, ``.frm``, ``.txt``,
``.vba``) or a ``.zip`` containing them, and produces the same extraction
payload shape that :mod:`converter.app.access.extractor` produces, so the
rest of the pipeline (IR -> analysis -> DB/backend/frontend generation)
runs unchanged.

Because there is no database catalog, tables/columns/queries are inferred
from the SQL and recordset usage found in the VBA code.
"""
from __future__ import annotations

import json
import logging
import re
import zipfile
from pathlib import Path
from typing import Callable, Optional

logger = logging.getLogger("converter.vba_files")

VBA_EXTENSIONS = (".bas", ".cls", ".frm", ".vba", ".txt", ".vb")
VBA_UPLOAD_EXTENSIONS = VBA_EXTENSIONS + (".zip",)

_SQL_KEYWORDS = {
    "select", "where", "from", "into", "set", "values", "and", "or", "on",
    "inner", "left", "right", "join", "order", "group", "by", "as", "not",
    "null", "is", "in", "like", "between", "top", "distinct", "dual",
}

_DATA_EXT_RE = re.compile(r"\.(accdb|mdb|xlsx?|csv)$", re.I)


def is_vba_source(path: str | Path) -> bool:
    """True when ``path`` is a VBA file, a zip of VBA files or a staged VBA dir."""
    p = Path(path)
    if p.is_dir():
        return (p / ".vba_source").exists()
    return p.suffix.lower() in VBA_UPLOAD_EXTENSIONS


# --------------------------------------------------------------------- reading

def _read_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-16", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            if "\x00" not in text:
                return text
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def collect_vba_files(source: Path, work_dir: Path) -> list[Path]:
    """Expand zips and return every VBA source file under ``source``."""
    files: list[Path] = []
    candidates = [source] if source.is_file() else sorted(p for p in source.rglob("*") if p.is_file())
    for path in candidates:
        ext = path.suffix.lower()
        if ext == ".zip":
            target = work_dir / "unzipped" / path.stem
            target.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(path) as zf:
                for member in zf.infolist():
                    name = Path(member.filename)
                    if member.is_dir() or name.suffix.lower() not in VBA_EXTENSIONS:
                        continue
                    # Guard against path traversal inside the archive.
                    dest = (target / name.name).resolve()
                    if target.resolve() not in dest.parents:
                        continue
                    dest.write_bytes(zf.read(member))
                    files.append(dest)
        elif ext in VBA_EXTENSIONS:
            files.append(path)
    return files


# --------------------------------------------------------------------- parsing

def _strip_header(text: str) -> tuple[str, Optional[str], list[str]]:
    """Remove VBE export headers; return (code, VB_Name, form control names)."""
    vb_name = None
    m = re.search(r'^\s*Attribute\s+VB_Name\s*=\s*"([^"]+)"', text, re.M | re.I)
    if m:
        vb_name = m.group(1)

    controls: list[str] = []
    # .frm designer block: "Begin VB.TextBox txtName" / "Begin {GUID} Name"
    for cm in re.finditer(r"^\s*Begin\s+\S+\s+(\w+)\s*$", text, re.M | re.I):
        controls.append(cm.group(1))

    lines = text.splitlines()
    code_start = 0
    depth = 0
    for i, line in enumerate(lines):
        s = line.strip()
        low = s.lower()
        if low.startswith("version ") or low.startswith("object =") or low.startswith("attribute "):
            code_start = i + 1
            continue
        if low.startswith("begin ") or low == "begin":
            depth += 1
            code_start = i + 1
            continue
        if low == "end" and depth > 0:
            depth -= 1
            code_start = i + 1
            continue
        if depth > 0:
            code_start = i + 1
            continue
        if s and not low.startswith("attribute "):
            break
    code = "\n".join(lines[code_start:])
    code = "\n".join(l for l in code.splitlines() if not l.strip().lower().startswith("attribute vb_"))
    return code.strip("\n"), vb_name, controls


def _module_type(path: Path, name: str, code: str) -> str:
    ext = path.suffix.lower()
    if ext == ".frm" or name.startswith("Form_"):
        return "FORM"
    if name.startswith("Report_"):
        return "REPORT"
    if ext == ".cls" or name.lower().startswith("cls"):
        return "CLASS"
    return "STANDARD"


_PROC_RE = re.compile(
    r"^\s*(?:(Public|Private|Friend)\s+)?(?:Static\s+)?(Sub|Function|Property\s+(?:Get|Let|Set))\s+(\w+)",
    re.M | re.I,
)


def _procedures(code: str) -> list[dict]:
    return [{"name": m.group(3), "kind": m.group(2).split()[0].title(),
             "scope": (m.group(1) or "Public").title()} for m in _PROC_RE.finditer(code)]


def _sql_strings(code: str) -> list[str]:
    """Pull SQL statements out of string literals (handles "a" & _ "b" concatenation)."""
    joined = re.sub(r'"\s*&\s*_\s*\r?\n\s*"', "", code)
    joined = re.sub(r'"\s*&\s*"', "", joined)
    out = []
    for lit in re.findall(r'"((?:[^"]|"")*)"', joined):
        s = lit.replace('""', '"').strip()
        if re.match(r"(?is)^\s*(select|insert\s+into|update|delete|create\s+table)\b", s) and len(s) > 12:
            out.append(s)
    return out


def _clean_ident(name: str) -> str:
    return name.strip().strip("[]`\"'").strip()


def _infer_schema(modules: list[dict]) -> tuple[dict[str, dict], list[dict]]:
    """Infer tables -> columns and saved-query candidates from VBA code."""
    tables: dict[str, dict] = {}
    queries: list[dict] = []

    def table(name: str) -> Optional[dict]:
        n = _clean_ident(name)
        if not n or n.lower() in _SQL_KEYWORDS or not re.match(r"^[A-Za-z_][\w ]*$", n) or _DATA_EXT_RE.search(n):
            return None
        return tables.setdefault(n.lower(), {"name": n, "columns": {}})

    def col(t: Optional[dict], c: str):
        c = _clean_ident(c.split(".")[-1])
        if t is None or not c or c == "*" or c.lower() in _SQL_KEYWORDS or not re.match(r"^[A-Za-z_][\w ]*$", c):
            return
        t["columns"].setdefault(c.lower(), c)

    ident = r"(\[[^\]]+\]|\w+)"
    for mod in modules:
        code = mod["source"]
        for i, sql in enumerate(_sql_strings(code)):
            low = sql.lower()
            m = re.search(rf"(?is)create\s+table\s+{ident}\s*\((.*)\)", sql)
            if m:
                t = table(m.group(1))
                for part in re.split(r",(?![^()]*\))", m.group(2)):
                    w = part.strip().split()
                    if w and w[0].lower() not in ("constraint", "primary", "foreign", "unique"):
                        col(t, w[0])
                continue
            m = re.search(rf"(?is)insert\s+into\s+{ident}\s*\(([^)]*)\)", sql)
            if m:
                t = table(m.group(1))
                for c in m.group(2).split(","):
                    col(t, c)
            m = re.search(rf"(?is)^\s*update\s+{ident}\s+set\s+(.*?)(\swhere\s|$)", sql)
            if m:
                t = table(m.group(1))
                for c in re.findall(rf"{ident}\s*=", m.group(2)):
                    col(t, c)
            for m in re.finditer(rf"(?is)\b(?:from|join)\s+{ident}", sql):
                t = table(m.group(1))
                if low.lstrip().startswith("select") and t is not None:
                    sm = re.search(r"(?is)select\s+(?:distinct\s+|top\s+\d+\s+)?(.*?)\s+from\s", sql)
                    if sm and len(re.findall(r"(?i)\bfrom\b", sql)) == 1:
                        for c in sm.group(1).split(","):
                            c = re.split(r"(?i)\s+as\s+", c.strip())[0]
                            if re.match(r"^[\w\[\]. ]+$", c):
                                col(t, c)
            for c in re.findall(rf"(?is)\bwhere\s+{ident}\s*(?:=|<|>|like)", sql):
                tm = re.search(rf"(?is)\bfrom\s+{ident}", sql)
                if tm:
                    col(table(tm.group(1)), c)
            if low.lstrip().startswith("select"):
                queries.append({
                    "name": f"qry_{mod['name']}_{i + 1}",
                    "sql": sql,
                    "query_type": "SELECT",
                    "type": "SELECT",
                    "parameters": [],
                    "description": f"Inferred from VBA module {mod['name']}",
                })

        # OpenRecordset("tbl") + rs!Field / rs("Field")
        rs_table: dict[str, dict] = {}
        for m in re.finditer(r'(?i)set\s+(\w+)\s*=\s*\w+\.OpenRecordset\(\s*"([^"]+)"', code):
            target = m.group(2)
            if not re.match(r"(?i)\s*select\b", target):
                t = table(target)
                if t is not None:
                    rs_table[m.group(1).lower()] = t
        for var, t in rs_table.items():
            for c in re.findall(rf"(?i)\b{re.escape(var)}!(\[[^\]]+\]|\w+)", code):
                col(t, c)
            for c in re.findall(rf'(?i)\b{re.escape(var)}\(\s*"([^"]+)"\s*\)', code):
                col(t, c)
        # DLookup("Field", "Table", ...)
        for m in re.finditer(r'(?i)\bD(?:Lookup|Count|Sum|Max|Min|Avg|First|Last)\(\s*"([^"]+)"\s*,\s*"([^"]+)"', code):
            col(table(m.group(2)), m.group(1))
    return tables, queries


def _guess_type(col_name: str) -> tuple[str, int, int]:
    n = col_name.lower()
    if n == "id" or n.endswith("id") or n.endswith("_id"):
        return "Long Integer", 4, 4
    if any(k in n for k in ("date", "time", "dt_", "_dt")):
        return "Date/Time", 8, 8
    if any(k in n for k in ("amount", "price", "cost", "total", "salary", "rate")):
        return "Currency", 5, 8
    if any(k in n for k in ("qty", "quantity", "count", "num", "age")):
        return "Long Integer", 4, 4
    if n.startswith("is") or n.startswith("has") or n.endswith("flag") or n in ("active", "enabled"):
        return "Yes/No", 1, 1
    return "Short Text", 10, 255


def _table_payload(t: dict) -> dict:
    cols = list(t["columns"].values())
    base = re.sub(r"^(tbl_?|tb_?|t_)", "", t["name"], flags=re.I).lower()
    pk_names = {"id", f"{t['name'].lower()}id", f"{base}id", f"{base}_id",
                f"{base.rstrip('s')}id", f"{base.rstrip('s')}_id"}
    pk_existing = next((c for c in cols if c.lower() in pk_names), None)
    has_id = pk_existing is not None
    if not has_id:
        cols.insert(0, "ID")
    else:
        cols.remove(pk_existing)
        cols.insert(0, pk_existing)
    columns = []
    for i, c in enumerate(cols):
        access_type, dao, size = _guess_type(c)
        is_pk = i == 0
        columns.append({
            "name": c, "dao_type_code": 4 if is_pk else dao,
            "access_type": "AutoNumber" if is_pk and not has_id else access_type,
            "size": 4 if is_pk else size, "precision": None, "scale": None,
            "required": is_pk, "allow_null": not is_pk, "auto_number": is_pk and not has_id,
            "default_value": "", "validation_rule": None, "validation_text": None,
            "ordinal": i, "description": "Inferred from VBA source", "is_lookup": False,
            "is_multivalue": False, "is_attachment": False, "is_calculated": False,
            "calculated_expression": "", "is_hyperlink": False,
            "lookup_row_source": None, "lookup_row_source_type": None,
        })
    pk = next((c["name"] for c in columns if c["required"]), columns[0]["name"])
    return {
        "name": t["name"], "is_linked": False, "connect": None, "source_table_name": "",
        "row_count": 0, "description": "Inferred from VBA source code", "columns": columns,
        "indexes": [{"name": "PrimaryKey", "primary": True, "unique": True, "fields": [pk], "columns": [pk]}],
    }


def _manifest_entry(name: str, kind: str, ok: bool, errors: Optional[list] = None) -> dict:
    return {"name": name, "type": kind, "extractionStatus": "SUCCESS" if ok else "FAILED",
            "sourceAvailable": ok, "errors": errors or []}


# ------------------------------------------------------------------- entrypoint

def run_vba_extraction(source: str | Path, workdir: str | Path,
                       progress_cb: Optional[Callable[[dict], None]] = None) -> dict:
    """Build an extraction payload from VBA files. Writes ``extraction.json``."""
    source = Path(source)
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)

    def progress(stage: str, detail: str, **counts):
        logger.info("[VBA-EXTRACT] %-10s %s", stage.upper(), detail)
        if progress_cb:
            try:
                progress_cb({"stage": stage, "detail": detail, **counts})
            except Exception:
                pass

    progress("attached", f"Reading VBA sources from {source.name}")
    files = collect_vba_files(source, workdir)
    if not files:
        raise RuntimeError(
            "No VBA source files found. Upload .bas, .cls, .frm, .txt or a .zip of them.")
    progress("modules", f"Found {len(files)} VBA file(s)", vba_modules=0)

    modules: list[dict] = []
    forms: list[dict] = []
    warnings: list[str] = []
    manifest = {k: [] for k in ("tables", "queries", "forms", "reports", "macros", "vbaModules", "relationships")}
    dump_dir = workdir / "source" / "modules"
    dump_dir.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()

    for idx, path in enumerate(files, 1):
        try:
            text = _read_text(path)
            code, vb_name, controls = _strip_header(text)
            name = vb_name or path.stem
            mtype = _module_type(path, name, code)
            if mtype == "FORM" and not name.startswith("Form_"):
                name = f"Form_{name}"
            base = name
            n = 2
            while name.lower() in seen:
                name = f"{base}_{n}"
                n += 1
            seen.add(name.lower())
            procs = _procedures(code)
            ok = bool(code.strip())
            modules.append({
                "name": name, "module_type": mtype, "source": code,
                "extraction_strategy": "VBAFileUpload",
                "extraction_error": None if ok else "file contains no VBA code",
                "file_name": path.name, "procedures": procs,
            })
            (dump_dir / f"{re.sub(r'[^A-Za-z0-9_]', '_', name)}.txt").write_text(code, encoding="utf-8")
            manifest["vbaModules"].append(_manifest_entry(name, "VBA_MODULE", ok,
                                                          None if ok else ["empty module"]))
            if mtype == "FORM":
                form_name = name[len("Form_"):]
                forms.append({
                    "name": form_name, "record_source": None, "caption": form_name,
                    "has_module": True, "default_view": "Single Form",
                    "controls": [{"name": c, "control_type": "TextBox", "control_source": None}
                                 for c in controls],
                    "sections": [], "events": [p["name"] for p in procs if "_" in p["name"]],
                })
                manifest["forms"].append(_manifest_entry(form_name, "FORM", True))
            progress("modules",
                     f"[{idx}/{len(files)}] {path.name} -> {mtype} module '{name}' "
                     f"({len(procs)} procedures, {len(code.splitlines())} lines)",
                     vba_modules=len(modules), forms=len(forms), current=f"module:{name}")
        except Exception as exc:  # one bad file must not kill the job
            msg = f"{path.name}: could not be parsed: {exc}"
            warnings.append(msg)
            logger.warning("[VBA-EXTRACT] %s", msg)

    progress("tables", "Inferring tables & columns from embedded SQL / recordsets")
    inferred, queries = _infer_schema(modules)
    tables = [_table_payload(t) for t in inferred.values()]
    for t in tables:
        manifest["tables"].append(_manifest_entry(t["name"], "TABLE", True))
        logger.info("[VBA-EXTRACT] TABLE      %s (%d columns: %s)", t["name"], len(t["columns"]),
                    ", ".join(c["name"] for c in t["columns"]))
    for q in queries:
        manifest["queries"].append(_manifest_entry(q["name"], "QUERY", True))
    progress("queries", f"Inferred {len(tables)} tables and {len(queries)} SQL queries",
             tables=len(tables), queries=len(queries))
    if not tables:
        warnings.append("No table usage found in VBA code; database/backend output will be minimal.")

    payload = {
        "source_file": str(source),
        "source_kind": "vba_files",
        "database": {"name": source.stem, "file_format": "VBA", "access_version": None,
                     "connect": None, "startup": {}},
        "tables": tables, "relationships": [], "queries": queries, "forms": forms,
        "reports": [], "macros": [], "modules": modules, "source_dumps": {},
        "warnings": warnings, "table_data": {}, "manifest": manifest,
    }
    (workdir / "extraction.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    progress("finalizing",
             f"VBA extraction complete: {len(modules)} modules, {len(forms)} forms, "
             f"{len(tables)} tables, {len(queries)} queries",
             tables=len(tables), queries=len(queries), forms=len(forms),
             vba_modules=len(modules), macros=0, reports=0)
    return payload
