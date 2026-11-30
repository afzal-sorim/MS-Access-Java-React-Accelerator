"""Persistence of verification runs and their evidence.

Layout (inside the job directory, next to the existing migration report)::

    migration-report/verification/
        latest.json              newest run (full functionality + test results)
        history/<run_id>.json    every run ever executed (never overwritten)
        evidence/<run_id>.log    full statement log of that run
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Optional


_RUN_ID = re.compile(r"^[0-9]{8}T[0-9]{6}-[0-9a-f]{6}$")
_SHOT_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}\.png$")


class VerificationStore:
    def __init__(self, job_dir: str | Path) -> None:
        self.root = Path(job_dir) / "migration-report" / "verification"

    @property
    def latest_path(self) -> Path:
        return self.root / "latest.json"

    def evidence_path(self, run_id: str) -> Path:
        return self.root / "evidence" / f"{run_id}.log"

    def screenshot_dir(self, run_id: str) -> Path:
        return self.root / "screenshots" / run_id

    def screenshot_path(self, run_id: str, name: str) -> Optional[Path]:
        """Stored screenshot, or None when the ids are malformed / the file is missing (no traversal)."""
        if not _RUN_ID.fullmatch(run_id or "") or not _SHOT_NAME.fullmatch(name or ""):
            return None
        p = self.screenshot_dir(run_id) / name
        return p if p.is_file() else None

    def save_run(self, run: dict[str, Any], log_lines: list[str]) -> Path:
        (self.root / "history").mkdir(parents=True, exist_ok=True)
        (self.root / "evidence").mkdir(parents=True, exist_ok=True)
        self.evidence_path(run["run_id"]).write_text("\n".join(log_lines), encoding="utf-8")
        text = json.dumps(run, indent=2, default=str)
        (self.root / "history" / f"{run['run_id']}.json").write_text(text, encoding="utf-8")
        self.latest_path.write_text(text, encoding="utf-8")
        return self.latest_path

    def load_latest(self) -> Optional[dict[str, Any]]:
        try:
            return json.loads(self.latest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def history(self) -> list[dict[str, Any]]:
        out = []
        for p in sorted((self.root / "history").glob("*.json")) if (self.root / "history").exists() else []:
            try:
                r = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            out.append({"run_id": r.get("run_id"), "generated_at": r.get("generated_at"),
                        "summary": r.get("summary", {}), "rerun_of": r.get("rerun_of")})
        return out

    def load_run(self, run_id: str) -> Optional[dict[str, Any]]:
        try:
            return json.loads((self.root / "history" / f"{run_id}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
