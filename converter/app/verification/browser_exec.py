"""Browser (Selenium) verification of a *running* migrated web UI.

Fully dynamic: nothing is specific to an application.  The page is inspected
at runtime; every visible form / input / button / link is discovered from the
DOM, forms are filled with values chosen from each input's own type and
constraints, submitted, and the outcome (navigation, DOM change, JS console
errors, HTTP errors) is recorded.

No admin rights are needed:
* ``selenium`` is a pure-Python package (``pip install --user selenium``).
* Chrome or Edge is located from the usual per-user / system paths or from
  ``VERIFY_BROWSER_PATH``; Chromium-based browsers are driven headless.
* The driver is resolved by Selenium Manager (downloads into the user cache)
  or from ``VERIFY_DRIVER_PATH`` for offline machines.

If Selenium or a browser/driver is unavailable the result is BLOCKED with the
reason - never a simulated PASS.
"""
from __future__ import annotations

import os
import re
import time
import shutil
import uuid
from pathlib import Path
from typing import Any, Optional

from .models import BLOCKED, FAIL, NEEDS_REVIEW, PASS

try:  # pragma: no cover - depends on environment
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import Select
    _IMPORT_ERROR = ""
except Exception as exc:  # noqa: BLE001
    webdriver = None  # type: ignore[assignment]
    By = Select = None  # type: ignore[assignment]
    _IMPORT_ERROR = f"selenium is not installed ({exc}); run: py -m pip install --user selenium"

_CANDIDATES = {
    "chrome": [
        r"%PROGRAMFILES%\Google\Chrome\Application\chrome.exe",
        r"%PROGRAMFILES(X86)%\Google\Chrome\Application\chrome.exe",
        r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
        "google-chrome", "chromium", "chromium-browser", "chrome",
    ],
    "edge": [
        r"%PROGRAMFILES(X86)%\Microsoft\Edge\Application\msedge.exe",
        r"%PROGRAMFILES%\Microsoft\Edge\Application\msedge.exe",
        "microsoft-edge", "msedge",
    ],
}


def find_browser() -> Optional[tuple[str, str]]:
    """Return (kind, path) of an installed Chromium-based browser."""
    override = os.environ.get("VERIFY_BROWSER_PATH")
    if override and Path(override).exists():
        return ("edge" if "msedge" in override.lower() else "chrome", override)
    for kind, paths in _CANDIDATES.items():
        for p in paths:
            p = os.path.expandvars(p)
            if os.path.isabs(p) and Path(p).exists():
                return kind, p
            found = shutil.which(p)
            if found:
                return kind, found
    return None


def make_driver(headless: bool = True):
    """Create a driver or raise RuntimeError with a human-readable reason."""
    if webdriver is None:
        raise RuntimeError(_IMPORT_ERROR)
    browser = find_browser()
    if not browser:
        raise RuntimeError("no Chrome/Edge installation found (set VERIFY_BROWSER_PATH)")
    kind, path = browser
    opts = webdriver.EdgeOptions() if kind == "edge" else webdriver.ChromeOptions()
    opts.binary_location = path
    if headless:
        opts.add_argument("--headless=new")
    for a in ("--disable-gpu", "--no-sandbox", "--window-size=1366,900",
              "--ignore-certificate-errors",
              "--proxy-bypass-list=localhost;127.0.0.1;<-loopback>"):  # corporate PAC must not capture local apps
        opts.add_argument(a)
    opts.set_capability("goog:loggingPrefs", {"browser": "ALL", "performance": "ALL"})
    driver_path = os.environ.get("VERIFY_DRIVER_PATH")
    try:
        if kind == "edge":
            from selenium.webdriver.edge.service import Service
            svc = Service(driver_path) if driver_path else Service()
            return webdriver.Edge(options=opts, service=svc)
        from selenium.webdriver.chrome.service import Service
        svc = Service(driver_path) if driver_path else Service()
        return webdriver.Chrome(options=opts, service=svc)
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"could not start {kind} driver: {str(exc).splitlines()[0]}") from exc


