"""Legacy (Access 95/97, secured, foreign-bitness) object recovery."""
import base64
import os
import sys
from pathlib import Path

import pytest

from converter.app.access.legacy_catalog import (
    _parse_design, _strings, merge_recovered, recover_objects,
)

ROOT = Path(__file__).resolve().parents[2]
MDB = next(iter(sorted((ROOT / "uploads").glob("*_Sample_MenuSystem.mdb"))),
           ROOT / "uploads" / "0962dfa7_Sample_MenuSystem.mdb")


def _blob(*parts: str) -> bytes:
    # Access 97 designs store strings with a 1-byte length prefix.
    return b"\x01\x00".join(bytes([len(p)]) + p.encode("latin-1") for p in parts)


def test_strings_strip_length_prefix():
    assert _strings(_blob("PACE - Menu")) == ["PACE - Menu"]


def test_parse_design_recovers_record_source_controls_events():
    form = _blob("tblCmenuitems", "Main Menu Caption", "Arial", "Detail",
                 "lstMenu", "Table/Query", "SELECT tblCmenuitems.tblID FROM tblCmenuitems;", "0;1440",
                 "[Event Procedure]", "MenuID", "MenuID", "cmdClose", "[Event Procedure]",
                 "Label7", "Item text:")
    typeinfo = _blob("Detail", "lstMenu", "MenuID", "cmdClose", "Label7")
    d = _parse_design("fmnu", form, typeinfo, {"tblCmenuitems"}, is_report=False)
    assert d["record_source"] == "tblCmenuitems"
    assert d["caption"] == "Main Menu Caption"
    by = {c["name"]: c for c in d["controls"]}
    assert by["lstMenu"]["control_type"] == "ListBox"
    assert by["lstMenu"]["row_source"].startswith("SELECT")
    assert by["lstMenu"]["row_source_type"] == "Table/Query"
    assert by["lstMenu"]["events"]
    assert by["MenuID"]["control_type"] == "TextBox" and by["MenuID"]["control_source"] == "MenuID"
    assert by["cmdClose"]["control_type"] == "CommandButton" and by["cmdClose"]["events"] == {"OnClick": "[Event Procedure]"}
    assert by["Label7"]["caption"] == "Item text:"
    assert d["extraction_status"] == "PARTIAL" and d["recovered_from"] == "jet_binary"


def _rec(slot: int, text: str) -> bytes:
    raw = text.encode("cp1252")
    return bytes([slot, len(raw)]) + raw + b"\x00\x01"


def test_record_parser_reads_localised_design_and_layout_is_synthesised():
    blob = b"".join([
        _rec(0xDC, "EmailsEnviados"), _rec(0xDD, "Enviar E-mail"),
        _rec(0xDF, "Detalhe"),
        _rec(0xDC, "txtAssunto"), _rec(0xDD, "Assunto"),
        _rec(0xDC, "Rótulo7"), _rec(0xDD, "Assunto do e-mail"),
        _rec(0xDF, "RodapéDoFormulário"),
        _rec(0xDC, "Command1"), _rec(0xDD, "&Enviar"), _rec(0xDF, "[Event Procedure]"),
    ])
    d = _parse_design("EnviarEmail", blob, None, {"EmailsEnviados"}, is_report=False)
    assert d["record_source"] == "EmailsEnviados" and d["caption"] == "Enviar E-mail"
    by = {c["name"]: c for c in d["controls"]}
    assert by["txtAssunto"]["control_type"] == "TextBox" and by["txtAssunto"]["control_source"] == "Assunto"
    assert by["Rótulo7"]["control_type"] == "Label" and by["Rótulo7"]["caption"] == "Assunto do e-mail"
    assert by["Command1"]["caption"] == "Enviar" and by["Command1"]["events"] == {"OnClick": "[Event Procedure]"}
    assert by["Command1"]["section"] == 2 and by["txtAssunto"]["section"] == 0
    # every drawable control has geometry; the label sits beside its field
    assert d["layout_synthesized"]
    assert all(c["width"] > 0 and c["height"] > 0 for c in d["controls"])
    assert by["Rótulo7"]["top"] == by["txtAssunto"]["top"]
    assert len(d["controls"]) == 3   # decorations live in layout_extras, not controls


