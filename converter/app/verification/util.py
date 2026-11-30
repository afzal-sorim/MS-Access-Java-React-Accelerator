"""Small helpers shared by the verification modules."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any


def norm(s: Any) -> str:
    """Normalise an identifier for cross-language comparison (matches coverage_engine._n)."""
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def sha_files(paths: list[Path], root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(paths):
        try:
            h.update(str(p.relative_to(root)).replace("\\", "/").encode())
            h.update(b"\0")
            h.update(p.read_bytes())
        except OSError:
            continue
    return h.hexdigest()


_SKIP_DIRS = {"node_modules", "dist", "target", "build", ".git", "__pycache__", "verification"}


def walk_files(base: Path) -> list[Path]:
    if not base.exists():
        return []
    out = []
    for p in base.rglob("*"):
        if p.is_file() and not (set(p.relative_to(base).parts) & _SKIP_DIRS):
            out.append(p)
    return out


def compute_fingerprints(job_dir: Path) -> dict[str, str]:
    """Per-module hash of the generated artefacts a verification result depends on."""
    schema = [p for p in [job_dir / "database" / "schema.sql", job_dir / "application_ir.json"] if p.exists()]
    fp = {
        "database": sha_files(schema, job_dir),
        "backend": sha_files(walk_files(job_dir / "backend"), job_dir),
        "frontend": sha_files(walk_files(job_dir / "frontend"), job_dir),
    }
    fp["integration"] = hashlib.sha256("|".join(fp[k] for k in ("database", "backend", "frontend")).encode()).hexdigest()
    return fp
