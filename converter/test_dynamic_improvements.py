"""Tests for dynamic table discovery, object classification, preview seed data,
and React frontend entry-point reconciliation.
"""
from __future__ import annotations

import copy

from converter.app.access.object_classifier import (
    DB_HIDDEN_OBJECT_FLAG,
    DB_SYSTEM_OBJECT_FLAG,
    MSYS_TYPE_LOCAL_TABLE,
    MSYS_TYPE_MACRO,
    MSYS_TYPE_MODULE,
    classify_access_object,
    is_system_or_temp_table,
    merge_discovered_names,
)
from converter.app.access.extractor import AccessExtractor
from converter.app.analyzers.table_classifier import (
    classify_tables_detailed,
    count_migratable_tables,
    is_excluded_table,
    migration_view,
)
from converter.app.generators.database.preview_seed import generate_preview_seed_data
from converter.app.generators.react.entrypoint_reconciler import reconcile_react_entrypoint
from converter.app.ir.models import ApplicationIR, TableIR, TableRole


def test_system_and_user_table_filtering():
    assert is_system_or_temp_table("MSysObjects")[0] is True
    assert is_system_or_temp_table("~TMPCLP123")[0] is True
    assert is_system_or_temp_table("UserItems", attributes=DB_SYSTEM_OBJECT_FLAG)[0] is True
    assert is_system_or_temp_table("UserItems", attributes=0)[0] is False
    assert is_system_or_temp_table("EmptySchemaTable")[0] is False


def test_system_tables_are_discovered_without_becoming_migration_tables(tmp_path):
    class TableDef:
        def __init__(self, name, attributes=0):
            self.Name = name
            self.Attributes = attributes

    class TableDefs:
        def __init__(self, tables):
            self.tables = tables
            self.Count = len(tables)

        def __call__(self, index):
            return self.tables[index]

    class Database:
        def __init__(self):
            self.TableDefs = TableDefs([
                TableDef("MSysObjects", DB_SYSTEM_OBJECT_FLAG),
                TableDef("USysRibbons"),
                TableDef("~temporary", DB_SYSTEM_OBJECT_FLAG),
            ])

    extractor = AccessExtractor("input.accdb", tmp_path, extract_data=False)
    assert extractor._extract_tables(Database()) == []
    assert [table["name"] for table in extractor.hidden_tables] == ["MSysObjects", "USysRibbons"]
    assert all(table["is_hidden"] for table in extractor.hidden_tables)
    assert [table["name"] for table in extractor.system_tables] == ["MSysObjects", "USysRibbons"]
    assert all(is_excluded_table(table["name"]) for table in extractor.system_tables)


def test_access_hidden_user_tables_are_discovered_separately(tmp_path):
    class TableDef:
        def __init__(self, name, attributes=0):
            self.Name = name
            self.Attributes = attributes
            self.Fields = type("Fields", (), {"Count": 0})()
            self.Indexes = type("Indexes", (), {"Count": 0})()

    class TableDefs:
        def __init__(self, tables):
            self.tables = tables
            self.Count = len(tables)

        def __call__(self, index):
            return self.tables[index]

    class Database:
        def __init__(self):
            self.TableDefs = TableDefs([TableDef("Visible"), TableDef("HiddenOrders", DB_HIDDEN_OBJECT_FLAG)])

    extractor = AccessExtractor("input.accdb", tmp_path, extract_data=False)
    tables = extractor._extract_tables(Database())
    assert [table["name"] for table in tables] == ["Visible"]
    assert [table["name"] for table in extractor.hidden_tables] == ["HiddenOrders"]
    assert extractor.hidden_tables[0]["is_hidden"] is True
    assert extractor.hidden_tables[0]["is_system"] is False


