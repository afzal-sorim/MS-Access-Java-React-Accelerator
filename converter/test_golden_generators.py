"""Golden-file regression for parsers + generators (no MS Access required).

The checked-in extraction fixture is the ``vba-heavy`` corpus application, so
its IR is compared against ``corpus/vba-heavy/expected/*.json`` (registered in
``corpus/registry.json``). Generator output shapes are pinned in
``converter/tests/golden/``.

Refresh snapshots after an intentional change with::

    $env:A2J_UPDATE_GOLDEN=1; py -m pytest converter/tests/test_golden_generators.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from converter.app.corpus.runner import CorpusRunner, _diff
from converter.app.ir.builder import build_ir

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).parent / "fixtures" / "access_example_vba" / "extraction.json"
CORPUS_ITEM = ROOT / "corpus" / "vba-heavy"
GOLDEN_DIR = Path(__file__).parent / "golden"
UPDATE = os.environ.get("A2J_UPDATE_GOLDEN") == "1"


def _strip_meta(d: dict) -> dict:
    return {k: v for k, v in d.items() if not k.startswith("_") and k != "application_name"}


def _golden(name: str, observed: dict) -> None:
    path = GOLDEN_DIR / f"{name}.json"
    if UPDATE or not path.exists():
        GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(observed, indent=2, sort_keys=True), encoding="utf-8")
        if not UPDATE:
            pytest.skip(f"golden snapshot created: {path.name}")
    expected = json.loads(path.read_text(encoding="utf-8"))
    diffs = _diff(expected, observed)
    assert not diffs, f"{name} drifted from golden:\n" + "\n".join(f"  {p}: {d}" for p, d in diffs[:20])


@pytest.fixture(scope="module")
def ir():
    return build_ir(FIXTURE)


# ------------------------------------------------------------------ registry wiring


def test_fixture_is_registered_in_corpus():
    reg = json.loads((ROOT / "corpus" / "registry.json").read_text(encoding="utf-8"))
    names = {i["name"]: i for i in reg["items"]}
    assert "vba-heavy" in names
    assert (CORPUS_ITEM / "expected" / "inventory.json").exists()


# ------------------------------------------------------------------ parser (IR) vs corpus golden


def test_ir_inventory_matches_corpus(ir):
    expected = _strip_meta(json.loads((CORPUS_ITEM / "expected" / "inventory.json").read_text(encoding="utf-8")))
    observed = _strip_meta(CorpusRunner._inventory(ir))
    # The checked-in fixture predates form-class-module extraction, so VBA
    # modules are pinned by the full (Access COM) corpus run instead.
    for d in (expected, observed):
        d.pop("vba_modules", None)
        d.get("counts", {}).pop("vba_modules", None)
    diffs = _diff(expected, observed)
    assert not diffs, "\n".join(f"{p}: {d}" for p, d in diffs[:20])


def test_ir_fragments_match_corpus(ir):
    expected = _strip_meta(json.loads((CORPUS_ITEM / "expected" / "ir.json").read_text(encoding="utf-8")))
    observed = CorpusRunner._ir_fragments(ir)
    # Column-level shape for tables is the stable contract.
    diffs = _diff(expected.get("tables", {}), observed["tables"])
    assert not diffs, "\n".join(f"{p}: {d}" for p, d in diffs[:20])


def test_parser_basic_invariants(ir):
    assert ir.tables, "parser produced no tables"
    for t in ir.tables:
        assert t.name and t.columns, f"table {t.name!r} has no columns"
    assert all(q.name for q in ir.queries)


# ------------------------------------------------------------------ generators


def test_postgres_schema_golden(ir):
    from converter.app.generators.database.postgres import generate_schema

    sql = generate_schema(ir)
    assert "CREATE TABLE" in sql.upper()
    _golden("postgres_schema", CorpusRunner._schema(ir))


def test_spring_generator_golden(ir, tmp_path):
    from converter.app.generators.spring import generate_spring_boot

    files = generate_spring_boot(ir, tmp_path / "backend")
    paths = sorted(str(p).replace("\\", "/") for p in files)
    assert any(p.endswith("pom.xml") for p in paths)
    java = [p for p in paths if p.endswith(".java")]
    assert java, "no Java sources generated"
    for p, content in files.items():
        if str(p).endswith(".java"):
            assert content.count("{") == content.count("}"), f"unbalanced braces in {p}"
    _golden(
        "spring_files",
        {
            "java_file_count": len(java),
            "has_pom": True,
            "entities": sorted(Path(p).name for p in java if "/entity/" in p),
        },
    )


def test_react_generator_golden(ir, tmp_path):
    from converter.app.generators.react import generate_react

    files = generate_react(ir, tmp_path / "frontend")
    paths = sorted(str(p).replace("\\", "/") for p in files)
    assert any(p.endswith("package.json") for p in paths)
    pkg = next(c for p, c in files.items() if str(p).replace("\\", "/").endswith("package.json"))
    json.loads(pkg)  # must be valid JSON
    _golden(
        "react_files",
        {"has_package_json": True, "jsx_count_bucket": len([p for p in paths if p.endswith((".jsx", ".tsx"))]) // 10},
    )
