"""Data model for the dynamic functional-verification engine.

Statuses (only genuine ``PASS`` ever counts as verified):

    PASS         executed, expected == actual
    FAIL         executed, expected != actual
    PARTIAL      some required checks passed, others did not
    BLOCKED      execution prevented by environment / dependency / bad data
    SKIPPED      deliberately not executed (reason recorded)
    NOT_TESTED   no execution evidence
    NEEDS_REVIEW expected behaviour cannot be derived reliably -> human review
    STALE        previously executed, but the generated code changed since
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional

PASS, FAIL, PARTIAL = "PASS", "FAIL", "PARTIAL"
BLOCKED, SKIPPED, NOT_TESTED = "BLOCKED", "SKIPPED", "NOT_TESTED"
NEEDS_REVIEW, STALE = "NEEDS_REVIEW", "STALE"

ALL_STATUSES = (PASS, FAIL, PARTIAL, BLOCKED, SKIPPED, NOT_TESTED, NEEDS_REVIEW, STALE)
#: statuses of a test that actually ran and produced an actual result
EXECUTED = (PASS, FAIL)

# Modules (where the functionality lives) and kinds (FL = functional logic,
# BL = business logic / rules).
MODULES = ("database", "backend", "frontend", "integration")
KINDS = ("fl", "bl")


@dataclass
class TestResult:
    """One executed (or not executed) test case, with its evidence."""
    test_id: str
    functionality_id: str
    description: str
    expected: str = ""
    actual: str = ""
    status: str = NOT_TESTED
    framework: str = ""
    timestamp: Optional[str] = None
    duration_ms: Optional[float] = None
    error: Optional[str] = None
    evidence: str = ""              # statements / log excerpt for this test
    log_ref: str = ""               # file holding the full execution log

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Functionality:
    """A discovered, verifiable piece of migrated functionality."""
    id: str
    module: str                     # one of MODULES
    kind: str                       # "fl" | "bl"
    category: str                   # e.g. table-crud, constraint, route, form
    name: str
    source: str = ""                # Access object / VBA procedure it came from
    target: str = ""                # generated object that implements it
    eligible: bool = True
    exclusion_reason: str = ""
    coverage_refs: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    plan: list[dict] = field(default_factory=list)          # generated test specs
    tests: list[TestResult] = field(default_factory=list)
    status: str = NOT_TESTED
    status_reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d
