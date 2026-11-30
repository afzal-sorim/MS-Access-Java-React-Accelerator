import argparse
import json
import logging
import sys

from .engine import load_metrics, run_verification

#: exit codes when --ui is given (without --ui the exit code is always 0, as before)
EXIT_OK, EXIT_UI_FAIL, EXIT_UI_NOT_VERIFIED = 0, 1, 2


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run functional verification for a migration output")
    ap.add_argument("job_dir")
    ap.add_argument("--rerun", default=None, help="comma separated statuses to re-execute, e.g. FAIL,BLOCKED")
    ap.add_argument("--json", action="store_true", help="print full metrics JSON")
    ap.add_argument("--ui", action="store_true",
                    help="also run the Selenium UI verification (starts the generated frontend, waits for "
                         "readiness, drives a browser, stops what it started)")
    ui = ap.add_argument_group("UI verification options (only used with --ui; env VERIFY_* also work)")
    ui.add_argument("--frontend-url", default=None, help="use an already running frontend instead of starting one")
    ui.add_argument("--frontend-cmd", default=None,
                    help="override the frontend start command; placeholders {port} {host} {api_url}")
    ui.add_argument("--ready-path", default=None, help="HTTP path that must answer 2xx/3xx before testing")
    ui.add_argument("--ready-timeout", type=float, default=None, help="seconds to wait for started services")
    ui.add_argument("--headed", action="store_true", help="show the browser window")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO)

    ui_options = None
    if a.ui:
        from .ui_verify import UiOptions
        ui_options = UiOptions.from_env(frontend_url=a.frontend_url, frontend_cmd=a.frontend_cmd,
                                        ready_path=a.ready_path, ready_timeout=a.ready_timeout,
                                        headless=False if a.headed else None)
    try:
        run = run_verification(a.job_dir, rerun=a.rerun.split(",") if a.rerun else None,
                               ui=a.ui, ui_options=ui_options)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    m = load_metrics(a.job_dir)
    print(json.dumps(m if a.json else {"run_id": run["run_id"], "summary": run["summary"]}, indent=2, default=str))
    if not a.ui:
        return EXIT_OK
    section = run.get("ui_verification") or {}
    status = section.get("status", "BLOCKED")
    print(f"UI verification: {status}" + (f" - {section.get('reason')}" if section.get("reason") else ""),
          file=sys.stderr)
    print(f"report: {a.job_dir}/migration-report/verification/latest.json (run {run['run_id']})", file=sys.stderr)
    return EXIT_OK if status == "PASS" else EXIT_UI_FAIL if status == "FAIL" else EXIT_UI_NOT_VERIFIED


if __name__ == "__main__":
    sys.exit(main())
