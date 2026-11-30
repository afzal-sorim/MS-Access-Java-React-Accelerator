"""Regression: generated Java must never contain VBA-only receiver syntax."""
from __future__ import annotations

import re

from app.generators import vba_service as vs


def _translator():
    ctx = vs.ProcContext(func_name="f")
    usage = vs.RuntimeUsage()
    return vs.ExprTranslator(ctx, usage), ctx


def test_bang_access_becomes_a_review_marker_not_broken_java():
    t, ctx = _translator()
    java = t.translate("CodeDb.Containers!Databases.Documents!SummaryInfo.Properties(\"Title\")")
    assert "!" not in re.sub(r'"[^"]*"', '""', java).replace("!=", "")
    assert java.startswith("AccessRuntime.unsupported(")
    assert ctx.has_unresolved_calls


def test_dangling_with_member_becomes_a_review_marker():
    t, _ = _translator()
    java = t.translate("Chr(.bMach(i))")
    assert not re.search(r'(?<![\w)\]"$])\.\s*[A-Za-z_]', re.sub(r'"[^"]*"', '""', java))


def test_plain_expressions_are_untouched():
    t, ctx = _translator()
    java = t.translate("1 + 2")
    assert "unsupported" not in java and not ctx.has_unresolved_calls


import pytest


@pytest.mark.parametrize("vba", [
    "Not (mc Is Nothing)",
    "tdf.Connect Like varConn",
    "TypeOf CtlDetail Is Access.Line",
    "[ChosenTableName]",
])
def test_other_vba_only_operators_never_reach_the_java(vba):
    t, _ = _translator()
    java = t.translate(vba)
    stripped = re.sub(r'"[^"]*"', '""', java)
    assert not re.search(r"\s(?:Is|Like)\s|TypeOf\s|(?<![\w)\]])\[[^\]\n]+\]", stripped, re.I)


@pytest.mark.parametrize("vba", ["a = b", "x <> 3", "Len(s) > 2", "a(1) + b(2)", "\"a!b\" & x"])
def test_valid_expressions_are_not_flagged(vba):
    t, ctx = _translator()
    assert "AccessRuntime.unsupported(\"expression\"" not in t.translate(vba)


def test_split_args_ignores_parens_and_commas_inside_string_literals():
    t, _ = _translator()
    assert t.split_args('s, "(", 1') == ["s", ' "("', " 1"]
    assert t.split_args('a, "x,y", b') == ["a", ' "x,y"', " b"]
    assert t.split_args('"say ""hi, there""", 2') == ['"say ""hi, there"""', " 2"]


def test_instr_translates_its_arguments():
    t, _ = _translator()
    java = t.translate('InStr(s, "(")')
    assert '"("' in java and "indexOf" in java
    assert java.count("(") == java.count(")") or '"("' in java


def test_iif_keeps_all_three_arguments():
    t, _ = _translator()
    java = t.translate("IIf(Len(x) > 0, True, False)")
    assert java.startswith("AccessRuntime.iif(") and java.rstrip().endswith(")")
    assert "true" in java and "false" in java
