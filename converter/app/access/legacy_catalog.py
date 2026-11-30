"""Recover Access objects that modern MS Access cannot open (any Access file).

Why this exists
---------------
Modern Access (2010+) only lists/opens forms, reports, macros and modules
that are stored in its own project format. For several kinds of input the
COM extractor therefore sees *zero* objects even though they exist:

* Access 95/97 (Jet 3) ``.mdb`` / ``.mde`` — the Jet 3 -> Jet 4 compaction
  keeps the object *documents* but their designs stay in the Access 97 binary
  project format, which Access 2013+ refuses to load.
* Access 2000-2003 ``.mdb`` that are user-level secured (``MSysObjects`` not
  readable without the workgroup identity).
* ``.accde`` / ``.mde`` compiled by a different bitness (``import failed:
  created with the 64-bit version``) — the sandbox import fails.

DAO itself still sees every object: the ``Forms`` / ``Reports`` /
``Scripts`` / ``Modules`` containers list them, and ``MSysModules2`` holds
the Access 97 design + code-behind blobs. This module reads that catalogue
through DAO (64-bit ACE ``DAO.DBEngine.120`` first, 32-bit Jet
``DAO.DBEngine.36`` second, both via a child PowerShell so the bitness of
the Python process does not matter) and converts it into the same payload
shape ``AccessExtractor`` produces.

Recovered objects carry ``recovered_from="jet_binary"`` and
``extraction_status="PARTIAL"``: names, record sources, control names,
row-source SQL, captions and event wiring are recovered; compiled VBA
statements are *not* decompiled (only string literals and comments are) and
are flagged for manual review. Nothing is invented.
"""
from __future__ import annotations

import base64
import json
import logging
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("converter.access.legacy_catalog")

CONTAINER_KIND = {"Forms": "forms", "Reports": "reports", "Scripts": "macros", "Modules": "modules"}

_PS_SCRIPT = r"""
param([string]$Path, [string]$Mdw, [string]$ProgId)
$ErrorActionPreference = 'Stop'
$e = New-Object -ComObject $ProgId
$db = $null
if ($Mdw -and (Test-Path -LiteralPath $Mdw)) {
  try { $e.SystemDB = $Mdw; $ws = $e.CreateWorkspace('a2j', 'Admin', '', 2); $db = $ws.OpenDatabase($Path, $false, $true) } catch { $db = $null }
}
if ($null -eq $db) { $db = $e.OpenDatabase($Path, $false, $true) }
$out = [ordered]@{ engine = $ProgId; version = [string]$db.Version; containers = [ordered]@{}; tables = @(); blobs = @(); macros = @(); designs = @() }
foreach ($c in $db.Containers) {
  $docs = @()
  foreach ($d in $c.Documents) { $docs += [ordered]@{ name = [string]$d.Name; created = [string]$d.DateCreated; updated = [string]$d.LastUpdated } }
  $out.containers[[string]$c.Name] = $docs
}
foreach ($t in $db.TableDefs) { $out.tables += [string]$t.Name }
foreach ($q in $db.QueryDefs) { $out.tables += [string]$q.Name }
function B64($v) { if ($null -eq $v -or $v -is [DBNull]) { return $null }; return [Convert]::ToBase64String([byte[]]$v) }
try {
  $rs = $db.OpenRecordset('SELECT Name, Type, Form, Module, TypeInfo FROM MSysModules2', 4)
  while (-not $rs.EOF) {
    $out.blobs += [ordered]@{ name = [string]$rs.Fields.Item('Name').Value; type = [int]$rs.Fields.Item('Type').Value;
      form = (B64 $rs.Fields.Item('Form').Value); module = (B64 $rs.Fields.Item('Module').Value); typeinfo = (B64 $rs.Fields.Item('TypeInfo').Value) }
    $rs.MoveNext()
  }
} catch { $out.blobs_error = [string]$_ }
try {
  $rs = $db.OpenRecordset('SELECT Name, Type, LvExtra, LvProp FROM MSysObjects WHERE Type IN (-32768, -32764, -32766)', 4)
  while (-not $rs.EOF) {
    $t = [int]$rs.Fields.Item('Type').Value
    $row = [ordered]@{ name = [string]$rs.Fields.Item('Name').Value; type = $t; extra = (B64 $rs.Fields.Item('LvExtra').Value); prop = (B64 $rs.Fields.Item('LvProp').Value) }
    if ($t -eq -32766) { $out.macros += $row } else { $out.designs += $row }
    $rs.MoveNext()
  }
} catch { $out.macros_error = [string]$_ }
$db.Close()
# Object names can be non-ASCII (e.g. Portuguese 'DiálogoSalvarURL'); emit UTF-8.
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$out | ConvertTo-Json -Depth 6 -Compress
"""


