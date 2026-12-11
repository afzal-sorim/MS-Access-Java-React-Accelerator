"""Single registry of the MS Access file formats the converter accepts.

Every upload check, local-source check, merge and extraction step reads the
extension lists from here, so supporting a new Access format means adding it
in one place. Formats are classified by what is *inside* the file rather than
by name:

* database files (Jet / ACE engine) - opened directly;
* aliases - the same binary as a database file under another extension
  (runtime ``.accdr``, add-ins ``.accda``/``.mda``); staged as the base type
  because COM automation refuses to open them under their own extension;
* packages - a signed ``.accdc`` package or `.zip` archive wrapping one
  database or code modules; it is unpacked and inner items are migrated.
* code/text files - `.bas`, `.cls`, `.frm`, `.vba`, `.vb`, `.txt` containing VBA/form text definitions.
"""
from __future__ import annotations

import logging
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

logger = logging.getLogger("converter.source_formats")

# extension -> (human label, kind, staged extension)
FORMATS: dict[str, tuple[str, str, str]] = {
    ".accdb": ("Access 2007-2016+ (.accdb)", "database", ".accdb"),
    ".mdb": ("Access 97 / 2000-2003 (.mdb)", "database", ".mdb"),
    ".accde": ("Access compiled front-end (.accde)", "database", ".accde"),
    ".mde": ("Access compiled front-end (.mde)", "database", ".mde"),
    ".accdr": ("Access runtime front-end (.accdr)", "alias", ".accdb"),
    ".accda": ("Access add-in (.accda)", "alias", ".accdb"),
    ".mda": ("Access add-in (.mda)", "alias", ".mdb"),
    ".accdc": ("Access signed package (.accdc)", "package", ""),
    ".bas": ("VBA Standard Module (.bas)", "code", ".bas"),
    ".cls": ("VBA Class Module (.cls)", "code", ".cls"),
    ".frm": ("Access Form Text Export (.frm)", "form", ".frm"),
    ".vba": ("VBA Source File (.vba)", "code", ".vba"),
    ".vb": ("Visual Basic Source File (.vb)", "code", ".vb"),
    ".txt": ("Text Export / Code (.txt)", "text", ".txt"),
    ".zip": ("Source Archive (.zip)", "package", ""),
}

ACCESS_EXTENSIONS: tuple[str, ...] = tuple(FORMATS)
DATABASE_EXTENSIONS: tuple[str, ...] = tuple(e for e, f in FORMATS.items() if f[1] not in ("package", "code", "text", "form"))
PACKAGE_EXTENSIONS: tuple[str, ...] = tuple(e for e, f in FORMATS.items() if f[1] == "package")
COMPILED_EXTENSIONS: tuple[str, ...] = (".accde", ".mde")
CODE_EXTENSIONS: tuple[str, ...] = (".bas", ".cls", ".frm", ".vba", ".vb", ".txt")

JET_SIGNATURES = (b"Standard Jet DB", b"Standard ACE DB")
CAB_SIGNATURE = b"MSCF"
ZIP_SIGNATURE = b"PK\x03\x04"


class PackageError(ValueError):
    """A package file could not be unpacked into an Access database or source archive."""


def describe_format(extension: str) -> str:
    return FORMATS.get((extension or "").lower(), (f"Access source/database ({extension})", "", ""))[0]


def is_access_file(name: str | Path) -> bool:
    return Path(str(name)).suffix.lower() in FORMATS


def detect_engine(path: str | Path) -> dict:
    """Read the file header and report engine, version, or format type."""
    info = {"signature": None, "engine": "unknown", "version_byte": None, "format_kind": "unknown"}
    try:
        with open(path, "rb") as fh:
            head = fh.read(0x20)
    except OSError:
        return info

    ext = Path(path).suffix.lower()
    if head[:4] == CAB_SIGNATURE or head[:4] == ZIP_SIGNATURE or ext in (".accdc", ".zip"):
        info.update(signature="ARCHIVE", engine="package", format_kind="package")
        return info

    if ext in CODE_EXTENSIONS or ext == ".frm":
        info.update(signature="TEXT_CODE", engine="text", format_kind="code")
        return info

    for sig in JET_SIGNATURES:
        if len(head) >= 4 + len(sig) and head[4:4 + len(sig)] == sig:
            info["signature"] = sig.decode()
            vb = head[0x14] if len(head) > 0x14 else None
            info["version_byte"] = vb
            info["format_kind"] = "compiled" if ext in COMPILED_EXTENSIONS else "database"
            if sig.startswith(b"Standard ACE"):
                info["engine"] = "ACE"
            elif vb == 0:
                info["engine"] = "Jet3"
            else:
                info["engine"] = "Jet4"
            return info

    # Fallback inspection by extension kind
    kind = FORMATS.get(ext, ("", "unknown", ""))[1]
    info["format_kind"] = kind
    return info


