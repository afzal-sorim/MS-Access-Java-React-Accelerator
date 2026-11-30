"""Hidden-failure channel: swallowed errors become logged, countable diagnostics.

Replace ``except ...: pass`` with::

    except OSError as exc:
        diagnostics.record("sql_files.cache_write", exc)

``drain()`` returns (and clears) the collected entries; the regeneration
scripts write them to ``migration-report/diagnostics.json`` and the coverage
engine reports their count, so a failure can no longer disappear silently.
"""
from __future__ import annotations

import logging
import threading
from typing import Any

logger = logging.getLogger("converter.diagnostics")
_LOCK = threading.Lock()
_ENTRIES: list[dict[str, str]] = []


def record(where: str, error: Any, *, severity: str = "warning") -> None:
    msg = f"{type(error).__name__}: {error}" if isinstance(error, BaseException) else str(error)
    with _LOCK:
        _ENTRIES.append({"where": where, "severity": severity, "message": msg})
    logger.warning("[%s] %s", where, msg)


def snapshot() -> list[dict[str, str]]:
    with _LOCK:
        return list(_ENTRIES)


def drain() -> list[dict[str, str]]:
    with _LOCK:
        out = list(_ENTRIES)
        _ENTRIES.clear()
    return out
