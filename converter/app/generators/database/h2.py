"""H2 Schema Generator - generates H2 embedded database compatible DDL from IR tables."""
from __future__ import annotations

from ...ir.models import ApplicationIR


class H2SchemaGenerator:
    """Generates H2 embedded database compatible DDL schema for local testing."""

    def __init__(self, app_ir: ApplicationIR):
        self.app_ir = app_ir

    def generate_schema(self) -> str:
        lines = ["-- H2 Embedded Database Schema", ""]
        for table in self.app_ir.tables:
            lines.append(f"CREATE TABLE IF NOT EXISTS {table.name} (")
            cols = []
            for col in table.columns:
                pk_str = " AUTO_INCREMENT" if col.primary_key else ""
                cols.append(f"  {col.name} VARCHAR(255){pk_str}")
            lines.append(",\n".join(cols))
            lines.append(");\n")
        return "\n".join(lines)
