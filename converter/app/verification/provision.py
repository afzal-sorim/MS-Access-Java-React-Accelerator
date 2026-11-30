"""Automatic provisioning of build tools for verification (no admin rights needed).

Maven is downloaded from the official Apache archive, its SHA-512 checksum is verified, and it is unpacked
into a managed folder (``VERIFY_TOOLS_DIR``'s first entry, else ``<repo>/storage/tools``).  Nothing is
installed system-wide and TLS checks are never disabled.  Disable with ``VERIFY_AUTO_PROVISION=0``.
A JDK is *not* downloaded here: the generated pom decides which one is needed (see toolchain.py).
"""
from __future__ import annotations

import hashlib
import logging
import os
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

MAVEN_VERSION = os.environ.get("VERIFY_MAVEN_VERSION", "3.9.9")
_BASE = "https://archive.apache.org/dist/maven/maven-3/{v}/binaries/apache-maven-{v}-bin.zip"


def enabled() -> bool:
    return os.environ.get("VERIFY_AUTO_PROVISION", "1").strip().lower() not in ("0", "false", "no", "off")


def tools_dir() -> Path:
    first = next(iter(filter(None, os.environ.get("VERIFY_TOOLS_DIR", "").split(os.pathsep))), None)
    return Path(first) if first else Path(__file__).resolve().parents[3] / "storage" / "tools"


def managed_maven() -> Optional[str]:
    exe = tools_dir() / f"apache-maven-{MAVEN_VERSION}" / "bin" / ("mvn.cmd" if os.name == "nt" else "mvn")
    return str(exe) if exe.is_file() else None


def _download(url: str, dest: Path) -> None:
    with urllib.request.urlopen(url, timeout=120) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)


def ensure_maven(log: Optional[list] = None) -> tuple[Optional[str], str]:
    """Return (path to mvn, note).  Path is None and note explains why when it could not be provisioned."""
    have = managed_maven()
    if have:
        return have, "managed Maven already installed"
    if not enabled():
        return None, "automatic provisioning disabled (VERIFY_AUTO_PROVISION=0)"
    url = _BASE.format(v=MAVEN_VERSION)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            zpath = Path(tmp) / "maven.zip"
            _download(url, zpath)
            expected = urllib.request.urlopen(url + ".sha512", timeout=60).read().decode().split()[0].lower()
            actual = hashlib.sha512(zpath.read_bytes()).hexdigest()
            if actual != expected:
                return None, "Maven download failed its SHA-512 check; not installed"
            target = tools_dir()
            target.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zpath) as z:
                z.extractall(target)
    except Exception as exc:  # noqa: BLE001 - provisioning must never crash verification
        msg = f"could not download Maven from {url}: {type(exc).__name__}: {exc}"
        logger.warning(msg)
        if log is not None:
            log.append("-- provision: " + msg)
        return None, msg
    exe = managed_maven()
    if exe and os.name != "nt":
        os.chmod(exe, 0o755)
    note = f"installed Maven {MAVEN_VERSION} (checksum verified) into {tools_dir()}"
    if log is not None:
        log.append("-- provision: " + note)
    return exe, note if exe else "Maven archive unpacked but mvn was not found"
