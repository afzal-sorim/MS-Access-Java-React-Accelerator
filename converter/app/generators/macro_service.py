"""Generate real Java for Access macros (service + controller + typed DTOs).

Each macro becomes ``MacroService.run<Name>(Map ctx)`` returning a typed
``MacroResult`` of ``MacroDirective`` objects that the React runner
(``services/macroRunner.js``) executes. Directives are the web equivalent of
the Access action (open a form, show a message, set a control value, ...).

Honesty rules
-------------
* A macro *condition* is translated by ``analyzers.access_condition``. If it
  cannot be translated the action is NOT emitted unconditionally; it becomes
  a ``manual_review`` directive carrying the exact reason.
* Actions with no safe web equivalent (RunCode, RunSQL, OpenQuery, ...) also
  become ``manual_review`` directives. They are never silently dropped and
  never counted as implemented.
* Every action is preceded by a ``// MACRO-ACTION <macro>#<index> <Action>``
  marker so the coverage engine can score each action from the code that
  follows it (it does not trust any status text).
"""
from __future__ import annotations

import re
from typing import Any, Optional

from ..analyzers.access_condition import (
    ConditionError, reference_key, translate_condition, translate_expression,
)

MARKER = "// MACRO-ACTION"


def _arg(action: Any, *names: str) -> str:
    args = getattr(action, "arguments", None) or {}
    wanted = {re.sub(r"[^a-z0-9]", "", n.lower()) for n in names}
    for k, v in args.items():
        if re.sub(r"[^a-z0-9]", "", str(k).lower()) in wanted:
            return "" if v is None else str(v).strip()
    return ""


def _java_str(s: str) -> str:
    import json
    return json.dumps(s)


def _ident(name: str, used: set[str]) -> str:
    base = re.sub(r"[^A-Za-z0-9]", " ", name).title().replace(" ", "") or "Macro"
    if base[0].isdigit():
        base = "M" + base
    cand, n = base, 2
    while cand in used:
        cand, n = f"{base}{n}", n + 1
    used.add(cand)
    return cand


class MacroActionResult:
    __slots__ = ("lines", "status", "reason")

    def __init__(self, lines: list[str], status: str, reason: str = ""):
        self.lines, self.status, self.reason = lines, status, reason


def _manual(reason: str) -> MacroActionResult:
    return MacroActionResult(
        [f'out.add(directive("manual_review", "reason", {_java_str(reason)}));'],
        "manual_review", reason)


def map_action(action: Any) -> MacroActionResult:
    """Translate one macro action to Java statements (inside ``out``)."""
    name = (getattr(action, "action", "") or "").strip()
    low = name.lower()
    try:
        if low == "openform":
            if _arg(action, "Where Condition"):
                return _manual("OpenForm has a Where Condition (SQL filter); not translated "
                               "because it cannot be made a safe parameterised filter")
            if _arg(action, "Filter Name"):
                return _manual("OpenForm uses a named filter query; no web equivalent generated")
            form = _arg(action, "Form Name")
            if not form:
                return _manual("OpenForm has no static form name")
            return MacroActionResult(
                [f'out.add(directive("openForm", "form", {_java_str(form)}, '
                 f'"windowMode", {_java_str(_arg(action, "Window Mode") or "0")}));'], "implemented")
        if low == "msgbox":
            msg = _arg(action, "Message")
            if not msg:
                return _manual("MsgBox has no message")
            val = f"str({translate_expression(msg, 'java')})" if msg.startswith("=") else _java_str(msg)
            return MacroActionResult(
                [f'out.add(directive("msgBox", "message", {val}, "title", '
                 f'{_java_str(_arg(action, "Title"))}));'], "implemented")
        if low == "beep":
            return MacroActionResult(['out.add(directive("beep"));'], "implemented")
        if low in ("close", "repaintobject", "requery", "gotocontrol"):
            kind = {"close": "close", "repaintobject": "repaint",
                    "requery": "requery", "gotocontrol": "focus"}[low]
            target = _arg(action, "Object Name", "Control Name")
            return MacroActionResult(
                [f'out.add(directive({_java_str(kind)}, "target", {_java_str(target)}));'], "implemented")
        if low == "setvalue":
            item, expr = _arg(action, "Item"), _arg(action, "Expression")
            if not item or not expr:
                return _manual("SetValue is missing its Item or Expression")
            key = reference_key(item)
            return MacroActionResult(
                [f'out.add(directive("setValue", "target", {_java_str(key)}, '
                 f'"value", {translate_expression(expr, "java")}));'], "implemented")
    except ConditionError as exc:
        return _manual(f"{name}: {exc}")
    if low == "runcode":
        return _manual(f"RunCode {_arg(action, 'Function Name') or '?'}: invokes VBA; "
                       "no migrated REST endpoint is bound to it")
    return _manual(f"action '{name}' has no safe web equivalent")


def _conditions(actions: list[Any]) -> list[Optional[str]]:
    """Resolve Access's '...' continuation rows to the previous condition."""
    out: list[Optional[str]] = []
    prev: Optional[str] = None
    for a in actions:
        c = (getattr(a, "condition", None) or "").strip() or None
        if c == "...":
            c = prev
        out.append(c)
        prev = c
    return out


