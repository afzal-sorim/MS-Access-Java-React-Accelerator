"""Tests: validation generation (ui/validation.py), backend DTO constraints,
and manifest-aware frontend scoring (coverage_engine.score_frontend)."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from converter.app.generators.react.ui.models import UIField, UIFieldType  # noqa: E402
from converter.app.generators.react.ui.validation import build_validation, translate_rule  # noqa: E402

APP = Path(__file__).resolve().parents[1] / "app"


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, APP / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


engine = _load("_t_engine_v", "reporting/coverage_engine.py")


def _f(id, ftype=UIFieldType.TEXT, **kw):
    return UIField(id=id, label=kw.pop("label", id), field_type=ftype, **kw)


def _plan(*fields):
    return build_validation(list(fields), lambda f: f.id)


# ── rule translation ────────────────────────────────────────────────────

def test_translate_supported_rules():
    assert translate_rule("Is Not Null")[0] == "!empty(val)"
    assert translate_rule(">0")[0] == "Number(val) > 0"
    assert translate_rule(">=1 And <=10")[0] == "Number(val) >= 1 && Number(val) <= 10"
    assert translate_rule("Between 1 And 5")[0] == "Number(val) >= 1 && Number(val) <= 5"
    assert translate_rule('<>"x"')[0] == 'String(val) !== "x"'
    assert translate_rule("<5 Or >10")[0] == "Number(val) < 5 || Number(val) > 10"


def test_translate_unsupported_rules_report_reason():
    for rule in ["Like \"A*\"", "Len([x])>3", ">Date()", "(>1)"]:
        expr, _, why = translate_rule(rule)
        assert expr is None and why, rule


# ── generated validator ─────────────────────────────────────────────────

def test_required_maxlength_numeric_date_from_metadata():
    p = _plan(_f("name", required=True, max_length=10),
              _f("qty", UIFieldType.NUMBER),
              _f("when", UIFieldType.DATE))
    assert p.active and p.keys == {"name", "qty", "when"}
    assert '"name is required"' in p.js and "String(val).length > 10" in p.js
    assert "!empty(val) && !Number.isFinite(Number(val))" in p.js      # optional+empty is valid
    assert "!empty(val) && Number.isNaN(Date.parse(val))" in p.js
    kinds = {(r["field"], r["kind"]) for r in p.rules}
    assert {("name", "required"), ("name", "maxLength"), ("qty", "numeric"), ("when", "date")} <= kinds


def test_no_metadata_means_no_rules():
    p = _plan(_f("a"), _f("b", UIFieldType.CHECKBOX, required=True))
    assert not p.active and p.rules == []          # nothing invented; booleans never 'required'


def test_validation_rule_uses_validation_text_and_skips_empty():
    p = _plan(_f("age", UIFieldType.NUMBER, column_rule=">=18", validation_text="Must be adult"))
    assert '"Must be adult"' in p.js
    assert "!empty(val) && !(Number(val) >= 18)" in p.js     # Access does not evaluate rules on Null


def test_same_rule_on_column_and_control_emitted_once():
    p = _plan(_f("n", column_rule=">0", validation_rule=">0"))
    assert sum(1 for r in p.rules if r["kind"] == "rule") == 1


def test_is_not_null_not_duplicated_with_required():
    p = _plan(_f("n", required=True, validation_rule="Is Not Null"))
    assert [r["kind"] for r in p.rules] == ["required"]


def test_unsupported_rule_and_unique_are_manual_review_not_validated():
    p = _plan(_f("code", column_rule='Like "A*"', column_unique=True))
    assert not p.active
    reasons = {m["rule"] for m in p.manual_review}
    assert reasons == {'Like "A*"', "unique"}


def test_readonly_and_expression_fields_skipped():
    p = _plan(_f("ro", required=True, readonly=True), _f("calc", required=True, is_expression=True))
    assert not p.active


# ── backend DTO constraints ─────────────────────────────────────────────

def test_dto_constraints_from_column_metadata():
    from types import SimpleNamespace as NS
    from converter.app.generators.spring.generator import SpringBootGenerator as G
    col = lambda **k: NS(**{"name": "C", "access_type": "Short Text", "size": 20, "required": True,
                            "primary_key": False, "auto_number": False, "is_calculated": False,
                            "default_value": "", **k})
    out = G._dto_constraints(col())
    assert any(a.startswith("@NotNull") for a in out) and any("max = 20" in a for a in out)
    assert G._dto_constraints(col(primary_key=True, size=0, access_type="Number")) == []
    assert G._dto_constraints(col(default_value="x", size=0)) == []        # DB default fills it
    assert G._dto_constraints(col(access_type="Long Text", size=0, required=False)) == []
    # is_calculated alone (extractor artefact) must NOT suppress a real required column
    assert any(a.startswith("@NotNull") for a in G._dto_constraints(col(is_calculated=True)))
    assert G._dto_constraints(col(is_calculated=True, calculated_expression="[a]+1", size=0)) == []


# ── manifest-aware frontend scoring ─────────────────────────────────────

def _fe_project(tmp_path, manifest):
    fe = tmp_path / "frontend"
    (fe / "src" / "pages").mkdir(parents=True)
    (fe / "src" / "services").mkdir(parents=True)
    (fe / ".ui").mkdir()
    (fe / "src" / "pages" / "N001DemoPage.jsx").write_text("export default function P(){return <div onClick={()=>1}/>}")
    (fe / ".ui" / "action-manifest.json").write_text(json.dumps(manifest))
    return tmp_path


IR = {"tables": [{"name": "tblDemo", "columns": [
          {"name": "Code", "required": True}, {"name": "Id", "required": True, "primary_key": True}]}],
      "forms": [{"name": "001_Demo_frm", "record_source": "tblDemo", "controls": [
          {"name": "txtCode", "control_type": "TextBox", "control_source": "Code", "events": {"AfterUpdate": "x"}},
          {"name": "cmdGo", "control_type": "CommandButton", "events": {"OnClick": "x"}}]}]}


def _scores(tmp_path, manifest):
    project = _fe_project(tmp_path, manifest)
    bl, fl, _ = engine.score_frontend(IR, project, {}, None)
    return bl, fl


def test_event_status_comes_from_manifest(tmp_path):
    manifest = {"screens": {"001_Demo_frm": [{"action": "cmdGo", "status": "implemented", "onClick": "navigate(-1)"}]},
                "events": {"001_Demo_frm": [{"target": "txtCode", "event": "AfterUpdate",
                                             "status": "implemented", "handler": "evt0"}]}}
    _, fl = _scores(tmp_path, manifest)
    assert sorted(fl.details["implemented"]) == ["event:001_Demo_frm.cmdGo", "event:001_Demo_frm.txtCode"]


def test_disabled_or_unresolved_events_are_never_implemented(tmp_path):
    manifest = {"screens": {"001_Demo_frm": [{"action": "cmdGo", "status": "implemented", "onClick": None}]},
                "events": {"001_Demo_frm": [{"target": "txtCode", "event": "AfterUpdate",
                                             "status": "implemented", "handler": None}]}}
    _, fl = _scores(tmp_path, manifest)
    assert "implemented" not in {k for k, v in fl.details.items() if any(r.startswith("event:") for r in v)}
    assert len(fl.details["manual_review"]) == 2           # kept in the denominator


def test_manual_review_events_stay_in_denominator(tmp_path):
    manifest = {"screens": {}, "events": {"001_Demo_frm": [
        {"target": "txtCode", "event": "AfterUpdate", "status": "manual_review", "handler": None}]}}
    _, fl = _scores(tmp_path, manifest)
    ev = [r for refs in fl.details.values() for r in refs if r.startswith("event:")]
    assert len(ev) == 2                                      # both source events counted exactly once


def test_frontend_bl_requires_manifest_validation_evidence(tmp_path):
    none_bl, _ = _scores(tmp_path / "a", {"screens": {}, "events": {}})
    assert none_bl.details.get("implemented", []) == []      # text like 'required' is not proof
    manifest = {"screens": {}, "events": {}, "validation": {"001_Demo_frm": {
        "rules": [{"field": "Code", "kind": "required"}], "manual_review": []}}}
    bl, _ = _scores(tmp_path / "b", manifest)
    assert bl.details["implemented"] == ["001_Demo_frm.Code:required"]
