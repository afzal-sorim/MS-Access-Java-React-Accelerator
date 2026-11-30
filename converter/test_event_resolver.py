"""Tests for the VBA event resolver (ui/event_resolver.py). Stdlib-only style."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from converter.app.generators.react.ui.event_resolver import (  # noqa: E402
    ORDER_FIELD, extract_procedure, procedure_name, resolve_event, handler_js,
)

FIELDS = {"status": ("status", False), "amount": ("amount", True), "note": ("note", False),
          "txtname": ("txtName", False)}


def _r(target, event, body, module=None):
    return resolve_event(target, event, body, fields=FIELDS, module_source=module, handler_id="h")


def test_procedure_name_and_extraction():
    assert procedure_name("Form", "OnLoad") == "Form_Load"
    assert procedure_name("cboX", "AfterUpdate") == "cboX_AfterUpdate"
    src = "Private Sub cboX_AfterUpdate()\n  Me.a = 1\nEnd Sub\nPrivate Sub Other()\nEnd Sub\n"
    assert "Me.a = 1" in extract_procedure(src, "cboX_AfterUpdate")
    assert extract_procedure(src, "Missing") is None


def test_conditional_assignment_generic_example():
    body = 'If Me.Status = "Active" Then Me.Amount = 100'
    p = _r("Status", "AfterUpdate", body)
    assert p.status == "implemented" and p.kind == "field" and p.field_key == "status"
    assert 'if (v("status") == "Active")' in p.body and 'd["amount"] = 100;' in p.body


def test_block_if_else_and_isnull():
    body = ("If IsNull(Me.Note) = False And Me.Amount > 5 Then\n"
            "    Me.Note = \"big\"\nElseIf Me.Amount < 0 Then\n    Me.Note = Null\nElse\n"
            "    Me.Note = \"small\"\nEnd If")
    p = _r("Amount", "OnChange", body)
    assert p.status == "implemented", p.reason
    assert "isNull ( v(\"note\") ) == false && n(\"amount\") > 5" in p.body
    assert "} else if (n(\"amount\") < 0) {" in p.body and "} else {" in p.body


def test_visibility_enable_focus_and_uses():
    body = "Me.Note.Visible = (Me.Status = \"Active\")\nMe.Note.Enabled = False\nMe.Note.SetFocus"
    p = _r("Status", "AfterUpdate", body)
    assert p.status == "implemented" and {"ui", "focus"} <= p.uses
    assert 'setUiProp("note", "visible", Boolean(( v("status") == "Active" )));' in p.body
    assert 'focusField("note");' in p.body


def test_form_load_and_close():
    p = _r("Form", "OnLoad", "On Error Resume Next\n  Me.txtName.SetFocus\n")
    assert p.status == "implemented" and p.kind == "load" and 'focusField("txtName")' in p.body
    c = _r("Form", "OnTimer", "DoCmd.Close")
    assert c.status == "manual_review"              # OnTimer has no mapping


def test_docmd_close_uses_navigate():
    p = _r("Status", "AfterUpdate", "DoCmd.Close")
    assert p.status == "implemented" and "navigate" in p.uses


def test_inlines_same_module_call():
    mod = "Private Sub Fill()\n  Me.Note = \"x\"\nEnd Sub\n"
    p = _r("Status", "AfterUpdate", "Call Fill", mod)
    assert p.status == "implemented" and 'd["note"] = "x";' in p.body


def test_unsupported_is_manual_review_with_reason_and_no_handler():
    for body, frag in [
        ("Call MissingProc", "MissingProc"),
        ("x = DLookup(\"a\",\"b\")", "not convertible"),
        ("Me.Note = Date()", "Date"),
        ("Select Case Me.Status\nCase 1\nEnd Select", "Select Case"),
        ("DoCmd.RunSQL \"delete\"", "not convertible"),
        ("Me.Ghost = 1", "Ghost"),
    ]:
        p = _r("Status", "AfterUpdate", body)
        assert p.status == "manual_review" and p.handler is None and p.body is None, body
        assert frag.lower() in p.reason.lower(), (body, p.reason)


def test_partial_translation_is_never_emitted():
    # first statement convertible, second not -> whole event is manual review
    p = _r("Status", "AfterUpdate", "Me.Note = \"a\"\nMe.Amount = Len(Me.Note)")
    assert p.status == "manual_review" and p.body is None


def test_noop_and_missing_procedure_not_implemented():
    assert _r("Form", "OnLoad", "' only a comment\nOn Error Resume Next").kind == "noop"
    assert _r("Form", "OnLoad", "' only a comment").status == "manual_review"
    assert _r("Form", "OnClose", "Me.Note = \"a\"").status == "manual_review"   # unmapped event
    assert _r("Status", "AfterUpdate", None).status == "manual_review"


def test_unmapped_events_and_unknown_controls():
    assert _r("Status", "OnClick", "Me.Note = \"a\"").status == "manual_review"
    assert _r("Form", "AfterUpdate", "Me.Note = \"a\"").status == "manual_review"


def test_event_order_constant_matches_access():
    assert ORDER_FIELD == ("OnChange", "BeforeUpdate", "AfterUpdate")


def test_error_epilogue_ignored_and_generated_handler_shape():
    body = ("On Error GoTo ErrTrap\n  Me.Note = \"ok\"\nExitProcedure:\n  Exit Sub\nErrTrap:\n"
            "  MsgBox Err.Description\n")
    p = _r("Status", "AfterUpdate", body)
    assert p.status == "implemented"
    js = handler_js(p)
    assert "const h = (data) =>" in js and "return d;" in js and "MsgBox" not in js
