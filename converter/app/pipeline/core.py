"""Pipeline primitives: context, stage protocol and runner."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Optional, Protocol, runtime_checkable

logger = logging.getLogger("converter.pipeline")

ProgressCallback = Callable[[str, float, str], None]  # (stage, percent, message)


class PipelineCancelled(Exception):
    """Raised between stages when the job has been cancelled."""


class StageError(Exception):
    """A stage failed; wraps the original exception with the stage name."""

    def __init__(self, stage: str, cause: BaseException):
        super().__init__(f"Stage '{stage}' failed: {cause}")
        self.stage = stage
        self.cause = cause


@dataclass
class PipelineContext:
    """Everything a stage may read or write. Stages share data via ``artifacts``."""

    job_id: str
    work_dir: Path
    source_path: Optional[Path] = None
    options: dict[str, Any] = field(default_factory=dict)
    artifacts: dict[str, Any] = field(default_factory=dict)
    on_progress: Optional[ProgressCallback] = None
    is_cancelled: Callable[[], bool] = lambda: False

    def report(self, stage: str, percent: float, message: str = "") -> None:
        if self.on_progress:
            try:
                self.on_progress(stage, percent, message)
            except Exception:  # progress must never break a stage
                logger.debug("progress callback failed", exc_info=True)

    def require(self, key: str) -> Any:
        if key not in self.artifacts:
            raise KeyError(f"Missing artifact '{key}' (is the producing stage enabled?)")
        return self.artifacts[key]


@runtime_checkable
class Stage(Protocol):
    """A single, independently testable pipeline step."""

    name: str
    requires: tuple[str, ...]
    provides: tuple[str, ...]

    def run(self, ctx: PipelineContext) -> None: ...


@dataclass
class StageResult:
    name: str
    status: str  # completed | skipped | failed
    seconds: float = 0.0
    error: Optional[str] = None


class Pipeline:
    """Runs stages in order, checking dependencies and cancellation between them."""

    def __init__(self, stages: Iterable[Stage]):
        self.stages: list[Stage] = list(stages)
        names = [s.name for s in self.stages]
        if len(names) != len(set(names)):
            raise ValueError(f"Duplicate stage names: {names}")

    def stage_names(self) -> list[str]:
        return [s.name for s in self.stages]

    def run(
        self,
        ctx: PipelineContext,
        *,
        only: Optional[Iterable[str]] = None,
        skip: Optional[Iterable[str]] = None,
    ) -> list[StageResult]:
        only_set = set(only) if only is not None else None
        skip_set = set(skip or ())
        results: list[StageResult] = []
        total = max(len(self.stages), 1)

        for index, stage in enumerate(self.stages):
            if ctx.is_cancelled():
                raise PipelineCancelled(ctx.job_id)
            if (only_set is not None and stage.name not in only_set) or stage.name in skip_set:
                results.append(StageResult(stage.name, "skipped"))
                continue
            missing = [k for k in stage.requires if k not in ctx.artifacts]
            if missing:
                raise StageError(stage.name, KeyError(f"missing artifacts: {missing}"))

            ctx.report(stage.name, 100.0 * index / total, f"Running {stage.name}")
            started = time.perf_counter()
            try:
                stage.run(ctx)
            except PipelineCancelled:
                raise
            except Exception as exc:
                results.append(StageResult(stage.name, "failed", time.perf_counter() - started, str(exc)))
                raise StageError(stage.name, exc) from exc
            elapsed = time.perf_counter() - started
            logger.info("Job %s: stage %s completed in %.2fs", ctx.job_id, stage.name, elapsed)
            results.append(StageResult(stage.name, "completed", elapsed))

        ctx.report("done", 100.0, "Pipeline complete")
        return results
