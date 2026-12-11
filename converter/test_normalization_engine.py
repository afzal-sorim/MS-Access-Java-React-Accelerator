"""Automated unit tests for the Dynamic Normalization Analyzer and Schema Metrics Engine."""
import pytest

from converter.app.ir.models import ApplicationIR, ColumnIR, IndexIR, RelationshipIR, TableIR
from converter.app.analyzers.normalization import (
    NormalizationAnalyzer,
    NormalizationStatus,
    analyze_app_normalization,
    calculate_schema_migration_metrics,
    generate_normalization_markdown_report,
)


def _build_test_ir():
    return ApplicationIR(
        application_name="TestNormalizationDB",
        tables=[
            # 1. 1NF violation: no PK and repeating columns Phone1, Phone2
            TableIR(
                name="tblCustomers",
                columns=[
                    ColumnIR(name="CustName", access_type="Short Text", size=50),
                    ColumnIR(name="Phone1", access_type="Short Text", size=20),
                    ColumnIR(name="Phone2", access_type="Short Text", size=20),
                ],
            ),
            # 2. 2NF violation: Composite PK (OrderID, LineID) but ItemName depends only on LineID
            TableIR(
                name="tblOrderDetails",
                columns=[
                    ColumnIR(name="OrderID", access_type="Long Integer", primary_key=True),
                    ColumnIR(name="LineID", access_type="Long Integer", primary_key=True),
                    ColumnIR(name="ItemName", access_type="Short Text", size=50),
                    ColumnIR(name="Quantity", access_type="Integer"),
                ],
                indexes=[IndexIR(name="PrimaryKey", columns=["OrderID", "LineID"], primary=True)],
            ),
            # 3. 3NF violation: CustID is PK, DeptID -> DeptName (transitive dependency)
            TableIR(
                name="tblEmployees",
                columns=[
                    ColumnIR(name="EmpID", access_type="Long Integer", primary_key=True, auto_number=True),
                    ColumnIR(name="EmpName", access_type="Short Text", size=50),
                    ColumnIR(name="DeptID", access_type="Long Integer"),
                    ColumnIR(name="DeptName", access_type="Short Text", size=50),
                ],
                indexes=[IndexIR(name="PrimaryKey", columns=["EmpID"], primary=True)],
            ),
            # 4. Clean 3NF table
            TableIR(
                name="tblProducts",
                columns=[
                    ColumnIR(name="ProductID", access_type="Long Integer", primary_key=True, auto_number=True),
                    ColumnIR(name="ProductName", access_type="Short Text", size=100),
                    ColumnIR(name="UnitPrice", access_type="Currency"),
                ],
                indexes=[IndexIR(name="PrimaryKey", columns=["ProductID"], primary=True)],
            ),
        ],
        relationships=[
            RelationshipIR(
                name="EmpDept",
                parent_table="tblEmployees",
                child_table="tblCustomers",
                parent_columns=["EmpID"],
                child_columns=["EmpID"],
            )
        ],
    )


def test_1nf_detection():
    analyzer = NormalizationAnalyzer()
    ir = _build_test_ir()
    tbl = ir.tables[0]  # tblCustomers
    res = analyzer.analyze_table(tbl)
    assert res.nf1_status == NormalizationStatus.FAIL
    assert res.current_normal_form == "UNNORMALIZED"
    rules = [f.violated_rule for f in res.findings]
    assert any("Row Identification" in r for r in rules)
    assert any("Repeating Column Groups" in r for r in rules)


def test_2nf_detection():
    analyzer = NormalizationAnalyzer()
    ir = _build_test_ir()
    tbl = ir.tables[1]  # tblOrderDetails (Composite PK)
    sample_rows = [
        {"OrderID": 1, "LineID": 10, "ItemName": "Widget A", "Quantity": 2},
        {"OrderID": 2, "LineID": 10, "ItemName": "Widget A", "Quantity": 5},
    ]
    res = analyzer.analyze_table(tbl, sample_rows=sample_rows)
    assert res.nf1_status == NormalizationStatus.PASS
    assert res.nf2_status == NormalizationStatus.FAIL
    assert any("2NF" in f.violated_rule for f in res.findings)