def head_is_valid(filename: str, head: bytes) -> bool:
    """Do the first bytes match what the extension or signatures promise?"""
    ext = Path(filename).suffix.lower()
    if ext not in FORMATS:
        return False
    kind = FORMATS[ext][1]
    if kind == "package":
        return head.startswith(CAB_SIGNATURE) or head.startswith(ZIP_SIGNATURE)
    if kind in ("code", "text", "form"):
        return True  # Text files can start with arbitrary text/BOM
    return any(len(head) >= 4 + len(s) and head[4:4 + len(s)] == s for s in JET_SIGNATURES)


def _expand_cab(cab: Path, dest: Path) -> None:
    """Extract every member of a CAB archive into *dest*."""
    dest.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        exe = shutil.which("expand") or str(Path(r"C:\Windows\System32\expand.exe"))
        proc = subprocess.run([exe, str(cab), "-F:*", str(dest)],
                              capture_output=True, text=True, timeout=600)
        if proc.returncode != 0:
            raise PackageError(f"expand.exe failed: {proc.stderr or proc.stdout}")
        return
    exe = shutil.which("cabextract")
    if not exe:
        raise PackageError("Unpacking .accdc needs 'cabextract' on non-Windows hosts")
    proc = subprocess.run([exe, "-d", str(dest), str(cab)],
                          capture_output=True, text=True, timeout=600)
    if proc.returncode != 0:
        raise PackageError(f"cabextract failed: {proc.stderr or proc.stdout}")


def _expand_zip(zip_path: Path, dest: Path) -> None:
    """Extract a ZIP archive into *dest*."""
    import zipfile
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(dest)


def unpack_package(package: Path, dest_dir: Optional[Path] = None) -> Path:
    """Unpack a signed ``.accdc`` package or `.zip` archive; return the inner database or primary file path."""
    package = Path(package)
    work = Path(dest_dir) if dest_dir else Path(tempfile.mkdtemp(prefix="pkg-"))
    if package.suffix.lower() == ".zip" or package.read_bytes().startswith(ZIP_SIGNATURE):
        _expand_zip(package, work)
    else:
        _expand_cab(package, work)

    candidates = []
    for p in work.rglob("*"):
        if p.is_file():
            try:
                with open(p, "rb") as fh:
                    head = fh.read(32)
            except OSError:
                continue
            if any(len(head) >= 4 + len(s) and head[4:4 + len(s)] == s for s in JET_SIGNATURES):
                candidates.append(p)
            elif p.suffix.lower() in CODE_EXTENSIONS:
                candidates.append(p)
    if not candidates:
        raise PackageError(f"'{package.name}' does not contain an Access database or recognized source files")
    inner = max(candidates, key=lambda p: p.stat().st_size)
    logger.info("Unpacked package %s -> %s", package.name, inner.name)
    return inner


def normalize_staged(staged: Path) -> Path:
    """Turn a converter-owned staged copy into a file COM can open or process."""
    staged = Path(staged)
    ext = staged.suffix.lower()
    kind = FORMATS.get(ext, ("", "database", ext))[1]
    if kind == "alias":
        target = staged.with_suffix(FORMATS[ext][2])
        staged.replace(target)
        return target
    if kind == "package":
        out = staged.parent / f"{staged.stem}_unpacked"
        inner = unpack_package(staged, out)
        if inner.suffix.lower() in DATABASE_EXTENSIONS:
            target = staged.parent / f"{staged.stem}{inner.suffix.lower()}"
            if target.exists():
                target.unlink()
            shutil.move(str(inner), str(target))
            shutil.rmtree(out, ignore_errors=True)
            return target
        return inner
    return staged
