"""End-to-end: synthetic Access form -> generated React page with converted events."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from converter.app.ir.models import ApplicationIR  # noqa: E402
from converter.app.generators.react.generator import ReactGenerator  # noqa: E402

MODULE = '''Option Explicit
Private Sub Form_Load()
    Me.cboState.SetFocus
End Sub
Private Sub cboState_AfterUpdate()
    If Me.cboState = "Active" Then Me.txtAmount = 100
    Me.txtNote.Visible = (Me.cboState = "Active")
End Sub
Private Sub txtAmount_DblClick(Cancel As Integer)
    Me.txtNote = "dbl"
End Sub
Private Sub txtNote_AfterUpdate()
    Me.txtAmount = Len(Me.txtNote)
End Sub
'''


def _ctrl(name, ctype, events=None, src=None):
    return {"name": name, "control_type": ctype, "control_source": src,
            "caption": name, "events": events or {}, "visible": True, "enabled": True,
            "locked": False, "section": 0}


def _generate():
    ir = ApplicationIR.model_validate({
        "application_name": "Synthetic", "source_file": "x.accdb",
        "forms": [{
            "name": "frmSettings", "record_source": None, "caption": "Settings",
            "module_source": MODULE, "events": {"OnLoad": "[Event Procedure]"},
            "controls": [
                _ctrl("cboState", "ComboBox", {"AfterUpdate": "[Event Procedure]"}),
                _ctrl("txtAmount", "TextBox", {"OnDblClick": "[Event Procedure]"}),
                _ctrl("txtNote", "TextBox", {"AfterUpdate": "[Event Procedure]"}),
            ]}],
    })
    g = ReactGenerator(ir, ui_style="classic")
    files = g.generate("out/frontend")
    page = next(c for p, c in files.items() if p.replace("\\", "/").endswith("pages/FrmSettingsPage.jsx")
                or "SettingsPage.jsx" in p)
    manifest = next(c for p, c in files.items() if p.endswith("action-manifest.json"))
    return page, manifest


def test_generated_page_wires_converted_events():
    import json
    page, manifest = _generate()
    assert 'if (v("cboState") == "Active") { d["txtAmount"] = 100; }' in page
    assert 'setUiProp("txtNote", "visible"' in page
    assert "const fieldHooks = {" in page and '"cboState": [' in page
    assert "useEffect(() => { setFormData(runLoadEvents(formData)); }, []);" in page
    assert "onDoubleClick={() => setFormData(" in page                  # DblClick wired
    assert "isVisible('txtNote')" in page                                # VBA-controlled visibility
    # the Len() event is NOT converted and must not leak into the page
    assert "Len(" not in page
    ev = {(e["target"], e["event"]): e for e in json.loads(manifest)["events"]["frmSettings"]}
    assert ev[("cboState", "AfterUpdate")]["status"] == "implemented"
    assert ev[("txtNote", "AfterUpdate")]["status"] == "manual_review"
    assert "Len" in ev[("txtNote", "AfterUpdate")]["reason"]


def test_no_event_handlers_without_source_events():
    ir = ApplicationIR.model_validate({
        "application_name": "S", "source_file": "x.accdb",
        "forms": [{"name": "frmPlain", "record_source": None, "module_source": "",
                   "controls": [_ctrl("txtA", "TextBox")]}]})
    files = ReactGenerator(ir, ui_style="classic").generate("out/frontend")
    page = next(c for p, c in files.items() if p.endswith("PlainPage.jsx"))
    assert "fieldHooks" not in page and "runLoadEvents" not in page and "evt" not in page
