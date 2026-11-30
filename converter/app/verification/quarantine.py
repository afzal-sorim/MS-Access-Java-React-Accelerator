"""Compile-error quarantine for verification builds.

When the generated backend does not compile, verification would otherwise stop at the first build and
report every route as BLOCKED. This module works on a *copy* of the project: for every javac error it
finds the enclosing method and replaces its body with a throwing stub, then lets the caller rebuild.
Nothing is hidden - each quarantined method is returned (file, method, javac message) so it can be
reported as a conversion defect, and the original sources are never modified.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

_ERR = re.compile(r"\[ERROR\]\s+/?([A-Za-z]:)?(?P<path>.+?\.java):\[(?P<line>\d+),\d+\]\s*(?P<msg>.*)")
_SIG = re.compile(r"^\s*(?:(?:public|private|protected|static|final|synchronized)\s+)+"
                  r"(?:[\w<>\[\],.? ]+?\s+)?\w+\s*\([^;]*\)\s*(?:throws\s+[\w., ]+)?\{\s*$")


def parse_errors(log: str) -> list[tuple[str, int, str]]:
    out, seen = [], set()
    for ln in log.splitlines():
        m = _ERR.search(ln)
        if not m:
            continue
        drive = m.group(1) or ""
        key = (drive + m.group("path"), int(m.group("line")))
        if key not in seen:
            seen.add(key)
            out.append((key[0], key[1], m.group("msg").strip()))
    return out


def _method_span(lines: list[str], err_line: int) -> tuple[int, int, str] | None:
    """(signature_idx, closing_idx, name) of the method enclosing 1-based `err_line`."""
    i = min(err_line, len(lines)) - 1
    while i >= 0:
        if _SIG.match(lines[i]) and not lines[i].lstrip().startswith(("if", "for", "while", "switch")):
            depth, j = 0, i
            while j < len(lines):
                code = re.sub(r'"(?:\\.|[^"\\])*"', '""', lines[j])
                code = re.sub(r"//.*$", "", code)
                depth += code.count("{") - code.count("}")
                if depth == 0 and j >= i:
                    break
                j += 1
            if j >= err_line - 1:
                name = re.search(r"(\w+)\s*\(", lines[i]).group(1)
                return i, j, name
            return None
        i -= 1
    return None


def quarantine(root: Path, log: str) -> tuple[list[dict], list[str]]:
    """Stub every method that javac rejected. Returns (quarantined, unresolved_messages)."""
    done, unresolved = [], []
    by_file: dict[str, list[tuple[int, str]]] = {}
    for path, line, msg in parse_errors(log):
        by_file.setdefault(path, []).append((line, msg))
    for path, errs in by_file.items():
        f = Path(path)
        if not f.is_absolute() or not f.exists():
            cand = list(root.rglob(f.name))
            if not cand:
                unresolved.append(f"{path}: file not found")
                continue
            f = cand[0]
        lines = f.read_text(encoding="utf-8", errors="replace").split("\n")
        spans: dict[int, tuple[int, int, str, str]] = {}
        for line, msg in errs:
            sp = _method_span(lines, line)
            if sp is None:
                unresolved.append(f"{f.name}:{line} {msg}")
                continue
            spans.setdefault(sp[0], (sp[0], sp[1], sp[2], msg))
        for start, end, name, msg in sorted(spans.values(), reverse=True):
            text = (msg or "does not compile").replace('"', "'")[:120]
            lines[start + 1:end] = [f'    throw new UnsupportedOperationException("Not compilable after conversion: {text}");']
            done.append({"file": f.name, "method": name, "error": msg})
        f.write_text("\n".join(lines), encoding="utf-8")
    return done, unresolved


def clone_project(project: Path, dest: Path) -> Path:
    if dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(project, dest, ignore=shutil.ignore_patterns("target", ".git", "node_modules"))
    return dest
