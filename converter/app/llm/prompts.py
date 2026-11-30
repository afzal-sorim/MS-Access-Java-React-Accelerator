"""Versioned prompt registry.

Prompts live in ``<repo>/prompts/<area>/<name>.txt`` and are referenced by id
(``"brd/system"``). Optional front matter sets an explicit version:

    ---
    version: 3
    description: BRD system prompt
    ---
    <prompt text>

Without front matter the version is the first 8 hex chars of the content
hash, so any edit produces a new version. The version is recorded in LLM usage
metrics and is part of the response-cache key, so changing a prompt never
returns stale cached output. Prompt history is the git history of the file.
"""
from __future__ import annotations

import hashlib
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from converter.app.settings import REPO_ROOT

DEFAULT_PROMPTS_DIR = REPO_ROOT / "prompts"


@dataclass(frozen=True)
class Prompt:
    id: str
    version: str
    text: str
    sha: str
    meta: dict = field(default_factory=dict)

    def render(self, **values) -> str:
        """Substitute ``{name}`` placeholders; unknown braces are left untouched
        (prompts often contain JSON examples)."""
        out = self.text
        for key, value in values.items():
            out = out.replace("{" + key + "}", str(value))
        return out


def _parse(prompt_id: str, raw: str) -> Prompt:
    meta: dict[str, str] = {}
    text = raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) == 3:
            for line in parts[1].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            text = parts[2].lstrip("\r\n")
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return Prompt(prompt_id, meta.get("version") or sha[:8], text, sha, meta)


class PromptRegistry:
    def __init__(self, root: Path = DEFAULT_PROMPTS_DIR):
        self.root = Path(root)
        self._cache: dict[str, tuple[float, Prompt]] = {}
        self._lock = threading.Lock()

    def _path(self, prompt_id: str) -> Path:
        for ext in (".txt", ".md"):
            p = self.root / f"{prompt_id}{ext}"
            if p.is_file():
                return p
        raise KeyError(f"Prompt '{prompt_id}' not found under {self.root}")

    def get(self, prompt_id: str) -> Prompt:
        path = self._path(prompt_id)
        mtime = path.stat().st_mtime
        with self._lock:
            cached = self._cache.get(prompt_id)
            if cached and cached[0] == mtime:
                return cached[1]
            prompt = _parse(prompt_id, path.read_text(encoding="utf-8"))
            self._cache[prompt_id] = (mtime, prompt)
            return prompt

    def try_get(self, prompt_id: str) -> Optional[Prompt]:
        try:
            return self.get(prompt_id)
        except KeyError:
            return None

    def list(self) -> list[dict]:
        out = []
        for p in sorted(self.root.rglob("*")):
            if p.suffix in (".txt", ".md") and p.is_file() and p.name.lower() != "readme.md":
                pid = p.relative_to(self.root).with_suffix("").as_posix()
                pr = self.get(pid)
                out.append({"id": pid, "version": pr.version, "sha": pr.sha[:12]})
        return out


_registry: Optional[PromptRegistry] = None


def get_prompt_registry() -> PromptRegistry:
    global _registry
    if _registry is None:
        _registry = PromptRegistry()
    return _registry


def get_prompt(prompt_id: str) -> Prompt:
    return get_prompt_registry().get(prompt_id)
