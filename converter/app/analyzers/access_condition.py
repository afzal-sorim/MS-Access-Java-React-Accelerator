"""Access macro/VBA *condition* and *expression* translator (shared helper).

Translates the subset of Access expression syntax that is used in macro
conditions, ``SetValue`` expressions and ``MsgBox`` messages into real,
executable Java or JavaScript. Nothing here is constant: a condition is
either translated faithfully or a ``ConditionError`` is raised with the
exact reason so the caller can mark the item MANUAL_REVIEW. It never
returns ``true`` as a stand-in.

Runtime contract (identical in Java ``MacroService`` and JS ``macroRunner``):

    ctx(key)            value of a form control / TempVar (null when absent)
    isNull(x)           Access Null test (null or empty string)
    nz(x, d)            Null-coalescing; default ``""`` when ``d`` omitted
    eq/ne/lt/le/gt/ge   null-safe comparisons (numeric when both numeric,
                        otherwise case-insensitive string compare, as Access)
    num(x)  str(x)      numeric / string coercion (null -> 0 / "")
    truthy(x)           value used as a boolean

Supported
---------
literals ("..." with "" escape, numbers, True/False/Null), ``[Ctl]``,
``[Forms]![F]![Ctl]`` / ``Forms!F!Ctl`` (+ optional ``.Value``),
``[TempVars]![x]`` / ``TempVars!x``, ``= <> < > <= >=``, ``And Or Not``,
``Is Null`` / ``Is Not Null``, ``+ - * / Mod``, ``&`` concatenation,
``IsNull() Nz() Len() Trim() UCase() LCase() Abs()``, parentheses.

Not supported (ConditionError): ``Like``, ``Between``, ``In``, domain
aggregates (``DLookup``/``DCount``...), arbitrary VBA functions.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Optional


class ConditionError(ValueError):
    """The expression has no safe translation; message is the exact reason."""


# --------------------------------------------------------------- tokenizer

_REF = r"""
    (?:\[(?:[^\]]+)\]|[A-Za-z_]\w*)            # [Name] or Name
    (?:\s*[!.]\s*(?:\[(?:[^\]]+)\]|[A-Za-z_]\w*))*   # ![Name] / .Name chain