def action_statuses(actions: list[Any]) -> list[dict]:
    """Per-action conversion status computed by the SAME code that generates Java.

    Used by the supportability engine so its verdict cannot drift from what is
    actually emitted. Includes the condition check (an action whose condition
    cannot be translated is manual_review, exactly as in ``render_method``).
    """
    out: list[dict] = []
    for a, cond in zip(actions, _conditions(actions)):
        res = map_action(a)
        status, reason = res.status, res.reason
        if cond:
            try:
                translate_condition(cond, "java")
            except ConditionError as exc:
                status, reason = "manual_review", f"condition not translated ({exc}): {cond}"
        out.append({"action": getattr(a, "action", ""), "status": status, "reason": reason})
    return out


def macro_index(app_ir: Any) -> dict[str, dict]:
    """lower-case macro name -> {"needs_context": bool, "unmapped": [reasons]}.

    ``needs_context`` is True when any action has a condition (it reads screen
    values the generic button handler cannot supply). ``unmapped`` lists the
    reasons of actions that will run as manual_review directives.
    """
    index: dict[str, dict] = {}
    for m in getattr(app_ir, "macros", None) or []:
        actions = list(m.actions or [])
        unmapped = [f"{getattr(a, 'action', '?')}: {r.reason}"
                    for a in actions for r in [map_action(a)] if r.status != "implemented"]
        index[m.name.strip().lower()] = {
            "needs_context": any(c for c in _conditions(actions)),
            "unmapped": unmapped,
        }
    return index


def render_method(macro_name: str, ident: str, actions: list[Any]) -> tuple[str, list[dict]]:
    """Java method for one macro + per-action report rows."""
    rows: list[dict] = []
    body: list[str] = []
    for i, (a, cond) in enumerate(zip(actions, _conditions(actions))):
        name = getattr(a, "action", "")
        body.append(f"        {MARKER} {macro_name}#{i} {name}")
        res = map_action(a)
        status, reason = res.status, res.reason
        lines = res.lines
        if cond:
            try:
                java_cond = translate_condition(cond, "java")
                lines = [f"if ({java_cond}) {{"] + ["    " + l for l in lines] + ["}"]
            except ConditionError as exc:
                status = "manual_review"
                reason = f"condition not translated ({exc}): {cond}"
                lines = [f'out.add(directive("manual_review", "reason", {_java_str(reason)}));']
        body += ["        " + l for l in lines]
        rows.append({"macro": macro_name, "index": i, "action": name,
                     "status": status, "reason": reason, "condition": cond})
    method = (
        f"    /** Access macro '{macro_name.replace('*/', '')}'. */\n"
        f"    public MacroResult run{ident}(Map<String, Object> ctx) {{\n"
        f"        List<MacroDirective> out = new ArrayList<>();\n"
        + "\n".join(body) + ("\n" if body else "")
        + f"        return new MacroResult({_java_str(macro_name)}, out);\n"
        f"    }}\n"
    )
    return method, rows


_HELPERS = '''
    // ------------------------------------------------ Access semantics helpers
    private static MacroDirective directive(String type, Object... kv) {
        Map<String, Object> args = new LinkedHashMap<>();
        for (int i = 0; i + 1 < kv.length; i += 2) {
            args.put(String.valueOf(kv[i]), kv[i + 1]);
        }
        return new MacroDirective(type, args);
    }

    private static boolean isNull(Object v) {
        return v == null || (v instanceof CharSequence cs && cs.toString().isEmpty());
    }

    private static Object nz(Object v) { return isNull(v) ? "" : v; }

    private static Object nz(Object v, Object d) { return isNull(v) ? d : v; }

    private static boolean truthy(Object v) {
        if (v == null) return false;
        if (v instanceof Boolean b) return b;
        if (v instanceof Number n) return n.doubleValue() != 0d;
        String s = v.toString().trim();
        return !(s.isEmpty() || s.equalsIgnoreCase("false") || s.equals("0"));
    }

    private static Double asNumber(Object v) {
        if (v instanceof Number n) return n.doubleValue();
        if (v == null) return null;
        try { return Double.valueOf(v.toString().trim()); } catch (NumberFormatException e) { return null; }
    }

    private static double num(Object v) {
        Double d = asNumber(v);
        return d == null ? 0d : d;
    }

    private static String str(Object v) { return v == null ? "" : v.toString(); }

    private static double div(Object a, Object b) {
        double d = num(b);
        if (d == 0d) throw new ArithmeticException("Division by zero in Access macro expression");
        return num(a) / d;
    }

    private static double len(Object v) { return str(v).length(); }
    private static String trim(Object v) { return str(v).trim(); }
    private static String ucase(Object v) { return str(v).toUpperCase(); }
    private static String lcase(Object v) { return str(v).toLowerCase(); }
    private static double abs(Object v) { return Math.abs(num(v)); }

    /** Null-safe comparison (Access: any comparison with Null is not true). */
    private static Integer cmp(Object a, Object b) {
        if (isNull(a) || isNull(b)) return null;
        Double x = asNumber(a), y = asNumber(b);
        if (x != null && y != null) return Double.compare(x, y);
        return str(a).compareToIgnoreCase(str(b));
    }

    private static boolean eq(Object a, Object b) { Integer c = cmp(a, b); return c != null && c == 0; }
    private static boolean ne(Object a, Object b) { Integer c = cmp(a, b); return c != null && c != 0; }
    private static boolean lt(Object a, Object b) { Integer c = cmp(a, b); return c != null && c < 0; }
    private static boolean le(Object a, Object b) { Integer c = cmp(a, b); return c != null && c <= 0; }
    private static boolean gt(Object a, Object b) { Integer c = cmp(a, b); return c != null && c > 0; }
    private static boolean ge(Object a, Object b) { Integer c = cmp(a, b); return c != null && c >= 0; }
'''


