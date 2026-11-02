"""Target Factory - dynamically routes schema generation to the appropriate database generator.

Supports: postgres, mysql, sqlserver, oracle, h2.
"""
from __future__ import annotations

from typing import Optional
from ...ir.models import ApplicationIR


class BaseTargetGenerator:
    """Base interface for all target database schema generators."""
    def __init__(self, app_ir: ApplicationIR):
        self.app_ir = app_ir

    def generate_schema(self) -> str:
        raise NotImplementedError


class TargetGeneratorFactory:
    """Factory to instantiate the correct database schema generator dynamically."""

    @staticmethod
    def get_generator(target_db: str, app_ir: ApplicationIR) -> BaseTargetGenerator:
        td = target_db.lower().strip()
        if td in ("postgres", "postgresql"):
            from .postgres import PostgresSchemaGenerator
            return PostgresSchemaGenerator(app_ir)
        elif td in ("mysql", "mariadb"):
            from .mysql import MySqlSchemaGenerator
            return MySqlSchemaGenerator(app_ir)
        elif td in ("sqlserver", "mssql"):
            from .sqlserver import SqlServerSchemaGenerator
            return SqlServerSchemaGenerator(app_ir)
        elif td in ("oracle",):
            from .oracle import OracleSchemaGenerator
            return OracleSchemaGenerator(app_ir)
        elif td in ("h2",):
            from .h2 import H2SchemaGenerator
            return H2SchemaGenerator(app_ir)
        else:
            raise ValueError(f"Unsupported target database: {target_db}")
