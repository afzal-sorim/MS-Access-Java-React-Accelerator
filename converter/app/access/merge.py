"""Merge a split Access application (front-end + back-end) into one database.

A split app keeps data in a back-end ``.accdb``/``.mdb`` and the UI objects
(forms, reports, macros, modules, queries) in a front-end ``.accdb``/``.accdr``
whose tables are only ODBC/Jet *links* back to the data file. Neither half
converts on its own: the back-end has no UI, the front-end has no data.

This module performs, through COM, the same import the user would otherwise do
by hand in Access (External Data -> Import -> Microsoft Access): it copies the
back-end, then pulls every front-end object that does not already exist into
that copy. Table names stay identical, so queries/forms/VBA keep resolving.

Like `extractor.py` this requires Windows + MS Access; COM imports are
function-local so the module stays importable on other platforms.
"""
from __future__ import annotations

import logging
import shutil
import sys
from pathlib import Path
from typing import Any, Optional

from converter.app.access.extractor import AccessExtractor

logger = logging.getLogger(__name__)

# Same watchdog the extractor uses to click away Access's modal prompts.
_DialogAutoDismisser = AccessExtractor._DialogAutoDismisser

# DoCmd.TransferDatabase object types (acTable/acQuery/acForm/acReport/acMacro/acModule).
AC_TABLE, AC_QUERY, AC_FORM, AC_REPORT, AC_MACRO, AC_MODULE = 0, 1, 2, 3, 4, 5
AC_IMPORT = 0

# MSysObjects.Type values for the container objects Access does not expose
# through DAO collections.
MSYS_TYPES = {"FORM": -32768, "MACRO": -32766, "REPORT": -32764, "MODULE": -32761}

# Front-end containers, imported in dependency order (queries before the forms
# and reports that bind to them).
IMPORT_ORDER = (
    ("QUERY", AC_QUERY),
    ("FORM", AC_FORM),
    ("REPORT", AC_REPORT),
    ("MACRO", AC_MACRO),
    ("MODULE", AC_MODULE),
)

# Runtime-only/compiled front-ends. `.accdr` is a plain `.accdb` renamed; the
# extension only tells Access to open it in runtime mode, so a copy with an
# `.accdb` suffix behaves normally. `.accde` has its VBA stripped to p-code.
from converter.app.access.source_formats import (  # noqa: E402
    ACCESS_EXTENSIONS as FRONTEND_EXTENSIONS,
    COMPILED_EXTENSIONS,
)


class MergeError(RuntimeError):
    """The two supplied databases could not be merged into one file."""


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def classify_pair(first: Path, second: Path) -> tuple[Path, Path]:
    """Guess which of two Access files is the back-end (data) half.

    Fallback for when the databases cannot be opened. Extensions are not
    trusted: a data file renamed to `.accdr` is still a data file. The larger
    file wins, since the data half carries the rows while the front-end holds
    only design objects.
    """
    if first.stat().st_size >= second.stat().st_size:
        return first, second
    return second, first


def _choose_backend(first: Path, second: Path,
                    info_first: Optional[dict],
                    info_second: Optional[dict]) -> tuple[Path, Path]:
    """Pick the data half from the two inventories: most local tables wins.

    The back-end owns the real tables and little else; the front-end owns the
    design objects and reaches the tables through links.
    """
    if info_first is None or info_second is None:
        return classify_pair(first, second)
    key_first = (len(info_first["local"]), -info_first["design"], first.stat().st_size)
    key_second = (len(info_second["local"]), -info_second["design"], second.stat().st_size)
    return (first, second) if key_first >= key_second else (second, first)


def _stage_copies(backend: Path, frontend: Path, workdir: Path) -> tuple[Path, Path]:
    """Copy both halves into `workdir`; the merge never touches the originals."""
    workdir.mkdir(parents=True, exist_ok=True)
    backend_suffix = backend.suffix.lower()
    if backend_suffix not in (".accdb", ".mdb"):
        backend_suffix = ".accdb"
    merged = workdir / f"{backend.stem}_merged{backend_suffix}"
    # Access refuses to import from a `.accdr` path, and would open a `.accde`
    # read-only; a plain `.accdb` copy avoids both.
    staged_frontend = workdir / f"{frontend.stem}_frontend.accdb"
    shutil.copy2(backend, merged)
    shutil.copy2(frontend, staged_frontend)
    return merged, staged_frontend


