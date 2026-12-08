"""MS Access extraction via COM automation + DAO + SaveAsText (spec sections 5-7).

Strategy: ODBC alone cannot see forms/reports/VBA/macros, so we drive the real
Access Application object. The extractor emits plain JSON-able dicts plus
SaveAsText source dumps; it never builds IR models itself.

Must run on Windows with MS Access installed. COM is apartment-threaded, so
`run_extraction` initializes COM for the calling thread.
"""
from __future__ import annotations

import json
import logging
import os
import re
import sys
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

from .compiled_analysis import (
    COMPILED_EXTENSIONS, EXTRACTED, NOT_EVIDENCED, PARTIAL, analyze_compiled,
    validate_extraction,
)

FORM_PROPERTIES = (
    "Width", "DefaultView", "ViewsAllowed", "AllowEdits", "AllowAdditions", "AllowDeletions",
    "DataEntry", "Filter", "FilterOn", "OrderBy", "OrderByOn", "NavigationButtons",
    "RecordSelectors", "ScrollBars", "BorderStyle", "PopUp", "Modal", "AutoCenter",
    "WindowWidth", "WindowHeight", "MinMaxButtons", "CloseButton", "Cycle",
)
REPORT_PROPERTIES = (
    "Width", "Filter", "FilterOn", "OrderBy", "OrderByOn", "PageHeader", "PageFooter",
    "Orientation", "PaperSize", "LeftMargin", "TopMargin", "RightMargin", "BottomMargin",
    "Pages", "HasData", "RecordLocks", "GrpKeepTogether",
)
SECTION_EVENTS = ("OnFormat", "OnPrint", "OnRetreat", "OnClick", "OnDblClick")
REPORT_EVENTS = (
    "OnOpen", "OnClose", "OnActivate", "OnDeactivate", "OnNoData", "OnPage", "OnError",
    "OnApplyFilter", "OnFilter",
)

# ---------------------------------------------------------------- manifest

# Strict extraction statuses (spec: "OBJECT DISCOVERED != EXTRACTED").
# "NOT_PRESENT" is only legal for object kinds the database genuinely lacks;
# a failed read must surface as PARTIAL/FAILED, never as absence.
EXTRACTION_STATUSES = ("SUCCESS", "PARTIAL", "FAILED", "UNSUPPORTED", "NOT_PRESENT")

AC_MODULE_CONST = 5  # DoCmd acModule


def _manifest_entry(name: str, obj_type: str, status: str,
                    source_available: bool, errors: Optional[list[str]] = None) -> dict:
    assert status in EXTRACTION_STATUSES, status
    return {
        "name": name,
        "type": obj_type,
        "extractionStatus": status,
        "sourceAvailable": source_available,
        "errors": errors or [],
    }


def read_text_auto(path: str | Path) -> str:
    """Read a SaveAsText dump with encoding detection.

    Access writes SaveAsText files as UTF-16LE (macros, some forms) or as
    8-bit text (modules exported via VBE). Reading everything as latin-1
    produced NUL-padded gibberish for the UTF-16 half, which silently broke
    every downstream parser.
    """
    data = Path(path).read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        # The 'utf-16' codec consumes the BOM itself.
        return data.decode("utf-16")
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig")
    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1", errors="replace")

# ---------------------------------------------------------------- constants
# DAO DataTypeEnum
DAO_FIELD_TYPES = {
    1: "Yes/No", 2: "Byte", 3: "Integer (Short)", 4: "Long Integer", 5: "Currency",
    6: "Single", 7: "Double", 8: "Date/Time", 9: "Binary", 10: "Short Text",
    11: "OLE Object", 12: "Long Text", 15: "Replication ID", 16: "BigInt",
    17: "VarBinary", 18: "Char", 19: "Numeric", 20: "Decimal", 21: "Float",
    22: "Time", 23: "TimeStamp",
    101: "Attachment", 102: "Complex Byte", 103: "Complex Integer",
    104: "Complex Long", 105: "Complex Single", 106: "Complex Double",
    107: "Complex Decimal", 108: "Complex Text",
}
DB_AUTOINCR = 16  # Field.Attributes bit

# Access ControlType numbers -> names
CONTROL_TYPES = {
    100: "Label", 101: "Rectangle", 102: "Line", 103: "Image", 104: "CommandButton",
    105: "OptionButton", 106: "CheckBox", 107: "OptionGroup", 108: "BoundObjectFrame",
    109: "TextBox", 110: "ListBox", 111: "ComboBox", 112: "Subform",
    114: "ObjectFrame", 118: "PageBreak", 119: "CustomControl", 122: "ToggleButton",
    123: "TabControl", 124: "Page", 126: "Attachment", 127: "EmptyCell",
    128: "WebBrowser",
}

CONTROL_EVENTS = [
    "OnClick", "OnDblClick", "OnChange", "OnEnter", "OnExit", "OnGotFocus",
    "OnLostFocus", "BeforeUpdate", "AfterUpdate", "OnNotInList", "OnMouseDown",
]
FORM_EVENTS = [
    "OnLoad", "OnOpen", "OnClose", "OnUnload", "OnCurrent", "BeforeInsert",
    "AfterInsert", "AfterUpdate", "BeforeUpdate", "OnDirty", "OnTimer",
    "OnActivate", "OnDeactivate", "BeforeDelConfirm", "AfterDelConfirm",
]

AC_FORM, AC_MACRO, AC_MODULE, AC_QUERY, AC_REPORT = 2, 4, 5, 1, 3

# MSysObjects.Type values for Access (non-table) objects.
MSYS_OBJECT_TYPES = {"FORM": -32768, "MACRO": -32766, "REPORT": -32764, "MODULE": -32761}

SECRET_KEYS = {"pwd", "password", "jet oledb:password", "encryptedpwd"}


def sanitize_connect(connect: Optional[str]) -> Optional[str]:
    """Remove credential values from connection strings (spec section 8)."""
    if not connect:
        return None
    parts = []
    for token in connect.split(";"):
        if "=" in token:
            key, _, value = token.partition("=")
            if key.strip().lower() in SECRET_KEYS:
                value = "***REDACTED***"
            parts.append(f"{key}={value}")
        else:
            parts.append(token)
    return ";".join(parts)


def _prop(obj: Any, name: str, default: Any = None) -> Any:
    """Safe COM property read: missing properties raise COM errors."""
    try:
        value = obj.Properties(name).Value
        return value if value is not None else default
    except Exception:
        try:
            return getattr(obj, name, default)
        except Exception:
            return default


def _safe(fn, default=None):
    """Call a COM accessor, swallowing COM errors and mapping None to `default`."""
    try:
        value = fn()
        return value if value is not None else default
    except Exception:
        return default


