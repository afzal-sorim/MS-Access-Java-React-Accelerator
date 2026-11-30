"""Dialect-neutral SQL script splitting.

Splits a script into statements while honouring everything that can hide a
``;`` or an apostrophe: single-quoted strings (``''`` escapes, optional
backslash escapes for ``E'..'`` strings), double-quoted / bracketed / backtick
identifiers, ``--`` and ``/* */`` comments (an apostrophe inside a comment
does NOT open a string), and PostgreSQL dollar-quoted bodies.

No dialect assumptions beyond those lexical rules, so it is safe for every
adapter.  Used by ``DatabaseAdapter.execute_script`` so that one bad statement
is reported precisely instead of blocking the whole job.
"""
from __future__ import annotations

import re
from typing import Iterator

_DOLLAR = re.compile(r"\$[A-Za-z_][A-Za-z_0-9]*\$|\$\$")
# whitespace and comments in front of a statement (kept out of the statement text and error evidence)
_LEADING_COMMENTS = re.compile(r"(?:\s+|--[^\n]*|/\*.*?\*/)+", re.S)


def split_statements(sql: str) -> list[tuple[int, str]]:
    """[(1-based start line, statement text)] - comments-only chunks are dropped."""
    out: list[tuple[int, str]] = []
    n, i = len(sql), 0
    buf: list[str] = []
    start_line, line = 1, 1
    has_code = False

    def flush() -> None:
        nonlocal buf, has_code, start_line
        raw = "".join(buf)
        lead = _LEADING_COMMENTS.match(raw)
        skipped = raw[:lead.end()] if lead else ""
        text = raw[len(skipped):].strip()
        if has_code and text:
            out.append((start_line + skipped.count("\n"), text))
        buf, has_code = [], False
        start_line = line

    while i < n:
        ch = sql[i]
        two = sql[i:i + 2]
        if ch == "\n":
            line += 1
        if two == "--":                                   # line comment
            j = sql.find("\n", i)
            j = n if j < 0 else j
            buf.append(sql[i:j])
            i = j
            continue
        if two == "/*":                                   # block comment (nestable in PG)
            depth, j = 1, i + 2
            while j < n and depth:
                if sql[j:j + 2] == "/*":
                    depth, j = depth + 1, j + 2
                elif sql[j:j + 2] == "*/":
                    depth, j = depth - 1, j + 2
                else:
                    j += 1
            line += sql.count("\n", i, j)
            buf.append(sql[i:j])
            i = j
            continue
        if ch == "'":                                     # string literal
            backslash = i > 0 and sql[i - 1] in "eE" and (i < 2 or not sql[i - 2].isalnum())
            j = i + 1
            while j < n:
                if backslash and sql[j] == "\\":
                    j += 2
                    continue
                if sql[j] == "'":
                    if sql[j + 1:j + 2] == "'":           # '' escape
                        j += 2
                        continue
                    break
                j += 1
            j = min(j + 1, n)
            line += sql.count("\n", i, j)
            buf.append(sql[i:j])
            has_code = True
            i = j
            continue
        if ch in '"`' or ch == "[" and _bracket_ident(sql, i):
            close = {'"': '"', "`": "`", "[": "]"}[ch]
            j = i + 1
            while j < n:
                if sql[j] == close:
                    if close != "]" and sql[j + 1:j + 2] == close:
                        j += 2
                        continue
                    break
                j += 1
            j = min(j + 1, n)
            line += sql.count("\n", i, j)
            buf.append(sql[i:j])
            has_code = True
            i = j
            continue
        if ch == "$":
            m = _DOLLAR.match(sql, i)
            if m and not (i > 0 and (sql[i - 1].isalnum() or sql[i - 1] == "_")):
                tag = m.group(0)
                end = sql.find(tag, m.end())
                j = n if end < 0 else end + len(tag)
                line += sql.count("\n", i, j)
                buf.append(sql[i:j])
                has_code = True
                i = j
                continue
        if ch == ";":
            flush()
            i += 1
            continue
        if not ch.isspace():
            has_code = True
        buf.append(ch)
        i += 1
    flush()
    return out


def _bracket_ident(sql: str, i: int) -> bool:
    """``[name]`` identifier (SQL Server) vs. a PostgreSQL array subscript/constructor."""
    j = sql.find("]", i)
    if j < 0 or j - i > 130:
        return False
    inner = sql[i + 1:j]
    prev = sql[i - 1] if i else " "
    return bool(inner) and "\n" not in inner and not prev.isalnum() and prev not in ")]_\"" \
        and not re.fullmatch(r"[\d,\s]*", inner)


def iter_statements(sql: str) -> Iterator[tuple[int, str]]:
    yield from split_statements(sql)