"""
_TOKEN = re.compile(
    r"""\s*(?:
      (?P<str>"(?:[^"]|"")*")
    | (?P<num>\d+(?:\.\d+)?)
    | (?P<op><>|<=|>=|=|<|>|&|\+|-|\*|/|\(|\)|,)
    | (?P<ref>""" + _REF + r""")
    )""", re.X)

_KEYWORDS = {"and", "or", "not", "is", "null", "true", "false", "mod",
             "like", "between", "in", "xor", "eqv", "imp"}
_FUNCS = {"isnull": (1, 1), "nz": (1, 2), "len": (1, 1), "trim": (1, 1),
          "ucase": (1, 1), "lcase": (1, 1), "abs": (1, 1)}


@dataclass
class _Tok:
    kind: str     # str num op ref kw
    text: str


def _tokenize(src: str) -> list[_Tok]:
    out: list[_Tok] = []
    pos, s = 0, src.strip()
    if s.startswith("="):
        s = s[1:]
    while pos < len(s):
        m = _TOKEN.match(s, pos)
        if not m or m.end() == pos:
            if s[pos:].strip() == "":
                break
            raise ConditionError(f"cannot tokenize near: {s[pos:pos + 25]!r}")
        pos = m.end()
        if m.group("str") is not None:
            out.append(_Tok("str", m.group("str")[1:-1].replace('""', '"')))
        elif m.group("num"):
            out.append(_Tok("num", m.group("num")))
        elif m.group("op"):
            out.append(_Tok("op", m.group("op")))
        else:
            text = m.group("ref")
            low = text.lower()
            if low in _KEYWORDS:
                out.append(_Tok("kw", low))
            else:
                out.append(_Tok("ref", text))
    return out


# ------------------------------------------------------------ references

def reference_key(ref: str) -> str:
    """Runtime context key for a control / TempVar reference.

    ``[Forms]![Orders]![Qty].Value`` -> ``Qty``; ``[TempVars]![x]`` ->
    ``TempVars.x``; ``[Qty]`` -> ``Qty``. Form name is dropped because the
    client posts the values of the *current* screen keyed by control name.
    """
    parts = [p.strip().strip("[]").strip() for p in re.split(r"\s*[!.]\s*", ref.strip()) if p.strip()]
    if not parts:
        raise ConditionError(f"empty reference: {ref!r}")
    if parts and parts[-1].lower() in ("value", "text") and len(parts) > 1:
        parts = parts[:-1]
    head = parts[0].lower()
    if head == "tempvars" and len(parts) == 2:
        return "TempVars." + parts[1]
    if head == "forms":
        if len(parts) < 3:
            raise ConditionError(f"form reference without a control: {ref!r}")
        return parts[-1]
    if head in ("screen", "me", "reports"):
        if head == "me" and len(parts) == 2:
            return parts[1]
        raise ConditionError(f"{parts[0]} reference has no web equivalent: {ref!r}")
    if len(parts) == 1:
        return parts[0]
    raise ConditionError(f"unsupported reference: {ref!r}")


# ----------------------------------------------------------------- parser
# Each emit returns (code, kind) where kind is "bool" or "val".

_CMP = {"=": "eq", "<>": "ne", "<": "lt", "<=": "le", ">": "gt", ">=": "ge"}


class _Parser:
    def __init__(self, toks: list[_Tok], target: str):
        if target not in ("java", "js"):
            raise ValueError("target must be 'java' or 'js'")
        self.t, self.i, self.target = toks, 0, target
        self.keys: list[str] = []

    # helpers
    def peek(self, k: int = 0) -> Optional[_Tok]:
        j = self.i + k
        return self.t[j] if j < len(self.t) else None

    def take(self) -> _Tok:
        tok = self.peek()
        if tok is None:
            raise ConditionError("unexpected end of expression")
        self.i += 1
        return tok

    def is_op(self, text: str) -> bool:
        p = self.peek()
        return bool(p and p.kind == "op" and p.text == text)

    def is_kw(self, text: str) -> bool:
        p = self.peek()
        return bool(p and p.kind == "kw" and p.text == text)

    def as_bool(self, code: str, kind: str) -> str:
        return code if kind == "bool" else f"truthy({code})"

    def ctx(self, key: str) -> str:
        if key not in self.keys:
            self.keys.append(key)
        k = json.dumps(key)
        return f"ctx.get({k})" if self.target == "java" else f"ctx[{k}]"

    # grammar: or -> and -> not -> cmp -> concat -> add -> mul -> unary -> atom
    def p_or(self):
        left = self.p_and()
        while self.is_kw("or"):
            self.take()
            right = self.p_and()
            left = (f"({self.as_bool(*left)} || {self.as_bool(*right)})", "bool")
        return left

    def p_and(self):
        left = self.p_not()
        while self.is_kw("and"):
            self.take()
            right = self.p_not()
            left = (f"({self.as_bool(*left)} && {self.as_bool(*right)})", "bool")
        return left

    def p_not(self):
        if self.is_kw("not"):
            self.take()
            code, kind = self.p_not()
            return (f"(!{self.as_bool(code, kind)})", "bool")
        return self.p_cmp()

    def p_cmp(self):
        left = self.p_concat()
        p = self.peek()
        if p is None:
            return left
        if p.kind == "op" and p.text in _CMP:
            self.take()
            right = self.p_concat()
            return (f"{_CMP[p.text]}({left[0]}, {right[0]})", "bool")
        if p.kind == "kw" and p.text == "is":
            self.take()
            neg = False
            if self.is_kw("not"):
                self.take()
                neg = True
            if not self.is_kw("null"):
                raise ConditionError("'Is' is only supported as 'Is Null' / 'Is Not Null'")
            self.take()
            code = f"isNull({left[0]})"
            return (f"(!{code})" if neg else code, "bool")
        if p.kind == "kw" and p.text in ("like", "between", "in"):
            raise ConditionError(f"operator '{p.text.title()}' has no safe translation")
        return left

    def p_concat(self):
        left = self.p_add()
        while self.is_op("&"):
            self.take()
            right = self.p_add()
            left = (f"str({left[0]}) + str({right[0]})", "val")
        return left

    def p_add(self):
        left = self.p_mul()
        while self.is_op("+") or self.is_op("-"):
            op = self.take().text
            right = self.p_mul()
            left = (f"(num({left[0]}) {op} num({right[0]}))", "val")
        return left

    def p_mul(self):
        left = self.p_unary()
        while self.is_op("*") or self.is_op("/") or self.is_kw("mod"):
            tok = self.take()
            op = "%" if tok.kind == "kw" else tok.text
            right = self.p_unary()
            if op == "/":
                left = (f"div({left[0]}, {right[0]})", "val")
            else:
                left = (f"(num({left[0]}) {op} num({right[0]}))", "val")
        return left

    def p_unary(self):
        if self.is_op("-"):
            self.take()
            code, _ = self.p_unary()
            return (f"(-num({code}))", "val")
        return self.p_atom()

    def p_atom(self):
        tok = self.take()
        if tok.kind == "str":
            return (json.dumps(tok.text), "val")
        if tok.kind == "num":
            return (tok.text if "." in tok.text else tok.text + (".0" if self.target == "java" else ""), "val")
        if tok.kind == "kw":
            if tok.text == "null":
                return ("null", "val")
            if tok.text in ("true", "false"):
                return (tok.text, "bool")
            raise ConditionError(f"keyword '{tok.text}' not supported here")
        if tok.kind == "op" and tok.text == "(":
            code, kind = self.p_or()
            if not self.is_op(")"):
                raise ConditionError("missing ')'")
            self.take()
            return (code, kind)
        if tok.kind == "ref":
            if self.is_op("("):                       # function call
                return self.p_call(tok.text)
            return (self.ctx(reference_key(tok.text)), "val")
        raise ConditionError(f"unexpected token {tok.text!r}")

    def p_call(self, name: str):
        low = name.lower()
        if low not in _FUNCS:
            raise ConditionError(f"function '{name}' has no safe translation")
        self.take()                                   # (
        args: list[str] = []
        if not self.is_op(")"):
            while True:
                code, _ = self.p_or()
                args.append(code)
                if self.is_op(","):
                    self.take()
                    continue
                break
        if not self.is_op(")"):
            raise ConditionError(f"missing ')' in call to {name}")
        self.take()
        lo, hi = _FUNCS[low]
        if not lo <= len(args) <= hi:
            raise ConditionError(f"{name} expects {lo}..{hi} arguments, got {len(args)}")
        if low == "isnull":
            return (f"isNull({args[0]})", "bool")
        if low == "nz":
            return (f"nz({', '.join(args)})", "val")
        return (f"{low}({args[0]})", "val")


# ------------------------------------------------------------ public API

def translate_expression(source: str, target: str = "java") -> str:
    """Translate an Access expression to Java/JS source. Raises ConditionError."""
    if source is None or not str(source).strip():
        raise ConditionError("empty expression")
    p = _Parser(_tokenize(str(source)), target)
    code, kind = p.p_or()
    if p.peek() is not None:
        raise ConditionError(f"unexpected token {p.peek().text!r}")
    return code


def translate_condition(source: str, target: str = "java") -> str:
    """Translate a macro condition to a *boolean* Java/JS expression."""
    if source is None or not str(source).strip():
        raise ConditionError("empty condition")
    p = _Parser(_tokenize(str(source)), target)
    code, kind = p.p_or()
    if p.peek() is not None:
        raise ConditionError(f"unexpected token {p.peek().text!r}")
    return code if kind == "bool" else f"truthy({code})"


def try_translate_condition(source: str, target: str = "java") -> tuple[Optional[str], Optional[str]]:
    """(code, None) on success, (None, reason) on failure."""
    try:
        return translate_condition(source, target), None
    except ConditionError as exc:
        return None, str(exc)


def referenced_keys(source: str) -> list[str]:
    """Context keys an expression reads (useful for payload validation)."""
    p = _Parser(_tokenize(str(source)), "js")
    p.p_or()
    return p.keys
