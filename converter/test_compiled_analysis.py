"""Evidence classification for compiled (.accde/.mde) analysis (no Access needed)."""
from converter.app.access.compiled_analysis import (
    EXTRACTED, NOT_EVIDENCED, PARTIAL, RECONSTRUCTED, analyze_compiled, is_compiled,
    referenced_objects,
)


def _payload(form_name, table, handler, macro_src=None):
    return {
        "tables": [{"name": table}],
        "queries": [{"name": "qry1", "sql": f"SELECT * FROM [{table}] JOIN Other ON 1=1"}],
        "macros": [{"name": "mcr1", "source": macro_src}] if macro_src else [],
        "modules": [{"name": f"Form_{form_name}", "source": ""}],
        "forms": [{
            "name": form_name, "record_source": "qry1", "extraction_mode": "runtime",
            "events": {"OnOpen": handler},
            "controls": [
                {"name": "c1", "control_type": "TextBox", "control_source": "=[a]*2",
                 "validation_rule": ">0", "events": {"OnClick": "[Event Procedure]"}},
                {"name": "sub", "control_type": "SubForm", "source_object": "Child"},
            ],
        }],
        "reports": [],
    }


def test_is_compiled():
    assert is_compiled("x.ACCDE") and is_compiled("x.mde") and not is_compiled("x.accdb")


def test_referenced_objects():
    assert referenced_objects("SELECT a FROM [T 1] INNER JOIN T2 ON 1=1") == ["T 1", "T2"]
    assert referenced_objects("PlainTable") == ["PlainTable"]


def test_stripped_vba_never_claimed_recovered():
    a = analyze_compiled(_payload("F1", "T1", "[Event Procedure]"))
    assert a["vba_source"]["status"] == NOT_EVIDENCED
    stubs = [e for e in a["events"] if e["kind"] == "event_procedure"]
    assert stubs and all(e["status"] == NOT_EVIDENCED for e in stubs)
    assert not any(i["status"] == RECONSTRUCTED for i in a["business_logic"]
                   if i["type"] == "EVENT_HANDLER")


def test_macro_navigation_reconstructed():
    src = 'Action ="OpenForm"\nArgument ="Orders"\nAction ="RunSQL"\nArgument ="DELETE FROM X"'
    a = analyze_compiled(_payload("Other", "T9", "mcr1", src))
    nav = [n for n in a["navigation"] if n["type"] == "OpenForm"]
    assert nav and nav[0]["to"] == "Orders" and nav[0]["status"] == RECONSTRUCTED
    assert any(i["type"] == "MACRO_RUNSQL" for i in a["business_logic"])


def test_rules_dependencies_and_limits():
    a = analyze_compiled(_payload("F2", "T2", "=DoWork()"))
    assert a["validation_rules"][0]["status"] == EXTRACTED
    dep = a["dependencies"][0]["targets"][0]
    assert dep["type"] == "QUERY" and "T2" in dep["depends_on"]
    assert any(i["type"] == "CALCULATION" for i in a["business_logic"])
    assert any(e["kind"] == "function_call" and e["status"] == PARTIAL for e in a["events"])
    assert any(l["status"] == PARTIAL for l in a["limitations"])


def _ops_payload(allow_add, props_mode="design", rs="T1"):
    return {
        "tables": [{"name": "T1", "columns": [{"name": "a"}]}], "queries": [], "macros": [],
        "modules": [], "reports": [{"name": "R1", "record_source": "T1", "extraction_mode": "design",
                                    "sections": [{"name": "Detail"}], "groups": [{"expression": "a"}],
                                    "controls": []}],
        "forms": [{"name": "F", "record_source": rs, "extraction_mode": props_mode,
                   "properties": {"AllowAdditions": allow_add, "AllowEdits": True},
                   "controls": [{"name": "cb", "control_type": "ComboBox", "row_source": "T1"}]}],
    }


def test_operations_reconstructed_only_with_evidence():
    from converter.app.access.compiled_analysis import analyze_compiled
    a = analyze_compiled(_ops_payload(True))
    ops = {(o["owner"], o["operation"]): o for o in a["operations"]}
    assert ops[("F", "CREATE")]["status"] == RECONSTRUCTED
    assert ops[("F", "DELETE")]["status"] == NOT_EVIDENCED  # AllowDeletions not read
    assert ops[("R1", "REPORT_RUN")]["status"] == RECONSTRUCTED
    for o in a["operations"] + a["events"]:
        ev = o["evidence"]
        assert {"source", "method", "confidence", "limitations", "component", "reference"} <= set(ev)


def test_unresolved_source_not_reconstructed():
    from converter.app.access.compiled_analysis import analyze_compiled
    a = analyze_compiled(_ops_payload(True, rs="Missing"))
    assert [o["status"] for o in a["operations"] if o["owner"] == "F"] == [NOT_EVIDENCED]


def test_observed_only_with_matching_successful_observation():
    from converter.app.access.compiled_analysis import analyze_compiled, merge_observations, OBSERVED
    a = analyze_compiled(_ops_payload(True))
    merge_observations(a, {"status": "OBSERVED", "observations": [
        {"owner": "F", "operation": "READ", "success": True, "reference": "form:F", "timestamp": "t"},
        {"owner": "R1", "operation": "REPORT_RUN", "success": False, "reference": "report:R1"}]})
    st = {(o["owner"], o["operation"]): o["status"] for o in a["operations"]}
    assert st[("F", "READ")] == OBSERVED
    assert st[("R1", "REPORT_RUN")] == RECONSTRUCTED   # failed probe must not upgrade
    assert st[("F", "CREATE")] == RECONSTRUCTED        # untested must not become OBSERVED


def test_probe_unavailable_is_not_evidenced(monkeypatch):
    from converter.app.access import runtime_probe as rp
    monkeypatch.setattr(rp, "detect_capabilities", lambda: {"available": False, "reason": "no Access"})
    r = rp.probe_runtime("x.accde", ".", ["F"], [])
    assert r["status"] == NOT_EVIDENCED and r["reason"] == "no Access" and not r["observations"]


def test_validate_extraction_flags_unresolved():
    from converter.app.access.compiled_analysis import validate_extraction
    v = validate_extraction({"tables": [{"name": "T", "columns": [{"name": "a"}]}],
                             "queries": [{"name": "q", "sql": "SELECT * FROM Gone"}],
                             "forms": [{"name": "F", "extraction_mode": "none"}]})
    assert not v["complete"] and len(v["issues"]) == 2