def _names_from_msys(db, kind: str) -> list[str]:
    names: list[str] = []
    rs = _safe(lambda: db.OpenRecordset(
        f"SELECT Name FROM MSysObjects WHERE Type = {MSYS_TYPES[kind]}", 4))
    if rs is None:
        return names
    try:
        while not rs.EOF:
            name = str(rs.Fields("Name").Value)
            if not name.startswith("~"):
                names.append(name)
            rs.MoveNext()
    finally:
        _safe(rs.Close)
    return names


def _query_names(db) -> list[str]:
    names: list[str] = []
    count = _safe(lambda: db.QueryDefs.Count, 0) or 0
    for i in range(count):
        name = _safe(lambda: str(db.QueryDefs(i).Name))
        if name and not name.startswith("~"):
            names.append(name)
    return names


def _table_names(db, *, linked: Optional[bool] = None) -> list[str]:
    """Table names, optionally restricted to linked or local tables."""
    names: list[str] = []
    count = _safe(lambda: db.TableDefs.Count, 0) or 0
    for i in range(count):
        tdef = _safe(lambda: db.TableDefs(i))
        if tdef is None:
            continue
        name = _safe(lambda: str(tdef.Name))
        if not name or name.startswith("MSys") or name.startswith("~"):
            continue
        is_linked = bool(_safe(lambda: str(tdef.Connect or "")))
        if linked is None or is_linked == linked:
            names.append(name)
    return names


def _existing_names(db) -> dict[str, set[str]]:
    return {
        "TABLE": {n.lower() for n in _table_names(db)},
        "QUERY": {n.lower() for n in _query_names(db)},
        "FORM": {n.lower() for n in _names_from_msys(db, "FORM")},
        "REPORT": {n.lower() for n in _names_from_msys(db, "REPORT")},
        "MACRO": {n.lower() for n in _names_from_msys(db, "MACRO")},
        "MODULE": {n.lower() for n in _names_from_msys(db, "MODULE")},
    }


def _inspect(engine, path: Path) -> Optional[dict]:
    """Inventory a database without making it the current one.

    DBEngine.OpenDatabase reads the file directly, so the database's AutoExec
    macro and startup form never run and broken table links never raise a
    modal dialog.
    """
    db = _safe(lambda: engine.OpenDatabase(str(path), False, True))
    if db is None:
        return None
    try:
        return {
            "local": _table_names(db, linked=False),
            "linked": _table_names(db, linked=True),
            "queries": _query_names(db),
            "design": sum(len(_names_from_msys(db, kind))
                          for kind in ("FORM", "REPORT", "MACRO", "MODULE")),
        }
    finally:
        _safe(db.Close)


