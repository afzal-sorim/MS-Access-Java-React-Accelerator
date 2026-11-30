"""Translate Access form/control event procedures into React handler code.

Only a strict, verifiable VBA subset is converted. An event is converted
all-or-nothing: if ANY effective statement is outside the subset the whole
event becomes ``manual_review`` with the offending statement as the reason.
Nothing here knows a form, table, control or field name; everything comes
from the VBA text and the screen's rendered field list.

Supported subset
----------------
* ``Me.X = <expr>`` / ``Me!X = <expr>`` / ``Me.X.Value = <expr>``   (field value)
* ``Me.X.Visible|Enabled|Locked = <expr>``                          (UI state)
* ``Me.X.SetFocus``                                                 (focus)
* ``DoCmd.Close``                                                   (navigate back)
* ``If / ElseIf / Else / End If`` with conditions built from field reads,
  literals, comparison, ``And/Or/Not``, arithmetic, ``&`` and ``IsNull()``
* ``Call P`` / ``P`` where ``P`` is a Sub in the same form module (inlined)
* ``Exit Sub``; ``On Error``/``Dim`` lines and the error-handler epilogue
  are skipped.

Event wiring (see ``EventPlan.kind``)
-------------------------------------
load      OnOpen, OnLoad, OnCurrent        run once when the page mounts
field     OnChange, BeforeUpdate, AfterUpdate  run (in that order) on user edit
dblclick  OnDblClick
focus     OnGotFocus, OnEnter
blur      OnLostFocus, OnExit
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Optional

LOAD_EVENTS = ("OnOpen", "OnLoad", "OnCurrent")          # Access firing order
FIELD_EVENTS = ("OnChange", "BeforeUpdate", "AfterUpdate")
ORDER_FIELD = FIELD_EVENTS            # Access fires OnChange, then BeforeUpdate, then AfterUpdate
_KIND = {
    **{e: "load" for e in LOAD_EVENTS},
    **{e: "field" for e in FIELD_EVENTS},
    "OnDblClick": "dblclick",
    "OnGotFocus": "focus", "OnEnter": "focus",
    "OnLostFocus": "blur", "OnExit": "blur",
}
_HANDLER_PROP = {"dblclick": "onDoubleClick", "focus": "onFocus", "blur": "onBlur"}


class Unsupported(Exception):
    pass


@dataclass
class EventPlan:
    target: str
    event: str
    status: str                      # implemented | manual_review
    kind: str                        # load|field|dblclick|focus|blur|noop|unsupported
    handler: Optional[str] = None    # JS identifier of the generated handler
    body: Optional[str] = None       # JS statements (operate on draft `d`)
    reason: str = ""
    procedure: str = ""
    statements: list[str] = field(default_factory=list)
    field_key: Optional[str] = None
    uses: set = field(default_factory=set)      # navigate | focus | ui

    def to_dict(self) -> dict:
        return {"target": self.target, "event": self.event, "status": self.status,
                "kind": self.kind, "handler": self.handler, "reason": self.reason,
                "source_procedure": self.procedure, "statements": self.statements,
                "field_key": self.field_key}


# ── VBA text helpers ────────────────────────────────────────────────────

def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def procedure_name(target: str, event: str) -> str:
    ev = event[2:] if event.startswith("On") else event
    ev = {"Dblclick": "DblClick"}.get(ev, ev)
    return f"Form_{ev}" if target == "Form" else f"{target}_{ev}"


def extract_procedure(module_source: Optional[str], name: str) -> Optional[str]:
    """Body of ``Sub <name>(...)`` (case-insensitive), or None."""
    if not module_source or not name:
        return None
    m = re.search(
        rf"^[ \t]*(?:Public\s+|Private\s+|Friend\s+)?(?:Static\s+)?Sub\s+{re.escape(name)}\s*\([^)]*\)[^\n]*\n"
        r"(.*?)^[ \t]*End\s+Sub\b",
        module_source.replace("\r", ""), re.I | re.S | re.M)
    return m.group(1) if m else None


def _strip_comment(line: str) -> str:
    out, in_str = [], False
    for ch in line:
        if ch == '"':
            in_str = not in_str
        if ch == "'" and not in_str:
            break
        out.append(ch)
    return "".join(out)


def clean_lines(vba: str) -> list[str]:
    text = re.sub(r"[ \t]_[ \t]*\r?\n[ \t]*", " ", (vba or "").replace("\r", ""))
    lines = []
    for raw in text.split("\n"):
        line = _strip_comment(raw).strip()
        if line:
            lines.append(line)
    return lines


_SKIP = re.compile(r"^(On\s+Error\b|Dim\s|Const\s|Option\s|Static\s|ReDim\s)", re.I)
_EPILOGUE = re.compile(r"^(ExitProcedure|ErrTrap|ErrorHandler|Err_?\w*|Exit_?\w*)\s*:\s*$", re.I)
_LABEL = re.compile(r"^\w+\s*:\s*$")


# ── expression translation ──────────────────────────────────────────────

_TOKEN = re.compile(
    r'\s*(?:(?P<str>"(?:[^"]|"")*")'
    r'|(?P<num>\d+(?:\.\d+)?)'
    r'|(?P<me>Me\s*[.!]\s*(?:\[(?P<br>[^\]]+)\]|(?P<id>\w+))(?:\s*\.\s*(?:Value|Text))?)'
    r'|(?P<word>[A-Za-z_]\w*)'
    r'|(?P<op><>|<=|>=|=|<|>|&|\+|-|\*|/|\(|\))'
    r')', re.I)

_WORDS = {"true": "true", "false": "false", "null": "null", "and": "&&", "or": "||",
          "not": "!", "mod": "%"}


class _Ctx:
    def __init__(self, fields: dict[str, tuple[str, bool]], module_source: Optional[str]):
        self.fields = fields                 # norm(control) -> (state key, is_numeric)
        self.module_source = module_source
        self.uses: set = set()
        self.statements: list[str] = []
        self.stack: list[str] = []

    def field(self, ctrl: str) -> tuple[str, bool]:
        hit = self.fields.get(norm(ctrl))
        if not hit:
            raise Unsupported(f"control '{ctrl}' is not rendered as a form field")
        return hit


def translate_expr(expr: str, ctx: _Ctx) -> str:
    pos, out, text = 0, [], expr.strip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m or m.end() == pos:
            raise Unsupported(f"expression not convertible: {expr.strip()}")
        pos = m.end()
        if m.group("str"):
            out.append(json.dumps(m.group("str")[1:-1].replace('""', '"')))
        elif m.group("num"):
            out.append(m.group("num"))
        elif m.group("me"):
            key, numeric = ctx.field(m.group("br") or m.group("id"))
            out.append(f"n({json.dumps(key)})" if numeric else f"v({json.dumps(key)})")
        elif m.group("word"):
            w = m.group("word").lower()
            if w == "isnull":
                out.append("isNull")
            elif w in _WORDS:
                out.append(_WORDS[w])
            else:
                raise Unsupported(f"'{m.group('word')}' is a local variable or function with no web equivalent")
        else:
            op = m.group("op")
            out.append({"=": "==", "<>": "!=", "&": "+"}.get(op, op))
    js = " ".join(out)
    if re.search(r"isNull(?!\s*\()", js):
        raise Unsupported(f"expression not convertible: {expr.strip()}")
    return js


# ── statement / block translation ───────────────────────────────────────

_ME = r"Me\s*[.!]\s*(?:\[([^\]]+)\]|(\w+))"


def _ctrl(m: re.Match, i: int = 1) -> str:
    return m.group(i) or m.group(i + 1)


def _translate_simple(line: str, ctx: _Ctx, depth: int) -> list[str]:
    if re.fullmatch(r"Me\s*\.\s*SetFocus", line, re.I):
        return []                                           # form-level focus: no-op on the web
    m = re.fullmatch(_ME + r"\s*\.\s*SetFocus", line, re.I)
    if m:
        key, _ = ctx.field(_ctrl(m))
        ctx.uses.add("focus")
        return [f"focusField({json.dumps(key)});"]
    if re.match(r"DoCmd\s*\.\s*Close\b", line, re.I):
        ctx.uses.add("navigate")
        return ["navigate(-1);"]
    m = re.fullmatch(_ME + r"\s*\.\s*(Visible|Enabled|Locked)\s*=\s*(.+)", line, re.I)
    if m:
        key, _ = ctx.field(_ctrl(m))
        prop = m.group(3).lower()
        ctx.uses.add("ui")
        return [f"setUiProp({json.dumps(key)}, {json.dumps(prop)}, Boolean({translate_expr(m.group(4), ctx)}));"]
    m = re.fullmatch(_ME + r"(?:\s*\.\s*Value)?\s*=\s*(.+)", line, re.I)
    if m:
        key, _ = ctx.field(_ctrl(m))
        rhs = m.group(3).strip()
        js = "''" if rhs.lower() == "null" else translate_expr(rhs, ctx)
        return [f"d[{json.dumps(key)}] = {js};"]
    m = re.fullmatch(r"(?:Call\s+)?(\w+)\s*(?:\(\s*\))?", line, re.I)
    if m and not re.match(r"(Exit|End|Else|Next|Loop|Wend)$", m.group(1), re.I):
        name = m.group(1)
        body = extract_procedure(ctx.module_source, name)
        if body is None:
            raise Unsupported(f"calls '{name}', which is not a Sub in the form module")
        if name.lower() in [s.lower() for s in ctx.stack] or depth > 3:
            raise Unsupported(f"recursive or deeply nested call to '{name}'")
        ctx.stack.append(name)
        try:
            lines = clean_lines(body)
            out, _, _ = _block(lines, 0, ctx, depth + 1, ())
        finally:
            ctx.stack.pop()
        return out
    raise Unsupported(f"statement not convertible: {line}")


def _block(lines: list[str], i: int, ctx: _Ctx, depth: int, stops: tuple) -> tuple[list[str], int, Optional[str]]:
    out: list[str] = []
    while i < len(lines):
        line = lines[i]
        low = line.lower()
        for s in stops:
            if re.match(s, line, re.I):
                return out, i, s
        if _SKIP.match(line):
            i += 1
            continue
        if _EPILOGUE.match(line):
            return out, len(lines), None
        if _LABEL.match(line):
            i += 1
            continue
        if re.fullmatch(r"Exit\s+Sub", line, re.I):
            out.append("return d;")
            if depth == 0 and not stops:
                return out, len(lines), None
            i += 1
            continue
        m = re.match(r"If\s+(.+?)\s+Then\s*(.*)$", line, re.I)
        if m:
            cond, rest = translate_expr(m.group(1), ctx), m.group(2).strip()
            ctx.statements.append(line)
            if rest:
                if re.search(r"\bElse\b", rest, re.I):
                    raise Unsupported(f"single-line If/Else not convertible: {line}")
                ctx.statements.append(rest)
                inner = _translate_simple(rest, ctx, depth)
                out.append(f"if ({cond}) {{ {' '.join(inner)} }}")
                i += 1
                continue
            body, i, stop = _block(lines, i + 1, ctx, depth, (r"ElseIf\b", r"Else\s*$", r"End\s+If\b"))
            out.append(f"if ({cond}) {{")
            out += ["    " + b for b in body]
            while stop and not re.match(r"End\s+If", stop, re.I):
                if re.match(r"ElseIf", stop, re.I):
                    em = re.match(r"ElseIf\s+(.+?)\s+Then\s*$", lines[i], re.I)
                    if not em:
                        raise Unsupported(f"statement not convertible: {lines[i]}")
                    ctx.statements.append(lines[i])
                    head = f"}} else if ({translate_expr(em.group(1), ctx)}) {{"
                else:
                    head = "} else {"
                body, i, stop = _block(lines, i + 1, ctx, depth, (r"ElseIf\b", r"Else\s*$", r"End\s+If\b"))
                out.append(head)
                out += ["    " + b for b in body]
            out.append("}")
            i += 1                                           # consume End If
            continue
        if re.match(r"(Select\s+Case|For\b|Do\b|While\b|With\b|Set\b|GoTo\b)", line, re.I):
            raise Unsupported(f"statement not convertible: {line}")
        ctx.statements.append(line)
        out += _translate_simple(line, ctx, depth)
        i += 1
    return out, i, None


# ── public API ──────────────────────────────────────────────────────────

def resolve_event(target: str, event: str, vba_body: Optional[str], *,
                  fields: dict[str, tuple[str, bool]], module_source: Optional[str],
                  handler_id: str) -> EventPlan:
    proc = procedure_name(target, event)
    kind = _KIND.get(event)

    def manual(reason: str, stmts=None, k: str = "unsupported") -> EventPlan:
        return EventPlan(target, event, "manual_review", k, None, None, reason, proc, stmts or [])

    if kind is None:
        return manual(f"event {event} has no web equivalent mapping (only "
                      "Load/Open/Current, Change/BeforeUpdate/AfterUpdate, DblClick, GotFocus/Enter, "
                      "LostFocus/Exit are converted)")
    if vba_body is None:
        return manual("event procedure was not found in the extracted form module")
    lines = clean_lines(vba_body)
    ctx = _Ctx(fields, module_source)
    try:
        key = None
        if target != "Form":
            key = ctx.field(target)[0]
        elif kind != "load":
            raise Unsupported("form-level event with no web equivalent")
        out, _, _ = _block(lines, 0, ctx, 0, ())
    except Unsupported as exc:
        return manual(str(exc), ctx.statements)
    if not out:
        return manual("procedure has no convertible effect (empty or comments only); "
                      "nothing to migrate, not counted as implemented", ctx.statements, "noop")
    return EventPlan(target, event, "implemented", kind, handler_id, "\n".join(out),
                     "", proc, ctx.statements, key, ctx.uses)


def handler_js(plan: EventPlan) -> str:
    body = "\n".join("        " + l for l in (plan.body or "").split("\n"))
    return (f"    const {plan.handler} = (data) => {{\n"
            f"        const d = {{ ...data }};\n"
            f"        const v = (k) => d[k];\n"
            f"        const n = (k) => (d[k] === '' || d[k] == null ? null : Number(d[k]));\n"
            f"{body}\n"
            f"        return d;\n"
            f"    }};\n")


def handler_prop(kind: str) -> Optional[str]:
    return _HANDLER_PROP.get(kind)
