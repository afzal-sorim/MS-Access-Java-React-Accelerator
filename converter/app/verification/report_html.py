"""Self-contained HTML verification report for one stored verification run.

Everything shown is read from the stored run (``migration-report/verification``) - the Verified FL/BL
figures, the environment, every functionality and, for the Selenium stage, each browser check with the
screenshot that was captured for it.  Nothing is hard coded: sections appear only when the run holds the
data, all text is HTML-escaped, and screenshots are embedded as ``data:`` URIs so the file can be
downloaded, mailed or archived on its own.
"""
from __future__ import annotations

import base64
import html
from pathlib import Path
from typing import Any, Optional

from .metrics import apply_staleness, compute_metrics
from .store import VerificationStore
from .util import compute_fingerprints

COLORS = {
    "PASS": "#16a34a", "FAIL": "#dc2626", "BLOCKED": "#d97706", "PARTIAL": "#ca8a04",
    "NEEDS_REVIEW": "#2563eb", "SKIPPED": "#6b7280", "NOT_TESTED": "#6b7280", "STALE": "#9333ea",
}
#: a screenshot larger than this is linked by name instead of embedded (keeps the report portable)
MAX_EMBED_BYTES = 3 * 1024 * 1024

_CSS = """
body{font:14px/1.45 system-ui,Segoe UI,Arial,sans-serif;margin:24px;color:#111827}
h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:26px 0 8px;border-bottom:1px solid #e5e7eb;padding-bottom:4px}
.muted{color:#6b7280;font-size:12px}table{border-collapse:collapse;width:100%;font-size:12px}
th,td{border-bottom:1px solid #f3f4f6;padding:4px 6px;text-align:left;vertical-align:top}th{border-color:#e5e7eb}
.cards{display:flex;gap:8px;flex-wrap:wrap}.card{flex:1 1 150px;border:1px solid #e5e7eb;border-radius:8px;padding:8px 12px}
.card b{display:block;font-size:22px}.badge{color:#fff;border-radius:10px;padding:1px 8px;font-size:11px;font-weight:600}
.shot{max-width:320px;max-height:200px;border:1px solid #e5e7eb;border-radius:4px;display:block}
code{background:#f3f4f6;padding:0 3px;border-radius:3px;word-break:break-all}
"""


def _e(v: Any) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def _badge(status: Any) -> str:
    s = str(status or "N/A")
    return f'<span class="badge" style="background:{COLORS.get(s, "#6b7280")}">{_e(s)}</span>'


def _card(label: str, group: Optional[dict]) -> str:
    if not group:
        return ""
    tl = group.get("test_level") or {}
    return (f'<div class="card"><span class="muted">{_e(label)}</span><b>{_e(group.get("display", "N/A"))}</b>'
            f'<span class="muted">{_e(group.get("verified"))}/{_e(group.get("eligible"))} functionalities · '
            f'checks {_e(tl.get("passed", 0))}/{_e(tl.get("applicable", 0))}</span></div>')


def _image(store: VerificationStore, run_id: Optional[str], name: Optional[str]) -> str:
    if not name or not run_id:
        return '<span class="muted">no screenshot</span>'
    path = store.screenshot_path(run_id, name)
    if path is None:
        return f'<span class="muted">screenshot {_e(name)} is no longer stored</span>'
    if path.stat().st_size > MAX_EMBED_BYTES:
        return f'<span class="muted">screenshot {_e(name)} ({path.stat().st_size // 1024} KB) not embedded</span>'
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f'<img class="shot" alt="{_e(name)}" src="data:image/png;base64,{data}">'


def _ui_section(ui: dict[str, Any], store: VerificationStore, fallback_run: str) -> str:
    shot_run = ui.get("run_id") or ui.get("carried_over_from") or fallback_run
    fe, be, infra = ui.get("frontend") or {}, ui.get("backend") or {}, ui.get("infrastructure") or {}
    parts = [f'<h2>UI verification (Selenium) {_badge(ui.get("status"))}</h2>']
    if ui.get("reason"):
        parts.append(f'<p>{_e(ui["reason"])}</p>')
    facts = [("Application URL", ui.get("base_url") or fe.get("url")),
             ("Frontend", " / ".join(str(x) for x in (fe.get("mode"), fe.get("framework")) if x)),
             ("Discovered from", fe.get("discovered_from")),
             ("Backend", " / ".join(str(x) for x in (be.get("mode"), be.get("url")) if x)),
             ("Browser", " ".join(str(x) for x in (infra.get("browser"), infra.get("selenium_version") and
                                                   f"(Selenium {infra['selenium_version']})") if x)),
             ("Duration", ui.get("duration_s") is not None and f'{ui["duration_s"]} s'),
             ("Carried over from run", ui.get("carried_over_from"))]
    rows = "".join(f"<tr><td>{_e(k)}</td><td>{_e(v)}</td></tr>" for k, v in facts if v)
    if rows:
        parts.append(f"<table>{rows}</table>")
    checks = ui.get("checks") or []
    if checks:
        body = "".join(
            f'<tr><td>{_e(c.get("test_id"))}</td><td>{_e(c.get("description"))}</td><td>{_badge(c.get("status"))}</td>'
            f'<td>{_e(c.get("error"))}</td><td>{_image(store, shot_run, c.get("screenshot"))}</td></tr>'
            for c in checks)
        parts.append("<table><tr><th>Check</th><th>Description</th><th>Status</th><th>Detail</th>"
                     f"<th>Screenshot</th></tr>{body}</table>")
    calls = ui.get("api_calls") or []
    if calls:
        s = ui.get("api_summary") or {}
        body = "".join(
            f'<tr><td>{_e(c.get("method"))}</td><td>{_e(c.get("url"))}</td><td>{_e(c.get("status"))}</td>'
            f'<td>{_badge(c.get("result"))}</td><td>{_e(c.get("error"))}</td>'
            f'<td>{_e(c.get("source") or "browser")}</td></tr>' for c in calls)
        parts.append(f'<h3>API calls: {_e(s.get("passed", 0))} succeeded, {_e(s.get("failed", 0))} failed '
                     f'of {_e(s.get("total", len(calls)))}</h3><table><tr><th>Method</th><th>URL</th><th>HTTP</th>'
                     f"<th>Result</th><th>Error</th><th>Made by</th></tr>{body}</table>")
    return "".join(parts)


