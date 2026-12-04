import os
import sys
from pathlib import Path

# Add project root and BRD/BRD to sys.path
root_dir = Path(__file__).resolve().parent.parent
brd_inner = root_dir / "BRD" / "BRD"
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))
if str(brd_inner) not in sys.path:
    sys.path.insert(0, str(brd_inner))

import unittest
from BRD.BRD.services.logic_extractor import extract_all_logic, format_pct, is_system_object
from BRD.BRD.services.static_analyzer import compute_static_metrics
from BRD.BRD.services.template_renderer import render_brd_template


class TestBRDLogicExtraction(unittest.TestCase):

    def setUp(self):
        self.sample_tables = [
            {
                "name": "Customers",
                "columns": [
                    {"name": "CustomerID", "access_type": "Long Integer", "is_pk": True, "pg_type": "BIGSERIAL"},
                    {"name": "CompanyName", "access_type": "Short Text", "size": 100, "required": True, "pg_type": "VARCHAR(100)"},
                    {"name": "CreditLimit", "access_type": "Currency", "validation_rule": "> 0", "pg_type": "NUMERIC(19,4)"},
                ],
                "primary_key": ["CustomerID"],
                "enforced_pk_cols": ["CustomerID"],
                "inferred_pk_cols": [],
                "has_primary_key": True,
                "pk_status": "CustomerID (Enforced)",
            },
            {
                "name": "Orders",
                "columns": [
                    {"name": "OrderID", "access_type": "Long Integer", "is_pk": True, "pg_type": "BIGSERIAL"},
                    {"name": "CustomerID", "access_type": "Long Integer", "is_fk": True, "fk_target": "Customers.CustomerID", "pg_type": "BIGINT"},
                    {"name": "OrderDate", "access_type": "Date/Time", "required": True, "pg_type": "TIMESTAMP"},
                ],
                "primary_key": ["OrderID"],
                "enforced_pk_cols": ["OrderID"],
                "inferred_pk_cols": [],
                "has_primary_key": True,
                "pk_status": "OrderID (Enforced)",
            }
        ]

        self.sample_relationships = [
            {
                "name": "FK_Orders_Customers",
                "parent_table": "Customers",
                "child_table": "Orders",
                "parent_columns": ["CustomerID"],
                "child_columns": ["CustomerID"],
                "enforce_integrity": True,
                "cascade_update": False,
                "cascade_delete": False,
                "one_to_one": False,
            }
        ]

        self.sample_queries = [
            {
                "name": "qryActiveCustomers",
                "sql": "SELECT CustomerID, CompanyName FROM Customers WHERE CreditLimit > 1000",
                "type": "SELECT",
                "tables": ["Customers"],
                "parameters": [],
                "has_aggregates": False,
            },
            {
                "name": "qryUpdateCredit",
                "sql": "UPDATE Customers SET CreditLimit = CreditLimit * 1.1 WHERE CustomerID = [p_id]",
                "type": "UPDATE",
                "tables": ["Customers"],
                "parameters": ["p_id"],
                "has_aggregates": False,
            }
        ]

        self.sample_vba_modules = [
            {
                "name": "modOrderProcessing",
                "module_type": "Standard",
                "source": "Sub ProcessOrder(orderId As Long)\n  If orderId > 0 Then\n    CurrentDb.Execute \"UPDATE Orders SET Status='SHIPPED' WHERE OrderID=\" & orderId\n  End If\nEnd Sub",
                "loc": 15,
                "procedures": [
                    {
                        "name": "ProcessOrder",
                        "kind": "Sub",
                        "params": "orderId As Long",
                        "return_type": "Void",
                        "behavioral_description": "Validates orderId and mutates Order status to SHIPPED.",
                        "signature": "Sub ProcessOrder(orderId As Long)",
                        "body": "If orderId > 0 Then CurrentDb.Execute ... End If",
                    }
                ]
            }
        ]

        self.sample_forms = [
            {
                "name": "CustomerForm",
                "record_source": "Customers",
                "controls_count": 5,
                "controls": [
                    {"name": "txtCompanyName", "control_type": "TextBox", "control_source": "CompanyName"},
                    {"name": "btnSave", "control_type": "CommandButton", "events": {"OnClick": "btnSave_Click"}}
                ],
                "events": {"OnLoad": "Form_Load", "OnClick": "Form_Click"},
                "behavioral_description": "Form view for Customer data entry.",
            }
        ]

        self.sample_reports = [
            {
                "name": "rptCustomerSummary",
                "record_source": "Customers",
                "groups": [{"expression": "Country"}],
                "summary_fields": ["CreditLimit"],
                "controls_count": 8,
                "behavioral_description": "Summary report of customers grouped by country.",
            }
        ]

        self.sample_macros = [
            {
                "name": "mcrOpenOrders",
                "actions": [{"action": "OpenForm", "arguments": {"Form Name": "CustomerForm"}}]
            }
        ]

    def test_format_pct_formulas(self):
        """Test Section 13 percentage calculation and 0-denominator handling."""
        self.assertEqual(format_pct(10, 10), "100%")
        self.assertEqual(format_pct(1, 2), "50%")
        self.assertEqual(format_pct(1, 3), "33.3%")
        self.assertEqual(format_pct(0, 5), "0%")
        self.assertEqual(format_pct(5, 0), "N/A")
        self.assertEqual(format_pct(0, 0), "N/A")

    def test_is_system_object(self):
        """Test system object identification."""
        self.assertTrue(is_system_object("MSysObjects"))
        self.assertTrue(is_system_object("USysRibbons"))
        self.assertTrue(is_system_object("~TMPCLP123"))
        self.assertFalse(is_system_object("Customers"))
        self.assertFalse(is_system_object("Orders"))

    def test_extract_all_logic(self):
        """Test deep extraction of business rules, functional reqs, workflows, RTM, and coverage."""
        result = extract_all_logic(
            tables=self.sample_tables,
            queries=self.sample_queries,
            forms=self.sample_forms,
            reports=self.sample_reports,
            macros=self.sample_macros,
            vba_modules=self.sample_vba_modules,
            relationships=self.sample_relationships,
            runtime_objects=[],
            output_targets=["frontend", "backend", "database"],
        )

        # 1. Business Rules Verification
        brs = result["business_rules"]
        self.assertGreater(len(brs), 0)

        pk_br = next((b for b in brs if "Primary Key" in b["name"]), None)
        self.assertIsNotNone(pk_br)
        self.assertIn("BR-", pk_br["rule_id"])
        self.assertEqual(pk_br["category"], "Referential integrity rules")
        self.assertEqual(pk_br["source_object"], "Customers")

        fk_br = next((b for b in brs if "Referential Integrity" in b["name"]), None)
        self.assertIsNotNone(fk_br)

        vba_br = next((b for b in brs if "modOrderProcessing" in b["source_object"]), None)
        self.assertIsNotNone(vba_br)

        # 2. Functional Requirements Verification
        frs = result["functional_requirements"]
        self.assertGreater(len(frs), 0)

        query_fr = next((f for f in frs if "qryActiveCustomers" in f["feature_name"]), None)
        self.assertIsNotNone(query_fr)
        self.assertIn("FR-", query_fr["req_id"])
        self.assertGreater(len(query_fr["acceptance_criteria"]), 0)

        # 3. Workflows & Mermaid Diagrams
        wfs = result["workflows"]
        self.assertGreater(len(wfs), 0)
        wf = wfs[0]
        self.assertIn("WF-", wf["workflow_id"])
        self.assertIn("graph TD", wf["mermaid_diagram"])

        # 4. Traceability Matrix
        tm = result["traceability_matrix"]
        self.assertGreater(len(tm), 0)
        item = tm[0]
        self.assertIn("REQ-", item["req_id"])
        self.assertIsNotNone(item["target_component"])

        # 5. Programmatic Coverage Metrics (Section 13)
        cov = result["coverage"]
        self.assertEqual(cov["overall_brd_coverage_pct"], "100%")
        self.assertEqual(cov["business_logic_coverage_pct"], "100%")
        self.assertEqual(cov["functional_logic_coverage_pct"], "100%")
        self.assertEqual(cov["vba_logic_coverage_pct"], "100%")
        self.assertEqual(cov["query_logic_coverage_pct"], "100%")

    def test_zero_denominator_coverage_handling(self):
        """Verify N/A output when an object category count is zero."""
        result = extract_all_logic(
            tables=self.sample_tables,
            queries=[],
            forms=[],
            reports=[],
            macros=[],
            vba_modules=[],
            relationships=[],
            runtime_objects=[],
            output_targets=["database"],
        )

        cov = result["coverage"]
        self.assertEqual(cov["vba_logic_coverage_pct"], "N/A")
        self.assertEqual(cov["form_event_coverage_pct"], "N/A")
        self.assertEqual(cov["query_logic_coverage_pct"], "N/A")
        self.assertEqual(cov["macro_logic_coverage_pct"], "N/A")

    def test_brd_template_rendering(self):
        """Verify end-to-end rendering of BRD HTML report with extracted logic and dashboard."""
        facts = {
            "project_name": "TestOrderSystem",
            "source_file": "TestOrderSystem.accdb",
            "source_file_size": 256000,
            "tables": self.sample_tables,
            "system_tables": [],
            "queries": self.sample_queries,
            "forms": self.sample_forms,
            "reports": self.sample_reports,
            "macros": self.sample_macros,
            "vba_modules": self.sample_vba_modules,
            "relationships": self.sample_relationships,
            "runtime_objects": [],
            "output_targets": ["frontend", "backend", "database"],
            "total_loc": 500,
            "feature_flags": {},
        }

        # Run logic extraction
        logic_details = extract_all_logic(
            tables=self.sample_tables,
            queries=self.sample_queries,
            forms=self.sample_forms,
            reports=self.sample_reports,
            macros=self.sample_macros,
            vba_modules=self.sample_vba_modules,
            relationships=self.sample_relationships,
            runtime_objects=[],
            output_targets=["frontend", "backend", "database"],
        )

        facts.update({
            "business_rules": logic_details["business_rules"],
            "functional_requirements": logic_details["functional_requirements"],
            "event_handlers": logic_details["event_handlers"],
            "workflows": logic_details["workflows"],
            "traceability_matrix": logic_details["traceability_matrix"],
            "coverage_metrics": logic_details["coverage"],
        })

        metrics = compute_static_metrics(facts)
        narratives = {
            "executive_summary_overview": "TestOrderSystem is a business ordering solution.",
            "executive_summary_business_need": "Modernizing legacy order data workflows to cloud architecture.",
        }

        html_out = render_brd_template(facts, metrics, narratives)

        # Assertions on HTML output
        self.assertIn("TestOrderSystem", html_out)
        self.assertIn("Overall BRD Logic Coverage", html_out)
        self.assertIn("BR-001", html_out)
        self.assertIn("FR-001", html_out)
        self.assertIn("REQ-001", html_out)
        self.assertIn("graph TD", html_out)
        self.assertIn("Customers", html_out)
        self.assertIn("Orders", html_out)


if __name__ == "__main__":
    unittest.main()
