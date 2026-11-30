"""Default stage implementations wrapping the existing converter modules.

Heavy imports are done inside ``run`` so each stage can be imported (and
tested with fakes) without pulling in the whole converter.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .core import PipelineContext


def write_files(files: dict[str, str]) -> int:
    for file_path, content in files.items():
        p = Path(file_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return len(files)


# ------------------------------------------------------------- 1. parse

@dataclass
class ExtractStage:
    """Parse the Access database (schema, queries, forms, reports, macros, VBA)."""

    name: str = "extract"
    requires: tuple[str, ...] = ()
    provides: tuple[str, ...] = ("extraction", "extraction_path")

    def run(self, ctx: PipelineContext) -> None:
        extract_dir = ctx.work_dir / ".extract"
        existing = extract_dir / "extraction.json"
        if ctx.options.get("reuse_extraction") and existing.is_file():
            ctx.artifacts["extraction"] = json.loads(existing.read_text(encoding="utf-8"))
        else:
            from converter.app.access.extractor import run_extraction

            if ctx.source_path is None:
                raise ValueError("ExtractStage needs ctx.source_path")
            def _progress(p):
                pct = p.get("percentage", 0) if isinstance(p, dict) else getattr(p, "percentage", 0)
                ctx.report(self.name, float(pct or 0), "extracting")

            ctx.artifacts["extraction"] = run_extraction(
                str(ctx.source_path), str(extract_dir), _progress)
        ctx.artifacts["extraction_path"] = existing


# ------------------------------------------------------------- 2. IR

@dataclass
class IRStage:
    """Normalize extraction into the Intermediate Representation."""

    name: str = "ir"
    requires: tuple[str, ...] = ("extraction_path",)
    provides: tuple[str, ...] = ("ir",)

    def run(self, ctx: PipelineContext) -> None:
        from converter.app.ir.builder import build_ir

        ir = build_ir(ctx.require("extraction_path"))
        ir._raw_data = ctx.artifacts.get("extraction")
        ctx.artifacts["ir"] = ir


@dataclass
class GraphStage:
    name: str = "graph"
    requires: tuple[str, ...] = ("ir",)
    provides: tuple[str, ...] = ("graph",)

    def run(self, ctx: PipelineContext) -> None:
        from converter.app.graph.builder import build_dependency_graph

        ctx.artifacts["graph"] = build_dependency_graph(ctx.require("ir"))


@dataclass
class SupportabilityStage:
    name: str = "supportability"
    requires: tuple[str, ...] = ("ir",)
    provides: tuple[str, ...] = ("supportability",)

    def run(self, ctx: PipelineContext) -> None:
        from converter.app.supportability.engine import analyze_supportability

        ctx.artifacts["supportability"] = analyze_supportability(ctx.require("ir"))


# ------------------------------------------------------------- 3. generators

@dataclass
class DatabaseGeneratorStage:
    name: str = "database"
    requires: tuple[str, ...] = ("ir",)
    provides: tuple[str, ...] = ("schema_path",)

    def run(self, ctx: PipelineContext) -> None:
        from converter.app.generators.database.postgres import generate_schema

        schema_path = ctx.work_dir / "database" / "schema.sql"
        schema_path.parent.mkdir(parents=True, exist_ok=True)
        generate_schema(
            ctx.require("ir"), schema_path,
            schema_name=ctx.options.get("db_schema_name") or None,
            region=ctx.options.get("db_region") or None,
        )
        ctx.artifacts["schema_path"] = schema_path


@dataclass
class SpringGeneratorStage:
    name: str = "backend"
    requires: tuple[str, ...] = ("ir",)
    provides: tuple[str, ...] = ("backend_files",)

    def run(self, ctx: PipelineContext) -> None:
        from converter.app.generators.spring import generate_spring_boot

        files = generate_spring_boot(
            ctx.require("ir"), ctx.work_dir / "backend",
            base_package=ctx.options.get("base_package", "com.generated.app"),
            app_name=ctx.options.get("project_name", "ConvertedApplication"),
            db_schema_name=ctx.options.get("db_schema_name") or None,
            db_region=ctx.options.get("db_region") or None,
        )
        write_files(files)
        ctx.artifacts["backend_files"] = files


@dataclass
class ReactGeneratorStage:
    name: str = "frontend"
    requires: tuple[str, ...] = ("ir",)
    provides: tuple[str, ...] = ("frontend_files",)

    def run(self, ctx: PipelineContext) -> None:
        from converter.app.generators.react import generate_react

        support = ctx.artifacts.get("supportability") or []
        form_conversions = {r.object: r.conversion for r in support if r.category == "FORM"}
        files = generate_react(
            ctx.require("ir"), ctx.work_dir / "frontend",
            form_conversions=form_conversions,
            ui_style=ctx.options.get("ui_style", "classic"),
            ui_reasoning=ctx.options.get("ui_reasoning", "automatic"),
        )
        write_files(files)
        ctx.artifacts["frontend_files"] = files


# ------------------------------------------------------------- 4. validation

@dataclass
class ValidateStage:
    name: str = "validate"
    requires: tuple[str, ...] = ()
    provides: tuple[str, ...] = ("validation",)

    def run(self, ctx: PipelineContext) -> None:
        from converter.app.build.validator import validate_project

        ctx.artifacts["validation"] = validate_project(str(ctx.work_dir))
