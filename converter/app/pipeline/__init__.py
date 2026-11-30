"""Pluggable conversion pipeline.

    Parse Access  ->  Intermediate Representation  ->  Generators  ->  Validation
    (extract)         (ir, graph, supportability)     (database,       (validate)
                                                       backend,
                                                       frontend, ...)

Each stage is a small object with ``name``, ``requires``, ``provides`` and
``run(ctx)``. Stages communicate only through ``ctx.artifacts`` so any stage
can be unit-tested in isolation, replaced, or skipped. New generators (e.g.
a different UI framework or BRD) are added with :func:`register_generator`.
"""
from .core import (
    Pipeline,
    PipelineCancelled,
    PipelineContext,
    Stage,
    StageError,
    StageResult,
)
from .registry import (
    available_generators,
    build_default_pipeline,
    get_generator,
    register_generator,
)

__all__ = [
    "Pipeline", "PipelineCancelled", "PipelineContext", "Stage", "StageError", "StageResult",
    "available_generators", "build_default_pipeline", "get_generator", "register_generator",
]