def _value_for(el) -> Optional[str]:
    """Pick a valid value from the input's own attributes (no app knowledge)."""
    t = (el.get_attribute("type") or "text").lower()
    name = (el.get_attribute("name") or el.get_attribute("id") or "").lower()
    maxlen = el.get_attribute("maxlength")
    uniq = uuid.uuid4().hex[:6]
    if t in ("hidden", "submit", "button", "image", "reset", "file"):
        return None
    if t == "email" or "email" in name:
        return f"user{uniq}@example.com"
    if t == "password" or "pass" in name:
        return f"Pw!{uniq}aA1"
    if t == "number" or t == "range":
        lo = el.get_attribute("min")
        return str(int(float(lo))) if lo not in (None, "") else "1"
    if t == "date":
        return "2024-01-15"
    if t == "time":
        return "10:30"
    if t == "datetime-local":
        return "2024-01-15T10:30"
    if t == "url":
        return "https://example.com"
    if t == "tel":
        return "5551234567"
    pattern = el.get_attribute("pattern")
    val = f"test{uniq}"
    if pattern:
        try:
            if not re.fullmatch(pattern, val):
                val = "1" * 5 if re.fullmatch(pattern, "1" * 5) else val
        except re.error:
            pass
    return val[: int(maxlen)] if maxlen and maxlen.isdigit() else val


def _fill_form(form) -> int:
    filled = 0
    for el in form.find_elements(By.CSS_SELECTOR, "input, textarea, select"):
        try:
            if not el.is_displayed() or not el.is_enabled():
                continue
            tag = el.tag_name.lower()
            t = (el.get_attribute("type") or "").lower()
            if tag == "select":
                sel = Select(el)
                opts = [o for o in sel.options if o.get_attribute("value")]
                if opts:
                    sel.select_by_value(opts[0].get_attribute("value"))
                    filled += 1
            elif t in ("checkbox", "radio"):
                if el.get_attribute("required") and not el.is_selected():
                    el.click()
                    filled += 1
            else:
                v = _value_for(el)
                if v is not None:
                    el.clear()
                    el.send_keys(v)
                    filled += 1
        except Exception:  # noqa: BLE001 - element went stale/not interactable
            continue
    return filled


def _console_errors(driver) -> list[str]:
    """SEVERE console entries, minus the browser's own automatic ``/favicon.ico`` probe (an app without a
    favicon is not a functional defect; every other failed resource is still reported)."""
    try:
        msgs = [e["message"] for e in driver.get_log("browser") if e.get("level") == "SEVERE"]
    except Exception:  # noqa: BLE001
        return []
    return [m for m in msgs if "favicon.ico" not in m.lower()]


def drain_api_calls(driver, sink: Optional[list]) -> None:
    """Append the XHR/fetch calls the page made since the last call (real traffic from the browser's own
    network log: method, URL, HTTP status).  A call that never completed is recorded as status 0 / FAIL."""
    if sink is None or driver is None:
        return
    import json
    try:
        entries = driver.get_log("performance")
    except Exception:  # noqa: BLE001
        return
    pending: dict[str, dict[str, Any]] = {}
    for e in entries:
        try:
            m = json.loads(e["message"])["message"]
            p = m["params"]
        except (KeyError, ValueError, TypeError):
            continue
        rid = p.get("requestId")
        if m["method"] == "Network.requestWillBeSent" and p.get("type") in ("XHR", "Fetch"):
            pending[rid] = {"method": p["request"].get("method", "GET"), "url": p["request"].get("url", ""),
                            "status": 0, "error": "no response"}
        elif m["method"] == "Network.responseReceived" and rid in pending:
            st = int(p["response"].get("status", 0))
            pending[rid].update(status=st, error="" if st < 400 else f"HTTP {st}")
        elif m["method"] == "Network.loadingFailed" and rid in pending:
            pending[rid]["error"] = p.get("errorText", "request failed")
    for c in pending.values():
        if c["method"] == "OPTIONS":       # CORS preflight is not an application call
            continue
        c["result"] = PASS if 200 <= c["status"] < 400 else FAIL
        sink.append(c)


_SLUG = re.compile(r"[^A-Za-z0-9]+")


def _slug(text: str, limit: int = 40) -> str:
    return _SLUG.sub("-", text).strip("-").lower()[:limit] or "step"


def _screenshot(driver, directory, index: int, label: str) -> Optional[str]:
    """Save a PNG of the current page; returns its file name inside *directory* (None when disabled or
    when the browser cannot take one - evidence is best effort and never changes a verdict)."""
    if directory is None:
        return None
    try:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        name = f"{index:02d}-{_slug(label)}.png"
        return name if driver.save_screenshot(str(directory / name)) else None
    except Exception:  # noqa: BLE001
        return None


