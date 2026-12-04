import React, { useCallback, useEffect, useRef, useState } from 'react';
import { getOpsSummary, getOpsJobs, getLlmCalls, printOpsToTerminal } from './apiClient';

/**
 * Floating LLM usage widget.
 * - Small badge (bottom-right) with live calls / failures / cost.
 * - Click to open a panel: totals, per-job metrics, recent LLM calls.
 * - Toast pop-ups for every new LLM call (completed / cached / failed).
 */
const POLL_MS = 4000;
const MAX_POLL_MS = 60000;
const STATUS_COLOR = { completed: '#16a34a', cached: '#ca8a04', failed: '#dc2626', running: '#2563eb' };

const fmt$ = (v) => `$${(v || 0).toFixed(4)}`;
const fmtS = (v) => (v == null ? '-' : `${Number(v).toFixed(1)}s`);

export default function LlmUsagePopup({ inline = false }) {
    const [open, setOpen] = useState(false);
    const [tab, setTab] = useState('summary');
    const [summary, setSummary] = useState(null);
    const [jobs, setJobs] = useState([]);
    const [calls, setCalls] = useState([]);
    const [toasts, setToasts] = useState([]);
    const [error, setError] = useState(null);
    const lastTs = useRef(null);
    const pollDelay = useRef(POLL_MS);
    const refreshInFlight = useRef(false);
    const mounted = useRef(false);

    const pushToast = (c) => {
        const id = `${c.ts}-${Math.random()}`;
        setToasts((t) => [...t.slice(-3), { id, ...c }]);
        setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 5000);
    };

    const refresh = useCallback(async () => {
        if (refreshInFlight.current) return;
        refreshInFlight.current = true;
        try {
            const [s, j, c] = await Promise.all([getOpsSummary(), getOpsJobs(20), getLlmCalls(null, 30)]);
            if (!s || typeof s !== 'object' || !Array.isArray(j) || !Array.isArray(c)) {
                throw new Error('Operations API returned an invalid response.');
            }
            if (!mounted.current) return;
            setSummary(s);
            setJobs(j);
            setCalls(c);
            setError(null);
            pollDelay.current = POLL_MS;
            if (c.length) {
                if (lastTs.current !== null) {
                    c.filter((x) => x.ts > lastTs.current).reverse().forEach(pushToast);
                }
                lastTs.current = Math.max(lastTs.current ?? 0, c[0].ts);
            } else if (lastTs.current === null) {
                lastTs.current = 0;
            }
        } catch (e) {
            pollDelay.current = Math.min(pollDelay.current * 2, MAX_POLL_MS);
            if (mounted.current) setError(e.message || 'Unable to load operations metrics.');
        } finally {
            refreshInFlight.current = false;
        }
    }, []);

    useEffect(() => {
        mounted.current = true;
        let timer;
        let stopped = false;
        const poll = async () => {
            await refresh();
            if (!stopped) timer = setTimeout(poll, pollDelay.current);
        };
        poll();
        return () => {
            stopped = true;
            mounted.current = false;
            clearTimeout(timer);
        };
    }, [refresh]);

    const llm = summary?.llm || {};

    const Wrapper = inline ? 'div' : React.Fragment;
    const wrapperProps = inline ? { style: { position: 'relative', display: 'inline-block' } } : {};

    return (
        <Wrapper {...wrapperProps}>
            {/* Toasts */}
            <div style={styles.toastStack}>
                {toasts.map((t) => (
                    <div key={t.id} style={{ ...styles.toast, borderLeftColor: STATUS_COLOR[t.status] || '#64748b' }}>
                        <strong style={{ color: STATUS_COLOR[t.status] }}>LLM {t.status}</strong>
                        <span> · {t.task}</span>
                        {t.step && t.step !== '-' && <span style={styles.small}> · step {t.step}</span>}
                        <div style={styles.small}>
                            {t.total_tokens} tokens · {fmt$(t.cost_usd)} · {fmtS(t.latency_s)}
                            {t.job_id && t.job_id !== '-' ? ` · job ${t.job_id.slice(0, 8)}` : ''}
                        </div>
                        {t.error && <div style={{ ...styles.small, color: '#dc2626' }}>{t.error}</div>}
                    </div>
                ))}
            </div>

            {/* Badge */}
            <button type="button" onClick={() => setOpen((o) => !o)} style={inline ? styles.inlineBadge : styles.badge} title="LLM usage">
                🤖 {llm.calls ?? 0} calls
                <span style={{ color: llm.failed ? '#fca5a5' : '#bbf7d0' }}> · {llm.failed ?? 0} failed</span>
                <span> · {fmt$(llm.cost_usd)}</span>
            </button>

            {/* Panel */}
            {open && (
                <div style={inline ? styles.inlinePanel : styles.panel}>
                    <div style={styles.header}>
                        <strong>LLM usage & jobs</strong>
                        <div>
                            <button type="button" style={styles.linkBtn} onClick={() => printOpsToTerminal()}>Print to terminal</button>
                            <button type="button" style={styles.linkBtn} onClick={refresh}>↻</button>
                            <button type="button" style={styles.linkBtn} onClick={() => setOpen(false)}>✕</button>
                        </div>
                    </div>
                    <div style={styles.tabs}>
                        {['summary', 'jobs', 'calls'].map((k) => (
                            <button key={k} type="button" onClick={() => setTab(k)}
                                style={{ ...styles.tab, ...(tab === k ? styles.tabActive : {}) }}>{k}</button>
                        ))}
                    </div>
                    {error && <div style={{ color: '#dc2626', fontSize: 12 }}>{error}</div>}

                    {tab === 'summary' && summary && (
                        <div style={styles.grid}>
                            <Stat label="LLM calls" value={llm.calls} />
                            <Stat label="Completed" value={llm.completed} color={STATUS_COLOR.completed} />
                            <Stat label="Failed" value={llm.failed} color={STATUS_COLOR.failed} />
                            <Stat label="Cached" value={llm.cached} color={STATUS_COLOR.cached} />
                            <Stat label="Retries" value={llm.retries} />
                            <Stat label="LLM failure rate" value={`${((summary.llm_failure_rate || 0) * 100).toFixed(1)}%`} />
                            <Stat label="Tokens in" value={llm.prompt_tokens} />
                            <Stat label="Tokens out" value={llm.completion_tokens} />
                            <Stat label="Cost" value={fmt$(llm.cost_usd)} />
                            <Stat label="Jobs total" value={summary.jobs_total} />
                            <Stat label="Jobs failed" value={summary.jobs_failed} color={STATUS_COLOR.failed} />
                            <Stat label="Job failure rate" value={`${((summary.failure_rate || 0) * 100).toFixed(1)}%`} />
                            <Stat label="Avg conversion" value={fmtS(summary.avg_conversion_s)} />
                            <Stat label="Running" value={summary.jobs_running} color={STATUS_COLOR.running} />
                        </div>
                    )}

                    {tab === 'jobs' && (
                        <table style={styles.table}>
                            <thead><tr><th>Job</th><th>Status</th><th>Time</th><th>Step</th><th>LLM</th><th>Fail</th><th>Cost</th></tr></thead>
                            <tbody>
                                {jobs.map((j) => (
                                    <tr key={j.job_id} title={(j.steps || []).map((s) => `${s.name}: ${fmtS(s.duration_s)} | LLM ${s.llm?.calls ?? 0} calls, ${s.llm?.failed ?? 0} failed, ${s.llm?.total_tokens ?? 0} tokens, ${fmt$(s.llm?.cost_usd)}`).join('\n')}>
                                        <td>{j.job_id.slice(0, 8)}</td>
                                        <td style={{ color: STATUS_COLOR[j.status] }}>{j.status}</td>
                                        <td>{fmtS(j.duration_s)}</td>
                                        <td>{j.current_step || '-'}</td>
                                        <td>{j.llm?.calls ?? 0}</td>
                                        <td>{j.llm?.failed ?? 0}</td>
                                        <td>{fmt$(j.llm?.cost_usd)}</td>
                                    </tr>
                                ))}
                                {!jobs.length && <tr><td colSpan={7}>No jobs yet</td></tr>}
                            </tbody>
                        </table>
                    )}

                    {tab === 'calls' && (
                        <table style={styles.table}>
                            <thead><tr><th>Time</th><th>Step</th><th>Task</th><th>Status</th><th>Tokens</th><th>Cost</th><th>Latency</th></tr></thead>
                            <tbody>
                                {calls.map((c, i) => (
                                    <tr key={`${c.ts}-${i}`} title={c.error || c.prompt_ref || ''}>
                                        <td>{new Date(c.ts * 1000).toLocaleTimeString()}</td>
                                        <td>{c.step || '-'}</td>
                                        <td>{c.task}</td>
                                        <td style={{ color: STATUS_COLOR[c.status] }}>{c.status}</td>
                                        <td>{c.total_tokens}</td>
                                        <td>{fmt$(c.cost_usd)}</td>
                                        <td>{fmtS(c.latency_s)}</td>
                                    </tr>
                                ))}
                                {!calls.length && <tr><td colSpan={7}>No LLM calls yet</td></tr>}
                            </tbody>
                        </table>
                    )}
                </div>
            )}
        </Wrapper>
    );
}

