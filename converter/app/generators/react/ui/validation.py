"""Generate client-side validation from Access metadata.

Sources (nothing is invented):
  * column ``required`` (minus autonumber/PK/calculated/has-default)
  * column ``size`` for text columns -> max length
  * numeric / date field types -> type checks
  * column ``validation_rule`` and control ``validation_rule`` (Access rule
    subset below), with ``validation_text`` as the message
  * column ``unique`` -> NOT checkable client-side; enforced by the DB
    constraint and reported as 409 by the backend handler (recorded as such)

Access rule subset: ``Is Not Null``, ``Is Null``, ``<op> <number|"text">``
(op in = <> < > <= >=), ``Between A And B``, joined by ``And``/``Or`` (no
parentheses). Anything else is NOT translated: it is returned in
``manual_review`` with the original rule text. As in Access, a rule is not
evaluated against an empty value (except the explicit null tests).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field


@dataclass
class ValidationPlan:
    js: str = ""                                   # `const validate = (data) => {...}` or ""
    keys: set = field(default_factory=set)         # field keys that have >=1 client rule
    rules: list = field(default_factory=list)     # traceability entries
    manual_review: list = field(default_factory=list)

    @property
    def active(self) -> bool:
        return bool(self.js)


_NUM = r"-?\d+(?:\.\d+)?"
_CMP = re.compile(rf'^(<=|>=|<>|<|>|=)\s*({_NUM}|"(?:[^"]|"")*")$')


def translate_rule(rule: str) -> tuple[str | None, bool, str]:
    """-> (JS boolean expr over ``val`` meaning "valid", needs_value, reason-if-None)."""
    text = (rule or "").strip()
    if not text:
        return None, False, "empty rule"
    if "(" in text or ")" in text:
        return None, False, "rule uses parentheses/functions"
    text = re.sub(rf"\bBetween\s+({_NUM}|\"[^\"]*\")\s+And\s+({_NUM}|\"[^\"]*\")",
                  r">=\1 AND <=\2", text, flags=re.I)
    # split on top-level And/Or (outside string literals)
    parts = re.split(r'\s+(AND|OR)\s+(?=(?:[^"]*"[^"]*")*[^"]*$)', text, flags=re.I)
    js: list[str] = []
    null_test = False
    for i, part in enumerate(parts):
        if i % 2:
            js.append("&&" if part.upper() == "AND" else "||")
            continue
        p = part.strip()
        if re.fullmatch(r"Is\s+Not\s+Null|Not\s+Is\s+Null", p, re.I):
            js.append("!empty(val)"); null_test = True
        elif re.fullmatch(r"Is\s+Null", p, re.I):
            js.append("empty(val)"); null_test = True
        else:
            m = _CMP.match(p)
            if not m:
                return None, False, f"unsupported clause '{p}'"
            op, lit = m.group(1), m.group(2)
            jsop = {"=": "===", "<>": "!==", "<": "<", ">": ">", "<=": "<=", ">=": ">="}[op]
            if lit.startswith('"'):
                js.append(f'String(val) {jsop} {json.dumps(lit[1:-1].replace(chr(34) * 2, chr(34)))}')
            else:
                js.append(f"Number(val) {jsop} {lit}")
    return " ".join(js), null_test, ""


def build_validation(fields, key_of) -> ValidationPlan:
    """``fields``: UIField list (as rendered); ``key_of(field)`` -> state key."""
    plan = ValidationPlan()
    blocks: list[str] = []
    for f in fields:
        if f.field_type.value in ("label", "hidden") or f.is_expression or f.readonly:
            continue
        key, label = key_of(f), (f.label or f.id)
        checks: list[tuple[str, str, str, str]] = []     # (fail-condition, message, kind, source)

        if f.required and f.field_type.value != "checkbox":
            checks.append(("empty(val)", f"{label} is required", "required", "column.required"))
        if f.max_length:
            checks.append((f"String(val).length > {f.max_length}",
                           f"{label} must be at most {f.max_length} characters",
                           "maxLength", f"column.size={f.max_length}"))
        ftype = f.field_type.value
        if ftype in ("number", "currency"):
            checks.append(("!Number.isFinite(Number(val))", f"{label} must be a number", "numeric",
                           f"type:{f.data_type or ftype}"))
        elif ftype == "date":
            checks.append(("Number.isNaN(Date.parse(val))", f"{label} must be a valid date", "date",
                           f"type:{f.data_type or ftype}"))

        seen = set()
        for source, rule in (("column.validation_rule", f.column_rule), ("control.validation_rule", f.validation_rule)):
            rule = (rule or "").strip()
            if not rule or rule.lower() in seen:
                continue                                   # same rule on column and control: once
            seen.add(rule.lower())
            expr, null_test, why = translate_rule(rule)
            if expr is None:
                plan.manual_review.append({"field": key, "rule": rule, "source": source, "reason": why})
                continue
            msg = (f.validation_text or "").strip() or f"{label} does not satisfy the rule: {rule}"
            if re.fullmatch(r"Is\s+Not\s+Null", rule, re.I) and not (f.validation_text or "").strip():
                msg = f"{label} is required"
            cond = f"!({expr})" if null_test else f"!empty(val) && !({expr})"
            if re.fullmatch(r"Is\s+Not\s+Null", rule, re.I):
                if any(k[2] == "required" for k in checks):
                    continue                               # already enforced; avoid duplicate logic
            checks.append((cond, msg, "rule", f"{source}: {rule}"))

        if f.column_unique:
            plan.manual_review.append({
                "field": key, "rule": "unique", "source": "column.unique",
                "reason": "uniqueness cannot be checked client-side; enforced by the database "
                          "constraint and returned as HTTP 409 by GlobalExceptionHandler"})
        if not checks:
            continue
        plan.keys.add(key)
        chain = []
        for n, (cond, msg, kind, src) in enumerate(checks):
            if kind in ("maxLength", "numeric", "date"):
                cond = f"!empty(val) && {cond}"          # optional + empty is valid
            plan.rules.append({"field": key, "kind": kind, "message": msg, "source": src, "layer": "frontend"})
            chain.append(f"{'if' if n == 0 else 'else if'} ({cond}) errors[{json.dumps(key)}] = {json.dumps(msg)};")
        blocks.append(f"        {{ const val = data[{json.dumps(key)}];\n            "
                      + "\n            ".join(chain) + "\n        }")
    if blocks:
        plan.js = ("    const validate = (data) => {\n"
                   "        const errors = {};\n"
                   "        const empty = (x) => x === null || x === undefined || x === '';\n"
                   + "\n".join(blocks) + "\n        return errors;\n    };\n")
    return plan
