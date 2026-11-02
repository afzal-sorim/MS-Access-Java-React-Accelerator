"""Source Factory - dynamically routes extraction to the appropriate database extractor.

Supports: access, sqlserver, oracle, foxpro, sqlite, mysql.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional
from ..ir.models import ApplicationIR


class BaseSourceExtractor:
    """Base interface for all database source extractors."""
    def __init__(self, source_path: str, workdir: str):
        self.source_path = source_path
        self.workdir = workdir

    def extract(self) -> ApplicationIR:
        raise NotImplementedError


class AccessSourceExtractor(BaseSourceExtractor):
    """Extractor wrapper for Microsoft Access databases."""
    def extract(self) -> ApplicationIR:
        from ..access.extractor import run_extraction
        from ..ir.builder import build_ir
        import json
        extraction = run_extraction(self.source_path, self.workdir)
        extraction_path = Path(self.workdir) / "extraction.json"
        extraction_path.write_text(json.dumps(extraction, indent=2, default=str), encoding="utf-8")
        app_ir = build_ir(str(extraction_path))
        return app_ir


class SourceFactory:
    """Factory to instantiate the correct database extractor dynamically."""

    @staticmethod
    def get_extractor(source_type: str, source_path: str, workdir: str) -> BaseSourceExtractor:
        st = source_type.lower().strip()
        if st in ("access", "accdb", "mdb", "accdr"):
            return AccessSourceExtractor(source_path, workdir)
        elif st in ("sqlserver", "mssql"):
            from .sqlserver_extractor import SqlServerExtractor
            return SqlServerExtractor(source_path, workdir)
        elif st in ("oracle", "foxpro", "sqlite", "mysql", "rdbms"):
            from .generic_rdbms_extractor import GenericRdbmsExtractor
            return GenericRdbmsExtractor(source_path, workdir, dialect=st)
        else:
            raise ValueError(f"Unsupported source database type: {source_type}")