def _first_line(exc: Exception) -> str:
    return (str(exc).splitlines() or [type(exc).__name__])[0]


def verify_ui(base_url: str, *, headless: bool = True, max_links: int = 10,
              screenshot_dir: Optional[Path | str] = None,
              api_calls: Optional[list] = None) -> list[dict[str, Any]]:
    """Return a list of {name, status, detail, screenshot} results for the live UI at base_url.

    With ``screenshot_dir`` a PNG of the page is saved as evidence for every navigation, form submission
    and finding.  File names derive from the step that produced them (so they follow whatever the
    application contains); ``screenshot`` is that file name, or None when none was captured.
    """
    results: list[dict[str, Any]] = []
    driver = None

    def add(name: str, status: str, detail: str = "", shot: bool = False) -> None:
        file = _screenshot(driver, screenshot_dir, len(results) + 1, name) if shot and driver is not None else None
        drain_api_calls(driver, api_calls)
        results.append({"name": name, "status": status, "detail": detail, "screenshot": file})

    try:
        driver = make_driver(headless)
    except RuntimeError as exc:
        add("browser available", BLOCKED, str(exc))
        return results
    try:
        driver.set_page_load_timeout(30)
        driver.get(base_url)
        add("page loads", PASS if driver.title is not None else FAIL, f"title={driver.title!r}", shot=True)
        errs = _console_errors(driver)
        add("no console errors on load", FAIL if errs else PASS, "; ".join(errs[:3]), shot=bool(errs))

        # Same-origin links discovered from the DOM.
        origin = base_url.split("/", 3)[:3]
        origin = "/".join(origin)
        hrefs: list[str] = []
        for a in driver.find_elements(By.CSS_SELECTOR, "a[href]"):
            h = a.get_attribute("href") or ""
            if h.startswith(origin) and "#" not in h and h not in hrefs and h != base_url:
                hrefs.append(h)
        for h in hrefs[:max_links]:
            try:
                driver.get(h)
                body = driver.find_element(By.TAG_NAME, "body").text.lower()
            except Exception as exc:  # noqa: BLE001
                add(f"navigate {h}", FAIL, _first_line(exc), shot=True)
                continue
            bad = any(s in body for s in ("404", "500", "whitelabel error", "internal server error"))
            add(f"navigate {h}", FAIL if bad else PASS, "error page rendered" if bad else "", shot=True)

        # Forms discovered from the DOM.
        driver.get(base_url)
        n_forms = len(driver.find_elements(By.TAG_NAME, "form"))
        if n_forms == 0:
            add("forms", NEEDS_REVIEW, "no <form> elements discovered on the landing page", shot=True)
        for i in range(n_forms):
            driver.get(base_url)
            forms = driver.find_elements(By.TAG_NAME, "form")
            if i >= len(forms):
                break
            form = forms[i]
            filled = _fill_form(form)
            before = driver.current_url
            btns = form.find_elements(By.CSS_SELECTOR, "[type=submit], button:not([type])")
            try:
                if btns:
                    btns[0].click()
                else:
                    form.submit()
            except Exception as exc:  # noqa: BLE001
                add(f"form #{i + 1} submit", FAIL, _first_line(exc), shot=True)
                continue
            try:
                body = driver.find_element(By.TAG_NAME, "body").text.lower()
            except Exception as exc:  # noqa: BLE001 - page replaced mid-navigation; re-read once
                time.sleep(0.5)
                try:
                    body = driver.find_element(By.TAG_NAME, "body").text.lower()
                except Exception as exc2:  # noqa: BLE001
                    add(f"form #{i + 1} fill+submit ({filled} fields)", FAIL, _first_line(exc2), shot=True)
                    continue
            bad = any(s in body for s in ("500", "whitelabel error", "internal server error", "exception"))
            errs = _console_errors(driver)
            status = FAIL if (bad or errs) else PASS
            add(f"form #{i + 1} fill+submit ({filled} fields)", status,
                f"{before} -> {driver.current_url}" + (f"; errors: {errs[:2]}" if errs else ""), shot=True)
    except Exception as exc:  # noqa: BLE001
        add("ui verification", FAIL, _first_line(exc), shot=True)
    finally:
        if driver is not None:
            driver.quit()
    return results