def test_recover_and_merge_only_adds_missing_objects():
    enc = lambda b: base64.b64encode(b).decode()
    catalog = {
        "containers": {"Forms": [{"name": "frmA"}, {"name": "frmB"}], "Reports": [{"name": "rptA"}],
                       "Scripts": [{"name": "autoexec"}], "Modules": [{"name": "modX"}]},
        "tables": ["tblA"],
        "blobs": [{"name": "Form_frmA", "form": enc(_blob("tblA", "Detail", "txtA", "A")),
                   "typeinfo": enc(_blob("Detail", "txtA")),
                   "module": enc(b"\x00\x00' validate the record\x00\x00")},
                  {"name": "modX", "module": enc(b"\x00*** fiscal year start\x00")}],
        "macros": [{"name": "autoexec", "extra": enc(_blob("frmA")), "prop": None}],
    }
    rec = recover_objects(catalog)
    assert {f["name"] for f in rec["forms"]} == {"frmA", "frmB"}
    assert rec["macros"][0]["is_autoexec"] and "frmA" in rec["macros"][0]["recovered_strings"]
    assert "MANUAL REVIEW" in rec["modules"][0]["source"] and "fiscal year start" in rec["modules"][0]["source"]

    payload = {"forms": [{"name": "frmB", "controls": []}], "reports": [], "macros": [], "modules": []}
    added = merge_recovered(payload, rec)
    assert added == {"forms": 1, "reports": 1, "macros": 1, "modules": 2}  # modX + Form_frmA code-behind
    assert [f["name"] for f in payload["forms"]] == ["frmB", "frmA"]   # COM result kept, not duplicated
    assert any("Recovered objects" in w for w in payload["warnings"])


def test_ir_marks_recovered_objects_partial(tmp_path):
    import json
    from converter.app.ir.builder import IRBuilder
    raw = {"source_file": "x.mdb", "database": {"name": "x"}, "tables": [], "queries": [],
           "relationships": [], "reports": [], "forms": [
               {"name": "frmA", "controls": [], "recovered_from": "jet_binary", "extraction_status": "PARTIAL"}],
           "macros": [{"name": "autoexec", "is_autoexec": True, "source": None,
                       "recovered_from": "jet_binary", "recovered_strings": ["frmA"]}],
           "modules": [{"name": "modX", "source": "' recovered\n", "recovered_from": "jet_binary",
                        "extraction_strategy": "JetBinaryRecovery"}]}
    p = tmp_path / "extraction.json"
    p.write_text(json.dumps(raw))
    ir = IRBuilder(p).load().build()
    assert ir.forms[0].recovered_from == "jet_binary"
    assert ir.macros[0].recovered_strings == ["frmA"]
    assert ir.vba_modules[0].extraction_status == "PARTIAL"


@pytest.mark.skipif(not (sys.platform == "win32" and MDB.exists()), reason="needs Windows DAO + sample mdb")
def test_real_access97_mdb_recovers_all_objects(tmp_path):
    from converter.app.access.legacy_catalog import read_catalog
    cat = read_catalog(MDB, tmp_path)
    if cat is None:
        pytest.skip("no DAO engine available")
    rec = recover_objects(cat)
    names = {f["name"] for f in rec["forms"]}
    assert {"frmAMenuItems", "frmAMenuadmin", "zsfrmUser", "fmnu"} <= names
    assert len(rec["forms"]) == 22 and len(rec["reports"]) == 5
    assert [m["name"] for m in rec["macros"]] == ["autoexec"]
    assert {m["name"] for m in rec["modules"]} == {"modFiscal", "modSys", "modUserComputer", "modUtility"}
    fmnu = next(f for f in rec["forms"] if f["name"] == "fmnu")
    assert fmnu["record_source"] == "tblCmenuitems"
    assert any(c["control_type"] == "ListBox" and c.get("row_source") for c in fmnu["controls"])
