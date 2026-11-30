"""Analysis cache: analyse an Access application once and reuse the result.

The (slow) MS Access extraction result is stored under a key derived from

* the SHA-256 of the source file bytes (or of every file in a VBA source
  folder), so the same application is recognised regardless of its file name
  or upload path, and a changed database is always re-analysed;
* a fingerprint of the extractor code, so upgrading the converter invalidates
  stale entries automatically.

Layout: ``<ANALYSIS_CACHE_DIR>/<key>/extraction.json`` + ``meta.json``.
Writes are atomic (temp file + rename) so concurrent jobs never read a
half-written entry.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import time
from pathlib import Path
from typing import Any, Optional

from converter.app import settings

logger = logging.getLogger("converter.analysis_cache")

CACHE_FORMAT = 1
_CHUNK = 1024 * 1024
# Code whose output is stored in the cache: changing it must invalidate entries.
_EXTRACTOR_MODULES = ("extractor.py", "vba_files.py", "merge.py", "local_source.py",
                      "legacy_catalog.py", "source_formats.py")
_fingerprint: Optional[str] = None


def _extractor_fingerprint() -> str:
    global _fingerprint
    if _fingerprint is None:
        h = hashlib.sha256(f"format={CACHE_FORMAT}".encode())
        access_dir = Path(__file__).resolve().parent
        for name in _EXTRACTOR_MODULES:
            p = access_dir / name
            if p.exists():
                h.update(name.encode())
                h.update(p.read_bytes())
        _fingerprint = h.hexdigest()[:16]
    return _fingerprint


def hash_source(source: str | Path) -> Optional[str]:
    """SHA-256 of a source file, or of all files in a source folder."""
    p = Path(source)
    h = hashlib.sha256()
    try:
        if p.is_file():
            files = [p]
        elif p.is_dir():
            files = sorted(f for f in p.rglob("*") if f.is_file())
        else:
            return None
        for f in files:
            if p.is_dir():
                h.update(str(f.relative_to(p)).replace("\\", "/").encode())
            with f.open("rb") as fh:
                while chunk := fh.read(_CHUNK):
                    h.update(chunk)
    except OSError as e:
        logger.warning("Cannot hash %s for analysis cache: %s", p, e)
        return None
    return h.hexdigest()


def combine_hashes(*hashes: str) -> str:
    """One key for several source files (e.g. split front-end + back-end)."""
    return hashlib.sha256("|".join(sorted(hashes)).encode()).hexdigest()


def cache_key(source_hash: str) -> str:
    return f"{source_hash}-{_extractor_fingerprint()}"


def _entry_dir(key: str) -> Path:
    return settings.ANALYSIS_CACHE_DIR / key


def _expired(meta: dict) -> bool:
    max_days = settings.ANALYSIS_CACHE_MAX_AGE_DAYS
    return bool(max_days) and (time.time() - float(meta.get("created_at", 0))) > max_days * 86400


def lookup(source_hash: Optional[str]) -> Optional[Path]:
    """Return the cached ``extraction.json`` for this source, if usable."""
    if not settings.ANALYSIS_CACHE_ENABLED or not source_hash:
        return None
    d = _entry_dir(cache_key(source_hash))
    extraction, meta_path = d / "extraction.json", d / "meta.json"
    if not (extraction.is_file() and meta_path.is_file()):
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if _expired(meta):
        shutil.rmtree(d, ignore_errors=True)
        return None
    try:  # record the hit (best effort)
        meta["hits"] = int(meta.get("hits", 0)) + 1
        meta["last_used_at"] = time.time()
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    except OSError:
        pass
    return extraction


def store(source_hash: Optional[str], extraction: dict[str, Any], *, source_name: str = "", job_id: str = "") -> Optional[Path]:
    """Save an extraction result. Partial/failed extractions are not cached."""
    if not settings.ANALYSIS_CACHE_ENABLED or not source_hash or not isinstance(extraction, dict):
        return None
    if extraction.get("error") or not any(extraction.get(k) for k in ("tables", "queries", "forms", "reports", "macros", "modules")):
        logger.info("Not caching empty/failed extraction for %s", source_name or source_hash[:12])
        return None
    d = _entry_dir(cache_key(source_hash))
    try:
        d.mkdir(parents=True, exist_ok=True)
        tmp = d / f"extraction.json.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(extraction, default=str), encoding="utf-8")
        os.replace(tmp, d / "extraction.json")
        meta = {
            "source_hash": source_hash, "extractor": _extractor_fingerprint(),
            "source_name": source_name, "job_id": job_id,
            "created_at": time.time(), "last_used_at": time.time(), "hits": 0,
            "counts": {k: len(extraction.get(k) or []) for k in ("tables", "queries", "forms", "reports", "macros", "modules")},
        }
        (d / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return d / "extraction.json"
    except OSError as e:
        logger.warning("Could not write analysis cache entry: %s", e)
        return None


def list_entries() -> list[dict]:
    root = settings.ANALYSIS_CACHE_DIR
    out = []
    if root.exists():
        for d in sorted(root.iterdir()):
            try:
                meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
                meta["key"] = d.name
                meta["stale"] = not d.name.endswith(_extractor_fingerprint()) or _expired(meta)
                meta["size_bytes"] = (d / "extraction.json").stat().st_size
                out.append(meta)
            except (OSError, ValueError):
                continue
    return out


def clear(source_hash: Optional[str] = None) -> int:
    """Remove one application's entries (any extractor version) or everything."""
    root = settings.ANALYSIS_CACHE_DIR
    removed = 0
    if source_hash is None:
        # Also drop the extractor's own low-level cache so the next run really
        # re-reads MS Access.
        inner = Path(os.environ.get("CONVERTER_EXTRACT_CACHE_DIR") or (settings.OUTPUT_DIR / ".extract_cache"))
        if inner.is_dir():
            for f in inner.glob("*.json"):
                f.unlink(missing_ok=True)
    if not root.exists():
        return removed
    for d in root.iterdir():
        if d.is_dir() and (source_hash is None or d.name.startswith(f"{source_hash}-")):
            shutil.rmtree(d, ignore_errors=True)
            removed += 1
    return removed