def test_hidden_tables_require_explicit_migration_selection():
    hidden = TableIR(name="MSysObjects", is_hidden=True, is_system=True, role=TableRole.SYSTEM)
    user_hidden = TableIR(name="HiddenOrders", is_hidden=True, role=TableRole.ENTITY)
    app_ir = ApplicationIR(tables=[hidden, user_hidden])

    excluded, _ = classify_tables_detailed(app_ir)
    assert "MSysObjects" in excluded
    assert "HiddenOrders" in excluded
    assert migration_view(app_ir, excluded).tables == []

    selected_exclusions, _ = classify_tables_detailed(
        app_ir,
        include_hidden_tables={"msysobjects", "hiddenorders"},
    )
    migrated = migration_view(app_ir, selected_exclusions)
    assert {table.name for table in migrated.tables} == {"MSysObjects", "HiddenOrders"}
    assert migrated.tables[0].role == TableRole.INTERNAL
    assert count_migratable_tables([
        {"name": "Visible"},
        {"name": "HiddenOrders", "is_hidden": True},
    ]) == 1


def test_merge_discovered_names_deduplicates_case_insensitively():
    merged = merge_discovered_names(
        ["Alpha", "MSysACEs", "~temp", "Beta"],
        ["alpha", "Gamma", "BETA"],
        kind="TABLE",
    )
    assert merged == ["Alpha", "Beta", "Gamma"]


def test_metadata_driven_macro_and_module_classification():
    assert classify_access_object(msys_type=MSYS_TYPE_MACRO)[0] == "MACRO"
    assert classify_access_object(msys_type=MSYS_TYPE_MODULE)[0] == "MODULE"
    assert classify_access_object(msys_type=MSYS_TYPE_LOCAL_TABLE)[0] == "TABLE"
    assert classify_access_object(container_name="Scripts")[0] == "MACRO"
    assert classify_access_object(container_name="Modules")[0] == "MODULE"
    assert classify_access_object(has_macro_xml=True)[0] == "MACRO"
    assert classify_access_object(vbe_component_type=1)[0] == "MODULE"
    assert classify_access_object()[0] == "UNKNOWN"


def test_dynamic_preview_seed_data_and_relationships():
    tables = [
        {
            "name": "ParentEntity",
            "columns": [
                {"name": "id", "type": "autonumber", "is_primary_key": True},
                {"name": "title", "type": "text", "required": True},
                {"name": "active", "type": "boolean"},
            ],
        },
        {
            "name": "ChildEntity",
            "columns": [
                {"name": "id", "type": "integer", "is_primary_key": True},
                {"name": "parent_id", "type": "integer", "required": True},
                {"name": "amount", "type": "currency"},
                {"name": "created_on", "type": "datetime"},
            ],
        },
        {
            "name": "PopulatedEntity",
            "columns": [{"name": "id", "type": "integer"}],
        },
    ]
    existing = {"PopulatedEntity": [{"id": 99}]}
    existing_snapshot = copy.deepcopy(existing)
    rels = [
        {
            "parent_table": "ParentEntity",
            "parent_column": "id",
            "child_table": "ChildEntity",
            "child_column": "parent_id",
        }
    ]

    seeded = generate_preview_seed_data(tables, existing, rels, rows_per_table=3)
    assert existing == existing_snapshot  # original input not mutated
    assert seeded["PopulatedEntity"] == [{"id": 99}]
    assert len(seeded["ParentEntity"]) == 3
    assert len(seeded["ChildEntity"]) == 3

    parent_ids = {r["id"] for r in seeded["ParentEntity"]}
    assert all(r["parent_id"] in parent_ids for r in seeded["ChildEntity"])


def test_reconcile_react_entrypoint_generates_app_and_routes():
    files = {
        "src/pages/DashboardPage.jsx": "export default function DashboardPage() { return <div>Dash</div>; }",
        "src/pages/OrdersPage.jsx": "export default function OrdersPage() { return <div>Orders</div>; }",
    }
    reconciled = reconcile_react_entrypoint(files)
    assert "src/App.jsx" in reconciled
    assert "src/main.jsx" in reconciled
    assert "DashboardPage" in reconciled["src/App.jsx"]
    assert "OrdersPage" in reconciled["src/App.jsx"]
    assert 'path="/"' in reconciled["src/App.jsx"]
    assert 'path="/orders"' in reconciled["src/App.jsx"]
