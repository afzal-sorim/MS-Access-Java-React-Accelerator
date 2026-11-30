"""Optional runtime probe for Access applications (compiled or not).

Safety model
    * Works ONLY on a temporary copy of the source file; the original is
      hashed before and after and the result reports whether it changed.
    * AutomationSecurity is forced to "disable all macros" so no event code runs.
    * Only read-style interactions are performed: open each form (record source
      loads), export each report. Buttons are NOT clicked and no data is
      written, so nothing here is destructive. Before/after table snapshots
      verify that.
    * Linked tables are never snapshotted (they would touch a back-end file).
    * Anything not actually performed is not reported as OBSERVED. If Access/COM
      is unavailable the result is NOT_EVIDENCED with the real reason.
"""
from __future__ import annotations

import hashlib
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .compiled_analysis import NOT_EVIDENCED, OBSERVED


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_capabilities() -> dict:
    """Report whether Access automation can be used here, with the actual reason if not."""
    caps: dict[str, Any] = {"available": False, "reason": None}
    try:
        import pythoncom
        import win32com.client
    except Exception as exc:
        caps["reason"] = f"pywin32/COM not importable: {exc}"
        return caps
    try:
        pythoncom.CoInitialize()
        try:
            app = win32com.client.DispatchEx("Access.Application")
            caps["access_version"] = str(getattr(app, "Version", "") or "")
            caps["available"] = True
            try:
                app.Quit()
            except Exception:
                pass
        finally:
            pythoncom.CoUninitialize()
    except Exception as exc:
        caps["reason"] = f"Microsoft Access COM server unavailable: {exc}"
    return caps


def _snapshot(db) -> dict:
    """Row counts for local (non-linked, non-system) tables."""
    snap: dict[str, Any] = {}
    for i in range(db.TableDefs.Count):
        t = db.TableDefs(i)
        name = t.Name
        if name.startswith(("MSys", "~", "USys")):
            continue
        if (getattr(t, "Connect", "") or ""):
            snap[name] = {"skipped": "linked table - not touched"}
            continue
        try:
            rs = db.OpenRecordset(f"SELECT COUNT(*) AS n FROM [{name}]")
            snap[name] = {"rows": int(rs.Fields("n").Value)}
            rs.Close()
        except Exception as exc:
            snap[name] = {"error": str(exc)}
    return snap


def probe_runtime(db_path: str, workdir: str | Path, forms: list[str], reports: list[str],
                  timeout_s: float = 300.0) -> dict:
    """Run the isolated, read-only probe. Never raises; failures become NOT_EVIDENCED."""
    started = _now()
    result: dict[str, Any] = {"status": NOT_EVIDENCED, "started": started, "observations": [],
                              "performed": [], "not_performed": [
                                  "button/control click execution (event code not run: macros disabled)",
                                  "data-modifying operations (probe is read-only by design)",
                                  "form screenshots (not supported through Access COM)"]}
    caps = detect_capabilities()
    result["capabilities"] = caps
    if not caps["available"]:
        result["reason"] = caps["reason"]
        return result

    src = Path(db_path)
    probe_dir = Path(workdir) / "_probe"
    probe_dir.mkdir(parents=True, exist_ok=True)
    original_hash = _sha(src)
    copy = probe_dir / f"probe_copy{src.suffix.lower()}"
    try:
        shutil.copy2(src, copy)
    except Exception as exc:
        result["reason"] = f"could not create isolated copy: {exc}"
        return result

    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    app = None
    deadline = time.time() + timeout_s
    try:
        app = win32com.client.DispatchEx("Access.Application")
        app.AutomationSecurity = 3  # msoAutomationSecurityForceDisable
        app.Visible = False
        try:
            app.DoCmd.SetWarnings(False)
        except Exception:
            pass
        app.OpenCurrentDatabase(str(copy), False)
        db = app.CurrentDb()
        before = _snapshot(db)

        for name in forms:
            if time.time() > deadline:
                result["observations"].append({"owner": name, "operation": "READ", "success": False,
                                               "limitations": "probe time budget exhausted",
                                               "reference": f"form:{name}", "timestamp": _now()})
                continue
            obs = {"owner": name, "operation": "READ", "reference": f"form:{name}",
                   "timestamp": _now(), "success": False}
            try:
                app.DoCmd.OpenForm(name, 0, None, None, None, 4)  # normal view, hidden
                frm = app.Forms(name)
                obs["detail"] = {
                    "record_count": int(getattr(frm.Recordset, "RecordCount", -1))
                    if getattr(frm, "RecordSource", "") else None,
                    "control_count": int(frm.Controls.Count),
                    "record_source": getattr(frm, "RecordSource", None) or None,
                }
                obs["success"] = True
                obs["limitations"] = "form opened and bound data loaded; no user interaction performed"
                app.DoCmd.Close(2, name, 2)
            except Exception as exc:
                obs["error"] = str(exc)
                try:
                    app.DoCmd.Close(2, name, 2)
                except Exception:
                    pass
            result["observations"].append(obs)

        for name in reports:
            if time.time() > deadline:
                break
            out = probe_dir / f"report_{abs(hash(name))}.pdf"
            obs = {"owner": name, "operation": "REPORT_RUN", "reference": f"report:{name}",
                   "timestamp": _now(), "success": False}
            try:
                app.DoCmd.OutputTo(3, name, "PDF Format (*.pdf)", str(out), False)  # acOutputReport
                size = out.stat().st_size if out.exists() else 0
                obs["success"] = size > 0
                obs["detail"] = {"artifact": str(out), "bytes": size}
                obs["limitations"] = "report rendered to PDF; content not compared to migrated output"
            except Exception as exc:
                obs["error"] = str(exc)
            result["observations"].append(obs)

        after = _snapshot(db)
        result["database_changes"] = {
            t: {"before": before.get(t), "after": after.get(t)}
            for t in set(before) | set(after) if before.get(t) != after.get(t)}
        result["performed"] = ["open forms (read bound data)", "render reports to PDF",
                               "before/after row-count snapshot of local tables"]
        result["status"] = OBSERVED if any(o["success"] for o in result["observations"]) else NOT_EVIDENCED
        if result["status"] == NOT_EVIDENCED:
            result["reason"] = "no form or report could be exercised successfully"
        try:
            app.CloseCurrentDatabase()
        except Exception:
            pass
    except Exception as exc:
        result["reason"] = f"runtime probe failed: {exc}"
    finally:
        if app is not None:
            try:
                app.Quit()
            except Exception:
                pass
        pythoncom.CoUninitialize()
        try:
            result["original_unmodified"] = (_sha(src) == original_hash)
            copy.unlink(missing_ok=True)
        except Exception:
            pass
    result["finished"] = _now()
    return result
