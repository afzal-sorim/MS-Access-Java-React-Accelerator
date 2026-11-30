"""Generator registry: plug in new output generators without touching the runner."""
from __future__ import annotations

from typing import Callable, Iterable, Optional

from .core import Pipeline, Stage
from .stages import (
    DatabaseGeneratorStage,
    ExtractStage,
    GraphStage,
    IRStage,
    ReactGeneratorStage,
    SpringGeneratorStage,
    SupportabilityStage,
    ValidateStage,
)

StageFactory = Callable[[], Stage]

_GENERATORS: dict[str, StageFactory] = {
    "database": DatabaseGeneratorStage,
    "backend": SpringGeneratorStage,
    "frontend": ReactGeneratorStage,
}


def register_generator(name: str, factory: StageFactory, *, replace: bool = False) -> None:
    """Register an output generator (e.g. ``"brd"``, ``"angular"``)."""
    if name in _GENERATORS and not replace:
        raise ValueError(f"Generator '{name}' already registered (use replace=True)")
    _GENERATORS[name] = factory


def get_generator(name: str) -> Stage:
    try:
        return _GENERATORS[name]()
    except KeyError:
        raise KeyError(f"Unknown generator '{name}'. Available: {available_generators()}") from None


def available_generators() -> list[str]:
    return sorted(_GENERATORS)


def build_default_pipeline(
    generators: Optional[Iterable[str]] = None,
    *,
    validate: bool = True,
) -> Pipeline:
    """parse -> IR -> generators -> validation."""
    names = list(generators) if generators is not None else ["database", "backend", "frontend"]
    stages: list[Stage] = [ExtractStage(), IRStage(), GraphStage(), SupportabilityStage()]
    stages += [get_generator(n) for n in names]
    if validate:
        stages.append(ValidateStage())
    return Pipeline(stages)
