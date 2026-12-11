"""Tests for modernization artifacts generated from the analysed Access file."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from converter.app.generators.modernization import ModernizationGenerator
from converter.app.ir.builder import build_ir
from converter.app.reporting.sql_translate import translate_access_sql

_FIXTURE_PATH = Path(__file__).parent / "fixtures" / "access_example_vba" / "extraction.json"
_FALLBACK_PATH = Path(__file__).parent / "extraction.json"
FIXTURE = _FIXTURE_PATH if _FIXTURE_PATH.exists() else _FALLBACK_PATH


@pytest.fixture(scope="module")
def files():
    from converter.app.generators.spring.generator import SpringBootGenerator
    ir = build_ir(FIXTURE)
    gen = SpringBootGenerator(ir)
    return ModernizationGenerator(ir, gen, base_package=gen.base_package).generate(), ir


def test_dlookup_nz_iif_translate_in_database_mode():
    r = translate_access_sql(
        "SELECT Nz(DLookup('[Rate]','tblRates','[Code]=1'),0) AS r, "
        "IIf([Qty]>5,'big','small') AS s, DCount('*','Orders') AS n FROM Orders",
        known_tables={"Orders", "tblRates"}, database_mode=True)
    assert r.ok, r.blockers
    assert 'COALESCE((SELECT "rate" FROM "tbl_rates" WHERE "code" = 1 LIMIT 1), 0)' in r.sql
    assert "CASE WHEN" in r.sql
    assert '(SELECT COUNT(*) FROM "orders")' in r.sql


def test_dlookup_with_runtime_criteria_is_refused():
    r = translate_access_sql("SELECT DLookup('X','T','ID=' & [Id]) FROM T",
                             known_tables={"T"}, database_mode=True)
    assert not r.ok


def test_vba_confidence_from_ast(files):
    out, ir = files
    vba = json.loads(out["migration/vba-translation-confidence.json"])
    assert vba["total_statements"] > 0
    for mod in vba["modules"]:
        for p in mod["details"]:
            assert 0.0 <= p["confidence"] <= 1.0
            assert p["confidence_level"] in {"HIGH", "MEDIUM", "LOW"}


def test_query_translation_covers_all_queries(files):
    out, ir = files
    q = json.loads(out["migration/query-translation.json"])
    assert len(q) == sum(1 for x in ir.queries if x.sql.strip())
    for item in q:
        assert item["postgresql"] or item["blockers"]


def test_data_migration_artifacts(files):
    out, ir = files
    v1 = out["src/main/resources/db/migration/V1__create_schema.sql"]
    assert v1.count("CREATE TABLE") >= 1
    # Flyway is the single runtime mechanism; Liquibase is only a deprecation pointer.
    assert "DEPRECATED" in out["database/liquibase/README.md"]
    assert "database/liquibase/db.changelog-master.yaml" not in out
    expected = json.loads(out["database/validation/expected-counts.json"])
    assert expected and all("expected_rows" in m for m in expected.values())
    assert "md5(" in out["database/validation/validate_counts.sql"]


def test_reports_mapped_to_jasper(files):
    out, ir = files
    jrxml = [k for k in out if k.endswith(".jrxml")]
    assert len(jrxml) == len(ir.reports)


def test_manual_review_has_effort(files):
    out, _ = files
    review = json.loads(out["migration/manual-review.json"])
    assert review["total_items"] == len(review["items"])
    assert all(i["effort_hours"] >= 0 for i in review["items"])
    assert out["migration/manual-review.csv"].startswith("priority,")


def test_junit_tests_are_balanced(files):
    out, ir = files
    tests = [k for k in out if k.endswith("Test.java")]
    assert tests
    for k in tests:
        assert out[k].count("{") == out[k].count("}")
        assert "@Test" in out[k]
