"""Terminal view of jobs and LLM usage.

    py -m converter.app.ops_cli jobs            # all jobs + LLM totals
    py -m converter.app.ops_cli job <job_id>    # end-to-end steps + LLM for one job
    py -m converter.app.ops_cli llm [--job ID]  # recent LLM calls
    py -m converter.app.ops_cli watch           # live refresh every 3s

Reads the persisted metrics in storage/metrics (no server needed).
"""
from __future__ import annotations

import argparse
import os
import sys
import time

from converter.app.observability import MetricsStore, print_all_jobs, print_job_summary


def _llm_table(store: MetricsStore, job_id: str | None, limit: int) -> None:
    calls = store.recent_llm_calls(job_id, limit)
    print(f"{'TIME':<9} {'JOB':<9} {'STEP':<22} {'TASK':<24} {'STATUS':<10} {'TOKENS':>7} {'COST $':>9} {'LAT':>6}  ERROR")
    for c in calls:
        print(f"{time.strftime('%H:%M:%S', time.localtime(c['ts'])):<9} {str(c['job_id'])[:8]:<9} "
              f"{str(c.get('step') or '-')[:22]:<22} "
              f"{c['task'][:24]:<24} {c['status']:<10} {c['total_tokens']:>7} {c['cost_usd']:>9.4f} "
              f"{c['latency_s']:>5.1f}s  {(c.get('error') or '')[:60]}")
    if not calls:
        print("No LLM calls recorded yet.")


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(prog="ops_cli", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("jobs")
    pj = sub.add_parser("job"); pj.add_argument("job_id")
    pl = sub.add_parser("llm"); pl.add_argument("--job"); pl.add_argument("--limit", type=int, default=40)
    pw = sub.add_parser("watch"); pw.add_argument("--interval", type=float, default=3.0)
    sub.add_parser("mongo")
    a = ap.parse_args(argv)

    if a.cmd == "mongo":
        import asyncio
        from converter.app.api.auth.mongo_db import check_connection_cli
        return asyncio.run(check_connection_cli())
    elif a.cmd == "job":
        store = MetricsStore()
        j = store.get_job(a.job_id) or next(
            (v for k, v in store.jobs.items() if k.startswith(a.job_id)), None)
        if not j:
            print(f"No metrics for job {a.job_id}")
            return 1
        print_job_summary(j)
        _llm_table(store, j["job_id"], 100)
    elif a.cmd == "llm":
        _llm_table(MetricsStore(), a.job, a.limit)
    elif a.cmd == "watch":
        try:
            while True:
                os.system("cls" if os.name == "nt" else "clear")
                store = MetricsStore()
                print_all_jobs(store)
                print("\nRecent LLM calls:")
                _llm_table(store, None, 10)
                time.sleep(a.interval)
        except KeyboardInterrupt:
            return 0
    else:
        print_all_jobs(MetricsStore(), limit=50)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
