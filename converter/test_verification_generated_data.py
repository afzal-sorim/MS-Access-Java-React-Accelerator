"""Regression tests for generated test data and adapter contracts."""
from __future__ import annotations

from app.verification.adapters import ColumnMeta, PostgresAdapter, T_STR
from app.verification.dbexec import DbExecutor


def _executor() -> DbExecutor:
    ex = DbExecutor.__new__(DbExecutor)
    ex._counter = 0
    ex._idx = lambda: (setattr(ex, "_counter", ex._counter + 1) or ex._counter)  # type: ignore[assignment]
    return ex


def test_generated_strings_stay_distinct_for_short_columns():
    """A UNIQUE varchar(2) must receive distinct values, never truncated repeats."""
    col = ColumnMeta("code", T_STR, "varchar", False, None, max_length=2)
    ex = _executor()
    values = [ex.value(col) for _ in range(300)]
    assert all(len(v) <= 2 for v in values)
    assert len(set(values)) == len(values)


def test_generated_strings_respect_length_and_stay_readable_when_they_fit():
    col = ColumnMeta("name", T_STR, "varchar", False, None, max_length=20)
    ex = _executor()
    assert ex.value(col) == "v1"


def test_connection_info_has_a_single_tuple_contract():
    """The managed backend unpacks (info, reason); a second same-named method once shadowed it."""
    info = PostgresAdapter.connection_info
    assert str(info.__annotations__.get("return", "")).startswith("tuple")
