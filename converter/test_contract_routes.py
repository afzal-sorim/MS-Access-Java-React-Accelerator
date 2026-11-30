"""Regression tests for frontend<->backend route matching in the contract validator."""
import importlib.util
import unittest
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "app" / "validation" / "contract.py"
_spec = importlib.util.spec_from_file_location("contract_under_test", _SRC)
contract = importlib.util.module_from_spec(_spec)
import sys
sys.modules["contract_under_test"] = contract
_spec.loader.exec_module(contract)

CONTROLLER = '''
@RestController
@RequestMapping("/api/reports")
public class ReportController {
    @GetMapping("/{endpoint}")
    public Object run(@PathVariable String endpoint) { return null; }
    @GetMapping("/{endpoint}/csv")
    public Object csv(@PathVariable String endpoint) { return null; }
}
'''


def _validate(service_js: str):
    files = {
        "backend/ReportController.java": CONTROLLER,
        "frontend/src/services/reportService.js": service_js,
    }
    return contract.ContractValidator(None).validate(files)


class TemplatedRouteMatching(unittest.TestCase):
    def test_literal_report_call_matches_path_variable_route(self):
        r = _validate("import apiClient from './apiClient';\n"
                      "export async function a() { return apiClient.get('/reports/sales-rpt'); }\n")
        self.assertEqual(r.stats["client_calls"], 1)
        self.assertEqual(r.stats["client_calls_verified"], 1)
        self.assertFalse(r.has_errors, r.violations)

    def test_wrong_verb_is_still_an_error(self):
        r = _validate("import apiClient from './apiClient';\n"
                      "export async function a() { return apiClient.post('/reports/sales-rpt', {}); }\n")
        self.assertTrue(r.has_errors)

    def test_unknown_path_is_still_an_error(self):
        r = _validate("import apiClient from './apiClient';\n"
                      "export async function a() { return apiClient.get('/orders/1/lines'); }\n")
        self.assertTrue(r.has_errors)

    def test_export_style_path_is_rejected(self):
        # the old generated /reports/{x}/export URL has no backend route
        r = _validate("import apiClient from './apiClient';\n"
                      "export async function a() { return apiClient.get('/reports/x/export'); }\n")
        self.assertTrue(r.has_errors)


if __name__ == "__main__":
    unittest.main()
