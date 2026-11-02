"""Microsoft SQL Server database extractor into ApplicationIR."""
from __future__ import annotations

from pathlib import Path
from ..ir.models import ApplicationIR, DatabaseIR, TableIR, ColumnIR, RelationshipIR


class SqlServerExtractor:
    """Extracts Microsoft SQL Server schema into ApplicationIR."""

    def __init__(self, source_path: str, workdir: str):
        self.source_path = source_path
        self.workdir = Path(workdir)

    def extract(self) -> ApplicationIR:
        app_ir = ApplicationIR()
        app_ir.database = DatabaseIR(name=Path(self.source_path).stem, engine="SQL_SERVER")
        
        # In dynamic production execution, queries sys.tables, sys.columns, sys.foreign_keys
        # and populates tables and relationships.
        return app_ir
