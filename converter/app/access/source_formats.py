"""Single registry of the MS Access file formats the converter accepts.

Every upload check, local-source check, merge and extraction step reads the
extension lists from here, so supporting a new Access format means adding it
in one place. Formats are classified by what is *inside* the file rather than
by name:

* database files (Jet / ACE engine) - opened directly;
* aliases - the same binary as a database file under another extension
  (runtime ``.accdr``, add-ins ``.accda``/``.mda``); staged as the base type
  because COM automation refuses to open them under their own extension;
* packages - a signed ``.accdc`` package is a CAB archive wrapping one
  database; it is unpacked and the inner database is migrated.

Everything else (format detection, object recovery for legacy Jet 3 designs)
is decided from the file contents at extraction time.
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
}

ACCESS_EXTENSIONS: tuple[str, ...] = tuple(FORMATS)
DATABASE_EXTENSIONS: tuple[str, ...] = tuple(e for e, f in FORMATS.items() if f[1] != "package")
PACKAGE_EXTENSIONS: tuple[str, ...] = tuple(e for e, f in FORMATS.items() if f[1] == "package")
COMPILED_EXTENSIONS: tuple[str, ...] = (".accde", ".mde")

JET_SIGNATURES = (b"Standard Jet DB", b"Standard ACE DB")
CAB_SIGNATURE = b"MSCF"


class PackageError(ValueError):
    """A package file could not be unpacked into an Access database."""


def describe_format(extension: str) -> str:
    return FORMATS.get((extension or "").lower(), (f"Access database ({extension})", "", ""))[0]


def is_access_file(name: str | Path) -> bool:
    return Path(str(name)).suffix.lower() in FORMATS


def detect_engine(path: str | Path) -> dict:
    """Read the database header and report engine / version.

    Jet stores a version byte at offset 0x14: 0 = Jet 3 (Access 95/97),
    1 = Jet 4 (2000-2003), 2+ = ACE (2007+).
    """
    info = {"signature": None, "engine": "unknown", "version_byte": None}
    try:
        with open(path, "rb") as fh:
            head = fh.read(0x20)
    except OSError:
        return info
    if head[:4] == CAB_SIGNATURE:
        info.update(signature="CAB", engine="package")
        return info
    for sig in JET_SIGNATURES:
        if head[4:4 + len(sig)] == sig:
            info["signature"] = sig.decode()
            vb = head[0x14] if len(head) > 0x14 else None
            info["version_byte"] = vb
            if sig.startswith(b"Standard ACE"):
                info["engine"] = "ACE"
            elif vb == 0:
                info["engine"] = "Jet3"
            else:
                info["engine"] = "Jet4"
    return info


def head_is_valid(filename: str, head: bytes) -> bool:
    """Do the first bytes match what the extension promises?"""
    ext = Path(filename).suffix.lower()
    if ext not in FORMATS:
        return False
    if FORMATS[ext][1] == "package":
        return head.startswith(CAB_SIGNATURE)
    return any(head[4:4 + len(s)] == s for s in JET_SIGNATURES)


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


def unpack_package(package: Path, dest_dir: Optional[Path] = None) -> Path:
    """Unpack a signed ``.accdc`` package; return the inner database path.

    The package is a CAB holding the database (plus the signature). The
    inner file is picked by content, not name: the largest member carrying a
    Jet/ACE signature.
    """
    package = Path(package)
    work = Path(dest_dir) if dest_dir else Path(tempfile.mkdtemp(prefix="accdc-"))
    _expand_cab(package, work)
    candidates = []
    for p in work.rglob("*"):
        if p.is_file():
            try:
                with open(p, "rb") as fh:
                    head = fh.read(32)
            except OSError:
                continue
            if any(head[4:4 + len(s)] == s for s in JET_SIGNATURES):
                candidates.append(p)
    if not candidates:
        raise PackageError(f"'{package.name}' does not contain an Access database")
    inner = max(candidates, key=lambda p: p.stat().st_size)
    # Give it an extension COM accepts, chosen from the engine signature.
    engine = detect_engine(inner)["engine"]
    want = ".accdb" if engine == "ACE" else ".mdb"
    if inner.suffix.lower() not in DATABASE_EXTENSIONS:
        inner = inner.rename(inner.with_suffix(want))
    logger.info("Unpacked %s -> %s (%s)", package.name, inner.name, engine)
    return inner


def normalize_staged(staged: Path) -> Path:
    """Turn a converter-owned staged copy into a file COM can open.

    Aliases are renamed to their base extension; packages are unpacked next
    to the staged copy. Never called on a user's own file.
    """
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
        target = staged.parent / f"{staged.stem}{inner.suffix.lower()}"
        if target.exists():
            target.unlink()
        shutil.move(str(inner), str(target))
        shutil.rmtree(out, ignore_errors=True)
        return target
    return staged
