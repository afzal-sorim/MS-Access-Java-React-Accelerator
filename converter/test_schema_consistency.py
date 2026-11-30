"""Schema/JPA consistency, composite keys and Access-runtime query replacement."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
IR = ROOT / "outputs" / "0962dfa7" / "application_ir.json"

pytestmark = pytest.mark.skipif(not IR.exists(), reason="Sample_MenuSystem IR not present")


@pytest.fixture(scope="module")
def generated(tmp_path_factory, monkeypatch_module=None):
    import os
    os.environ["LLM_PROVIDER"] = "none"
    from converter.app.ir.models import ApplicationIR
    from converter.app.generators.spring.generator import SpringBootGenerator
    ir = ApplicationIR.model_validate_json(IR.read_text(encoding="utf-8"))
    out = tmp_path_factory.mktemp("be")
    gen = SpringBootGenerator(ir, db_schema_name="ghjkl", db_region="tbc")
    files = {str(Path(p).relative_to(out)).replace("\\", "/"): c for p, c in gen.generate(out).items()}
    return ir, gen, files


def _find(files, suffix):
    return next(c for p, c in files.items() if p.endswith(suffix))


def test_flyway_tables_match_entity_tables(generated):
    _, _, files = generated
    ddl = _find(files, "db/migration/V1__create_schema.sql")
    assert 'CREATE SCHEMA IF NOT EXISTS "ghjkl"' in ddl
    ddl_tables = set(re.findall(r'CREATE TABLE IF NOT EXISTS "ghjkl"\."(\w+)"', ddl))
    entity_tables = set()
    for p, c in files.items():
        m = re.search(r'@Table\(name = "(\w+)", schema = "ghjkl"\)', c)
        if m:
            entity_tables.add(m.group(1))
    assert entity_tables and entity_tables == ddl_tables
    assert all(t.endswith("_tbc") for t in ddl_tables)
    assert 'CREATE TABLE IF NOT EXISTS "tbl' not in ddl  # nothing in public


def test_views_are_schema_qualified(generated):
    _, _, files = generated
    v2 = _find(files, "db/migration/V2__views.sql")
    for frm in re.findall(r"FROM\s+(\S+)", v2):
        assert frm.startswith('"ghjkl".'), frm


def test_single_migration_mechanism(generated):
    _, _, files = generated
    yml = _find(files, "application.yml")
    pom = _find(files, "pom.xml")
    assert "flyway:" in yml and "ddl-auto: validate" in yml
    assert "liquibase:\n    enabled: false" in yml
    assert "spring-boot-starter-flyway" in pom and "liquibase" not in pom
    assert not any(p.endswith(".yaml") and "liquibase" in p for p in files)


def test_composite_key_sys_objects(generated):
    _, _, files = generated
    ent = _find(files, "entity/TlkpCSysObjects.java")
    assert "@IdClass(TlkpCSysObjectsId.class)" in ent
    assert ent.count("@Id\n") == 2
    repo = _find(files, "repository/TlkpCSysObjectsRepository.java")
    assert "JpaRepository<TlkpCSysObjects, TlkpCSysObjectsId>" in repo
    ctrl = _find(files, "controller/TlkpCSysObjectsController.java")
    assert '@GetMapping("/{name}/{dB}")' in ctrl and "String id" not in ctrl
    ddl = _find(files, "V1__create_schema.sql")
    assert 'PRIMARY KEY ("name", "db")' in ddl


def test_surrogate_keys_consistent(generated):
    _, _, files = generated
    ddl = _find(files, "V1__create_schema.sql")
    for table, entity in (("tbl_af_user_tbc", "TblAFUser"), ("tbl_alog_calls_tbc", "TblAlogCalls"),
                          ("tbl_clog_reminder_tbc", "TblClogReminder")):
        block = ddl.split(f'"ghjkl"."{table}" (')[1].split(");")[0]
        assert '"generated_id" bigserial PRIMARY KEY' in block
        assert '@Column(name = "generated_id")' in _find(files, f"entity/{entity}.java")


def test_no_wildcard_cors(generated):
    _, _, files = generated
    assert not any('@CrossOrigin(origins = "*")' in c for c in files.values())


def test_all_five_queries_implemented(generated):
    _, gen, files = generated
    assert not any(p.endswith("QueryStubs.java") for p in files)
    q = _find(files, "controller/AccessQueryController.java")
    assert '"/qry-a-menu-items"' in q and '"/qry-a-sys-objects-view"' in q
    assert "ORDER BY" in q
    cat = _find(files, "service/SystemCatalogService.java")
    sql_blocks = "".join(re.findall(r'"""(.*?)"""', cat, re.S))
    assert sql_blocks and "msysobjects" not in sql_blocks.lower()
    assert "pg_catalog.pg_class" in cat and "DELETE FROM" in cat and "INSERT INTO" in cat
    cu = _find(files, "service/CurrentUserService.java")
    assert "tbl_cemployees_tbc" in cu and '\\"login\\" = ?' in cu
    assert "GetCurrentUserName" not in cu.split("*/", 1)[1]
    sec = _find(files, "config/SecurityConfig.java")
    assert '.requestMatchers("/api/admin/**").hasRole("ADMIN")' in sec


def test_java_string_literals_balanced(generated):
    """Cheap syntax guard: every non-text-block line has an even number of unescaped quotes."""
    _, _, files = generated
    for p, c in files.items():
        if not p.endswith(".java"):
            continue
        in_block = False
        for line in c.splitlines():
            if line.count('"""') % 2:
                in_block = not in_block
                continue
            if in_block or line.strip().startswith(("*", "/*", "//")):
                continue
            line = re.sub(r"'(\\.|[^'\\])'", "''", line)  # char literals like '"'
            assert len(re.findall(r'(?<!\\)"', line)) % 2 == 0, f"{p}: {line}"
