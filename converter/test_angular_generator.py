"""Tests for the enhanced Angular frontend generator."""
from __future__ import annotations

import json
from pathlib import Path
import pytest

from converter.app.generators.angular.generator import generate_angular_frontend
from converter.app.ir.models import ApplicationIR, ControlIR, FormIR
from converter.app.technology_versions import load_technology_versions


class MockConfig:
    project_name = "TestAngularApp"


def test_angular_generator_output(tmp_path):
    ir_data = {
        "tables": {
            "Customers": {"columns": [{"name": "ID", "type": "Long"}]},
            "Orders": {"columns": [{"name": "OrderID", "type": "Long"}]}
        },
        "forms": [
            {"name": "CustomerForm", "record_source": "Customers", "controls": [{"name": "Name", "control_type": "TextBox"}, {"name": "Country", "control_type": "ComboBox", "row_source": "Countries"}]}
        ],
        "reports": [
            {"name": "SalesReport"}
        ]
    }
    config = MockConfig()
    frontend_dir = generate_angular_frontend(ir_data, tmp_path, config)

    assert frontend_dir.exists()
    assert (frontend_dir / "package.json").exists()
    assert (frontend_dir / "angular.json").exists()
    angular_config = json.loads((frontend_dir / "angular.json").read_text(encoding="utf-8"))
    project = angular_config["projects"]["testangularapp"]
    assert "production" in project["architect"]["build"]["configurations"]
    assert (frontend_dir / "tsconfig.json").exists()
    assert (frontend_dir / "src/main.ts").exists()
    assert (frontend_dir / "src/app/app.routes.ts").exists()
    assert (frontend_dir / "src/app/core/models/app.models.ts").exists()
    assert (frontend_dir / "src/app/core/services/api.service.ts").exists()
    assert (frontend_dir / "src/app/core/services/auth.service.ts").exists()
    assert (frontend_dir / "src/app/core/interceptors/auth.interceptor.ts").exists()
    assert (frontend_dir / "src/app/features/dashboard.component.ts").exists()
    assert (frontend_dir / "src/app/features/login.component.ts").exists()
    assert (frontend_dir / "src/app/features/tables/customers.table.component.ts").exists()
    assert (frontend_dir / "src/app/features/tables/orders.table.component.ts").exists()
    assert (frontend_dir / "src/app/features/forms/customerform.form.component.ts").exists()

    pkg = json.loads((frontend_dir / "package.json").read_text(encoding="utf-8"))
    assert pkg["name"] == "testangularapp"
    assert "@angular/core" in pkg["dependencies"]
    assert "@angular/forms" in pkg["dependencies"]
    assert "rxjs" in pkg["dependencies"]
    frontend_versions = load_technology_versions()["generated"]["frontend"]
    angular_versions = frontend_versions["angular"]
    assert pkg["dependencies"]["@angular/core"] == angular_versions["core"]
    assert pkg["devDependencies"]["@angular/cli"] == angular_versions["cli"]
    assert pkg["devDependencies"]["typescript"] == angular_versions["typescript"]
    assert all(
        not version.startswith(("^", "~"))
        for section in ("dependencies", "devDependencies")
        for version in pkg[section].values()
    )
    assert pkg["packageManager"] == f"npm@{frontend_versions['npm']['tested']}"

    auth_service = (frontend_dir / "src/app/core/services/auth.service.ts").read_text(encoding="utf-8")
    assert "environment.apiUrl + '/auth'" in auth_service
    assert "response.access_token" in auth_service
    assert "new HttpParams()" in auth_service


def test_angular_generator_accepts_application_ir_and_maps_all_forms(tmp_path):
    app_ir = ApplicationIR(forms=[
        FormIR(name="Customer Form", controls=[
            ControlIR(name="Customer Name", control_type="TextBox", control_source="Name"),
        ]),
        FormIR(name="Customer-Form", controls=[
            ControlIR(name="Customer Name", control_type="TextBox", control_source="Name"),
        ]),
    ])

    frontend_dir = generate_angular_frontend(app_ir, tmp_path, MockConfig())
    mapping = json.loads((frontend_dir / "angular-ui-mapping.json").read_text(encoding="utf-8"))

    assert mapping["source_form_count"] == 2
    assert mapping["generated_component_count"] == 2
    assert (frontend_dir / "src/app/features/forms/customerform.form.component.ts").is_file()
    assert (frontend_dir / "src/app/features/forms/customerform2.form.component.ts").is_file()
    assert len(mapping["forms"]) == 2
    assert all(item["control_mappings"] for item in mapping["forms"])
    assert mapping["forms"][0]["control_mappings"][0]["target_binding"] == "Name"
    assert all(
        (frontend_dir / item["component_path"]).is_file()
        and item["route"].lstrip("/") in (frontend_dir / "src/app/app.routes.ts").read_text(encoding="utf-8")
        for item in mapping["forms"]
    )


def test_angular_generator_does_not_invent_missing_metadata(tmp_path):
    frontend_dir = generate_angular_frontend({}, tmp_path, MockConfig())

    routes = (frontend_dir / "src/app/app.routes.ts").read_text(encoding="utf-8")
    assert "tables/customers" not in routes.lower()
    assert "tables/orders" not in routes.lower()
    assert "tables/products" not in routes.lower()


def test_angular_generator_uses_configured_framework_version(tmp_path):
    frontend_dir = generate_angular_frontend({
        "tables": {},
        "forms": [],
        "reports": [],
    }, tmp_path, MockConfig())

    configured = load_technology_versions()["generated"]["frontend"]["angular"]["core"]
    dashboard = (frontend_dir / "src/app/features/dashboard.component.ts").read_text(encoding="utf-8")
    app_component = (frontend_dir / "src/app/app.component.ts").read_text(encoding="utf-8")

    assert f"Angular {configured}" in dashboard
    assert f"Angular {configured}" in app_component
    assert "Angular 19" not in dashboard
    assert "Angular 19" not in app_component


