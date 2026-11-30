"""Verification metrics computed ONLY from stored test results.

Formulas (all separate, none derived from another):

* **Verified FL %**        = functionalities whose status is PASS
                             / eligible functionalities           (kind = fl)
* **Verified BL %**        = same, for kind = bl
* **Implementation**       = reported by ``reporting.coverage_engine`` (static); never mixed in here
* **Test execution cov.**  = eligible test cases that actually executed (PASS or FAIL)
                             / all eligible test cases
* **Test pass rate**       = PASS test cases / executed test cases

Functionality status from its test cases (documented weighting: every
functionality counts once, however many test cases it has):

    any STALE            -> STALE   (code changed since the evidence was produced)
    any FAIL             -> FAIL
    all PASS             -> PASS
    some PASS            -> PARTIAL
    any BLOCKED          -> BLOCKED
    any NEEDS_REVIEW     -> NEEDS_REVIEW
    otherwise            -> NOT_TESTED

Failed, blocked, skipped, stale, needs-review and untested items are never
counted as verified.  No eligible functionality => ``None`` / "N/A" (never 100%).
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Optional

from .models import (BLOCKED, FAIL, KINDS, MODULES, NEEDS_REVIEW, NOT_TESTED, PARTIAL, PASS, SKIPPED, STALE)


def aggregate_status(tests: list[dict]) -> tuple[str, str]:
    """(functionality status, reason) from its test-case dicts."""
    if not tests:
        return NOT_TESTED, "no test case could be generated"
    sts = [t["status"] for t in tests]

    def first_reason(*want: str) -> str:
        for t in tests:
            if t["status"] in want and t.get("error"):
                return str(t["error"])
        return ""

    if STALE in sts:
        return STALE, "generated code changed since this test was executed - rerun required"
    if FAIL in sts:
        return FAIL, first_reason(FAIL)
    if all(s == PASS for s in sts):
        return PASS, ""
    if PASS in sts:
        return PARTIAL, first_reason(BLOCKED, NEEDS_REVIEW, NOT_TESTED, SKIPPED)
    if BLOCKED in sts:
        return BLOCKED, first_reason(BLOCKED)
    if NEEDS_REVIEW in sts:
        return NEEDS_REVIEW, first_reason(NEEDS_REVIEW)
    return NOT_TESTED, first_reason(NOT_TESTED, SKIPPED)


def apply_staleness(run: dict[str, Any], current: dict[str, str]) -> dict[str, Any]:
    """Mark executed results STALE when their module's fingerprint changed."""
    stored = run.get("fingerprints", {}) or {}
    stale_modules = [m for m in MODULES if m in stored and current.get(m) is not None and stored[m] != current[m]]
    run["stale_modules"] = stale_modules
    for f in run.get("functionalities", []):
        if f["module"] in stale_modules:
            for t in f.get("tests", []):
                if t["status"] in (PASS, FAIL):
                    t["status_before_stale"] = t["status"]
                    t["status"] = STALE
        f["status"], f["status_reason"] = aggregate_status(f.get("tests", [])) if f.get("tests") else (
            f.get("status", NOT_TESTED), f.get("status_reason", ""))
    ui = run.get("ui_verification")
    if ui and ui.get("status") in (PASS, FAIL, PARTIAL):        # the browser evidence is stale too
        old = ui.get("fingerprints") or {}
        if any(old.get(k) is not None and current.get(k) is not None and old[k] != current[k]
               for k in ("backend", "frontend")):
            ui["status_before_stale"], ui["status"] = ui["status"], STALE
            ui["reason"] = "generated code changed since the UI verification ran - rerun with the UI option"
    return run


def _test_level(funcs: list[dict]) -> dict[str, Any]:
    """Check-level coverage: PASS checks / applicable checks.

    Applicable = checks of eligible functionalities.  SKIPPED checks are
    deliberately not run (not applicable) and are excluded from the denominator;
    BLOCKED / FAIL / NEEDS_REVIEW / NOT_TESTED / STALE stay in it and are never
    counted as passed.  Checks are de-duplicated by test id so a duplicate can
    never inflate the numerator.
    """
    seen: set[str] = set()
    tc: Counter = Counter()
    for f in funcs:
        if not f["eligible"]:
            continue
        for t in f.get("tests", []):
            key = t.get("test_id") or f"{f['id']}#{len(seen)}"
            if key in seen:
                continue
            seen.add(key)
            tc[t["status"]] += 1
    applicable = sum(v for s, v in tc.items() if s != SKIPPED)
    return {
        "applicable": applicable, "passed": tc[PASS], "failed": tc[FAIL], "blocked": tc[BLOCKED],
        "needs_review": tc[NEEDS_REVIEW], "not_tested": tc[NOT_TESTED], "stale": tc[STALE],
        "not_applicable": tc[SKIPPED], "executed": tc[PASS] + tc[FAIL],
        "verified_pct": round(100.0 * tc[PASS] / applicable, 1) if applicable else None,
        "display": f"{round(100.0 * tc[PASS] / applicable, 1)}%" if applicable else "N/A",
    }