def test_3nf_detection():
    analyzer = NormalizationAnalyzer()
    ir = _build_test_ir()
    tbl = ir.tables[2]  # tblEmployees
    sample_rows = [
        {"EmpID": 1, "EmpName": "Alice", "DeptID": 100, "DeptName": "Engineering"},
        {"EmpID": 2, "EmpName": "Bob", "DeptID": 100, "DeptName": "Engineering"},
    ]
    res = analyzer.analyze_table(tbl, sample_rows=sample_rows)
    assert res.nf1_status == NormalizationStatus.PASS
    assert res.nf2_status == NormalizationStatus.PASS
    assert res.nf3_status == NormalizationStatus.FAIL
    assert any("3NF" in f.violated_rule for f in res.findings)


def test_clean_table_normalization():
    analyzer = NormalizationAnalyzer()
    ir = _build_test_ir()
    tbl = ir.tables[3]  # tblProducts
    res = analyzer.analyze_table(tbl)
    assert res.nf1_status == NormalizationStatus.PASS
    assert res.nf2_status == NormalizationStatus.PASS
    assert res.nf3_status == NormalizationStatus.PASS
    assert res.current_normal_form in ("3NF", "BCNF")


def test_dynamic_normalization_scoring():
    ir = _build_test_ir()
    sample_data = {
        "tblEmployees": [
            {"EmpID": 1, "EmpName": "Alice", "DeptID": 100, "DeptName": "Eng"},
            {"EmpID": 2, "EmpName": "Bob", "DeptID": 100, "DeptName": "Eng"},
        ]
    }
    analysis = analyze_app_normalization(ir, sample_data=sample_data)
    summary = analysis["summary"]

    assert summary["tables_analyzed"] == 4
    assert summary["tables_requiring_normalization"] >= 2
    assert 0.0 <= summary["overall_normalization_compliance_pct"] <= 100.0
    assert summary["assessment_coverage_pct"] == 100.0
    assert "numerator" in summary and "denominator" in summary


def test_schema_migration_metrics_calculation():
    ir = _build_test_ir()
    ddl = """
    CREATE TABLE "tblcustomers" ("custname" VARCHAR(50), "phone1" VARCHAR(20), "phone2" VARCHAR(20));
    CREATE TABLE "tblorderdetails" ("orderid" INTEGER, "lineid" INTEGER, "itemname" VARCHAR(50), "quantity" INTEGER);
    CREATE TABLE "tblemployees" ("empid" INTEGER PRIMARY KEY, "empname" VARCHAR(50), "deptid" INTEGER, "deptname" VARCHAR(50));
    CREATE TABLE "tblproducts" ("productid" INTEGER PRIMARY KEY, "productname" VARCHAR(100), "unitprice" NUMERIC(19,4));
    """
    checks = [
        {"table": "tblCustomers", "status": "MATCHED"},
        {"table": "tblOrderDetails", "status": "MATCHED"},
        {"table": "tblEmployees", "status": "EQUIVALENT"},
        {"table": "tblProducts", "status": "MATCHED"},
    ]
    metrics = calculate_schema_migration_metrics(ir, ddl, checks)
    assert metrics["table_coverage_pct"] == 100.0
    assert metrics["table_coverage_counts"]["migrated"] == 4
    assert metrics["schema_fidelity_pct"] == 100.0


def test_normalization_report_generation():
    ir = _build_test_ir()
    analysis = analyze_app_normalization(ir)
    report = generate_normalization_markdown_report(analysis)
    assert "# Database Normalization Analysis Report" in report
    assert "tblCustomers" in report
    assert "tblOrderDetails" in report
