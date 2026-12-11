"""Load the repository's verified generated-technology versions."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_technology_versions() -> dict[str, Any]:
    path = Path(__file__).resolve().parents[2] / "technology-versions.json"
    try:
        versions = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Unable to load technology versions from {path}: {exc}") from exc
    if not isinstance(versions, dict):
        raise RuntimeError(f"Technology versions file must contain an object: {path}")
    return versions