function Stat({ label, value, color }) {
    return (
        <div style={styles.stat}>
            <div style={styles.small}>{label}</div>
            <div style={{ fontWeight: 700, fontSize: 16, color: color || '#0f172a' }}>{value ?? 0}</div>
        </div>
    );
}

const styles = {
    badge: {
        position: 'fixed', right: 20, bottom: 20, zIndex: 1000, border: 'none', borderRadius: 999,
        padding: '8px 14px', background: '#1e293b', color: '#fff', fontSize: 13, cursor: 'pointer',
        boxShadow: '0 4px 14px rgba(0,0,0,.25)',
    },
    panel: {
        position: 'fixed', right: 20, bottom: 64, zIndex: 1000, width: 460, maxHeight: '65vh', overflow: 'auto',
        background: '#fff', border: '1px solid #e2e8f0', borderRadius: 10, padding: 12,
        boxShadow: '0 10px 30px rgba(0,0,0,.2)', fontSize: 12,
    },
    inlineBadge: {
        display: 'inline-flex', alignItems: 'center', gap: 4, background: '#fff', color: '#3730A3',
        border: '1px solid #C7D2FE', borderRadius: 10, padding: '0.4rem 0.8rem', fontSize: '0.8rem',
        fontWeight: 700, cursor: 'pointer',
    },
    inlinePanel: {
        position: 'absolute', right: 0, top: 'calc(100% + 6px)', zIndex: 1000, width: 460, maxHeight: '65vh',
        overflow: 'auto', background: '#fff', border: '1px solid #e2e8f0', borderRadius: 10, padding: 12,
        boxShadow: '0 10px 30px rgba(0,0,0,.2)', fontSize: 12, textAlign: 'left',
    },
    header: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 },
    linkBtn: { border: 'none', background: 'transparent', color: '#2563eb', cursor: 'pointer', fontSize: 12, marginLeft: 6 },
    tabs: { display: 'flex', gap: 4, marginBottom: 8 },
    tab: { flex: 1, border: '1px solid #e2e8f0', background: '#f8fafc', padding: 4, borderRadius: 6, cursor: 'pointer', textTransform: 'capitalize' },
    tabActive: { background: '#1e293b', color: '#fff' },
    grid: { display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 6 },
    stat: { background: '#f8fafc', borderRadius: 6, padding: 6 },
    small: { fontSize: 11, color: '#64748b' },
    table: { width: '100%', borderCollapse: 'collapse', textAlign: 'left' },
    toastStack: { position: 'fixed', right: 20, top: 80, zIndex: 1001, display: 'flex', flexDirection: 'column', gap: 6 },
    toast: {
        background: '#fff', borderLeft: '4px solid', borderRadius: 6, padding: '6px 10px', minWidth: 240,
        boxShadow: '0 4px 14px rgba(0,0,0,.15)', fontSize: 12,
    },
};
