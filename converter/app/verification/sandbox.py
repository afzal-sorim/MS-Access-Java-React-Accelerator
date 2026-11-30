"""Sandbox runner: start backend + frontend, run functional verification (API + browser + scenarios), save report.

    py -m converter.app.verification.sandbox <job_dir> [--out report.html] [--backend-url URL]
                                              [--frontend-url URL] [--no-require-backend]

Backend: ``--backend-url`` / VERIFY_BACKEND_URL (any running server, e.g. a container or hosted deploy) or,
when a JDK + Maven exist, the generated Spring project is built and started on an isolated test database.
Frontend: started from the generated project's own scripts (or ``--frontend-url``).
Everything started is stopped afterwards.  Exit code: 0 all verified, 1 failures, 2 not fully verified.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

from . import report_html
from .engine import run_verification
from .ui_verify import UiOptions


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("job_dir")
    ap.add_argument("--out", default=None, help="where to copy the standalone HTML report")
    ap.add_argument("--backend-url", default=None)
    ap.add_argument("--frontend-url", default=None)
    ap.add_argument("--no-require-backend", action="store_true", help="verify the UI even without a backend")
    ap.add_argument("--headed", action="store_true")
    a = ap.parse_args(argv)
    if a.backend_url:
        os.environ["VERIFY_BACKEND_URL"] = a.backend_url
    if a.no_require_backend:
        os.environ["VERIFY_UI_REQUIRE_BACKEND"] = "0"
    opts = UiOptions.from_env(frontend_url=a.frontend_url, headless=False if a.headed else None)
    run = run_verification(a.job_dir, ui=True, ui_options=opts)
    html = report_html.render_latest(a.job_dir, Path(a.job_dir).name)
    job = Path(a.job_dir)
    default = job / "migration-report" / "verification" / "sandbox-report.html"
    default.parent.mkdir(parents=True, exist_ok=True)
    default.write_text(html or "", encoding="utf-8")
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(default, a.out)
    ui = run.get("ui_verification") or {}
    status = ui.get("status", "BLOCKED")
    print(f"summary: {run['summary']}")
    print(f"UI verification: {status} - {ui.get('reason', '')}")
    for c in ui.get("checks", []):
        print(f"  [{c['status']}] {c['description']}" + (f" | {c['error']}" if c.get("error") else ""))
    print(f"report: {a.out or default}")
    return 0 if status == "PASS" else 1 if status == "FAIL" else 2


if __name__ == "__main__":
    sys.exit(main())
