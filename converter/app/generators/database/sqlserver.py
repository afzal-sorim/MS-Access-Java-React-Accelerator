"""SQL Server Schema Generator - generates T-SQL compatible DDL from IR tables."""
from __future__ import annotations

from ...ir.models import ApplicationIR


class SqlServerSchemaGenerator:
    """Generates T-SQL compatible DDL schema for Microsoft SQL Server."""

    def __init__(self, app_ir: ApplicationIR):
        self.app_ir = app_ir

    def generate_schema(self) -> str:
        lines = ["-- Microsoft SQL Server (T-SQL) Schema", ""]
        for table in self.app_ir.tables:
            lines.append(f"CREATE TABLE [{table.name}] (")
            cols = []
            for col in table.columns:
                pk_str = " IDENTITY(1,1)" if col.primary_key else ""
                cols.append(f"  [{col.name}] VARCHAR(MAX){pk_str}")
            lines.append(",\n".join(cols))
            lines.append(");\n")
        return "\n".join(lines)
