"""Functional UI scenarios: end-to-end checks that need the live frontend *and* the live backend.

Two sources, both executed in the same real browser used by :mod:`browser_exec`:

1. ``<job>/functional-scenarios.json`` (optional, hand written or generated)::

       {"scenarios": [{"name": "add person", "steps": [
           {"open": "/people"},
           {"fill": {"selector": "input[name=name]", "value": "Zed"}},
           {"click": "button[type=submit]"},
           {"expect_text": "Zed"},
           {"expect_url": "/people"},
           {"expect_api": {"path": "/people", "contains": "Zed"}}]}]}

   Steps: ``open`` (path or URL), ``fill``, ``click``, ``wait`` (seconds), ``expect_text``,
   ``expect_url``, ``expect_api`` (GET through the backend; ``contains`` or ``status``).

2. Automatic API<->UI consistency: every GET collection endpoint of the generated Spring backend that
   returns records is read through the API, then the UI pages are searched for a value of the first record.
   A value shown by the UI proves data flows backend -> frontend.  Not shown -> NEEDS_REVIEW (the UI may
   use a route we cannot guess), an unreachable/erroring API -> FAIL.  Never a fake PASS.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Optional

from selenium.webdriver.common.by import By

from . import browser_exec
from .models import BLOCKED, FAIL, NEEDS_REVIEW, PASS

SCENARIO_FILE = "functional-scenarios.json"


def load_scenarios(job: Path) -> list[dict[str, Any]]:
    f = Path(job) / SCENARIO_FILE
    if not f.is_file():
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        return [{"name": SCENARIO_FILE, "steps": None, "invalid": True}]
    return data.get("scenarios", []) if isinstance(data, dict) else []


def _url(base: str, target: str) -> str:
    return target if target.startswith("http") else base.rstrip("/") + "/" + target.lstrip("/")


def _body(driver) -> str:
    return driver.find_element(By.TAG_NAME, "body").text


def _run_step(driver, base: str, step: dict[str, Any], http: Any) -> Optional[str]:
    """Execute one step; return None on success or a failure message."""
    if "open" in step:
        driver.get(_url(base, step["open"]))
    elif "fill" in step:
        f = step["fill"]
        el = driver.find_element(By.CSS_SELECTOR, f["selector"])
        el.clear()
        el.send_keys(str(f.get("value", "")))
    elif "click" in step:
        driver.find_element(By.CSS_SELECTOR, step["click"]).click()
    elif "wait" in step:
        time.sleep(float(step["wait"]))
    elif "expect_text" in step:
        want, deadline = str(step["expect_text"]), time.monotonic() + float(step.get("timeout", 5))
        while want.lower() not in _body(driver).lower():
            if time.monotonic() > deadline:
                return f"text {want!r} not found on {driver.current_url}"
            time.sleep(0.25)
    elif "expect_url" in step:
        if str(step["expect_url"]) not in driver.current_url:
            return f"url {driver.current_url} does not contain {step['expect_url']!r}"
    elif "expect_api" in step:
        if http is None:
            return "BLOCKED: no backend available for expect_api"
        e = step["expect_api"]
        r = http.request("GET", e["path"])
        if "status" in e and r.status != int(e["status"]):
            return f"GET {e['path']} -> {r.status}, expected {e['status']}"
        if "status" not in e and not r.ok:
            return f"GET {e['path']} -> {r.status} {r.error}"
        if "contains" in e and str(e["contains"]).lower() not in r.text.lower():
            return f"GET {e['path']} response lacks {e['contains']!r}"
    else:
        return f"unknown step {sorted(step)}"
    return None


def run_declared(driver, base: str, scenarios: list[dict[str, Any]], http: Any, add) -> None:
    for sc in scenarios:
        name = f"scenario: {sc.get('name', 'unnamed')}"
        if sc.get("invalid") or not isinstance(sc.get("steps"), list):
            add(name, FAIL, f"{SCENARIO_FILE} is not valid", False)
            continue
        problem = None
        for i, step in enumerate(sc["steps"], 1):
            try:
                problem = _run_step(driver, base, step, http)
            except Exception as exc:  # noqa: BLE001
                problem = browser_exec._first_line(exc)
            if problem:
                problem = f"step {i} {list(step)[0]}: {problem}"
                break
        status = PASS if not problem else BLOCKED if problem.split(": ", 1)[-1].startswith("BLOCKED") else FAIL
        add(name, status, problem or f"{len(sc['steps'])} steps", True)


def _first_value(rec: Any) -> Optional[str]:
    if isinstance(rec, dict):
        for v in rec.values():
            if isinstance(v, str) and 2 < len(v) <= 60 and not v.isdigit():
                return v
    return None


def _records(body: Any) -> list[Any]:
    if isinstance(body, list):
        return body
    if isinstance(body, dict):
        for k in ("content", "items", "data", "results", "records", "rows"):
            if isinstance(body.get(k), list):
                return body[k]
    return []


def run_consistency(driver, base: str, job: Path, http: Any, pages: list[str], add,
                    api_calls: Optional[list] = None) -> None:
    if http is None:
        return
    try:
        from .inventory import _spring_routes
        routes = _spring_routes(Path(job) / "backend")
    except Exception:  # noqa: BLE001
        routes = []
    collections = sorted({p for v, p, _ in routes if v == "GET" and "{" not in p})[:15]
    for path in collections:
        name = f"api<->ui: GET {path} data is shown in the UI"
        # routes may or may not include the /api prefix already
        rel = path[len(http.api_prefix):] if http.api_prefix and path.startswith(http.api_prefix + "/") else path
        r = http.request("GET", rel)
        if api_calls is not None:
            api_calls.append({"method": "GET", "url": http.url(rel), "status": r.status,
                              "result": PASS if r.ok else FAIL, "error": r.error or ("" if r.ok else f"HTTP {r.status}"),
                              "source": "verifier"})
        if not r.ok:
            add(name, FAIL, f"API answered {r.status} {r.error}".strip(), False)
            continue
        recs = _records(r.body)
        value = next((v for v in map(_first_value, recs) if v), None)
        if value is None:
            add(name, NEEDS_REVIEW, "API returned no records with a displayable text value (no data to compare)", False)
            continue
        found = False
        for p in pages:
            try:
                driver.get(p)
                time.sleep(0.6)
                if value.lower() in _body(driver).lower():
                    found = True
                    break
            except Exception:  # noqa: BLE001
                continue
        add(name, PASS if found else NEEDS_REVIEW,
            f"value {value!r} " + ("rendered by the UI" if found else f"not found on {len(pages)} UI page(s)"), True)


def run_scenarios(base_url: str, job: Path, http: Any, *, headless: bool = True, max_links: int = 10,
                  screenshot_dir: Optional[Path] = None, start_index: int = 0,
                  api_calls: Optional[list] = None) -> list[dict[str, Any]]:
    """Return browser_exec-style results ({name, status, detail, screenshot})."""
    results: list[dict[str, Any]] = []
    declared = load_scenarios(job)
    driver = None

    def add(name: str, status: str, detail: str = "", shot: bool = False) -> None:
        file = (browser_exec._screenshot(driver, screenshot_dir, start_index + len(results) + 1, name)
                if shot and driver is not None else None)
        browser_exec.drain_api_calls(driver, api_calls)
        results.append({"name": name, "status": status, "detail": detail, "screenshot": file})

    try:
        driver = browser_exec.make_driver(headless)
    except RuntimeError as exc:
        add("scenarios: browser available", BLOCKED, str(exc))
        return results
    try:
        driver.set_page_load_timeout(30)
        driver.get(base_url)
        origin = "/".join(base_url.split("/", 3)[:3])
        pages = [base_url]
        for a in driver.find_elements(By.CSS_SELECTOR, "a[href]"):
            h = a.get_attribute("href") or ""
            if h.startswith(origin) and "#" not in h and h not in pages:
                pages.append(h)
        pages = pages[:max_links + 1]
        run_declared(driver, base_url, declared, http, add)
        run_consistency(driver, base_url, job, http, pages, add, api_calls)
    except Exception as exc:  # noqa: BLE001
        add("functional scenarios", FAIL, browser_exec._first_line(exc), True)
    finally:
        if driver is not None:
            driver.quit()
    return results