def generate_macro_files(app_ir: Any, base_package: str = "com.generated.app"):
    """Return ({relative path under src/main/java/<pkg>: content}, report rows)."""
    macros = list(getattr(app_ir, "macros", None) or [])
    if not macros:
        return {}, []
    used: set[str] = set()
    methods: list[str] = []
    cases: list[str] = []
    names: list[str] = []
    rows: list[dict] = []
    autoexec: Optional[str] = None
    for m in macros:
        ident = _ident(m.name, used)
        method, mrows = render_method(m.name, ident, list(m.actions or []))
        methods.append(method)
        rows += mrows
        names.append(m.name)
        cases.append(f"            case {_java_str(m.name)} -> run{ident}(ctx);")
        if getattr(m, "is_autoexec", False) or m.name.lower() == "autoexec":
            autoexec = m.name
    pkg = base_package
    names_java = ", ".join(_java_str(n) for n in names)
    auto_java = _java_str(autoexec) if autoexec else "null"

    service = f"""package {pkg}.service;

import {pkg}.dto.MacroDirective;
import {pkg}.dto.MacroResult;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.NoSuchElementException;

/**
 * Executes converted Access macros. Each method returns the directives the
 * browser must apply; conditions are evaluated here with Access null rules.
 * Generated from the Access macro definitions; do not edit by hand.
 */
@Service
public class MacroService {{

    public static final List<String> MACRO_NAMES = List.of({names_java});
    /** Name of the macro Access would run on startup, or null. */
    public static final String AUTOEXEC = {auto_java};

    public List<String> names() {{
        return MACRO_NAMES;
    }}

    public MacroResult run(String name, Map<String, Object> ctx) {{
        Map<String, Object> context = ctx == null ? Map.of() : ctx;
        return dispatch(name, context);
    }}

    private MacroResult dispatch(String name, Map<String, Object> ctx) {{
        return switch (name) {{
{chr(10).join(cases)}
            default -> throw new NoSuchElementException("Unknown macro: " + name);
        }};
    }}

{chr(10).join(methods)}{_HELPERS}}}
"""

    dto_directive = f"""package {pkg}.dto;

import java.util.Map;

/** One browser-side effect produced by a converted Access macro action. */
public record MacroDirective(String type, Map<String, Object> args) {{
}}
"""
    dto_result = f"""package {pkg}.dto;

import java.util.List;

/** Typed response of a macro run. */
public record MacroResult(String macro, List<MacroDirective> directives) {{
}}
"""
    dto_request = f"""package {pkg}.dto;

import jakarta.validation.constraints.NotNull;

import java.util.Map;

/** Values of the current screen's controls, keyed by control name. */
public record MacroRequest(@NotNull(message = "context is required") Map<String, Object> context) {{
}}
"""
    controller = f"""package {pkg}.controller;

import {pkg}.dto.MacroRequest;
import {pkg}.dto.MacroResult;
import {pkg}.service.MacroService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.NoSuchElementException;

/** Runs converted Access macros. */
@RestController
@RequestMapping("/api/macros")
public class MacroController {{

    private final MacroService macroService;

    public MacroController(MacroService macroService) {{
        this.macroService = macroService;
    }}

    @GetMapping
    public List<String> list() {{
        return macroService.names();
    }}

    @PostMapping("/{{name}}/run")
    public MacroResult run(@PathVariable String name, @Valid @RequestBody MacroRequest request) {{
        return macroService.run(name, request.context());
    }}

    /** Macro Access runs at startup (AutoExec); 404 when the source has none. */
    @GetMapping("/autoexec")
    public MacroResult autoexec() {{
        if (MacroService.AUTOEXEC == null) {{
            throw new NoSuchElementException("No AutoExec macro in the source application");
        }}
        return macroService.run(MacroService.AUTOEXEC, Map.of());
    }}

    @ExceptionHandler(NoSuchElementException.class)
    @ResponseStatus(HttpStatus.NOT_FOUND)
    public Map<String, String> notFound(NoSuchElementException ex) {{
        return Map.of("message", ex.getMessage());
    }}
}}
"""
    files = {
        "service/MacroService.java": service,
        "controller/MacroController.java": controller,
        "dto/MacroDirective.java": dto_directive,
        "dto/MacroResult.java": dto_result,
        "dto/MacroRequest.java": dto_request,
    }
    return files, rows
