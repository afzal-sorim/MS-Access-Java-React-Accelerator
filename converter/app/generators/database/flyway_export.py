"""Put the migration on the backend classpath so Flyway builds *and fills* the database.

``schema.sql`` (DDL) and ``data.sql`` (real rows extracted from the Access file,
never synthetic) become ``V1__schema.sql`` / ``V2__data.sql`` under
``src/main/resources/db/migration``.  Spring Boot runs Flyway before Hibernate
validation, so one ``mvn spring-boot:run`` against an empty PostgreSQL database
yields a populated schema that matches the generated entities.

Flyway already wraps each migration in a transaction, so explicit
``BEGIN;`` / ``COMMIT;`` lines are removed.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Optional

from . import sql_files

logger = logging.getLogger(__name__)

_TX = re.compile(r"^\s*(BEGIN|COMMIT)\s*;\s*$", re.I | re.M)


def export_flyway(schema_path: Path, extraction_path: Optional[Path], backend_dir: Path,
                  database_dir: Optional[Path] = None) -> dict:
    """Write the Flyway migrations; return a summary (also records row counts)."""
    schema_path = Path(schema_path)
    raw = schema_path.read_text(encoding="utf-8", errors="replace")
    access = sql_files.load_access_table_data(extraction_path) if extraction_path else {}

    ddl = sql_files.generate_schema_sql(raw)
    # sample_rows=0: real Access rows only - a migration must never invent data.
    data = sql_files.generate_data_sql(raw, access, 0)

    target = Path(backend_dir) / "src" / "main" / "resources" / "db" / "migration"
    target.mkdir(parents=True, exist_ok=True)
    (target / "V1__schema.sql").write_text(_TX.sub("", ddl), encoding="utf-8")
    (target / "V2__data.sql").write_text(_TX.sub("", data), encoding="utf-8")
    if database_dir:
        Path(database_dir).mkdir(parents=True, exist_ok=True)
        (Path(database_dir) / "data.sql").write_text(data, encoding="utf-8")

    rows = {name: len(r) for name, r in (access or {}).items()}
    summary = {"migration_dir": str(target), "tables_with_data": sum(1 for n in rows.values() if n),
               "source_rows": sum(rows.values()), "rows_by_table": rows}
    logger.info("Flyway export: %d tables, %d source rows -> %s",
                len(rows), summary["source_rows"], target)
    return summary