def merge_split_database(first_path: str | Path,
                         second_path: str | Path,
                         workdir: str | Path) -> dict[str, Any]:
    """Merge two halves of a split Access application into one database.

    Which file is the back-end is decided from the files themselves, not from
    their extensions. Returns ``{"path", "backend", "frontend", "imported",
    "skipped", "warnings"}``. Raises `MergeError` when the merge cannot be
    attempted at all (wrong platform, no pywin32/Access, unreadable source).
    """
    first = Path(first_path).resolve()
    second = Path(second_path).resolve()

    if sys.platform != "win32":
        raise MergeError(
            "Merging a split Access application requires Windows with MS Access "
            f"installed; this backend runs on {sys.platform}. Merge the two files "
            "in Access and upload the single result instead.")
    try:
        import pythoncom
        import win32com.client
    except ImportError as exc:
        raise MergeError(
            f"pywin32 is not available on the backend ({exc}), so the front-end "
            "and back-end cannot be merged automatically.") from exc

    warnings: list[str] = []
    imported: dict[str, list[str]] = {}
    skipped: dict[str, list[str]] = {}

    try:
        pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
    except Exception:
        pythoncom.CoInitialize()

    # Any prompt Access raises during the import would block forever in a
    # service with no user; the extractor's watchdog answers them.
    dismisser = _DialogAutoDismisser()
    dismisser.start()

    app = None
    try:
        try:
            app = win32com.client.DispatchEx("Access.Application")
        except Exception as exc:
            raise MergeError(
                f"Could not start MS Access to merge the two files ({exc}). "
                "Merge them in Access and upload the single result instead.") from exc

        _safe(lambda: setattr(app, "Visible", False))
        _safe(lambda: setattr(app, "AutomationSecurity", 1))
        _safe(lambda: setattr(app, "DisplayAlerts", False))

        backend, frontend = _choose_backend(
            first, second, _inspect(app.DBEngine, first), _inspect(app.DBEngine, second))
        logger.info("Split application: back-end=%s front-end=%s",
                    backend.name, frontend.name)

        if frontend.suffix.lower() in COMPILED_EXTENSIONS:
            warnings.append(
                f"{frontend.name} is a compiled front-end; its VBA source was removed "
                "when it was built, so modules and form code cannot be recovered.")

        merged, staged_frontend = _stage_copies(backend, frontend, Path(workdir))

        try:
            app.OpenCurrentDatabase(str(merged), False)
        except Exception as exc:
            raise MergeError(f"Could not open the back-end database {backend.name}: {exc}") from exc
        _safe(lambda: app.DoCmd.SetWarnings(False))

        target_db = _safe(app.CurrentDb)
        if target_db is None:
            raise MergeError(
                f"MS Access opened {backend.name} but closed it again before the "
                "merge could start (startup macro or missing linked tables).")
        existing = _existing_names(target_db)

        source_db = _safe(lambda: app.DBEngine.OpenDatabase(str(staged_frontend), False, True))
        if source_db is None:
            raise MergeError(f"Could not read the front-end database {frontend.name}.")

        # Local (non-linked) tables only: the front-end's linked tables already
        # point at the back-end, which is the file being merged into.
        local_tables = [n for n in _table_names(source_db, linked=False)
                        if n.lower() not in existing["TABLE"]]
        source_names: dict[str, list[str]] = {"TABLE": local_tables,
                                              "QUERY": _query_names(source_db)}
        for kind in ("FORM", "REPORT", "MACRO", "MODULE"):
            source_names[kind] = _names_from_msys(source_db, kind)
        _safe(source_db.Close)

        for kind, obj_type in (("TABLE", AC_TABLE),) + IMPORT_ORDER:
            done: list[str] = []
            missed: list[str] = []
            for name in source_names.get(kind, []):
                if name.lower() in existing[kind]:
                    # Keep the back-end's own object: renaming it to <name>1
                    # would silently break every reference to it.
                    missed.append(name)
                    continue
                try:
                    app.DoCmd.TransferDatabase(
                        AC_IMPORT, "Microsoft Access", str(staged_frontend),
                        obj_type, name, name, False)
                    done.append(name)
                except Exception as exc:
                    missed.append(name)
                    warnings.append(f"{kind.lower()} '{name}' could not be imported: {exc}")
            if done:
                imported[kind] = done
            if missed:
                skipped[kind] = missed

        _safe(app.CloseCurrentDatabase)
    finally:
        _safe(dismisser.stop)
        if app is not None:
            _safe(app.Quit)
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass

    if not any(imported.get(kind) for kind, _ in IMPORT_ORDER):
        warnings.append(
            f"No design objects were imported from {frontend.name}; the back-end "
            "already contained objects with the same names, or the front-end is empty.")

    logger.info("Merged %s + %s -> %s (imported: %s)", backend.name, frontend.name,
                merged.name, {k: len(v) for k, v in imported.items()})

    return {
        "path": str(merged),
        "backend": str(backend),
        "frontend": str(frontend),
        "imported": imported,
        "skipped": skipped,
        "warnings": warnings,
    }