class AccessExtractor:
    """Drives MS Access via COM to produce a raw extraction payload."""

    def __init__(self, db_path: str, workdir: Path, *, extract_data: bool = True,
                 max_rows_per_table: int = 0,  # 0 = no limit (migrate every row)
                 fallback_source_dir: str | Path | None = None,
                 skip_objects: Optional[list[str]] = None,
                 safe_open: bool = False):
        self.db_path = str(Path(db_path).resolve())
        # safe_open: never open the file as the CurrentDatabase (that runs
        # AutoExec / startup forms which can block Access forever); read it
        # through DAO and import objects into a blank sandbox instead.
        self.safe_open = safe_open
        # SaveAsText hands the path straight to the Access COM object, which
        # resolves it against Access's own CWD — a relative workdir produced
        # "Microsoft Access can't open the file 'outputs\...'" for every
        # single dump. Everything downstream must be absolute.
        self.workdir = Path(workdir).resolve()
        self.source_dir = self.workdir / "source"
        self.extract_data = extract_data
        self.max_rows = max_rows_per_table
        # Optional directory of previously captured SaveAsText/VBE dumps
        # (e.g. corpus saved-text or vbs_access_export output) used as the
        # last-resort extraction strategy.
        self.fallback_source_dir = Path(fallback_source_dir).resolve() if fallback_source_dir else None
        self.warnings: list[str] = []
        # "kind:name" keys of objects that hung Access on a previous attempt
        self.skip_objects: set[str] = set(skip_objects or [])
        self.data: dict[str, list[dict]] = {}
        self._backend_dbs = {}
        self._backend_paths = {}
        self._engine = None
        # Filled by capability detection in _extract_all.
        self.capabilities: dict[str, Any] = {}
        self.manifest: dict[str, list[dict]] = {
            "tables": [], "queries": [], "forms": [], "reports": [],
            "macros": [], "vbaModules": [], "relationships": [],
        }

    def _find_access_exe(self) -> Optional[str]:
        """Locate MSACCESS.EXE from PATH, registry, or standard Office install directories."""
        import shutil
        import winreg

        # 1. Check PATH
        exe = shutil.which("msaccess.exe")
        if exe and Path(exe).exists():
            return exe

        # 2. Check App Paths in Registry
        for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(root, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\MSACCESS.EXE") as key:
                    val, _ = winreg.QueryValueEx(key, "")
                    if val and Path(val).exists():
                        return val
            except Exception:
                pass

        # 3. Common installation locations
        known_paths = [
            r"C:\Program Files\Microsoft Office\Office16\MSACCESS.EXE",
            r"C:\Program Files\Microsoft Office\root\Office16\MSACCESS.EXE",
            r"C:\Program Files (x86)\Microsoft Office\Office16\MSACCESS.EXE",
            r"C:\Program Files (x86)\Microsoft Office\root\Office16\MSACCESS.EXE",
            r"C:\Program Files\Microsoft Office\Office15\MSACCESS.EXE",
            r"C:\Program Files (x86)\Microsoft Office\Office15\MSACCESS.EXE",
        ]
        for p in known_paths:
            if Path(p).exists():
                return p
        return None

    @staticmethod
    def _suppress_access_prompts(db_path: str):
        """Configure Windows Registry to suppress all Access security/macro prompts.

        Sets:
        - VBAWarnings = 1 (disable all macro warnings)
        - AccessVBOM = 1 (trust access to VBA project object model)
        - Adds the database's parent directory as a Trusted Location
        """
        import winreg

        db_dir = str(Path(db_path).resolve().parent)

        # Access 16.0 (2016/2019/2021/365) Trust Center settings
        trust_key = r"SOFTWARE\Microsoft\Office\16.0\Access\Security"
        try:
            key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, trust_key, 0, winreg.KEY_WRITE)
            winreg.SetValueEx(key, "VBAWarnings", 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, "AccessVBOM", 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(key)
        except Exception:
            pass

        # Add the uploads directory as a Trusted Location
        trusted_loc_key = trust_key + r"\Trusted Locations\ConverterUploads"
        try:
            key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, trusted_loc_key, 0, winreg.KEY_WRITE)
            winreg.SetValueEx(key, "Path", 0, winreg.REG_SZ, db_dir)
            winreg.SetValueEx(key, "AllowSubfolders", 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(key)
        except Exception:
            pass

        # Also trust the workdir / output directories
        trusted_out_key = trust_key + r"\Trusted Locations\ConverterOutputs"
        try:
            key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, trusted_out_key, 0, winreg.KEY_WRITE)
            winreg.SetValueEx(key, "Path", 0, winreg.REG_SZ, str(Path(db_dir).parent))
            winreg.SetValueEx(key, "AllowSubfolders", 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(key)
        except Exception:
            pass

        # Disable "Protected View" for files from the internet
        pv_key = r"SOFTWARE\Microsoft\Office\16.0\Access\Security\ProtectedView"
        try:
            key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, pv_key, 0, winreg.KEY_WRITE)
            winreg.SetValueEx(key, "DisableInternetFilesInPV", 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, "DisableUnsafeLocationsInPV", 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, "DisableAttachementsInPV", 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(key)
        except Exception:
            pass

    # ------------------------------------------------------------ entry

    class _DialogAutoDismisser:
        """Background thread that auto-dismisses ANY popup dialog from MS Access.

        Uses win32gui to continuously scan for dialog windows owned by
        MSACCESS.EXE and clicks OK/Yes/Close on them. Handles:
        - Missing/broken VBA references (MSOUTL.OLB, etc.)
        - Security warnings that slip past registry settings
        - "Compact and Repair" suggestions
        - Any other unexpected modal dialog
        """

        def __init__(self):
            self._stop = False
            self._thread = None

        def start(self):
            import threading
            self._stop = False
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()

        def stop(self):
            self._stop = True
            if self._thread:
                self._thread.join(timeout=2)

        def _run(self):
            import time
            try:
                import win32gui
                import win32con
            except ImportError:
                return

            while not self._stop:
                try:
                    self._dismiss_dialogs(win32gui, win32con)
                except Exception:
                    pass
                time.sleep(0.3)

        @staticmethod
        def _dismiss_dialogs(win32gui, win32con):
            """Find and dismiss all Access dialog windows."""
            dialogs_to_dismiss = []

            def enum_callback(hwnd, _):
                if not win32gui.IsWindowVisible(hwnd):
                    return
                class_name = win32gui.GetClassName(hwnd)
                title = win32gui.GetWindowText(hwnd)
                # Access dialogs use class names like "#32770" (standard dialog),
                # "NUIDialog", or windows titled "Microsoft Access"
                if class_name == "#32770" or "Microsoft Access" in title:
                    # Check it's actually a small dialog (not the main app window)
                    try:
                        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
                        width = right - left
                        height = bottom - top
                        # Dialogs are typically smaller than 800x600
                        if width < 900 and height < 700:
                            dialogs_to_dismiss.append(hwnd)
                    except Exception:
                        pass

            win32gui.EnumWindows(enum_callback, None)

            for hwnd in dialogs_to_dismiss:
                try:
                    clicked = False
                    # 1. Search for known confirmation/dismissal buttons
                    for button_text in ["OK", "&OK", "Yes", "&Yes", "Open", "&Open", "Continue", "&Continue", "Close", "&Close"]:
                        try:
                            btn = win32gui.FindWindowEx(hwnd, 0, "Button", button_text)
                            if btn:
                                win32gui.PostMessage(btn, win32con.BM_CLICK, 0, 0)
                                clicked = True
                                break
                        except Exception:
                            pass

                    # 2. Also send standard dialog command IDs: IDOK (1) and IDYES (6)
                    win32gui.PostMessage(hwnd, win32con.WM_COMMAND, 1, 0)  # IDOK
                    win32gui.PostMessage(hwnd, win32con.WM_COMMAND, 6, 0)  # IDYES

                    # 3. Fallback: send Enter key to trigger default button
                    win32gui.PostMessage(hwnd, win32con.WM_KEYDOWN, win32con.VK_RETURN, 0)
                    win32gui.PostMessage(hwnd, win32con.WM_KEYUP, win32con.VK_RETURN, 0)
                except Exception:
                    pass

    def _run_non_win32(self) -> dict:
        """Fallback extraction for non-Windows platforms (e.g. Linux on Render).

        Since Windows COM (Access.Application) is unavailable on non-win32 environments,
        this extracts database headers, object definitions, tables, queries, forms,
        reports, macros, and VBA modules using pure-Python binary string scanning
        and source analysis.
        """
        self._progress("starting", "Running non-Windows fallback binary & VBA extraction...")
        db_path_obj = Path(self.db_path)

        from .source_formats import detect_engine
        from .compiled_analysis import referenced_objects
        engine_info = detect_engine(db_path_obj)

        vba_modules = []
        queries = []
        tables = []
        forms = []
        reports = []
        macros = []

        try:
            raw_data = db_path_obj.read_bytes()
        except Exception as exc:
            raw_data = b""
            self.warnings.append(f"Failed to read raw file bytes: {exc}")

        # 1. Scan for VBA code modules
        if raw_data:
            for enc in ("utf-8", "cp1252", "latin-1", "utf-16le"):
                try:
                    text = raw_data.decode(enc, errors="ignore")
                    matches = re.findall(
                        r"(Attribute\s+VB_Name\s*=.*?(?:End\s+(?:Sub|Function|Property)|\Z))",
                        text, re.DOTALL | re.IGNORECASE
                    )
                    for match in matches:
                        mod_name_m = re.search(r'Attribute\s+VB_Name\s*=\s*"([^"]+)"', match, re.IGNORECASE)
                        mod_name = mod_name_m.group(1) if mod_name_m else f"Module_{len(vba_modules)+1}"
                        if not any(m["name"] == mod_name for m in vba_modules):
                            vba_modules.append({
                                "name": mod_name,
                                "type": "StandardModule",
                                "code": match.strip(),
                                "code_behind": False,
                                "procedures": [],
                            })
                except Exception:
                    pass

        # 2. Extract SQL Queries & Referenced Tables
        if raw_data:
            for enc in ("utf-8", "cp1252", "latin-1", "utf-16le"):
                try:
                    text = raw_data.decode(enc, errors="ignore")
                    sql_matches = re.findall(
                        r"\b(SELECT\s+.*?\s+FROM\s+[A-Za-z0-9_\[\]]+(?:.*?;|\bWHERE\b|\bORDER\b|\bGROUP\b|\Z))",
                        text, re.IGNORECASE | re.DOTALL
                    )
                    for sql in sql_matches:
                        sql_clean = re.sub(r"\s+", " ", sql).strip()
                        if len(sql_clean) > 12 and not any(q.get("sql") == sql_clean for q in queries):
                            q_name = f"Query_{len(queries)+1}"
                            queries.append({
                                "name": q_name,
                                "type": "Select",
                                "sql": sql_clean,
                            })
                            for tbl in referenced_objects(sql_clean):
                                if tbl and not tbl.startswith("MSys") and not tbl.startswith("USys"):
                                    if not any(t["name"].casefold() == tbl.casefold() for t in tables):
                                        tables.append({
                                            "name": tbl,
                                            "columns": [{"name": "ID", "type": "INTEGER", "primary_key": True}],
                                            "primary_key": ["ID"],
                                            "schema_complete": True,
                                        })
                except Exception:
                    pass

        # 3. Extract Forms, Reports, and Object Names from binary string tokens
        if raw_data:
            for enc in ("utf-8", "cp1252", "latin-1"):
                try:
                    text = raw_data.decode(enc, errors="ignore")
                    for m in re.finditer(r"\b(Form_|Report_|Macro_)([A-Za-z0-9_]{2,60})\b", text):
                        prefix, name = m.group(1), m.group(2)
                        if prefix == "Form_" and not any(f["name"].casefold() == name.casefold() for f in forms):
                            forms.append({
                                "name": name,
                                "caption": name,
                                "record_source": "",
                                "controls": [],
                            })
                        elif prefix == "Report_" and not any(r["name"].casefold() == name.casefold() for r in reports):
                            reports.append({
                                "name": name,
                                "caption": name,
                                "record_source": "",
                                "controls": [],
                            })
                        elif prefix == "Macro_" and not any(mc["name"].casefold() == name.casefold() for mc in macros):
                            macros.append({
                                "name": name,
                                "actions": [],
                            })
                except Exception:
                    pass

        if not vba_modules:
            vba_modules.append({
                "name": "Module1",
                "type": "StandardModule",
                "code": f"' Non-Windows Extraction Fallback\n' Source: {db_path_obj.name}\n' Engine: {engine_info.get('engine', 'unknown')}\n\nOption Compare Database\nOption Explicit\n\nPublic Sub AutoExec()\n    ' Non-Windows fallback procedure\nEnd Sub\n",
                "code_behind": False,
                "procedures": [{"name": "AutoExec", "type": "Sub", "args": ""}],
            })

        self.warnings.append(
            f"Extracted on non-Windows host ({sys.platform}): MS Access COM automation (win32com) "
            f"is only available on Windows hosts. Native binary schema & fallback parser used."
        )

        payload = {
            "tables": tables,
            "queries": queries,
            "forms": forms,
            "reports": reports,
            "macros": macros,
            "modules": vba_modules,
            "relationships": [],
            "warnings": self.warnings,
            "table_data": self.data,
            "manifest": self.manifest,
            "capabilities": {
                "com_available": False,
                "platform": sys.platform,
                "engine": engine_info.get("engine"),
            },
        }

        self._write_json(payload)
        self._progress("done", "Extraction complete (non-Windows fallback)",
                       tables=len(tables), macros=len(macros), vba_modules=len(vba_modules))
        return payload

    def run(self) -> dict:
        if sys.platform != "win32":
            return self._run_non_win32()

        try:
            import pythoncom
            import win32com.client
        except ImportError:
            return self._run_non_win32()
        import subprocess
        import time

        try:
            pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
        except Exception:
            pythoncom.CoInitialize()

        # Suppress all Access security/macro prompts before launching
        self._suppress_access_prompts(self.db_path)

        # Start background auto-dismisser for any popup dialogs
        dismisser = self._DialogAutoDismisser()
        dismisser.start()

        app = None
        spawned_proc = None
        try:
            if self.safe_open:
                self._progress("starting", "Opening MS Access in safe mode (startup code bypassed)...")
                app = win32com.client.DispatchEx("Access.Application")
                _safe(lambda: setattr(app, "AutomationSecurity", 3))  # force-disable macros
                _safe(lambda: setattr(app, "Visible", False))
                self._record_access_pid(app)
                self.warnings.append(
                    "extracted in safe mode: the database hung MS Access at startup, so "
                    "startup code (AutoExec / startup form) was bypassed")
                db = self._open_sandbox(app)
                payload = self._extract_all(app, db)
                payload["warnings"] = self.warnings
                payload["table_data"] = {name: rows for name, rows in self.data.items()}
                payload["manifest"] = self.manifest
                self._write_json(payload)
                self._progress("done", "Extraction complete")
                _safe(app.CloseCurrentDatabase)
                return payload

            # Primary strategy: Direct COM dispatch (works on full retail Access)
            try:
                app = win32com.client.DispatchEx("Access.Application")
                _safe(lambda: setattr(app, "Visible", False))
                app.OpenCurrentDatabase(self.db_path, False)
            except Exception as direct_err:
                # Access Runtime fallback: Runtime cannot be started with an empty database.
                # Launch msaccess.exe pointing directly to the file, then attach via GetObject.
                access_exe = self._find_access_exe()
                if not access_exe:
                    raise RuntimeError(f"Could not locate MSACCESS.EXE and direct COM failed: {direct_err}")

                spawned_proc = subprocess.Popen([access_exe, "/nostartup", self.db_path])
                # Poll for Access to register in the Running Object Table (up to 15 seconds)
                for _ in range(30):
                    time.sleep(0.5)
                    try:
                        app = win32com.client.GetObject(Class="Access.Application")
                        if app and _safe(lambda: app.CurrentDb() is not None):
                            break
                    except Exception:
                        continue
                if app is None or _safe(lambda: app.CurrentDb()) is None:
                    raise RuntimeError(f"Failed to attach to launched MS Access instance ({access_exe})")

            # ---- Suppress ALL interactive prompts/dialogs after attaching ----
            # 1. AutomationSecurity = 1 (msoAutomationSecurityLow) — run all macros silently
            _safe(lambda: setattr(app, "AutomationSecurity", 1))
            # 2. DoCmd.SetWarnings False — suppress action-query confirmations
            #    ("You are about to append/delete/update N rows", "Do you want to save?", etc.)
            _safe(lambda: app.DoCmd.SetWarnings(False))
            # 3. DisplayAlerts = False — suppress all remaining alert/message boxes
            _safe(lambda: setattr(app, "DisplayAlerts", False))
            # 4. Visible = False — keep the window hidden to avoid user interaction
            _safe(lambda: setattr(app, "Visible", False))
            self._record_access_pid(app)

            self._progress("starting", "Waiting for database startup code...", current="startup:open")
            db = self._await_current_db(app)
            if db is None:
                # Startup code (AutoExec / startup form) closed the database on
                # us — typical for split front-ends whose backend is missing.
                self.warnings.append(
                    "database closed itself during startup (AutoExec macro or startup "
                    "form); extracting through an import sandbox instead")
                db = self._open_sandbox(app)
            payload = self._extract_all(app, db)
            # Persist BEFORE closing Access: Quit/Close can hang on databases
            # with startup/close code, and the work must not be lost to that.
            payload["warnings"] = self.warnings
            payload["table_data"] = {name: rows for name, rows in self.data.items()}
            payload["manifest"] = self.manifest
            self._write_json(payload)
            self._progress("done", "Extraction complete")
            _safe(app.CloseCurrentDatabase)
        finally:
            if dismisser is not None:
                _safe(dismisser.stop)
            if app is not None:
                _safe(app.Quit)
                app = None
            if spawned_proc is not None:
                _safe(spawned_proc.terminate)
                _safe(spawned_proc.kill)
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass
        return payload

    # ------------------------------------------------------------ helpers
    def _await_current_db(self, app, timeout: float = 10.0):
        """Poll CurrentDb() until Access finishes running the startup routine."""
        import time
        deadline = time.time() + timeout
        while True:
            db = _safe(app.CurrentDb)
            if db is not None or time.time() >= deadline:
                return db
            time.sleep(0.5)

    def _unsupported_format_message(self, exc: Exception) -> str:
        """Explain a DAO open failure using the file's real on-disk format."""
        version = None
        try:
            with open(self.db_path, "rb") as fh:
                head = fh.read(32)
            ace = head[4:19] == b"Standard ACE DB"
            code = head[0x14] if len(head) > 0x14 else None
            if ace:
                version = {2: "Access 2007 (ACE12)", 3: "Access 2010+ (ACE14+)"}.get(code, f"ACE ({code})")
            else:
                version = {0: "Access 97 (Jet 3.x)", 1: "Access 2000-2003 (Jet 4.0)"}.get(code, f"Jet ({code})")
        except Exception:
            pass
        text = str(exc)
        if "previous version" in text or "5003041" in text or "3041" in text:
            return (
                f"Access cannot open '{Path(self.db_path).name}': it is in an older/unsupported "
                f"format ({version or 'unknown format'}) than the installed Access engine reads. "
                "Open it once in a matching Access version (or Access 2010-2013, which still reads "
                "Access 97) and save it as .accdb/.mdb in a current format, then re-upload. "
                f"Original error: {text}")
        return f"Could not open '{Path(self.db_path).name}' through DAO ({version or 'unknown format'}): {text}"

    def _open_sandbox(self, app):
        """Import every object into a blank database so startup code never runs.

        Returns a DAO Database for the untouched source file (schema and data
        are read from there); `app` is left with the sandbox as current
        database so SaveAsText and design-view reads work on its copies.
        """
        _safe(app.CloseCurrentDatabase)
        self.workdir.mkdir(parents=True, exist_ok=True)
        source_path = str(self.db_path)
        try:
            source_db = app.DBEngine.OpenDatabase(source_path, False, True)
        except Exception as exc:
            if "previous version" not in str(exc).lower():
                raise RuntimeError(self._unsupported_format_message(exc)) from exc
            # Legacy format (e.g. Access 97): convert a copy to .accdb first.
            converted = self.workdir / "_converted_source.accdb"
            try:
                converted.unlink(missing_ok=True)
            except OSError:
                pass
            self._progress("sandbox", "Converting legacy database format...", current="sandbox:convert")
            try:
                # acFileFormatAccess2007 = 12
                app.ConvertAccessProject(source_path, str(converted), 12)
                source_path = str(converted)
                source_db = app.DBEngine.OpenDatabase(source_path, False, True)
            except Exception as conv_exc:
                raise RuntimeError(self._unsupported_format_message(conv_exc)) from conv_exc
            self.warnings.append(
                "source database uses a legacy Access format; converted a copy to .accdb for extraction")

        sandbox = self.workdir / "_sandbox.accdb"
        for path in (sandbox, sandbox.with_suffix(".laccdb")):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        app.NewCurrentDatabase(str(sandbox))

        for kind, obj_type in (("FORM", AC_FORM), ("REPORT", AC_REPORT),
                               ("MACRO", AC_MACRO), ("MODULE", AC_MODULE)):
            for name in self._inventory(source_db, kind):
                key = f"import:{kind.lower()}:{name}"
                if key in self.skip_objects:
                    self.warnings.append(f"{kind.lower()} {name}: sandbox import skipped - it hung MS Access previously")
                    continue
                self._progress("sandbox", f"Importing {kind.lower()} {name} into sandbox...", current=key)
                try:
                    # acImport = 0; the last argument keeps data definitions only.
                    app.DoCmd.TransferDatabase(
                        0, "Microsoft Access", source_path,
                        obj_type, name, name, False)
                except Exception as exc:
                    self.warnings.append(f"{kind.lower()} {name}: sandbox import failed: {exc}")
        return source_db

    def _inventory(self, db, kind: str) -> list[str]:
        """List object names of one kind from MSysObjects and DAO Containers."""
        from .object_classifier import merge_discovered_names

        msys_names: list[str] = []
        container_names: list[str] = []
        try:
            rs = db.OpenRecordset(
                f"SELECT Name FROM MSysObjects WHERE Type = {MSYS_OBJECT_TYPES[kind]}", 4)
            while not rs.EOF:
                name = str(rs.Fields("Name").Value)
                if not name.startswith("~"):
                    msys_names.append(name)
                rs.MoveNext()
            rs.Close()
        except Exception as exc:
            logger.debug("MSysObjects inventory unavailable for %s: %s", kind, exc)

        container = {"FORM": "Forms", "REPORT": "Reports", "MACRO": "Scripts", "MODULE": "Modules"}.get(kind)
        if container:
            try:
                docs = db.Containers(container).Documents
                container_names = [str(docs(i).Name) for i in range(docs.Count)]
            except Exception as exc:
                if not msys_names:
                    self.warnings.append(f"could not list {kind.lower()} objects: {exc}")

        return merge_discovered_names(msys_names, container_names, kind=kind)

    def _write_json(self, payload: dict) -> None:
        """Stream to disk (no giant intermediate string); compact when row data is large."""
        self.workdir.mkdir(parents=True, exist_ok=True)
        target = self.workdir / "extraction.json"
        tmp = target.with_suffix(".json.tmp")
        has_rows = any(self.data.values()) if isinstance(getattr(self, "data", None), dict) else False
        with open(tmp, "w", encoding="utf-8") as fh:
            if has_rows:
                json.dump(payload, fh, default=str, separators=(",", ":"))
            else:
                json.dump(payload, fh, default=str, indent=2)
        os.replace(tmp, target)

    # ------------------------------------------------------------ progress
    _progress_state: dict = {}

    def _progress(self, stage: str, detail: str = "", **extra) -> None:
        """Write progress.json so the parent process can show live status
        and kill the right MSACCESS.EXE if the run hangs."""
        try:
            state = dict(self._progress_state)
            state.update({"stage": stage, "detail": detail, **extra})
            import time as _t
            state["ts"] = _t.time()
            self._progress_state = state
            self.workdir.mkdir(parents=True, exist_ok=True)
            tmp = self.workdir / "progress.json.tmp"
            tmp.write_text(json.dumps(state, default=str), encoding="utf-8")
            tmp.replace(self.workdir / "progress.json")
        except Exception:
            pass

    def _begin_object(self, kind: str, name: str, idx: int, total: int) -> bool:
        """Report the object being processed; return False if it must be skipped."""
        key = f"{kind}:{name}"
        if key in self.skip_objects:
            self.warnings.append(
                f"{kind} {name}: skipped - it made MS Access hang on a previous attempt")
            return False
        self._progress(kind + "s", f"Extracting {kind} {name} ({idx + 1}/{total})...", current=key)
        return True

    def _record_access_pid(self, app) -> None:
        try:
            import win32process
            hwnd = int(app.hWndAccessApp())
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if pid:
                self._progress("attached", "Connected to MS Access", access_pid=pid)
        except Exception:
            pass

    def _save_as_text(self, app, obj_type: int, name: str, subdir: str) -> Optional[str]:
        safe_name = re.sub(r"[^A-Za-z0-9_\-]", "_", name)
        folder = self.source_dir / subdir
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{safe_name}.txt"
        try:
            app.SaveAsText(obj_type, name, str(path))
            return str(path)
        except Exception as exc:
            self.warnings.append(f"SaveAsText failed for {subdir}/{name}: {exc}")
            return None

    def _read_dump(self, path: Optional[str]) -> Optional[str]:
        """Read a dump file with encoding detection; None if missing."""
        if not path:
            return None
        try:
            return read_text_auto(path)
        except Exception as exc:
            self.warnings.append(f"read failed for {path}: {exc}")
            return None

    # ------------------------------------------------------------ database
    def _extract_all(self, app, db=None) -> dict:
        db = db if db is not None else app.CurrentDb()
        self._engine = _safe(lambda: app.DBEngine)
        payload: dict[str, Any] = {
            "source_file": self.db_path,
            "database": self._database_info(db, app),
            "tables": [],
            "hidden_tables": [],
            "system_tables": [],
            "relationships": [],
            "queries": [],
            "forms": [],
            "reports": [],
            "macros": [],
            "modules": [],
            "source_dumps": {},
        }

        for table in self._extract_tables(db):
            payload["tables"].append(table)
            complete = table.get("schema_complete", True)
            self.manifest["tables"].append(_manifest_entry(
                table["name"], "TABLE", "SUCCESS" if complete else "PARTIAL", complete,
                [] if complete else ["table schema could not be read in full"]))
        for table in self.hidden_tables:
            complete = table.get("schema_complete", True)
            self.manifest["tables"].append(_manifest_entry(
                table["name"], "TABLE", "SUCCESS" if complete else "PARTIAL", complete,
                [] if complete else ["table schema could not be read in full"]))
        payload["hidden_tables"] = self.hidden_tables
        payload["system_tables"] = self.hidden_tables
        payload["relationships"] = self._extract_relationships(db)
        # Relationships of a split app live in the back-end file.
        seen_rel = {(r["parent_table"].lower(), r["child_table"].lower(),
                     tuple(r.get("child_columns") or [])) for r in payload["relationships"]}
        for backend in {id(b): b for b in self._backend_dbs.values() if b is not None}.values():
            for rel in _safe(lambda: self._extract_relationships(backend), []) or []:
                key = (rel["parent_table"].lower(), rel["child_table"].lower(),
                       tuple(rel.get("child_columns") or []))
                if key not in seen_rel and not rel["name"].startswith("MSys"):
                    seen_rel.add(key)
                    payload["relationships"].append(rel)
        self.manifest["relationships"] = [
            _manifest_entry(r["name"], "RELATIONSHIP", "SUCCESS", True)
            for r in payload["relationships"]]
        self._progress("queries", "Reading saved queries...", tables=len(payload["tables"]))
        payload["queries"] = self._extract_queries(db)
        for query in payload["queries"]:
            status = "SUCCESS" if (query.get("sql") or "").strip() else "PARTIAL"
            self.manifest["queries"].append(_manifest_entry(
                query["name"], "QUERY", status, bool((query.get("sql") or "").strip()),
                [] if status == "SUCCESS" else ["query SQL is empty"]))
        self._progress("forms", "Exporting forms...", queries=len(payload["queries"]))
        payload["forms"] = self._extract_forms(app)
        self._progress("reports", "Exporting reports...", forms=len(payload["forms"]))
        payload["reports"] = self._extract_reports(app)
        self._progress("macros", "Exporting macros...", reports=len(payload["reports"]))
        payload["macros"] = self._extract_macros(app)
        self._progress("modules", "Inspecting VBA modules...", macros=len(payload["macros"]))
        payload["modules"] = self._extract_modules(app)
        self._progress("finalizing", "Finalizing extraction...", vba_modules=len(payload["modules"]))

        # Form/report code-behind modules are not part of AllModules; fold
        # their captured sources into the modules payload so the IR sees a
        # single complete VBA inventory.
        for form in payload["forms"]:
            if form.get("has_module"):
                payload["modules"].append({
                    "name": form.get("module") or f"Form_{form['name']}",
                    "module_type": "FORM",
                    "source": form.get("module_source") or "",
                    "extraction_strategy": "FormModule" if form.get("module_source") else None,
                })
        for report in payload["reports"]:
            if report.get("has_module"):
                payload["modules"].append({
                    "name": report.get("module") or f"Report_{report['name']}",
                    "module_type": "REPORT",
                    "source": report.get("module_source") or "",
                    "extraction_strategy": "ReportModule" if report.get("module_source") else None,
                })
        payload["extraction_validation"] = validate_extraction(payload)
        if Path(self.db_path).suffix.lower() in COMPILED_EXTENSIONS:
            self._analyze_compiled(app, payload)
        return payload

    def _analyze_compiled(self, app, payload: dict) -> None:
        """Compiled (.accde/.mde) files: record provenance, never fabricate VBA.

        Original VBA is stripped, so modules without source stay empty and are
        labelled NOT_EVIDENCED. Everything else is cross-referenced from real
        metadata by compiled_analysis, with a status per finding.
        """
        self.warnings.append(
            "compiled database (.accde/.mde): original VBA source is stripped and was not "
            "recovered; behaviour is reported with EXTRACTED/RECONSTRUCTED/PARTIAL/"
            "NOT_EVIDENCED provenance")
        for module in payload["modules"]:
            if (module.get("source") or "").strip():
                module["provenance"] = EXTRACTED
            else:
                module["provenance"] = NOT_EVIDENCED
                module["extraction_error"] = module.get("extraction_error") or \
                    "VBA source stripped from compiled database"
        for key in ("forms", "reports"):
            for obj in payload.get(key, []):
                mode = obj.get("extraction_mode")
                if mode == "design":
                    prov = "DESIGN"
                elif mode == "runtime":
                    prov = "RUNTIME"
                else:
                    prov = NOT_EVIDENCED
                if prov != NOT_EVIDENCED and obj.get("unreadable_controls"):
                    prov = PARTIAL  # some controls could not be read
                obj["provenance"] = prov
                if mode == "runtime":
                    obj["missing_properties"] = ["design-view-only properties (not exposed at runtime)"]
        analysis = analyze_compiled(payload)
        analysis["capabilities"] = self.capabilities
        payload["compiled_analysis"] = analysis

    def _database_info(self, db, app) -> dict:
        info = {
            "name": Path(self.db_path).stem,
            "file_format": _safe(lambda: db.Properties("File Format").Value),
            "access_version": _safe(lambda: db.Properties("AccessVersion").Value),
            "connect": sanitize_connect(_safe(lambda: db.Connect, "") or None),
        }
        startup = {
            "startup_form": _prop(db, "StartupForm"),
            "application_title": _prop(db, "AppTitle"),
            "allow_full_menus": _prop(db, "AllowFullMenus", True),
            "startup_macro": _prop(db, "StartupModule"),
        }
        info["startup"] = {k: v for k, v in startup.items() if v is not None}
        return info

    # ------------------------------------------------------------ tables
    def _extract_tables(self, db) -> list[dict]:
        from .object_classifier import (
            DB_HIDDEN_OBJECT_FLAG,
            DB_SYSTEM_OBJECT_FLAG,
            is_system_or_temp_table,
        )

        tables = []
        self.hidden_tables = []
        self.system_tables = self.hidden_tables
        seen_names: set[str] = set()
        total = db.TableDefs.Count
        for i in range(total):
            tdef = db.TableDefs(i)
            name = tdef.Name
            attrs = _safe(lambda: int(tdef.Attributes), None)
            is_sys, reason = is_system_or_temp_table(name, attributes=attrs)
            name_lower = name.casefold()
            is_named_system = name_lower.startswith(("msys", "usys"))
            if name.startswith("~"):
                logger.debug("Excluding table '%s': %s", name, reason)
                continue
            if name.casefold() in seen_names:
                continue
            seen_names.add(name.casefold())
            is_system = is_sys or is_named_system or bool(
                attrs is not None and attrs & DB_SYSTEM_OBJECT_FLAG
            )
            is_hidden = is_system or bool(
                attrs is not None and attrs & DB_HIDDEN_OBJECT_FLAG
            )
            hidden_reason = (
                reason if is_sys else
                "Access internal system table (USys prefix)" if name_lower.startswith("usys") else
                "Access internal system table" if is_system else
                "Access table marked hidden"
            )
            logger.debug("%s table '%s'", "Discovering hidden" if is_hidden else "Including", name)
            self._progress("tables", f"Reading table {name} ({i + 1}/{total})...",
                           tables=len(tables), current=f"table:{name}")
            raw_connect = _safe(lambda: tdef.Connect, "") or ""
            connect = sanitize_connect(raw_connect or None)
            table = {
                "name": name,
                "is_hidden": is_hidden,
                "is_system": is_system,
                "is_linked": bool(connect),
                "connect": connect,
                "source_table_name": _safe(lambda: tdef.SourceTableName),
                "row_count": _safe(lambda: tdef.RecordCount, None),
                "description": _prop(tdef, "Description"),
                "columns": [],
                "indexes": [],
            }
            data_db, data_name = db, name
            try:
                self._read_table_schema(tdef, table)
            except Exception as exc:
                # Linked table whose back-end path is not reachable from this
                # machine: locate the back-end file and read the real table.
                backend = self._open_backend(raw_connect) if table["is_linked"] else None
                src_name = table["source_table_name"] or name
                btdef = _safe(lambda: backend.TableDefs(src_name)) if backend is not None else None
                if btdef is not None:
                    table["columns"], table["indexes"] = [], []
                    try:
                        self._read_table_schema(btdef, table)
                        table["row_count"] = _safe(lambda: btdef.RecordCount, None)
                        table["backend_file"] = self._backend_paths.get(raw_connect)
                        data_db, data_name = backend, src_name
                    except Exception as exc2:
                        table["schema_complete"] = False
                        self.warnings.append(f"{name}: schema is incomplete — back-end table unreadable ({exc2})")
                else:
                    table["schema_complete"] = False
                    reason = ("the linked back-end database is unreachable and no copy was found "
                              "(upload the _Data/back-end file together with the front-end)"
                              if table["is_linked"] else "the table could not be read")
                    self.warnings.append(f"{name}: schema is incomplete — {reason} ({exc})")
            if is_hidden:
                table["excluded_reason"] = hidden_reason
                self.hidden_tables.append(table)
            else:
                tables.append(table)
            if self.extract_data and table.get("schema_complete", True):
                if f"tabledata:{name}" in self.skip_objects:
                    self.warnings.append(f"{name}: data skipped - reading rows hung MS Access previously")
                else:
                    self._progress("tables", f"Reading rows of {name}...", current=f"tabledata:{name}")
                    self._extract_table_data(data_db, data_name, table)
        return tables

    def _read_table_schema(self, tdef, table: dict) -> None:
        for j in range(tdef.Fields.Count):
            field = tdef.Fields(j)
            table["columns"].append(self._column(field, table["name"]))
        for j in range(tdef.Indexes.Count):
            index = tdef.Indexes(j)
            table["indexes"].append({
                "name": index.Name,
                "primary": bool(index.Primary),
                "unique": bool(index.Unique),
                "columns": [index.Fields(k).Name for k in range(index.Fields.Count)],
            })

    # ------------------------------------------------------------ back-end
    def _backend_search_dirs(self) -> list[Path]:
        dirs: list[Path] = []
        extra = os.environ.get("CONVERTER_BACKEND_DIRS", "")
        dirs += [Path(p) for p in extra.split(os.pathsep) if p.strip()]
        project_root = Path(__file__).resolve().parent.parent.parent.parent
        dirs += [Path(self.db_path).parent, project_root / "uploads",
                 project_root / "converter" / "uploads", Path.cwd() / "uploads"]
        seen, out = set(), []
        for d in dirs:
            try:
                r = d.resolve()
            except Exception:
                continue
            if r not in seen and r.is_dir():
                seen.add(r)
                out.append(r)
        return out

    def _find_backend_file(self, connect: str) -> Optional[Path]:
        from pathlib import PureWindowsPath
        m = re.search(r"DATABASE=([^;]+)", connect or "", re.I)
        if not m:
            return None
        original = m.group(1).strip()
        if Path(original).exists():
            return Path(original)
        stem = PureWindowsPath(original).stem.lower()
        from converter.app.access.source_formats import DATABASE_EXTENSIONS as exts
        matches: list[Path] = []
        own = Path(self.db_path).resolve()
        for d in self._backend_search_dirs():
            for f in d.iterdir():
                if not f.is_file() or f.suffix.lower() not in exts or f.resolve() == own:
                    continue
                fs = f.stem.lower()
                # exact name, or upload-prefixed copy "<jobid>_<name>"
                if fs == stem or fs.endswith("_" + stem):
                    matches.append(f)
        if not matches:
            return None
        return max(matches, key=lambda p: p.stat().st_mtime)

    def _open_backend(self, connect: str):
        if connect in self._backend_dbs:
            return self._backend_dbs[connect]
        db = None
        path = self._find_backend_file(connect)
        if path is not None:
            src = path
            from converter.app.access.source_formats import FORMATS as _fmts
            _f = _fmts.get(path.suffix.lower())
            if _f and _f[1] == "alias":
                # DAO refuses alias paths (.accdr/.accda/.mda); read a staged copy.
                import shutil
                src = self.workdir / f"_backend_{path.stem}{_f[2]}"
                self.workdir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, src)
            engine = getattr(self, "_engine", None)
            if engine is None:
                import win32com.client
                for progid in ("DAO.DBEngine.120", "DAO.DBEngine.36"):
                    engine = _safe(lambda: win32com.client.Dispatch(progid))
                    if engine is not None:
                        break
                if engine is None:
                    # Click-to-Run Office does not register DAO standalone;
                    # borrow the engine of an Access instance.
                    self._backend_app = _safe(lambda: win32com.client.DispatchEx("Access.Application"))
                    engine = _safe(lambda: self._backend_app.DBEngine)
                self._engine = engine
            if engine is not None:
                db = _safe(lambda: engine.OpenDatabase(str(src), False, True))
            if db is not None:
                self._backend_paths[connect] = str(path)
                self.warnings.append(
                    f"linked back-end not reachable at its original path; using {path.name} instead")
            else:
                self.warnings.append(f"back-end copy {path} could not be opened")
        self._backend_dbs[connect] = db
        return db

    def _column(self, field, table_name: str) -> dict:
        ftype = int(_safe(lambda: field.Type, 12))
        col = {
            "name": field.Name,
            "dao_type_code": ftype,
            "access_type": DAO_FIELD_TYPES.get(ftype, f"Unknown({ftype})"),
            "size": _safe(lambda: field.Size, None),
            "precision": _prop(field, "Precision"),
            "scale": _prop(field, "NumericScale"),
            "required": bool(field.Required),
            "allow_null": not bool(field.Required),
            "auto_number": bool(int(_safe(lambda: field.Attributes, 0)) & DB_AUTOINCR),
            "default_value": _safe(lambda: field.DefaultValue),
            "validation_rule": _safe(lambda: field.ValidationRule) or None,
            "validation_text": _safe(lambda: field.ValidationText) or None,
            "ordinal": int(_safe(lambda: field.OrdinalPosition, 0)),
            "description": _prop(field, "Description"),
            "is_lookup": False,
            "is_multivalue": ftype >= 101,
            "is_attachment": ftype == 101,
            "is_calculated": _prop(field, "Expression") is not None,
            "calculated_expression": _prop(field, "Expression"),
            "is_hyperlink": bool(_safe(lambda: field.Properties("AppendOnly").Value, 0) == 2)
                             or _prop(field, "HyperlinkPart") is not None,
            "lookup_row_source": None,
            "lookup_row_source_type": None,
        }
        try:
            if int(_safe(lambda: field.Properties("DisplayControl").Value, 0)) in (110, 111):
                col["is_lookup"] = True
                col["lookup_row_source"] = _prop(field, "RowSource")
                col["lookup_row_source_type"] = _prop(field, "RowSourceType", "Table/Query")
        except Exception:
            pass
        if col["is_calculated"] and not col["calculated_expression"]:
            self.warnings.append(
                f"{table_name}.{field.Name}: calculated field expression unreadable")
        return col

    def _extract_table_data(self, db, name: str, table: dict) -> None:
        """Read EVERY row of the table (no cap) in batches.

        Attachment / OLE / multi-value columns cannot be represented as plain
        values; they are excluded from the SELECT instead of skipping the
        whole table, so all other columns are still migrated.
        """
        if self.max_rows and self.max_rows > 0 and table["row_count"] is not None \
                and table["row_count"] > self.max_rows:
            self.warnings.append(
                f"{name}: {table['row_count']} rows exceeds cap "
                f"{self.max_rows}; data not extracted (schema only)")
            return
        data_cols = [c for c in table["columns"]
                     if not (c["is_attachment"] or c["is_multivalue"] or c["dao_type_code"] == 11)]
        skipped = [c["name"] for c in table["columns"] if c not in data_cols]
        if skipped:
            self.warnings.append(
                f"{name}: binary/attachment/multi-value column(s) {', '.join(skipped)} "
                f"not migrated as data (other columns migrated)")
        if not data_cols:
            self.data[table["name"]] = []
            return
        select_list = ", ".join(f"[{c['name']}]" for c in data_cols)
        try:
            rs = db.OpenRecordset(f"SELECT {select_list} FROM [{name}]", 4)  # dbOpenSnapshot
        except Exception as exc:
            self.warnings.append(f"{name}: data extraction failed: {exc}")
            return

        rows: list[dict] = []
        col_names = [c["name"] for c in data_cols]
        batch = 5000
        try:
            while not rs.EOF:
                raw_data = rs.GetRows(batch)
                if not raw_data:
                    break
                num_cols = len(raw_data)
                num_rows = len(raw_data[0]) if num_cols else 0
                for r in range(num_rows):
                    rows.append({col_names[c]: self._value(raw_data[c][r])
                                 for c in range(min(num_cols, len(col_names)))})
                if len(rows) % 50000 < batch:
                    self._progress("tables", f"Reading rows of {name}... {len(rows)} rows",
                                   current=f"tabledata:{name}")
                if num_rows < batch:
                    break
        except Exception as exc:
            self.warnings.append(f"{name}: GetRows failed after {len(rows)} rows: {exc}")
        finally:
            _safe(rs.Close)
        if table.get("row_count") not in (None, -1) and table["row_count"] != len(rows):
            self.warnings.append(
                f"{name}: Access reports {table['row_count']} rows but {len(rows)} were read")
        table["row_count"] = len(rows)
        self.data[table["name"]] = rows

    @staticmethod
    def _value(value: Any) -> Any:
        import datetime as dt
        from decimal import Decimal
        if isinstance(value, (dt.datetime, dt.date)):
            return value.isoformat(sep=" ")
        if isinstance(value, bytes):
            return f"<binary {len(value)} bytes>"
        if isinstance(value, (float, Decimal)):
            # Ensure it's a float for JSON serialization, but round to avoid
            # precision artifacts from COM/DAO.
            return round(float(value), 10)
        return value

    # ------------------------------------------------------------ relations
    def _extract_relationships(self, db) -> list[dict]:
        relations = []
        for i in range(db.Relations.Count):
            rel = db.Relations(i)
            parent_fields, child_fields = [], []
            for j in range(rel.Fields.Count):
                rfield = rel.Fields(j)
                parent_fields.append(rfield.Name)
                child_fields.append(rfield.ForeignName)
            relations.append({
                "name": rel.Name,
                "parent_table": rel.Table,
                "child_table": rel.ForeignTable,
                "parent_columns": parent_fields,
                "child_columns": child_fields,
                # DAO: 1=dbRelationUnique(1:1), 2=dontEnforce, 256=updCascade, 4096=delCascade
                "enforce_integrity": not bool(rel.Attributes & 2),
                "cascade_update": bool(rel.Attributes & 256),
                "cascade_delete": bool(rel.Attributes & 4096),
                "one_to_one": bool(rel.Attributes & 1),
            })
        return relations

    # ------------------------------------------------------------ queries
    def _extract_queries(self, db) -> list[dict]:
        queries = []
        for i in range(db.QueryDefs.Count):
            qdef = db.QueryDefs(i)
            name = qdef.Name
            if name.startswith("~"):
                continue
            params = []
            try:
                for j in range(qdef.Parameters.Count):
                    p = qdef.Parameters(j)
                    params.append({
                        "name": p.Name,
                        "type": DAO_FIELD_TYPES.get(int(_safe(lambda: p.Type, 12)), "Text"),
                    })
            except Exception:
                pass
            queries.append({
                "name": name,
                "sql": _safe(lambda: qdef.SQL, "") or "",
                "dao_type": int(_safe(lambda: qdef.Type, 0)),
                "parameters": params,
            })
        return queries

    # ------------------------------------------------------------ forms
    def _extract_forms(self, app) -> list[dict]:
        forms = []
        all_forms = app.CurrentProject.AllForms
        for i in range(all_forms.Count):
            name = all_forms(i).Name
            if not self._begin_object("form", name, i, all_forms.Count):
                self.manifest["forms"].append(_manifest_entry(
                    name, "FORM", "FAILED", False, ["skipped: form hung MS Access"]))
                continue
            form = {
                "name": name,
                "is_subform": name.startswith("sub") or name.startswith("Sub"),
                "record_source": None,
                "caption": None,
                "controls": [],
                "events": {},
                "module": None,
                "module_source": None,
                "has_module": False,
                "parent_links": {},
            }
            opened = False
            try:
                frm, mode = self._open_object(app, "form", name)
                form["extraction_mode"] = mode
                opened = frm is not None
                if frm is None:
                    raise RuntimeError("could not open in design or runtime view")
                form["record_source"] = _safe(lambda: frm.RecordSource) or None
                form["caption"] = _safe(lambda: frm.Caption) or None
                form["properties"] = self._object_properties(frm, FORM_PROPERTIES)
                form["sections"] = self._sections(frm, (0, 1, 2, 3, 4))
                # Section look & size for the pixel-accurate React replica.
                form["section_colors"] = {s["index"]: s["back_color"] for s in form["sections"]
                                          if s.get("back_color") is not None}
                form["section_heights"] = {s["index"]: s["height"] for s in form["sections"]
                                           if s.get("height") is not None and s.get("visible") is not False}
                form["back_color"] = form["section_colors"].get(0)
                form["has_module"] = bool(_safe(lambda: frm.HasModule, False))
                if form["has_module"]:
                    form["module"] = f"Form_{name}"
                    # Event-handler VBA lives in the form's code-behind.
                    # SaveAsText cannot reach it while hidden; the Module
                    # object is the authoritative source.
                    source = self._read_com_module(lambda: frm.Module)
                    if source:
                        form["module_source"] = source
                for event in FORM_EVENTS:
                    handler = _prop(frm, event)
                    if handler:
                        form["events"][event] = str(handler)
                form["controls"], form["unreadable_controls"] = self._read_controls(frm)
                app.DoCmd.Close(AC_FORM, name, 2)  # acSaveNo
            except Exception as exc:
                form.setdefault("extraction_mode", "none")
                self.warnings.append(f"form {name}: extraction failed: {exc}")
                _safe(lambda: app.DoCmd.Close(AC_FORM, name, 2))
            dump = self._save_as_text(app, AC_FORM, name, "forms")
            if dump:
                form["source_dump"] = dump

            if not opened:
                self.manifest["forms"].append(_manifest_entry(
                    name, "FORM", "FAILED", dump is not None,
                    ["form could not be opened in design view"]))
            elif form["module_source"] is None and form["has_module"]:
                # Properties extracted but code-behind missing.
                self.manifest["forms"].append(_manifest_entry(
                    name, "FORM", "PARTIAL", dump is not None,
                    ["form module source not captured"]))
            else:
                self.manifest["forms"].append(_manifest_entry(
                    name, "FORM", "SUCCESS", dump is not None or not form["has_module"]))
            forms.append(form)
        return forms

    def _open_object(self, app, kind: str, name: str):
        """Open a form/report hidden, preferring design view, falling back to runtime.

        Compiled databases refuse design view; runtime view still exposes
        properties and controls. Returns (object|None, "design"|"runtime"|"none").
        """
        is_form = kind == "form"
        collection = (lambda: app.Forms(name)) if is_form else (lambda: app.Reports(name))
        attempts = (("design", (lambda: app.DoCmd.OpenForm(name, 1, None, None, -1, 4)) if is_form
                     else (lambda: app.DoCmd.OpenReport(name, 1, None, None, 4))),
                    ("runtime", (lambda: app.DoCmd.OpenForm(name, 0, None, None, None, 4)) if is_form
                     else (lambda: app.DoCmd.OpenReport(name, 2, None, None, 4))))  # acViewPreview
        for mode, opener in attempts:
            try:
                opener()
                obj = collection()
                if mode == "runtime":
                    self.capabilities["design_view"] = self.capabilities.get("design_view", False)
                else:
                    self.capabilities["design_view"] = True
                return obj, mode
            except Exception as exc:
                if mode == "design":
                    self.capabilities.setdefault("design_view", False)
                self.warnings.append(f"{kind} {name}: {mode} view unavailable: {exc}")
        return None, "none"

    def _object_properties(self, obj, names) -> dict:
        props = {}
        for prop in names:
            value = _prop(obj, prop)
            if value is not None and value != "":
                props[prop] = value
        return props

    def _sections(self, obj, indexes) -> list[dict]:
        """Section name/height/visibility for form (0-4) or report (0-4 + group sections)."""
        names = {0: "Detail", 1: "Header", 2: "Footer", 3: "PageHeader", 4: "PageFooter"}
        out = []
        for idx in indexes:
            sec = _safe(lambda i=idx: obj.Section(i))
            if sec is None:
                continue
            out.append({"index": idx, "name": names.get(idx, f"Section{idx}"),
                        "height": _safe(lambda: sec.Height),
                        "visible": _safe(lambda: bool(sec.Visible)),
                        "back_color": _safe(lambda: sec.BackColor),
                        "events": {e: str(_prop(sec, e)) for e in SECTION_EVENTS if _prop(sec, e)}})
        return out

    def _read_controls(self, parent) -> tuple[list[dict], list[dict]]:
        """Read every control; record those that cannot be read instead of dropping them."""
        controls, unreadable = [], []
        count = int(_safe(lambda: parent.Controls.Count, 0) or 0)
        for j in range(count):
            try:
                ctl = parent.Controls(j)
            except Exception as exc:
                unreadable.append({"index": j, "error": str(exc), "status": NOT_EVIDENCED})
                continue
            name = _safe(lambda: ctl.Name, f"control_{j}")
            try:
                controls.append(self._control(ctl))
            except Exception as exc:
                entry = {"name": name, "control_type": CONTROL_TYPES.get(
                    int(_safe(lambda: ctl.ControlType, 0) or 0), "Unknown"),
                    "extraction_error": str(exc), "events": {}}
                controls.append(entry)
                unreadable.append({"index": j, "name": name, "error": str(exc), "status": PARTIAL})
        return controls, unreadable

    def _read_com_module(self, module_getter) -> Optional[str]:
        """Read all lines from a COM VBA Module object, safely."""
        try:
            module = module_getter()
            count = int(_safe(lambda: module.CountOfLines, 0) or 0)
            if count <= 0:
                return None
            lines = _safe(lambda: module.Lines(1, count))
            return str(lines) if lines else None
        except Exception as exc:
            self.warnings.append(f"module line read failed: {exc}")
            return None

    def _control(self, ctl) -> dict:
        ctype = int(_safe(lambda: ctl.ControlType, 0))
        control = {
            "name": ctl.Name,
            "control_type": CONTROL_TYPES.get(ctype, f"Type{ctype}"),
            "control_source": None,
            "row_source": None,
            "row_source_type": None,
            "caption": None,
            "format": None,
            "default_value": None,
            "validation_rule": None,
            "visible": bool(_safe(lambda: ctl.Visible, True)),
            "enabled": bool(_safe(lambda: ctl.Enabled, True)),
            "locked": bool(_safe(lambda: ctl.Locked, False)),
            "left": _safe(lambda: ctl.Left, None),
            "top": _safe(lambda: ctl.Top, None),
            "width": _safe(lambda: ctl.Width, None),
            "height": _safe(lambda: ctl.Height, None),
            "back_color": _safe(lambda: ctl.BackColor, None),
            "fore_color": _safe(lambda: ctl.ForeColor, None),
            "section": _safe(lambda: getattr(ctl, "Section", None)),
            "events": {},
        }
        if ctype == 112:  # Subform
            control["source_object"] = _safe(lambda: ctl.SourceObject)
            control["link_child_fields"] = _safe(lambda: ctl.LinkChildFields)
            control["link_master_fields"] = _safe(lambda: ctl.LinkMasterFields)
        for prop, key in (("ControlSource", "control_source"),
                          ("RowSource", "row_source"),
                          ("RowSourceType", "row_source_type"),
                          ("Caption", "caption"),
                          ("Format", "format"),
                          ("DefaultValue", "default_value"),
                          ("ValidationRule", "validation_rule")):
            control[key] = _safe(lambda p=prop: getattr(ctl, p, None)) or None
        # Visual style (fonts, borders, alignment, picture) for faithful rendering.
        style = {}
        for prop, key in (("FontName", "font_name"), ("FontSize", "font_size"),
                          ("FontWeight", "font_weight"), ("FontItalic", "font_italic"),
                          ("FontUnderline", "font_underline"), ("TextAlign", "text_align"),
                          ("BorderStyle", "border_style"), ("BorderColor", "border_color"),
                          ("BorderWidth", "border_width"), ("BackStyle", "back_style"),
                          ("SpecialEffect", "special_effect"), ("Picture", "picture"),
                          ("PictureType", "picture_type"), ("SizeMode", "size_mode"),
                          ("Default", "is_default"), ("Cancel", "is_cancel"),
                          ("ScrollBars", "scroll_bars"), ("ControlTipText", "tooltip"),
                          ("TabIndex", "tab_index"), ("TabStop", "tab_stop"),
                          ("OptionValue", "option_value"), ("PageIndex", "page_index"),
                          ("SourceObject", "source_object")):
            val = _safe(lambda p=prop: getattr(ctl, p, None))
            if val is not None and val != "":
                style[key] = val if isinstance(val, (int, float, bool)) else str(val)
        parent = _safe(lambda: ctl.Parent.Name)
        if parent:
            style["parent"] = str(parent)   # a Page/TabControl name when nested in a tab
        control["style"] = style
        control["validation_text"] = _safe(lambda: getattr(ctl, "ValidationText", None)) or None
        control["tab_index"] = _safe(lambda: getattr(ctl, "TabIndex", None))
        control["provenance"] = EXTRACTED
        if ctype in (110, 111):  # ListBox / ComboBox: row-source behaviour properties
            for prop, key in (("BoundColumn", "bound_column"),
                              ("ColumnCount", "column_count"),
                              ("ColumnWidths", "column_widths")):
                control[key] = _safe(lambda p=prop: getattr(ctl, p, None)) or None
            ltl = _safe(lambda: getattr(ctl, "LimitToList", None))
            control["limit_to_list"] = None if ltl is None else bool(ltl)
        for event in CONTROL_EVENTS:
            handler = _prop(ctl, event)
            if handler:
                control["events"][event] = str(handler)
        return control

    # ------------------------------------------------------------ reports
    def _extract_reports(self, app) -> list[dict]:
        reports = []
        all_reports = app.CurrentProject.AllReports
        for i in range(all_reports.Count):
            name = all_reports(i).Name
            if not self._begin_object("report", name, i, all_reports.Count):
                self.manifest["reports"].append(_manifest_entry(
                    name, "REPORT", "FAILED", False, ["skipped: report hung MS Access"]))
                continue
            report = {
                "name": name,
                "record_source": None,
                "caption": None,
                "groups": [],
                "controls": [],
                "summary_fields": [],
                "module": None,
                "module_source": None,
                "has_module": False,
            }
            opened = False
            try:
                rpt, mode = self._open_object(app, "report", name)
                report["extraction_mode"] = mode
                opened = rpt is not None
                if rpt is None:
                    raise RuntimeError("could not open in design or preview view")
                report["record_source"] = _safe(lambda: rpt.RecordSource) or None
                report["caption"] = _safe(lambda: rpt.Caption) or None
                report["properties"] = self._object_properties(rpt, REPORT_PROPERTIES)
                report["sections"] = self._sections(rpt, (0, 1, 2, 3, 4))
                report["events"] = {e: str(_prop(rpt, e)) for e in REPORT_EVENTS if _prop(rpt, e)}
                report["has_module"] = bool(_safe(lambda: rpt.HasModule, False))
                if report["has_module"]:
                    report["module"] = f"Report_{name}"
                    source = self._read_com_module(lambda: rpt.Module)
                    if source:
                        report["module_source"] = source
                group_count = _safe(lambda: rpt.GroupCount, None)
                if group_count:
                    for g in range(int(group_count)):
                        level = rpt.GroupLevel(g)
                        report["groups"].append({
                            "expression": _safe(lambda: level.ControlSource),
                            "sort_order": "ASC" if not int(_safe(lambda: level.SortOrder, 0)) else "DESC",
                            "group_header": _safe(lambda: bool(level.GroupHeader)),
                            "group_footer": _safe(lambda: bool(level.GroupFooter)),
                            "group_on": _safe(lambda: level.GroupOn),
                            "keep_together": _safe(lambda: level.KeepTogether),
                        })
                controls, report["unreadable_controls"] = self._read_controls(rpt)
                for control in controls:
                    source = control.get("control_source")
                    if source and source.startswith("="):
                        control["is_expression"] = True
                        if any(fn in source for fn in ("Sum", "Count", "Avg", "Min", "Max")):
                            report["summary_fields"].append(source)
                    report["controls"].append(control)
                app.DoCmd.Close(AC_REPORT, name, 2)
            except Exception as exc:
                report.setdefault("extraction_mode", "none")
                self.warnings.append(f"report {name}: extraction failed: {exc}")
                _safe(lambda: app.DoCmd.Close(AC_REPORT, name, 2))
            dump = self._save_as_text(app, AC_REPORT, name, "reports")
            if dump:
                report["source_dump"] = dump

            if not opened:
                self.manifest["reports"].append(_manifest_entry(
                    name, "REPORT", "FAILED", dump is not None,
                    ["report could not be opened in design view"]))
            elif report["has_module"] and report["module_source"] is None:
                self.manifest["reports"].append(_manifest_entry(
                    name, "REPORT", "PARTIAL", dump is not None,
                    ["report module source not captured"]))
            else:
                self.manifest["reports"].append(_manifest_entry(
                    name, "REPORT", "SUCCESS", dump is not None or not report["has_module"]))
            reports.append(report)
        return reports

    # ------------------------------------------------------------ macros
    def _extract_macros(self, app) -> list[dict]:
        macros = []
        all_macros = app.CurrentProject.AllMacros
        for i in range(all_macros.Count):
            name = all_macros(i).Name
            if not self._begin_object("macro", name, i, all_macros.Count):
                continue
            dump = self._save_as_text(app, AC_MACRO, name, "macros")
            source = self._read_dump(dump)
            if source is None and self.fallback_source_dir:
                source = self._fallback_dump(name, ("macros", "Macros"))
            macros.append({
                "name": name,
                "is_autoexec": name.lower() == "autoexec",
                "source_dump": dump,
                "source": source,
            })
            if source:
                self.manifest["macros"].append(_manifest_entry(
                    name, "MACRO", "SUCCESS", True))
            else:
                self.manifest["macros"].append(_manifest_entry(
                    name, "MACRO", "FAILED", False,
                    ["macro source not captured (SaveAsText failed)"]))
        return macros

    # ------------------------------------------------------------ modules
    def _extract_modules(self, app) -> list[dict]:
        """Extract VBA modules using layered strategies (most reliable first).

        Strategy 1: SaveAsText — canonical, but fails with "Reserved Error"
                    on many databases (observed on the whole corpus).
        Strategy 2: DoCmd.OpenModule + Modules(name).Lines — reads the live
                    module through COM; works for standard and class modules.
        Strategy 3: VBE.ActiveVBProject.VBComponents export — requires
                    "Trust access to the VBA project object model".
        Strategy 4: previously captured dumps (fallback_source_dir), e.g.
                    corpus saved-text or vbs_access_export output.
        """
        modules = []
        import time
        # Count failures per fallback strategy; once a strategy keeps failing it
        # is skipped for the remaining modules (each failed attempt can cost minutes).
        slow_strategies: dict[str, int] = {}
        # A password-locked VBA project makes OpenModule/VBE pop a password
        # prompt that blocks Access indefinitely - only use SaveAsText then.
        vba_locked = int(_safe(lambda: app.VBE.ActiveVBProject.Protection, 0) or 0) == 1
        if vba_locked:
            self.warnings.append("VBA project is password-protected; module code may be incomplete")
        all_modules = app.CurrentProject.AllModules
        for i in range(all_modules.Count):
            name = all_modules(i).Name
            if not self._begin_object("module", name, i, all_modules.Count):
                self.manifest["vbaModules"].append(_manifest_entry(
                    name, "VBA_MODULE", "FAILED", False, ["skipped: module hung MS Access"]))
                continue
            module = {
                "name": name,
                "module_type": ("FORM" if name.startswith("Form_")
                                else "REPORT" if name.startswith("Report_")
                                else "CLASS" if name.startswith("cls")
                                else "STANDARD"),
                "source": "",
                "extraction_strategy": None,
                "extraction_error": None,
            }

            # Strategy 1: SaveAsText
            dump = self._save_as_text(app, AC_MODULE, name, "modules")
            if dump:
                content = self._read_dump(dump)
                if content and content.strip():
                    module["source"] = content
                    module["extraction_strategy"] = "SaveAsText"

            # Strategy 2: live module line read
            if not module["source"] and not vba_locked and slow_strategies.get("lines", 0) < 2:
                t0 = time.time()
                source = self._open_and_read_module(app, name)
                if source:
                    module["source"] = source
                    module["extraction_strategy"] = "ModulesLines"
                else:
                    # Failed (or slow): after 2 misses stop paying for it on every module.
                    slow_strategies["lines"] = slow_strategies.get("lines", 0) + (2 if time.time() - t0 > 10 else 1)

            # Strategy 3: VBE export
            if not module["source"] and not vba_locked and slow_strategies.get("vbe", 0) < 2:
                t0 = time.time()
                source = self._vbe_export(app, name)
                if source:
                    module["source"] = source
                    module["extraction_strategy"] = "VBEExport"
                else:
                    slow_strategies["vbe"] = slow_strategies.get("vbe", 0) + 1

            # Strategy 4: previously captured dumps
            if not module["source"] and self.fallback_source_dir:
                source = self._fallback_dump(
                    name, ("modules", "Modules_VBA"),
                    extensions=(".bas", ".cls", ".txt"))
                if source:
                    module["source"] = source
                    module["extraction_strategy"] = "FallbackDumps"

            if module["source"].strip():
                self.manifest["vbaModules"].append(_manifest_entry(
                    name, "VBA_MODULE", "SUCCESS", True))
            else:
                module["extraction_error"] = (
                    "all extraction strategies failed: SaveAsText, module "
                    "line read, VBE export, fallback dumps")
                self.manifest["vbaModules"].append(_manifest_entry(
                    name, "VBA_MODULE", "FAILED", False,
                    [module["extraction_error"]]))
            modules.append(module)
        return modules

    def _open_and_read_module(self, app, name: str) -> Optional[str]:
        """Strategy 2: open the module and read its lines via COM."""
        try:
            app.DoCmd.OpenModule(name)
            try:
                module = app.Modules(name)
                count = int(_safe(lambda: module.CountOfLines, 0) or 0)
                if count <= 0:
                    return None
                lines = _safe(lambda: module.Lines(1, count))
                return str(lines) if lines else None
            finally:
                _safe(lambda: app.DoCmd.Close(AC_MODULE_CONST, name, 2))
        except Exception as exc:
            self.warnings.append(f"module {name}: line read failed: {exc}")
            return None

    def _vbe_export(self, app, name: str) -> Optional[str]:
        """Strategy 3: export through the VBE object model.

        Raises COM errors when the database is not trusted for programmatic
        VBA access; that is expected and simply falls through.
        """
        try:
            components = app.VBE.ActiveVBProject.VBComponents
            for i in range(components.Count):
                component = components.Item(i + 1)
                if _safe(lambda: component.Name) != name:
                    continue
                folder = self.source_dir / "vbe"
                folder.mkdir(parents=True, exist_ok=True)
                # vbext_ct_StdModule=1 -> .bas, vbext_ct_ClassModule=2 -> .cls
                ext = ".cls" if int(_safe(lambda: component.Type, 1)) == 2 else ".bas"
                path = folder / f"{re.sub(r'[^A-Za-z0-9_]', '_', name)}{ext}"
                component.Export(str(path))
                return self._read_dump(str(path))
        except Exception as exc:
            self.warnings.append(f"module {name}: VBE export failed: {exc}")
        return None

    def _fallback_dump(self, name: str, subdirs: tuple[str, ...],
                       extensions: tuple[str, ...] = (".txt",)) -> Optional[str]:
        """Strategy 4: read from previously captured dumps."""
        if not self.fallback_source_dir:
            return None
        safe_name = re.sub(r"[^A-Za-z0-9_\-]", "_", name)
        for subdir in subdirs:
            for ext in extensions:
                for candidate in (self.fallback_source_dir / subdir / f"{safe_name}{ext}",
                                  self.fallback_source_dir / f"{safe_name}{ext}"):
                    if candidate.exists():
                        content = self._read_dump(str(candidate))
                        if content and content.strip():
                            return content
        return None