def test_duplicate_form_controls_are_emitted_once(tmp_path):
    ir_data = {
        "tables": {},
        "forms": [{
            "name": "DuplicateControlForm",
            "controls": [
                {"name": "lblTitle", "control_type": "Label"},
                {"name": "lblTitle", "control_type": "TextBox"},
            ],
        }],
    }
    frontend_dir = generate_angular_frontend(ir_data, tmp_path, MockConfig())
    form_source = (frontend_dir / "src/app/features/forms/duplicatecontrolform.form.component.ts").read_text(encoding="utf-8")

    assert form_source.count("lblTitle:") == 1


def test_people_table_crud_uses_source_columns_and_kebab_api(tmp_path):
    ir_data = {
        "tables": {
            "tblPeople": {"columns": [
                {"name": "PersonID", "type": "Long", "auto_number": True, "primary_key": True},
                {"name": "FirstName", "type": "Text", "required": True, "allow_null": False},
                {"name": "LastName", "type": "Text", "required": True, "allow_null": False},
            ]},
        },
        "forms": [],
        "reports": [],
    }
    frontend_dir = generate_angular_frontend(ir_data, tmp_path, MockConfig())

    people_source = (frontend_dir / "src/app/features/tables/tblpeople.table.component.ts").read_text(encoding="utf-8")
    api_source = (frontend_dir / "src/app/core/services/api.service.ts").read_text(encoding="utf-8")

    assert "PersonID" in people_source
    assert "FirstName" in people_source
    assert "LastName" in people_source
    assert 'createRecord("tblPeople"' in people_source or "createRecord('tblPeople'" in people_source
    assert "toApiResource(tableName)" in api_source


def test_angular_lookup_does_not_generate_fake_options(tmp_path):
    ir_data = {
        "tables": {},
        "forms": [{
            "name": "LookupForm",
            "controls": [{
                "name": "Country",
                "control_type": "ComboBox",
                "row_source": "Countries",
            }],
        }],
    }
    frontend_dir = generate_angular_frontend(ir_data, tmp_path, MockConfig())
    form_source = (frontend_dir / "src/app/features/forms/lookupform.form.component.ts").read_text(encoding="utf-8")

    assert "RowSource: Countries" in form_source
    assert "Option 1" not in form_source
    assert "option2" not in form_source


def test_unbound_empty_form_does_not_invent_fields_or_api_save(tmp_path):
    frontend_dir = generate_angular_frontend({
        "forms": [{"name": "UnboundForm", "controls": []}],
    }, tmp_path, MockConfig())
    form_source = (frontend_dir / "src/app/features/forms/unboundform.form.component.ts").read_text(encoding="utf-8")

    assert "Record Name" not in form_source
    assert "No controls were present in the extracted source metadata." in form_source
    assert "Saving is unavailable because no RecordSource was extracted." in form_source
    assert "createRecord(" not in form_source


def test_form_generator_maps_decorative_and_required_controls_semantically(tmp_path):
    frontend_dir = generate_angular_frontend({
        "forms": [{
            "name": "SemanticForm",
            "record_source": "People",
            "controls": [
                {"name": "lblTitle", "control_type": "Label", "caption": "People"},
                {"name": "divider", "control_type": "Line"},
                {"name": "PersonID", "control_type": "TextBox", "required": True},
                {"name": "Notes", "control_type": "TextBox", "required": False},
                {"name": "Country", "control_type": "ComboBox", "row_source": "Countries"},
                {"name": "Photo", "control_type": "Image"},
            ],
        }],
    }, tmp_path, MockConfig())
    form_source = (
        frontend_dir / "src/app/features/forms/semanticform.form.component.ts"
    ).read_text(encoding="utf-8")

    assert "<p class=\"mb-4 text-sm font-medium text-gray-700\">People</p>" in form_source
    assert '<hr class="mb-4 border-gray-200" />' in form_source
    assert "Photo" not in form_source
    assert "PersonID: ['', Validators.required]" in form_source
    assert "Notes: ['']" in form_source
    assert "lookupCountry: any[] = [];" in form_source
    assert 'this.api.getTableData("Countries")' in form_source or "this.api.getTableData('Countries')" in form_source
    assert "ngOnInit(): void" in form_source
    assert "loadRecord(): void" in form_source


def test_angular_structured_artifacts_generated(tmp_path):
    ir_data = {
        "tables": {"People": {"columns": [{"name": "ID", "type": "Long"}]}},
        "forms": [{"name": "EmployeeForm", "record_source": "People", "controls": [{"name": "EmpName", "control_type": "TextBox"}]}],
        "reports": [{"name": "StaffReport"}]
    }
    frontend_dir = generate_angular_frontend(ir_data, tmp_path, MockConfig())

    expected_artifacts = [
        "angular_application_model.json",
        "form_control_mapping.json",
        "event_mapping.json",
        "record_source_mapping.json",
        "navigation_mapping.json",
        "frontend_business_rules.json",
        "frontend_functional_workflows.json",
        "api_contract.json",
        "angular_migration_traceability.json",
        "angular-ui-mapping.json"
    ]

    for artifact in expected_artifacts:
        artifact_path = frontend_dir / artifact
        assert artifact_path.is_file(), f"Missing required artifact: {artifact}"
        data = json.loads(artifact_path.read_text(encoding="utf-8"))
        assert isinstance(data, dict)
        assert data.get("framework") == "angular" or "application_name" in data or "version" in data or "routes" in data