def _group(funcs: list[dict]) -> dict[str, Any]:
    elig = [f for f in funcs if f["eligible"]]
    c = Counter(f["status"] for f in elig)
    n = len(elig)
    return {
        "discovered": len(funcs),
        "eligible": n, "verified": c[PASS], "failed": c[FAIL], "partial": c[PARTIAL], "blocked": c[BLOCKED],
        "needs_review": c[NEEDS_REVIEW], "not_tested": c[NOT_TESTED] + c[SKIPPED], "stale": c[STALE],
        "excluded": len(funcs) - n,
        "verified_pct": round(100.0 * c[PASS] / n, 1) if n else None,
        "display": f"{round(100.0 * c[PASS] / n, 1)}%" if n else "N/A",
        # transparent second view: the same functionalities measured per check
        "test_level": _test_level(funcs),
    }


def compute_metrics(run: Optional[dict[str, Any]], implementation: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    if not run:
        return {"available": False,
                "note": "no verification run recorded; every functionality is NOT_TESTED (0% verified)"}
    funcs = run.get("functionalities", [])
    elig_tests = [t for f in funcs if f["eligible"] for t in f.get("tests", [])]
    tc = Counter(t["status"] for t in elig_tests)
    executed = tc[PASS] + tc[FAIL]
    modules = {m: {k: _group([f for f in funcs if f["module"] == m and f["kind"] == k]) for k in KINDS}
               for m in MODULES}
    for m in MODULES:
        modules[m]["all"] = _group([f for f in funcs if f["module"] == m])
    return {
        "available": True,
        "run_id": run.get("run_id"), "job_id": run.get("job_id"), "generated_at": run.get("generated_at"),
        "scope": run.get("scope"), "environment": run.get("environment"),
        "stale_modules": run.get("stale_modules", []),
        "verified_fl": _group([f for f in funcs if f["kind"] == "fl"]),
        "verified_bl": _group([f for f in funcs if f["kind"] == "bl"]),
        "overall": _group(funcs),
        "modules": modules,
        "tests": {
            "eligible": len(elig_tests), "executed": executed, "passed": tc[PASS], "failed": tc[FAIL],
            "blocked": tc[BLOCKED], "skipped": tc[SKIPPED], "needs_review": tc[NEEDS_REVIEW],
            "not_tested": tc[NOT_TESTED], "stale": tc[STALE],
            "execution_coverage_pct": round(100.0 * executed / len(elig_tests), 1) if elig_tests else None,
            "pass_rate_pct": round(100.0 * tc[PASS] / executed, 1) if executed else None,
        },
        "excluded": [{"id": f["id"], "reason": f.get("exclusion_reason", "")} for f in funcs if not f["eligible"]],
        "implementation": implementation,
        # Selenium UI stage: reported next to - never folded into - the Verified FL/BL figures.
        "ui_verification": run.get("ui_verification"),
        "formulas": {
            "verified_fl_pct": "functionalities with status PASS / eligible functionalities (kind=fl)",
            "test_execution_coverage_pct": "eligible test cases executed (PASS or FAIL) / eligible test cases",
            "test_pass_rate_pct": "PASS test cases / executed test cases",
            "test_level_verified_pct": ("PASS checks / applicable checks (SKIPPED = not applicable is "
                                        "excluded; BLOCKED, FAIL, NEEDS_REVIEW, NOT_TESTED stay in the "
                                        "denominator and never count as passed)"),
            "weighting": "each functionality counts once regardless of its number of test cases; "
                         "it is PASS only when all its test cases PASS",
        },
    }


def ref_verification(run: Optional[dict[str, Any]]) -> dict[tuple[str, str], dict[str, bool]]:
    """{(module, kind): {coverage_ref: True/False}} - a ref is verified only if every
    functionality that carries it is PASS (used by the existing coverage engine)."""
    out: dict[tuple[str, str], dict[str, bool]] = {}
    for f in (run or {}).get("functionalities", []):
        if not f["eligible"]:
            continue
        for ref in f.get("coverage_refs", []):
            d = out.setdefault((f["module"], f["kind"]), {})
            d[ref] = d.get(ref, True) and f["status"] == PASS
    return out