def render_report(run: dict[str, Any], metrics: dict[str, Any], store: VerificationStore, job_id: str = "") -> str:
    fl, bl, tests = metrics.get("verified_fl"), metrics.get("verified_bl"), metrics.get("tests") or {}
    mods = metrics.get("modules") or {}
    env = run.get("environment") or {}
    tc = env.get("toolchain") or {}
    out = [f"<!doctype html><html><head><meta charset='utf-8'><title>Verification report {_e(job_id or run.get('job_id'))}"
           f"</title><style>{_CSS}</style></head><body>",
           f"<h1>Verification report</h1><div class='muted'>Job {_e(job_id or run.get('job_id'))} · run "
           f"{_e(run.get('run_id'))} · generated {_e(run.get('generated_at'))}</div>",
           "<h2>Verified functional logic</h2><div class='cards'>",
           _card("Overall Verified FL", fl), _card("Verified BL", bl),
           *(_card(f"{m.capitalize()} FL", (mods.get(m) or {}).get("fl")) for m in ("frontend", "backend", "database")),
           "</div>"]
    if tests:
        out.append(f"<p class='muted'>Checks: {_e(tests.get('passed'))} passed · {_e(tests.get('failed'))} failed · "
                   f"{_e(tests.get('blocked'))} blocked · {_e(tests.get('needs_review'))} need review · "
                   f"{_e(tests.get('not_tested'))} not tested · {_e(tests.get('stale'))} stale "
                   f"(of {_e(tests.get('eligible'))} eligible). Only PASS counts as verified.</p>")
    if metrics.get("stale_modules"):
        out.append(f"<p style='color:#9333ea'>Stale - generated code changed since this run: "
                   f"{_e(', '.join(metrics['stale_modules']))}</p>")

    ui = run.get("ui_verification")
    out.append(_ui_section(ui, store, str(run.get("run_id") or "")) if ui else
               "<h2>UI verification (Selenium)</h2><p class='muted'>Not executed in this run "
               "(start verification with the UI option to include it).</p>")

    out.append("<h2>Environment</h2><table>")
    for k, v in (("Toolchain", ", ".join(f"{n}: {'yes' if tc.get(n) else 'missing'}"
                                         for n in ("java", "maven", "node") if n in tc)),
                 ("Database", (env.get("database") or {}).get("dialect") or (env.get("database") or {}).get("blocker")),
                 ("Backend", (env.get("backend") or {}).get("mode") or (env.get("backend") or {}).get("blocker"))):
        if v:
            out.append(f"<tr><td>{_e(k)}</td><td>{_e(v)}</td></tr>")
    out.append("</table>")

    funcs = run.get("functionalities") or []
    if funcs:
        order = {s: i for i, s in enumerate(("FAIL", "BLOCKED", "PARTIAL", "NEEDS_REVIEW", "STALE", "NOT_TESTED", "PASS"))}
        rows = "".join(
            f"<tr><td>{_e(f.get('id'))}</td><td>{_e(f.get('module'))}/{_e(f.get('kind'))}</td>"
            f"<td>{_e(f.get('name'))}</td><td>{_badge(f.get('status'))}</td>"
            f"<td>{_e(f.get('status_reason') or f.get('exclusion_reason'))}</td></tr>"
            for f in sorted(funcs, key=lambda f: order.get(f.get("status"), 9)))
        out.append(f"<h2>Functionalities ({len(funcs)})</h2><table><tr><th>Id</th><th>Module</th><th>Name</th>"
                   f"<th>Status</th><th>Reason</th></tr>{rows}</table>")
    out.append("</body></html>")
    return "".join(out)


def render_latest(job_dir: str | Path, job_id: str = "") -> Optional[str]:
    """HTML for the newest stored run of *job_dir* (None when nothing was ever verified)."""
    store = VerificationStore(job_dir)
    run = store.load_latest()
    if not run:
        return None
    apply_staleness(run, compute_fingerprints(Path(job_dir)))
    return render_report(run, compute_metrics(run), store, job_id)
