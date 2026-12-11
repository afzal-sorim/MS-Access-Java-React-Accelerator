"""Tests for the extended ContractValidator and the BL/FL coverage engine.

All fixtures are synthetic and generic (no real Access project names are
assumed by the code under test). The modules are loaded by file path so the
tests run without the converter's heavy runtime dependencies.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parent / "app"


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, APP / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


contract = _load("_t_contract", "validation/contract.py")
engine = _load("_t_engine", "reporting/coverage_engine.py")

CONTROLLER = """
@RestController
@RequestMapping("/api/widgets")
public class WidgetController {
    @GetMapping public List<Widget> getAll() { return null; }
    @GetMapping("/{id}") public Widget getById(@PathVariable Long id) { return null; }
    @PostMapping public Widget create(@RequestBody WidgetDTO dto) { return null; }
}
"""
ENTITY = "public class Widget {\n private Long id;\n private String name;\n}\n"
DTO = "public class WidgetDTO {\n private String name;\n private Integer qty;\n private Long id;\n}\n"


def _service_js(extra: str = "") -> str:
    return (
        "import apiClient from './apiClient';\nconst ENDPOINT = '/widgets';\n"
        "export async function getAll() { return apiClient.get(ENDPOINT); }\n"
        "export async function create(d) { return apiClient.post(ENDPOINT, d); }\n"
        "export async function remove(id) { return apiClient.delete(`${ENDPOINT}/${id}`); }\n" + extra
    )


def _files(service: str) -> dict[str, str]:
    return {
        "backend/src/main/java/x/WidgetController.java": CONTROLLER,
        "backend/src/main/java/x/Widget.java": ENTITY,
        "backend/src/main/java/x/WidgetDTO.java": DTO,
        "frontend/src/services/WidgetService.js": service,
    }


def test_missing_http_method_is_reported():
    rep = contract.ContractValidator(None).validate(_files(_service_js()))
    msgs = [v.detail for v in rep.violations if v.severity == "ERROR"]
    assert any("DELETE" in m for m in msgs), msgs          # no DELETE route exists
    assert rep.stats["client_calls"] == 3
    assert rep.stats["client_calls_verified"] == 2


def test_matching_calls_verified():
    svc = ("import apiClient from './apiClient';\nconst ENDPOINT = '/widgets';\n"
           "export async function getAll() { return apiClient.get(ENDPOINT); }\n"
           "export async function create(d) { return apiClient.post(ENDPOINT, d); }\n")
    rep = contract.ContractValidator(None).validate(_files(svc))
    assert not [v for v in rep.violations if v.layer == "API_CLIENT"]
    assert rep.stats["client_calls_verified"] == rep.stats["client_calls"] == 2


def test_payload_field_mismatch_is_flagged():
    rep = contract.ContractValidator(None).validate(_files(_service_js()))
    assert rep.stats["payload_fields_checked"] == 3
    assert rep.stats["payload_field_mismatches"] == 1       # qty missing on entity
    assert any("qty" in v.detail for v in rep.violations)


def test_mock_fallback_without_flag_is_error():
    svc = "import { mockWidget } from './mockData';\n" + _service_js()
    rep = contract.ContractValidator(None).validate(_files(svc))
    assert rep.stats["mock_dependencies"] == 1
    # an explicit dev flag makes the dependency acceptable
    ok = contract.ContractValidator(None).validate(
        _files(svc + "\nconst USE_MOCK = import.meta.env.VITE_USE_MOCK_DATA === 'true';\n"))
    assert ok.stats["mock_dependencies"] == 0


def test_page_importing_unexported_function_is_error():
    files = _files(_service_js())
    files["frontend/src/pages/WidgetPage.jsx"] = (
        "import { getAll, nope } from '../services/WidgetService';\nexport default function P(){return null}")
    rep = contract.ContractValidator(None).validate(files)
    assert any("nope" in v.detail for v in rep.violations)
    assert rep.stats["pages_with_service"] == 1


# ------------------------------------------------------------------ engine

def _project(tmp_path: Path, java_body: str, tests: bool = False) -> Path:
    ir = {
        "tables": [{"name": "Things", "columns": [
            {"name": "ID", "primary_key": True, "auto_number": True},
            {"name": "Qty", "required": True, "validation_rule": ">0", "default_value": "1"}]}],
        "relationships": [], "queries": [], "forms": [], "reports": [], "macros": [],
        "vba_modules": [{"name": "modX", "procedures": [{"name": "CalcTotal"}, {"name": "Missing"}]}],
    }
    (tmp_path / "application_ir.json").write_text(json.dumps(ir), encoding="utf-8")
    (tmp_path / "database").mkdir()
    (tmp_path / "database" / "schema.sql").write_text(
        'CREATE TABLE IF NOT EXISTS "things" (\n "id" BIGSERIAL PRIMARY KEY,\n'
        ' "qty" INTEGER NOT NULL DEFAULT 1,\n CHECK (qty > 0)\n);\n', encoding="utf-8")
    j = tmp_path / "backend" / "src" / "main" / "java"
    j.mkdir(parents=True)
    (j / "XService.java").write_text(
        "public class XService {\n" + java_body + "\n}\n", encoding="utf-8")
    if tests:
        t = tmp_path / "backend" / "src" / "test" / "java"
        t.mkdir(parents=True)
        (t / "XServiceTest.java").write_text("class XServiceTest { void calcTotal() {} }", encoding="utf-8")
    return tmp_path


REAL = ("public int calcTotal(int a, int b) {\n int t = a * b;\n if (t > 10) { t = t - 1; }\n return t;\n}")
STUB = 'public int calcTotal(int a, int b) {\n throw new UnsupportedOperationException("MANUAL_REVIEW");\n}'


def test_real_method_counts_and_missing_is_not_generated(tmp_path):
    cov = engine.compute_coverage(_project(tmp_path, REAL))
    c = cov["layers"]["backend"]["bl"]["counts"]
    assert c["implemented"] == 1 and c["not_generated"] == 1 and c["verified"] == 0
    assert cov["layers"]["backend"]["bl"]["denominator"] == 2
    assert "UNVERIFIED" in cov["test_results"]["backend"]


def test_placeholder_is_never_implemented(tmp_path):
    cov = engine.compute_coverage(_project(tmp_path, STUB))
    c = cov["layers"]["backend"]["bl"]["counts"]
    assert c["implemented"] == 0 and c["manual_review"] == 1


def test_test_files_alone_do_not_verify(tmp_path):
    # tests exist but no passing execution evidence -> still not verified
    cov = engine.compute_coverage(_project(tmp_path, REAL, tests=True))
    assert cov["layers"]["backend"]["bl"]["counts"]["verified"] == 0


def test_passing_build_evidence_verifies_referenced_item(tmp_path):
    p = _project(tmp_path, REAL, tests=True)
    (p / "migration-report").mkdir()
    (p / "migration-report" / "build.json").write_text(
        json.dumps({"backend_tests": {"status": "passed"}}), encoding="utf-8")
    cov = engine.compute_coverage(p)
    assert cov["layers"]["backend"]["bl"]["counts"]["verified"] == 1


def test_database_constraints_measured_from_source_metadata(tmp_path):
    cov = engine.compute_coverage(_project(tmp_path, REAL))
    bl = cov["layers"]["database"]["bl"]
    assert bl["denominator"] == 3                           # validation, required, default
    assert bl["counts"]["implemented"] == 3
    # drop the constraints from the DDL: score must drop, nothing hardcoded
    (tmp_path / "database" / "schema.sql").write_text(
        'CREATE TABLE "things" ("id" BIGSERIAL PRIMARY KEY, "qty" INTEGER);', encoding="utf-8")
    bl2 = engine.compute_coverage(tmp_path)["layers"]["database"]["bl"]
    assert bl2["counts"]["implemented"] == 0


def test_angular_coverage_uses_angular_routes_and_controls(tmp_path):
    project = _project(tmp_path, REAL)
    ir_path = project / "application_ir.json"
    ir = json.loads(ir_path.read_text(encoding="utf-8"))
    ir["forms"] = [{
        "name": "InvoiceEntry",
        "record_source": "Things",
        "controls": [{
            "name": "Customer Name",
            "control_source": "CustomerName",
            "events": {"OnClick": "SaveInvoice"},
        }],
        "events": {},
    }]
    ir_path.write_text(json.dumps(ir), encoding="utf-8")

    frontend = project / "frontend"
    component_path = frontend / "src" / "app" / "features" / "forms" / "invoiceentry.form.component.ts"
    component_path.parent.mkdir(parents=True)
    component_path.write_text(
        "@Component({ standalone: true }) export class InvoiceEntryFormComponent { "
        "form!: FormGroup; template = '<form formControlName=\"CustomerName\"></form>'; }",
        encoding="utf-8",
    )
    routes = frontend / "src" / "app" / "app.routes.ts"
    routes.parent.mkdir(parents=True, exist_ok=True)
    routes.write_text("{ path: 'forms/invoiceentry', component: InvoiceEntryFormComponent }", encoding="utf-8")
    (frontend / "package.json").write_text(
        json.dumps({"dependencies": {"@angular/core": "version"}}), encoding="utf-8")
    (frontend / "angular-ui-mapping.json").write_text(json.dumps({
        "forms": [{
            "source_form_id": "InvoiceEntry",
            "source_name": "InvoiceEntry",
            "component_path": "src/app/features/forms/invoiceentry.form.component.ts",
            "route": "/forms/invoiceentry",
            "control_mappings": [{
                "source_control_id": "Customer Name",
                "source_name": "Customer Name",
                "target_binding": "CustomerName",
            }],
            "source_events": ["OnClick"],
            "unimplemented_events": ["OnClick"],
        }],
    }), encoding="utf-8")

    cov = engine.compute_coverage(project)
    metrics = cov["layers"]["frontend"]["angular_metrics"]

    assert cov["target_counts"]["frontend_framework"] == "angular"
    assert cov["target_counts"]["react_pages"] == 0
    assert metrics["form_migration"]["implemented_pct"] == 100.0
    assert metrics["control_migration"]["implemented_pct"] == 100.0
    assert metrics["event_migration"]["implemented_pct"] == 0.0
    assert "Angular migration evidence" in engine.render_markdown(cov)