def _powershell(bits: int) -> str:
    windir = os.environ.get("WINDIR", r"C:\Windows")
    sub = "SysWOW64" if bits == 32 else "System32"
    p = Path(windir) / sub / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    return str(p) if p.exists() else "powershell.exe"


def default_workgroup() -> Optional[str]:
    """Workgroup file used to read secured system tables as Admin (no password)."""
    env = os.environ.get("CONVERTER_ACCESS_MDW")
    if env and Path(env).exists():
        return env
    appdata = os.environ.get("APPDATA")
    if appdata:
        p = Path(appdata) / "Microsoft" / "Access" / "System.mdw"
        if p.exists():
            return str(p)
    return None


def read_catalog(db_path: str | Path, workdir: str | Path, timeout: int = 300) -> Optional[dict]:
    """Read the DAO catalogue of *db_path*; None if no DAO engine can open it."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    script = workdir / "_legacy_catalog.ps1"
    script.write_text(_PS_SCRIPT, encoding="utf-8")
    mdw = default_workgroup() or ""
    errors = []
    for bits, prog in ((64, "DAO.DBEngine.120"), (32, "DAO.DBEngine.120"), (32, "DAO.DBEngine.36")):
        try:
            proc = subprocess.run(
                [_powershell(bits), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                 "-File", str(script), "-Path", str(Path(db_path).resolve()), "-Mdw", mdw, "-ProgId", prog],
                capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        except Exception as exc:  # pragma: no cover - environment specific
            errors.append(f"{prog}/{bits}: {exc}")
            continue
        text = (proc.stdout or "").strip()
        if proc.returncode == 0 and text.startswith("{"):
            try:
                data = json.loads(text)
                data["bits"] = bits
                return data
            except ValueError as exc:
                errors.append(f"{prog}/{bits}: bad json {exc}")
        else:
            errors.append(f"{prog}/{bits}: {(proc.stderr or text).strip()[:300]}")
    logger.warning("legacy catalogue unavailable for %s: %s", db_path, " | ".join(errors))
    return None


# --------------------------------------------------------------- blob parsing

_SECTION_NAMES = {"detail", "formheader", "formfooter", "pageheader", "pagefooter",
                  "reportheader", "reportfooter", "groupheader0", "groupfooter0",
                  "groupheader1", "groupfooter1", "groupheader2", "groupfooter2",
                  # localised Access builds name the detail section in their language
                  "detalhe", "detalle", "détail", "dettaglio", "detailbereich", "detalj", "szczegóły"}
_FONT_NAMES = {"arial", "ms sans serif", "tahoma", "times new roman", "calibri", "verdana",
               "courier new", "ms serif", "system", "small fonts", "segoe ui"}
_EVENT = "[Event Procedure]"
_PREFIX_TYPES = (
    (("lst",), "ListBox"), (("cbo", "cmb", "combo"), "ComboBox"), (("txt", "text", "texto", "testo"), "TextBox"),
    (("cmd", "command", "btn", "comando", "befehl", "bouton", "botón", "boton"), "CommandButton"),
    (("lbl", "label", "rótulo", "rotulo", "etiqueta", "étiquette", "etichetta", "bezeichnungsfeld"), "Label"),
    (("chk", "check", "kontrollkästchen", "casilla", "caixa"), "CheckBox"), (("opt", "option", "opção", "opcion"), "OptionButton"),
    (("fra", "frame", "grp", "grupo"), "OptionGroup"),
    (("tgl", "toggle"), "ToggleButton"), (("child", "sub", "fsub", "frm"), "Subform"),
    (("line", "linha", "linea", "línea", "linie", "ligne"), "Line"),
    (("box", "rect", "retângulo", "rectángulo", "rechteck"), "Rectangle"), (("tabctl", "tab"), "TabControl"),
    (("page",), "Page"), (("img", "image"), "Image"), (("ole",), "BoundObjectFrame"),
)


def _strings(blob: Optional[bytes], min_len: int = 3) -> list[str]:
    """Printable runs from a Jet binary blob, with a 1-byte length prefix removed.

    Access 95/97 stores text in the database's ANSI code page, so accented
    characters (bytes 0xA0-0xFF) belong to the string: "Rótulo2" and
    "Formulário" must not be split at the accent.
    """
    if not blob:
        return []
    out = []
    for m in re.finditer(rb"[\x20-\x7e\xa0-\xff]{%d,}" % min_len, blob):
        s = m.group(0).decode("cp1252", errors="replace")
        if len(s) > 1 and ord(s[0]) == len(s) - 1:
            s = s[1:]
        out.append(s)
    return out


def _is_noise(s: str) -> bool:
    if len(s) < 2:
        return True
    if s.lower() in _FONT_NAMES:
        return True
    if re.fullmatch(r"(.)\1{3,}\w?", s):          # DDDDD / DDDDDJ
        return True
    if len(s) <= 4 and not re.fullmatch(r"[A-Za-z_]\w*", s):
        return True                                # j~6k, 7U`<
    return False


def _control_type(name: str, props: list[str], known_fields: set[str]) -> str:
    if props and props[0] == name and not name.lower().startswith(("lst", "cbo", "cmb", "chk", "opt")):
        return "TextBox"                      # "Name, ControlSource=Name": bound field
    low = name.lower()
    for prefixes, kind in _PREFIX_TYPES:
        for p in prefixes:
            # Hungarian prefix: "cmdSave", "lstMenu", "Command66", "Label7"
            if low.startswith(p) and (len(name) == len(p) or not name[len(p)].islower()):
                return kind
    if any(p.upper().startswith("SELECT") for p in props):
        return "ComboBox"
    if name in known_fields or any(p in known_fields for p in props) or (props and props[0] == name):
        return "TextBox"
    if props and props[0].startswith("="):
        return "TextBox"
    return "Unknown"


# Twip geometry used when a design blob carries no readable positions.
_LBL_W, _FLD_W, _ROW_H, _GAP, _LEFT = 1800, 3600, 330, 90, 120
_FIELD_TYPES = {"TextBox", "ComboBox", "ListBox", "CheckBox", "OptionButton",
                "ToggleButton", "OptionGroup", "BoundObjectFrame"}
_BUTTON_TYPES = {"CommandButton"}


def synthesize_layout(controls: list[dict], caption: str = "",
                      extras: Optional[list] = None) -> bool:
    """Give geometry-less controls a readable form layout (in twips).

    Access 95/97 designs are stored in a binary format whose control
    coordinates cannot be decoded reliably, so a conventional layout is
    generated from the controls themselves: header caption, one labelled row
    per data control, subforms full-width, command buttons in a footer row.
    Controls that already carry geometry are left untouched. Drawing-only
    decorations (field labels, caption) go to *extras*, never into
    *controls*, so control counts and generated code are unaffected.
    Returns True when any geometry was synthesised.
    """
    def placed(c):
        try:
            return float(c.get("width") or 0) > 0 and float(c.get("height") or 0) > 0
        except (TypeError, ValueError):
            return False

    todo = [c for c in controls if not placed(c) and not c.get("layout_skipped")]
    if not todo:
        return False
    if extras is None:
        extras = []
    names = {c.get("name") for c in controls}
    full_w = _LBL_W + _GAP + _FLD_W
    width = _LEFT + full_w

    def kind(c):
        t = c.get("control_type") or "Unknown"
        if t == "Unknown" and (c.get("control_source") or c.get("default_value")):
            return "TextBox"
        return t

    def drawable(c):
        t = kind(c)
        if t == "Unknown" and not (c.get("caption") or c.get("events")):
            c["layout_skipped"] = True  # name-only entries: nothing to draw
            return False
        if t == "Label" and not c.get("caption"):
            c["layout_skipped"] = True
            return False
        return True

    # Labels attached to a field: "lblX"/"X_Label" by name, otherwise the
    # label stored right after (Access 97 order) or before a field.
    attached: dict[int, dict] = {}
    used: set[int] = set()
    for c in todo:
        if kind(c) == "Label":
            n = str(c.get("name") or "")
            for target in (n[3:] if n.lower().startswith("lbl") else None,
                           n[:-6] if n.endswith("_Label") else None):
                if target and target in names:
                    tgt = next(x for x in controls if x.get("name") == target)
                    attached[id(tgt)] = c
                    used.add(id(c))
    for i, c in enumerate(todo):
        if kind(c) not in _FIELD_TYPES or id(c) in attached:
            continue
        for j in (i + 1, i - 1):
            if 0 <= j < len(todo):
                lab = todo[j]
                if kind(lab) == "Label" and id(lab) not in used and lab.get("caption") \
                        and lab.get("section") == c.get("section"):
                    attached[id(c)] = lab
                    used.add(id(lab))
                    break

    has_sections = any(c.get("section") is not None for c in todo)
    groups: dict[int, list] = {}
    for c in todo:
        sec = c.get("section")
        if sec is None:
            sec = 2 if (not has_sections and kind(c) in _BUTTON_TYPES) else 0
        groups.setdefault(int(sec), []).append(c)

    def flow(items, sec):
        x, y = _LEFT, _GAP
        for c in items:
            if id(c) in used or not drawable(c):
                continue
            label = str(c.get("caption") or c.get("name") or "")
            w = max(1200, 110 * len(label)) if kind(c) in _BUTTON_TYPES | {"Label"} else _FLD_W
            w = min(w, full_w)
            if x > _LEFT and x + w > width:
                x, y = _LEFT, y + _ROW_H + 60 + _GAP
            c.update(left=x, top=y, width=w, height=_ROW_H + 60, section=sec)
            x += w + _GAP

    def rows(items, sec):
        y = _GAP
        pending_buttons: list = []

        def flush():
            nonlocal y
            if pending_buttons:
                x = _LEFT
                for b in pending_buttons:
                    bw = min(full_w, max(1200, 110 * len(str(b.get("caption") or b.get("name") or ""))))
                    if x > _LEFT and x + bw > width:
                        x, y = _LEFT, y + _ROW_H + 60 + _GAP
                    b.update(left=x, top=y, width=bw, height=_ROW_H + 60, section=sec)
                    x += bw + _GAP
                y += _ROW_H + 60 + _GAP
                pending_buttons.clear()

        for c in items:
            if id(c) in used or not drawable(c):
                continue
            t = kind(c)
            if t in _BUTTON_TYPES:
                pending_buttons.append(c)
                continue
            flush()
            if t in ("Subform", "TabControl", "ListBox", "CustomControl"):
                h = _ROW_H * (4 if t == "ListBox" else 6)
                c.update(left=_LEFT, top=y, width=full_w, height=h, section=sec)
            elif t in ("Label", "Line", "Rectangle", "Image", "Page"):
                lines = max(1, len(str(c.get("caption") or "")) // 60 + 1) if t == "Label" else 1
                h = _ROW_H * lines if t != "Line" else 30
                c.update(left=_LEFT, top=y, width=full_w, height=h, section=sec)
            else:
                lbl = attached.get(id(c))
                if lbl is None:
                    lbl = {"name": f"{c.get('name')}_Label", "control_type": "Label",
                           "caption": c.get("control_source") or c.get("name"), "synthesized": True}
                    extras.append(lbl)
                fw = _ROW_H if t in ("CheckBox", "OptionButton") else _FLD_W
                h = _ROW_H * 3 if t == "OptionGroup" else _ROW_H
                lbl.update(left=_LEFT, top=y, width=_LBL_W, height=_ROW_H, section=sec)
                c.update(left=_LEFT + _LBL_W + _GAP, top=y, width=fw, height=h, section=sec)
            y += h + _GAP
        flush()

    for sec, items in groups.items():
        (rows if sec == 0 else flow)(items, sec)

    if caption and 1 not in groups and not any(c.get("name") == "FormCaption" for c in extras):
        extras.append({"name": "FormCaption", "control_type": "Label", "caption": caption,
                       "left": _LEFT, "top": _GAP, "width": full_w, "height": _ROW_H + 60,
                       "section": 1, "synthesized": True})
    return True


# ------------------------------------------------- Access 95/97 design records
# Design blobs are a sequence of records; each string property is stored as
# <slot byte><length byte>[<u16 length> when length byte is 0xFF]<ANSI text>.
# The slot meaning is positional within the record: for the form record
# 0xDC = RecordSource and 0xDD = Caption; for a control 0xDC = Name,
# 0xDD = ControlSource (data controls) or Caption (labels/buttons),
# 0xDF = event property or section name, 0xE7 = DefaultValue,
# 0xEF/0xE9 = ActiveX class.
_SLOT_NAME, _SLOT_TEXT, _SLOT_EVENT, _SLOT_DEFAULT = 0xDC, 0xDD, 0xDF, 0xE7
_SLOT_OLECLASS = (0xE9, 0xEF)
_HEADER_WORDS = ("header", "cabe", "kopf", "encabez", "en-t", "intestaz", "nagłów")
_FOOTER_WORDS = ("footer", "rodap", "fuß", "fuss", "pie", "pied", "piè", "stopka")


def _nested_record(chunk: bytes) -> bool:
    """A false-positive record whose payload swallows real Name/Text records."""
    for k in range(len(chunk) - 3):
        if chunk[k] in (_SLOT_NAME, _SLOT_TEXT):
            ln = chunk[k + 1]
            seg = chunk[k + 2:k + 2 + ln]
            if 2 <= ln < 0x80 and len(seg) == ln and all(0x20 <= b <= 0x7E for b in seg[:min(ln, 6)]) \
                    and re.match(rb"[A-Za-z\[]", seg):
                return True
    return False


def _records(blob: Optional[bytes]) -> list[tuple[int, str]]:
    """Decode (slot, text) string records from an Access 95/97 design blob."""
    if not blob:
        return []
    out: list[tuple[int, str]] = []
    i, n = 0, len(blob)
    while i < n - 2:
        slot, ln, start = blob[i], blob[i + 1], i + 2
        if ln == 0xFF and i + 3 < n:
            ln, start = blob[i + 2] | (blob[i + 3] << 8), i + 4
        end = start + ln
        if slot >= 0xC0 and 2 <= ln <= 8000 and end <= n:
            chunk = blob[start:end]
            if all(0x20 <= b <= 0x7E or b >= 0xA0 or b in (0x0D, 0x0A) for b in chunk) \
                    and re.search(rb"[A-Za-z]", chunk) and chunk.count(b"\xff") < len(chunk) // 2 \
                    and not _nested_record(chunk):
                out.append((slot, chunk.decode("cp1252", errors="replace")))
                i = end
                continue
        i += 1
    return out


def _section_id(label: str, ordinal: int, total: int) -> int:
    low = label.lower()
    if any(w in low for w in _HEADER_WORDS):
        return 1
    if any(w in low for w in _FOOTER_WORDS):
        return 2
    if low in _SECTION_NAMES:
        return 0
    return 0 if total == 1 else ([1, 0, 2][ordinal] if ordinal < 3 else 0)


def _parse_records(recs: list[tuple[int, str]], objects: set[str]) -> Optional[dict]:
    """Form properties + controls from decoded records; None if not a design."""
    if not any(s == _SLOT_NAME for s, _ in recs):
        return None
    objects_lc = {o.lower(): o for o in objects}
    form: dict[str, Any] = {"record_source": None, "caption": None, "events": {}}
    controls: list[dict] = []
    current: Optional[dict] = None
    section: Optional[int] = None
    def _is_section(t: str) -> bool:
        low = t.lower()
        return bool(re.fullmatch(r"[^\W\d][\w]*", t)) and (
            low in _SECTION_NAMES or any(w in low for w in _HEADER_WORDS + _FOOTER_WORDS))

    section_labels = [t for s, t in recs if s == _SLOT_EVENT and _is_section(t)]
    seen_sections = 0
    for slot, text in recs:
        if slot == _SLOT_EVENT and text in section_labels:
            section = _section_id(text, seen_sections, len(section_labels))
            seen_sections += 1
            current = None
            continue
        if section is None:                      # form-level record
            if slot == _SLOT_NAME and not form["record_source"]:
                form["record_source"] = objects_lc.get(text.strip("[]").lower(), text)
            elif slot == _SLOT_TEXT and not form["caption"]:
                form["caption"] = text
            elif slot == _SLOT_EVENT and text == _EVENT:
                form["events"].setdefault("OnLoad", _EVENT)
            continue
        if slot == _SLOT_NAME:
            current = {"name": text, "control_type": _control_type(text, [], set()),
                       "events": {}, "control_source": None, "caption": None,
                       "section": section, "recovered_from": "jet_binary"}
            controls.append(current)
            continue
        if current is None:
            continue
        t = current["control_type"]
        is_event = text == _EVENT or (text.startswith("=") and text.rstrip().endswith(")")
                                      and t in ("CommandButton", "Image", "ToggleButton", "Label"))
        if slot == _SLOT_TEXT and not is_event:
            if text == current["name"] and t not in ("Label",):
                current["control_source"] = text      # bound field named after its column
                current["control_type"] = "TextBox"
            elif t in ("Label", "CommandButton", "ToggleButton", "CheckBox", "OptionButton", "Page"):
                current["caption"] = text.replace("&&", "\x00").replace("&", "").replace("\x00", "&")
            else:
                current["control_source"] = text
                if t == "Unknown":
                    current["control_type"] = "TextBox"
        elif is_event:
            order = (["OnClick"] if t in ("CommandButton", "Label", "Image", "ToggleButton")
                     else ["AfterUpdate", "OnDblClick", "OnClick", "OnEnter", "OnExit"])
            for ev in order:
                if ev not in current["events"]:
                    current["events"][ev] = text
                    break
        elif text in ("Table/Query", "Value List", "Field List"):
            current["row_source_type"] = text
            if t == "Unknown":
                current["control_type"] = "ComboBox"
        elif text.upper().startswith(("SELECT", "PARAMETERS", "TRANSFORM")) or (
                current.get("row_source_type") and not current.get("row_source")
                and text.strip("[]").lower() in objects_lc):
            current["row_source"] = text
        elif re.fullmatch(r"\d+(\.\d+)?(cm|\"|in)?(;\d+(\.\d+)?(cm|\"|in)?)+", text):
            current["column_widths"] = text
        elif slot == _SLOT_DEFAULT:
            current["default_value"] = text
            if t == "Unknown":
                current["control_type"] = "TextBox"
        elif slot in _SLOT_OLECLASS and "." in text:
            current["control_type"] = "CustomControl"
            current["ole_class"] = text
        elif t == "Subform" and text in objects and not current.get("source_object"):
            current["source_object"] = text
    for c in controls:
        if c["control_type"] == "Unknown" and c["name"].lower().endswith("txt"):
            c["control_type"] = "TextBox"
    form["controls"] = controls
    return form

def _parse_design(name: str, form_blob: Optional[bytes], typeinfo: Optional[bytes],
                  objects: set[str], is_report: bool) -> dict:
    """Recover record source, caption and controls from an Access 97 design blob."""
    parsed = _parse_records(_records(form_blob), objects)
    if parsed is not None:
        result = {
            "name": name,
            "record_source": parsed["record_source"],
            "caption": parsed["caption"],
            "controls": parsed["controls"],
            "events": parsed["events"],
            "recovered_from": "jet_binary",
            "extraction_status": "PARTIAL",
            "layout_extras": [],
        }
        result["layout_synthesized"] = synthesize_layout(
            result["controls"], result["caption"] or name, result["layout_extras"])
        if not is_report:
            result["is_subform"] = name.lower().startswith(("sub", "fsub")) or bool(re.search(r"(SF\d*|Sub)$", name))
            result["parent_links"] = {}
        else:
            result.update({"groups": [], "summary_fields": [], "subreports": [
                c.get("source_object") for c in result["controls"] if c.get("source_object")]})
        return result
    names = [s for s in _strings(typeinfo) if not _is_noise(s)]
    control_names = [n for n in names if n.lower() not in _SECTION_NAMES]
    raw = [s for s in _strings(form_blob) if not _is_noise(s)]
    objects_lc = {o.lower(): o for o in objects}
    if not control_names:
        # No code-behind => no TypeInfo name list. Control names are then the
        # identifier-shaped strings that look like Access control names: a
        # known type prefix (any UI language) or the default "<Type><n>".
        first_section = next((i for i, s in enumerate(raw) if s.lower() in _SECTION_NAMES), 0)
        for s in raw[first_section + 1:]:
            if (re.fullmatch(r"[^\W\d]\w{1,63}", s) and s.lower() not in _SECTION_NAMES
                    and s.lower() not in objects_lc and s not in control_names
                    and (_control_type(s, [], set()) != "Unknown" or re.search(r"[^\W\d]\d+$", s))):
                control_names.append(s)

    # Header = everything before the first section/control name.
    stop = next((i for i, s in enumerate(raw) if s.lower() in _SECTION_NAMES or s in control_names), len(raw))
    header = raw[:stop]
    record_source = None
    for s in header:
        if s.upper().startswith(("SELECT", "PARAMETERS")):
            record_source = s
            break
        if s.strip("[]").lower() in objects_lc:
            record_source = objects_lc[s.strip("[]").lower()]
            break
    caption = next((s for s in header if " " in s and s != record_source and s != _EVENT
                    and not s.upper().startswith("SELECT") and "." not in s.split(" ")[0]), None)
    form_events = {"OnLoad": _EVENT} if _EVENT in header else {}

    # Field names of the record source help classify bound controls.
    fields = set()
    for s in header:
        if "." in s and s.split(".")[0].lower() in objects_lc:
            fields.add(s.split(".", 1)[1])

    controls = []
    # A control name immediately repeated is "Name, ControlSource" (bound
    # field with the same name), not the start of a second control.
    positions = [i for i, s in enumerate(raw)
                 if s in control_names and not (i > 0 and raw[i - 1] == s)]
    for k, pos in enumerate(positions):
        cname = raw[pos]
        if any(c["name"] == cname for c in controls):
            continue
        end = positions[k + 1] if k + 1 < len(positions) else len(raw)
        props = [p for p in raw[pos + 1:end] if p.lower() not in _SECTION_NAMES]
        ctype = _control_type(cname, props, fields)
        ctl: dict[str, Any] = {"name": cname, "control_type": ctype, "events": {},
                               "control_source": None, "row_source": None, "row_source_type": None,
                               "caption": None, "recovered_from": "jet_binary"}
        n_events = sum(1 for p in props if p == _EVENT)
        if n_events:
            ev = ["OnClick"] if ctype in ("CommandButton", "Label", "Image") else ["AfterUpdate", "OnDblClick", "OnClick"]
            for e in ev[:n_events]:
                ctl["events"][e] = _EVENT
        for p in props:
            if p == _EVENT:
                continue
            if p in ("Table/Query", "Value List", "Field List"):
                ctl["row_source_type"] = p
            elif p.upper().startswith(("SELECT", "PARAMETERS")) or (
                    ctype in ("ListBox", "ComboBox") and p.strip("[]").lower() in objects_lc and not ctl["row_source"]):
                ctl["row_source"] = p
            elif re.fullmatch(r"\d+(\.\d+)?(;\d+(\.\d+)?)+", p):
                ctl["column_widths"] = p
            elif p.startswith("=") and ctype in ("CommandButton", "Image", "ToggleButton"):
                ctl["events"].setdefault("OnClick", p)   # =Function() expression handler
            elif p.startswith("="):
                ctl["control_source"] = p
            elif p.startswith('"') and p.endswith('"'):
                ctl["default_value"] = p
            elif ctype in ("Label", "CommandButton", "Page", "CheckBox", "OptionButton", "ToggleButton") \
                    and not ctl["caption"] and (" " in p or not re.fullmatch(r"[A-Za-z_]\w*\d*", p)):
                ctl["caption"] = p.lstrip("&")
            elif ctype == "Subform" and p in objects:
                ctl["source_object"] = p
            elif ctype not in ("Label", "CommandButton", "Line", "Rectangle", "Page", "TabControl") \
                    and not ctl["control_source"] and re.fullmatch(r"[A-Za-z_][\w ]*", p) \
                    and (p == cname or p in fields or ctype in ("TextBox", "CheckBox", "ComboBox")):
                ctl["control_source"] = p
        controls.append(ctl)
    # Controls known only from TypeInfo (no properties in the design blob).
    for cname in control_names:
        if not any(c["name"] == cname for c in controls):
            controls.append({"name": cname, "control_type": _control_type(cname, [], fields),
                             "events": {}, "recovered_from": "jet_binary"})

    result = {
        "name": name,
        "record_source": record_source or None,
        "caption": caption,
        "controls": controls,
        "events": form_events,
        "recovered_from": "jet_binary",
        "extraction_status": "PARTIAL",
    }
    result["layout_extras"] = []
    result["layout_synthesized"] = synthesize_layout(controls, caption or name, result["layout_extras"])
    if not is_report:
        result["is_subform"] = name.lower().startswith(("sub", "fsub")) or bool(re.search(r"(SF\d*|Sub)$", name))
        result["parent_links"] = {}
    else:
        result.update({"groups": [], "summary_fields": [], "subreports": [
            c.get("source_object") for c in controls if c.get("source_object")]})
    return result


def _guess_typeinfo(blob: bytes) -> bytes:
    """Synthesize a TypeInfo-like list: identifier strings that look like control names."""
    names = []
    for s in _strings(blob):
        if _is_noise(s) or s in names or s.lower() in _SECTION_NAMES:
            continue
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", s) and any(
                s.lower().startswith(p) and (len(s) == len(p) or not s[len(p)].islower())
                for prefixes, _ in _PREFIX_TYPES for p in prefixes):
            names.append(s)
    return b"\x00".join(n.encode("latin-1") for n in names)


def _module_text(name: str, module_blob: Optional[bytes]) -> str:
    """Comment-only VBA: what is readable from compiled Access 97 p-code.

    Compiled statements cannot be decompiled without Access 97, so only
    string literals/comments are surfaced — clearly labelled — and the
    module is flagged for manual review. No executable code is fabricated.
    """
    lits = []
    for s in _strings(module_blob, 4):
        s = s.strip().rstrip("'").strip()
        if _is_noise(s) or s.startswith(("_VBA_", "Attribut")) or s in lits:
            continue
        lits.append(s)
    head = [f"' {name}: recovered from an Access 95/97 binary module (p-code).",
            "' MANUAL REVIEW: statements could not be decompiled by modern Access;",
            "' the lines below are the string literals and comments found in the module.", "'"]
    return "\n".join(head + [f"'   {s}" for s in lits]) + "\n"


def recover_objects(catalog: dict) -> dict[str, list[dict]]:
    """Turn a DAO catalogue into payload lists for forms/reports/macros/modules."""
    containers = catalog.get("containers") or {}
    objects = set(catalog.get("tables") or [])
    for docs in containers.values():
        objects.update(d.get("name") for d in docs or [] if d.get("name"))
    blobs = {b.get("name"): b for b in catalog.get("blobs") or []}
    # Forms/reports without code-behind keep their design in MSysObjects.
    designs = {(d.get("type"), d.get("name")): d for d in catalog.get("designs") or []}
    dec = lambda v: base64.b64decode(v) if v else None
    out: dict[str, list[dict]] = {"forms": [], "reports": [], "macros": [], "modules": []}

    for cont, kind in CONTAINER_KIND.items():
        for doc in containers.get(cont) or []:
            name = doc.get("name") or ""
            if not name or name.startswith(("~", "MSys")):
                continue
            if kind in ("forms", "reports"):
                b = blobs.get(("Form_" if kind == "forms" else "Report_") + name) or {}
                design_blob, type_blob = dec(b.get("form")), dec(b.get("typeinfo"))
                if not design_blob:
                    d = designs.get((-32768 if kind == "forms" else -32764, name)) or {}
                    design_blob = (dec(d.get("extra")) or b"") + b"\x00" + (dec(d.get("prop")) or b"")
                    if not type_blob and design_blob.strip(b"\x00"):
                        # No TypeInfo: control names are the identifier-like
                        # strings that are followed by property values.
                        type_blob = _guess_typeinfo(design_blob)
                item = _parse_design(name, design_blob, type_blob, objects, kind == "reports")
                if b.get("module"):
                    item["has_module"] = True
                    item["module"] = ("Form_" if kind == "forms" else "Report_") + name
                    item["module_source"] = _module_text(item["module"], dec(b.get("module")))
                else:
                    item["has_module"] = False
                if not b and not item["controls"] and not item["record_source"]:
                    item["extraction_status"] = "NAME_ONLY"
                out[kind].append(item)
            elif kind == "macros":
                m = next((x for x in catalog.get("macros") or [] if x.get("name") == name), {})
                strings = [s for s in _strings(dec(m.get("extra"))) + _strings(dec(m.get("prop")))
                           if not _is_noise(s)]
                out["macros"].append({
                    "name": name, "is_autoexec": name.lower() == "autoexec",
                    "source": None, "recovered_from": "jet_binary",
                    "recovered_strings": strings[:200],
                    "extraction_status": "PARTIAL" if strings else "NAME_ONLY",
                })
            else:
                b = blobs.get(name) or {}
                out["modules"].append({
                    "name": name, "module_type": "STANDARD",
                    "source": _module_text(name, dec(b.get("module"))) if b.get("module") else "",
                    "extraction_strategy": "JetBinaryRecovery",
                    "recovered_from": "jet_binary",
                })
    return out


def merge_recovered(payload: dict, recovered: dict[str, list[dict]], manifest_entry=None) -> dict[str, int]:
    """Add recovered objects that the COM extraction missed (by name, case-insensitive)."""
    added: dict[str, int] = {}
    warnings = payload.setdefault("warnings", [])
    manifest = payload.setdefault("manifest", {})
    for kind, items in recovered.items():
        have = {str(o.get("name", "")).lower() for o in payload.get(kind) or []}
        if kind == "modules":
            have |= {str(o.get("module", "")).lower() for o in payload.get("forms") or []}
            have |= {str(o.get("module", "")).lower() for o in payload.get("reports") or []}
        n = 0
        for item in items:
            if item["name"].lower() in have:
                continue
            payload.setdefault(kind, []).append(item)
            n += 1
            if manifest_entry is not None:
                manifest.setdefault(kind, []).append(manifest_entry(
                    item["name"], kind[:-1].upper(), "PARTIAL", False,
                    ["recovered from the legacy binary catalogue; verify behaviour manually"]))
        # Form/report code-behind recovered with the design must also be in
        # the module inventory (same contract as the COM path).
        if kind in ("forms", "reports"):
            for item in items:
                if item.get("has_module") and item.get("module_source") and \
                        item["module"].lower() not in {str(m.get("name", "")).lower() for m in payload.get("modules") or []}:
                    payload.setdefault("modules", []).append({
                        "name": item["module"], "module_type": kind[:-1].upper(),
                        "source": item["module_source"], "extraction_strategy": "JetBinaryRecovery",
                        "recovered_from": "jet_binary"})
                    added["modules"] = added.get("modules", 0) + 1
        if n:
            added[kind] = added.get(kind, 0) + n
    if added:
        warnings.append(
            "Recovered objects modern MS Access could not open (legacy/secured/foreign-bitness file): "
            + ", ".join(f"{v} {k}" for k, v in added.items())
            + ". Designs are partial and VBA statements are not decompiled; review before go-live.")
    return added


def recover_into(payload: dict, db_path: str | Path, workdir: str | Path, manifest_entry=None) -> dict[str, int]:
    """Read the catalogue of *db_path* and merge anything COM missed into *payload*."""
    catalog = read_catalog(db_path, workdir)
    if not catalog:
        return {}
    payload.setdefault("database", {})["legacy_catalog"] = {
        "engine": catalog.get("engine"), "bits": catalog.get("bits"), "version": catalog.get("version"),
        "blobs_error": catalog.get("blobs_error"),
    }
    return merge_recovered(payload, recover_objects(catalog), manifest_entry)
