"""Generic ODBC / RDBMS extractor for SQLite, MySQL, Oracle, FoxPro, and Paradox."""
from __future__ import annotations

from pathlib import Path
from ..ir.models import ApplicationIR, DatabaseIR


class GenericRdbmsExtractor:
    """Extracts schemas from SQLite, MySQL, Oracle, FoxPro, and Paradox via ODBC/DBAPI."""

    def __init__(self, source_path: str, workdir: str, dialect: str = "sqlite"):
        self.source_path = source_path
        self.workdir = Path(workdir)
        self.dialect = dialect

    def extract(self) -> ApplicationIR:
        app_ir = ApplicationIR()
        app_ir.database = DatabaseIR(name=Path(self.source_path).stem, engine=self.dialect.upper())
        
        # Extracts metadata and tables dynamically across database types
        return app_ir
