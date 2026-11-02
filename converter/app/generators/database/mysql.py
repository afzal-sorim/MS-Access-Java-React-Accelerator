"""MySQL Schema Generator - generates MySQL compatible DDL from IR tables."""
from __future__ import annotations

from ...ir.models import ApplicationIR


class MySqlSchemaGenerator:
    """Generates MySQL compatible DDL schema."""

    def __init__(self, app_ir: ApplicationIR):
        self.app_ir = app_ir

    def generate_schema(self) -> str:
        lines = ["-- MySQL Compatible Schema", "SET FOREIGN_KEY_CHECKS = 0;", ""]
        for table in self.app_ir.tables:
            lines.append(f"CREATE TABLE IF NOT EXISTS `{table.name}` (")
            cols = []
            for col in table.columns:
                pk_str = " AUTO_INCREMENT" if col.primary_key and col.type in ("Integer", "Long Integer") else ""
                cols.append(f"  `{col.name}` VARCHAR(255){pk_str}")
            lines.append(",\n".join(cols))
            lines.append(") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;\n")
        lines.append("SET FOREIGN_KEY_CHECKS = 1;")
        return "\n".join(lines)
