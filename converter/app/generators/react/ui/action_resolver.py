"""Resolve an Access button's click handler into a concrete React behaviour.

The handler's real VBA statements (``UIAction.vba_code``) are inspected. A
button is only given an ``onClick`` when EVERY effective statement has a true
web equivalent. Otherwise it is rendered disabled with the reason, and the
decision is recorded in the action manifest so nothing is silently dropped.

Status vocabulary (shared with the coverage engine):

    implemented    all statements mapped to a working behaviour
    partial        mapped, but with a documented behavioural difference
    manual_review  at least one statement has no mapping; reason recorded

Nothing here knows any form, table or control name; all decisions come from
the VBA text, the form's bound/unbound state and the generated route set.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class ActionPlan:
    action_id: str
    label: str
    status: str                       # implemented | partial | manual_review
    kind: str                         # navigate | back | print | new_record | open_report | unsupported
    js: Optional[str] = None          # JS expression for onClick (None => disabled)
    reason: str = ""
    source_procedure: str = ""
    statements: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "action": self.action_id, "label": self.label, "status": self.status,
            "kind": self.kind, "onClick": self.js, "reason": self.reason,
            "source_procedure": self.source_procedure, "statements": self.statements,
        }


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


_LABEL = re.compile(r"^\s*\w+\s*:\s*$")
_ERR_START = re.compile(r"^\s*(ExitProcedure|ErrTrap|ErrorHandler|Err_\w+|Exit_\w+)\s*:", re.I)


def happy_path_statements(vba: str) -> list[str]:
    """Statements of the handler before its error-handling epilogue."""
    out: list[str] = []
    for raw in (vba or "").replace("\r", "").split("\n"):
        line = re.sub(r"\s'.*$|^\s*'.*$", "", raw).strip()      # strip comments
        if not line:
            continue
        if _ERR_START.match(line) or re.match(r"^Exit\s+(Sub|Function)\b", line, re.I):
            break
        if re.match(r"^(On\s+Error|Dim\s|Const\s|Option\s)", line, re.I) or _LABEL.match(line):
            continue
        out.append(line)
    return out


def _arg_string(stmt: str, verb: str) -> Optional[str]:
    m = re.search(rf'DoCmd\.{verb}\s*\(?\s*(?:acForm\s*,\s*|acReport\s*,\s*)?"([^"]+)"', stmt, re.I)
    return m.group(1) if m else None


def _lookup_var(stmts: list[str], var: str) -> Optional[str]:
    """Resolve ``stDocName = "x"`` style indirection used before DoCmd calls."""
    for s in stmts:
        m = re.match(rf'{re.escape(var)}\s*=\s*"([^"]+)"', s, re.I)
        if m:
            return m.group(1)
    return None


def resolve_action(
    action,
    *,
    is_bound: bool,
    endpoint: str,
    resolve_route: Callable[[str], str],
    has_reports: bool,
    macros: Optional[dict[str, dict]] = None,
) -> ActionPlan:
    """Build the plan for one UIAction.

    ``resolve_route(target)`` must return a route that EXISTS in the generated
    router, or ``""``.

    ``macros`` maps lower-cased macro name -> {"needs_context": bool,
    "unmapped": [reason, ...]} (see ``themes.base.macro_index``). A button whose
    click handler names such a macro is wired to the generated macro runner.
    """
    aid, label = action.id, action.label or action.id
    vba = getattr(action, "vba_code", None)
    proc = (getattr(action, "vba_handler", None) or "")
    proc = f"{aid}_Click" if not re.fullmatch(r"[A-Za-z_]\w*", proc or "") else proc

    def manual(reason: str, stmts: Optional[list[str]] = None) -> ActionPlan:
        return ActionPlan(aid, label, "manual_review", "unsupported", None, reason, proc, stmts or [])

    if vba is None or not str(vba).strip():
        handler = (getattr(action, "vba_handler", None) or "").strip()
        macro_key = re.sub(r"^macro\s*:\s*", "", handler, flags=re.I).strip().lower()
        if macros is not None and macro_key in macros:
            info = macros[macro_key]
            if info.get("needs_context"):
                return manual(f"macro '{handler}' has conditions on control values; the generic "
                              "button handler cannot pass screen values to the macro runner")
            call = f"window.accessMacros.run({json.dumps(handler)}, {{}})"
            unmapped = info.get("unmapped") or []
            if unmapped:
                return ActionPlan(aid, label, "partial", "macro", call,
                                  f"{len(unmapped)} macro action(s) are manual_review: "
                                  + "; ".join(unmapped)[:300], handler, [f"RunMacro {handler}"])
            return ActionPlan(aid, label, "implemented", "macro", call, "", handler,
                              [f"RunMacro {handler}"])
        # No code-behind: fall back to a macro/handler-less control.
        if getattr(action, "vba_handler", None):
            return manual("click handler is declared but its code-behind procedure was not found in the extracted module")
        return manual("button has no click handler in the source form")

    stmts = happy_path_statements(vba)
    if not stmts:
        return manual("click handler contains no executable statements")

    mapped: list[tuple[str, str, str, str]] = []   # (kind, js, status, note)
    for s in stmts:
        low = s.lower()
        if re.match(r"docmd\.close\b", low):
            mapped.append(("back", "navigate(-1)", "implemented", ""))
        elif re.match(r"docmd\.openform\b", low):
            target = _arg_string(s, "OpenForm")
            if not target:
                m = re.search(r"OpenForm\s*\(?\s*(\w+)", s, re.I)
                target = _lookup_var(stmts, m.group(1)) if m else None
            if not target:
                return manual("OpenForm target is computed at runtime and cannot be resolved statically", stmts)
            route = resolve_route(target)
            if not route:
                return manual(f"target form '{target}' has no generated page/route", stmts)
            mapped.append(("navigate", f"navigate('{route}')", "implemented", ""))
        elif re.match(r"docmd\.openreport\b", low):
            target = _arg_string(s, "OpenReport")
            if not target:
                m = re.search(r"OpenReport\s*\(?\s*(\w+)", s, re.I)
                target = _lookup_var(stmts, m.group(1)) if m else None
            if not has_reports:
                return manual(f"report '{target or '?'}' was not converted, so no Reports page exists", stmts)
            mapped.append(("open_report", "navigate('/reports')", "partial",
                           f"opens the Reports page; report '{target or '?'}' is not preselected"))
        elif re.match(r"docmd\.printout\b", low):
            mapped.append(("print", "window.print()", "implemented", ""))
        elif re.match(r"docmd\.gotorecord\b", low) and re.search(r"acnewrec", low):
            if is_bound and endpoint:
                mapped.append(("new_record", f"navigate('/{endpoint}/new')", "implemented", ""))
            else:
                return manual("'new record' needs a bound form; this form has no RecordSource", stmts)
        elif re.match(r"docmd\.(gotorecord|findrecord|findnext|domenuitem|runcommand|applyfilter|showallrecords)\b", low):
            why = ("record-cursor operation (first/next/previous/find/filter/save/undo) has no generated "
                   "equivalent yet" if is_bound else
                   "record operation needs a bound form; this form has no RecordSource")
            return manual(why, stmts)
        elif re.match(r"docmd\.(runsql|openquery|runmacro|sendobject|outputto|transfer\w*|quit)\b", low):
            verb = re.match(r"docmd\.(\w+)", low).group(1)
            return manual(f"DoCmd.{verb} has no migrated service endpoint", stmts)
        elif re.match(r"screen\.previouscontrol\.setfocus|me\.\w+\.setfocus", low):
            continue          # focus handling is a no-op on the web; not a business action
        else:
            return manual("calls VBA/other code with no REST endpoint: " + s[:80], stmts)

    if not mapped:
        return manual("no statement with a web equivalent", stmts)
    kinds = {m[0] for m in mapped}
    if len(mapped) > 1 and kinds != {"back"}:
        # Chained actions: only the last navigation can be honoured by a single onClick.
        return manual("handler chains several actions; sequential execution is not generated", stmts)
    kind, js, status, note = mapped[-1]
    return ActionPlan(aid, label, status, kind, js, note, proc, stmts)