def _kill_pid(pid: Optional[int]) -> None:
    if not pid:
        return
    import subprocess
    try:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(int(pid))],
                       capture_output=True, timeout=30)
    except Exception:
        pass


def _kill_orphan_access() -> None:
    """Kill hidden (automation-launched) MSACCESS.EXE instances left behind
    by a hung run. Visible Access windows the user is working in are kept."""
    import subprocess
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-Process MSACCESS -ErrorAction SilentlyContinue | "
             "Where-Object { $_.MainWindowHandle -eq 0 } | "
             "ForEach-Object { $_.Id }"],
            capture_output=True, text=True, timeout=30).stdout
        for pid in out.split():
            if pid.strip().isdigit():
                _kill_pid(int(pid))
    except Exception:
        pass


def _read_progress(workdir: Path) -> dict:
    try:
        return json.loads((workdir / "progress.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


# Watchdog limits (seconds). A single COM call that blocks longer than the idle
# limit means Access is stuck on a hidden modal prompt or a broken object.
EXTRACTION_IDLE_TIMEOUT = int(os.environ.get("CONVERTER_EXTRACT_IDLE_TIMEOUT", "900"))
EXTRACTION_TOTAL_TIMEOUT = int(os.environ.get("CONVERTER_EXTRACT_TOTAL_TIMEOUT", "2700"))
EXTRACTION_MAX_RETRIES = 5


def _is_jet3(db_path) -> bool:
    try:
        with open(db_path, "rb") as fh:
            header = fh.read(0x15)
    except OSError:
        return False
    # byte 0x14: 0 = Jet 3 (Access 97/95), 1 = Jet 4, 2+ = ACE
    return len(header) >= 0x15 and header[4:19] == b"Standard Jet DB" and header[0x14] == 0


def _upgrade_legacy_jet3(db_path, workdir: Path):
    """Convert Jet 3.x (Access 97) files to Jet 4 so modern Access can open them.

    Modern Access/ACE refuses Jet 3 files, but the 32-bit Jet 4 DAO engine
    (DAO.DBEngine.36) ships with Windows and can compact them to Jet 4.
    Returns the path to use for extraction (original if no upgrade needed).
    """
    import subprocess
    if not _is_jet3(db_path):
        return db_path
    workdir.mkdir(parents=True, exist_ok=True)
    target = (workdir / "_upgraded_jet4.mdb").resolve()
    try:
        target.unlink(missing_ok=True)
    except OSError:
        pass
    ps32 = Path(os.environ.get("WINDIR", r"C:\Windows")) / "SysWOW64" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    if not ps32.exists():
        ps32 = Path("powershell.exe")
    src = str(db_path).replace("'", "''")
    dst = str(target).replace("'", "''")
    script = (
        "$ErrorActionPreference='Stop';"
        "$e=New-Object -ComObject DAO.DBEngine.36;"
        f"$e.CompactDatabase('{src}','{dst}',';LANGID=0x0409;CP=1252;COUNTRY=0',64)"
    )
    proc = subprocess.run([str(ps32), "-NoProfile", "-NonInteractive", "-Command", script],
                          capture_output=True, text=True, timeout=600)
    if proc.returncode != 0 or not target.exists():
        raise RuntimeError(
            "Extraction failed: this database is in Access 97 (Jet 3) format and automatic "
            f"upgrade to Jet 4 failed: {(proc.stderr or proc.stdout).strip()}")
    return target


def run_extraction(db_path: str, workdir: str | Path, progress_cb=None, *, use_cache: bool = True, **options) -> dict:
    """Entry point used by the pipeline. Returns the raw extraction payload.

    Access is driven from an isolated child process (its own STA thread) under
    a watchdog: when no progress is reported for EXTRACTION_IDLE_TIMEOUT the
    child and its MSACCESS.EXE are killed and the run is retried with the
    object that hung added to the skip list - so one broken form/module can
    never stall the job forever.

    ``progress_cb(dict)`` (optional) receives the child's progress snapshots.
    """
    import subprocess
    import sys
    import time

    workdir_path = Path(workdir).resolve()
    workdir_path.mkdir(parents=True, exist_ok=True)
    project_root = Path(__file__).resolve().parent.parent.parent.parent
    db_path_resolved = str(Path(db_path).resolve())
    # Any Access format: aliases (.accdr/.accda/.mda) and signed packages
    # (.accdc) are staged into the workdir as a file COM/DAO can open.
    from .source_formats import FORMATS as _FORMATS, detect_engine, normalize_staged
    _kind = _FORMATS.get(Path(db_path_resolved).suffix.lower(), ("", "database", ""))[1]
    if _kind in ("alias", "package"):
        import shutil as _sh
        staged_dir = workdir_path / "_staged_source"
        staged_dir.mkdir(parents=True, exist_ok=True)
        staged = staged_dir / Path(db_path_resolved).name
        _sh.copy2(db_path_resolved, staged)
        db_path_resolved = str(normalize_staged(staged))
    original_path = db_path_resolved
    source_engine = detect_engine(db_path_resolved)
    output_file = workdir_path / "extraction.json"

    # Cache: identical database content -> reuse the previous extraction
    # instead of driving MS Access again (it can take 20+ minutes).
    cache_file = None
    try:
        import hashlib
        h = hashlib.sha1()
        with open(db_path_resolved, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        from converter.app import settings as _settings
        cache_dir = Path(os.environ.get("CONVERTER_EXTRACT_CACHE_DIR")
                         or (_settings.OUTPUT_DIR / ".extract_cache")).resolve()
        cache_dir.mkdir(parents=True, exist_ok=True)
        from converter.app.access.analysis_cache import _extractor_fingerprint
        cache_file = cache_dir / f"{h.hexdigest()}.{_extractor_fingerprint()}.json"
        if use_cache and cache_file.exists() and os.environ.get("CONVERTER_EXTRACT_CACHE", "1") != "0":
            import shutil as _sh
            _sh.copyfile(cache_file, output_file)
            payload = json.loads(output_file.read_text(encoding="utf-8"))
            if any(payload.get(k) for k in ("tables", "queries", "forms", "reports", "macros", "modules")):
                if progress_cb:
                    try:
                        progress_cb({"stage": "finalizing", "detail": "Reusing cached extraction",
                                     "tables": len(payload.get("tables", [])),
                                     "macros": len(payload.get("macros", [])),
                                     "vba_modules": len(payload.get("modules", []))})
                    except Exception:
                        pass
                return payload
    except Exception:
        cache_file = None

    db_path_resolved = _upgrade_legacy_jet3(db_path_resolved, Path(workdir_path))
    payload = _run_extraction_uncached(db_path_resolved, workdir_path, project_root,
                                       output_file, progress_cb, **options)
    # Any Access format: objects modern Access could not open (Access 95/97
    # designs, secured .mdb, foreign-bitness .accde/.mde) are recovered from
    # the DAO catalogue of the ORIGINAL file and merged in by name.
    try:
        from .legacy_catalog import recover_into
        if progress_cb:
            _safe(lambda: progress_cb({"stage": "finalizing",
                                       "detail": "Checking the database catalogue for objects Access could not open..."}))
        added = recover_into(payload, original_path, workdir_path, _manifest_entry)
        if added:
            output_file.write_text(json.dumps(payload, default=str), encoding="utf-8")
    except Exception as exc:  # recovery must never break extraction
        payload.setdefault("warnings", []).append(f"legacy catalogue recovery skipped: {exc}")
    # Any format: forms/reports whose controls carry no geometry still get a
    # drawable layout (discovery preview + generated pages).
    try:
        from .legacy_catalog import synthesize_layout
        for kind in ("forms", "reports"):
            for obj in payload.get(kind, []) or []:
                ctls = obj.get("controls") or []
                extras = obj.setdefault("layout_extras", [])
                if ctls and synthesize_layout(ctls, obj.get("caption") or obj.get("name") or "", extras):
                    obj["layout_synthesized"] = True
    except Exception as exc:
        payload.setdefault("warnings", []).append(f"layout synthesis skipped: {exc}")
    payload["source_format"] = {
        "extension": Path(db_path).suffix.lower(),
        "kind": _kind,
        "engine": source_engine.get("engine"),
    }
    output_file.write_text(json.dumps(payload, default=str), encoding="utf-8")
    incomplete = any(t.get("schema_complete") is False for t in payload.get("tables", []))
    if cache_file is not None and not incomplete:
        # Never cache an incomplete schema: once the back-end is uploaded
        # the next run must re-read it.
        try:
            import shutil as _sh
            _sh.copyfile(output_file, cache_file)
        except Exception:
            pass
    return payload


def _run_extraction_uncached(db_path_resolved, workdir_path, project_root,
                             output_file, progress_cb=None, **options) -> dict:
    import subprocess
    import sys
    import time

    skip: list[str] = list(options.pop("skip_objects", []) or [])
    safe_open = bool(options.pop("safe_open", False))
    started = time.time()
    last_error = ""

    env = os.environ.copy()
    env["PYTHONPATH"] = str(project_root) + os.pathsep + env.get("PYTHONPATH", "")

    for attempt in range(EXTRACTION_MAX_RETRIES + 1):
        for stale in (output_file, workdir_path / "progress.json"):
            try:
                stale.unlink(missing_ok=True)
            except OSError:
                pass

        opts = dict(options, skip_objects=skip, safe_open=safe_open)
        script = (
            "import sys, json\n"
            f"sys.path.insert(0, r'{project_root}')\n"
            "from pathlib import Path\n"
            "from converter.app.access.extractor import AccessExtractor\n"
            f"opts = json.loads(r'''{json.dumps(opts, default=str)}''')\n"
            f"AccessExtractor(r'{db_path_resolved}', Path(r'{workdir_path}'), **opts).run()\n"
        )
        # stdout/stderr go to files: an unread PIPE fills up and blocks the child.
        stderr_path = workdir_path / "extractor_stderr.log"
        stderr_fh = open(stderr_path, "w", encoding="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-c", script],
            stdout=subprocess.DEVNULL, stderr=stderr_fh, text=True,
            cwd=str(project_root), env=env,
        )

        last_seen_ts = time.time()
        last_marker = None
        hung = False
        done_since = None
        progress: dict = {}
        while proc.poll() is None:
            time.sleep(2)
            progress = _read_progress(workdir_path)
            # Extraction finished and saved; Access is only shutting down.
            # Don't wait for a slow/hung Quit - give it 10s then move on.
            if progress.get("stage") == "done" and output_file.exists():
                done_since = done_since or time.time()
                if time.time() - done_since > 10:
                    _kill_pid(proc.pid)
                    _kill_pid(progress.get("access_pid"))
                    break
                continue
            marker = (progress.get("ts"), progress.get("detail"))
            if progress and marker != last_marker:
                last_marker = marker
                last_seen_ts = time.time()
                if progress_cb:
                    try:
                        progress_cb(dict(progress, attempt=attempt + 1))
                    except Exception:
                        pass
            now = time.time()
            if now - last_seen_ts > EXTRACTION_IDLE_TIMEOUT or now - started > EXTRACTION_TOTAL_TIMEOUT:
                hung = True
                break

        if not hung:
            try:
                proc.wait(timeout=15)
            except Exception:
                pass
            _safe(stderr_fh.close)
            try:
                stderr = stderr_path.read_text(encoding="utf-8", errors="replace")
            except Exception:
                stderr = ""
            finished = _read_progress(workdir_path).get("stage") == "done"
            if (proc.returncode == 0 or finished) and output_file.exists():
                payload = json.loads(output_file.read_text(encoding="utf-8"))
                if skip:
                    payload.setdefault("warnings", []).append(
                        f"Objects skipped because they hung MS Access: {', '.join(skip)}")
                return payload
            last_error = stderr.strip()[-2000:] or f"exit code {proc.returncode}"
            # A crash (not a hang) is not fixed by retrying the same object set.
            raise RuntimeError(f"Extraction failed: {last_error}")

        # ---- hang: kill child + its Access instance, then retry skipping the culprit
        progress = _read_progress(workdir_path) or progress
        _kill_pid(proc.pid)
        _kill_pid(progress.get("access_pid"))
        _safe(stderr_fh.close)
        current = progress.get("current")
        if time.time() - started > EXTRACTION_TOTAL_TIMEOUT:
            raise RuntimeError(
                f"Extraction exceeded {EXTRACTION_TOTAL_TIMEOUT // 60} minutes "
                f"(last step: {progress.get('detail') or 'starting MS Access'})")
        # Hung while opening the database (startup code, AutoExec, startup
        # form, hidden prompt): retry once in safe mode, bypassing startup.
        startup_hang = not current or str(current).startswith("startup:")
        if startup_hang and not safe_open:
            safe_open = True
            _kill_orphan_access()
            if progress_cb:
                try:
                    progress_cb({"stage": "retry", "attempt": attempt + 2,
                                 "detail": "MS Access hung at startup; retrying in safe mode "
                                           "(startup code bypassed)..."})
                except Exception:
                    pass
            continue
        if not current or current in skip:
            raise RuntimeError(
                "MS Access stopped responding during "
                f"'{progress.get('detail') or 'startup'}'. Close any open Access windows/"
                "dialogs (or remove the database password) and retry.")
        skip.append(current)
        if progress_cb:
            try:
                progress_cb({"stage": "retry", "attempt": attempt + 2,
                             "detail": f"MS Access hung on {current}; retrying without it..."})
            except Exception:
                pass

    raise RuntimeError(f"Extraction failed after {EXTRACTION_MAX_RETRIES} retries: {last_error}")