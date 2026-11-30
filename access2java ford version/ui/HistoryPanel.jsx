import React, { useCallback, useEffect, useRef, useState } from 'react';
import { RefreshCw, RotateCw, Trash2 } from 'lucide-react';
import Modal from './Modal';
import {
    getHistory, regenerateJob, connectProgressWebSocket,
    getAnalysisCache, clearAnalysisCache,
} from './apiClient';

const TERMINAL = new Set(['COMPLETED', 'FAILED', 'CANCELLED', 'READY_TO_GENERATE', 'SUPPORTABILITY_ANALYZED']);
const ACTIVE = { has: (s) => !!s && !TERMINAL.has(s) };

/** Errors may arrive as strings or as {code, message, details} objects. */
const toText = (v) => {
    if (v == null || v === '') return '';
    if (typeof v === 'string') return v;
    if (typeof v === 'object') {
        const msg = toText(v.message) || toText(v.detail) || toText(v.code);
        return msg || JSON.stringify(v);
    }
    return String(v);
};

/** Conversion history with re-run (reuses the stored extraction) and live progress. */
export default function HistoryPanel({ config, onClose }) {
    const [jobs, setJobs] = useState(null);
    const [error, setError] = useState(null);
    const [live, setLive] = useState({}); // jobId -> {percent, message, state}
    const [cache, setCache] = useState(null);
    const sockets = useRef({});

    const load = useCallback(() => {
        getHistory(100).then((d) => setJobs(Array.isArray(d) ? d : (d?.jobs || []))).catch((e) => setError(e.message));
        getAnalysisCache().then(setCache).catch(() => setCache(null));
    }, []);

    const clearCache = async () => {
        if (!window.confirm('Clear all cached analyses? The next run of each application will re-analyse it with MS Access.')) return;
        try {
            await clearAnalysisCache();
            load();
        } catch (e) {
            setError(e.message);
        }
    };

    useEffect(() => {
        load();
        const open = sockets.current;
        return () => Object.values(open).forEach((ws) => ws.close());
    }, [load]);

    const watch = useCallback((jobId) => {
        if (sockets.current[jobId]) return;
        const ws = connectProgressWebSocket(jobId, (msg) => {
            if (!msg || typeof msg !== 'object') return;
            const state = typeof msg.state === 'string' ? msg.state.toUpperCase() : '';
            const pct = Number(msg.percentage);
            const text = [msg.message, msg.step].find((v) => typeof v === 'string' && v);
            setLive((prev) => ({
                ...prev,
                [jobId]: {
                    percent: Number.isFinite(pct) ? pct : (prev[jobId]?.percent ?? 0),
                    message: text || prev[jobId]?.message || '',
                    state: state || prev[jobId]?.state,
                },
            }));
            if (['COMPLETED', 'FAILED', 'CANCELLED'].includes(state)) {
                ws.close();
                delete sockets.current[jobId];
                load();
            }
        });
        sockets.current[jobId] = ws;
    }, [load]);

    // Attach live progress to any job still running.
    useEffect(() => {
        (jobs || []).filter((j) => ACTIVE.has(String(j.state).toUpperCase())).forEach((j) => watch(j.id));
    }, [jobs, watch]);

    const rerun = async (job) => {
        try {
            // Keep the current stack settings but let the backend derive the
            // project name from the job's own source file.
            // eslint-disable-next-line no-unused-vars
            const { project_name, ...cfg } = config || {};
            const created = await regenerateJob(job.id, cfg);
            await load();
            watch(created.id);
        } catch (e) {
            setError(e.message);
        }
    };

    return (
        <Modal
            title="Conversion history"
            subtitle="Re-run reuses the stored Access extraction with the current configuration"
            onClose={onClose}
            width="1100px"
            actions={<>
                {cache && (
                    <span style={{ fontSize: '.75rem', color: '#64748b' }}>
                        Analysis cache: {cache.enabled ? `${(cache.entries || []).length} app(s), ${((cache.total_bytes || 0) / 1048576).toFixed(1)} MB` : 'disabled'}
                    </span>
                )}
                {cache?.entries?.length > 0 && (
                    <button className="wb-btn" onClick={clearCache} title="Force the next run of every application to re-analyse it">
                        <Trash2 size={14} />Clear cache
                    </button>
                )}
                <button className="wb-btn" onClick={load}><RefreshCw size={14} />Refresh</button>
            </>}
        >
            <div style={{ flex: 1, overflow: 'auto' }}>
                {error && <div className="wb-error" style={{ padding: '.75rem 1rem' }}>{toText(error)}</div>}
                {!jobs ? <div className="wb-empty">Loading…</div> : !jobs.length ? <div className="wb-empty">No conversions yet.</div> : (
                    <table className="wb-table">
                        <thead><tr><th>Job</th><th>Project / source</th><th>Started</th><th>Objects</th><th>Status</th><th /></tr></thead>
                        <tbody>
                            {jobs.map((j) => {
                                const l = live[j.id];
                                const state = (l?.state || String(j.state)).toUpperCase();
                                const s = j.statistics || {};
                                return (
                                    <tr key={j.id}>
                                        <td><code>{j.id}</code>{j.rerun_of && <div style={{ fontSize: '.7rem', color: '#64748b' }}>re-run of {j.rerun_of}</div>}
                                            {j.from_cache && <div style={{ fontSize: '.7rem', color: '#047857' }}>⚡ analysis from cache</div>}</td>
                                        <td><strong>{j.project_name}</strong><div style={{ fontSize: '.72rem', color: '#64748b' }}>{j.source_file}</div></td>
                                        <td>{j.created_at ? new Date(j.created_at).toLocaleString() : '—'}</td>
                                        <td style={{ fontSize: '.72rem', color: '#475569' }}>
                                            {s.tables ?? 0} T · {s.queries ?? 0} Q · {s.forms ?? 0} F · {s.reports ?? 0} R · {s.vba_modules ?? 0} VBA
                                        </td>
                                        <td style={{ minWidth: 160 }}>
                                            <span className={`wb-state ${state}`}>{state}</span>
                                            {ACTIVE.has(state) && l && (
                                                <>
                                                    <div className="wb-progress"><div style={{ width: `${Math.min(100, l.percent)}%` }} /></div>
                                                    <div style={{ fontSize: '.68rem', color: '#64748b' }}>{l.message}</div>
                                                </>
                                            )}
                                            {state === 'FAILED' && j.error && <div className="wb-error" title={toText(j.error)} style={{ fontSize: '.68rem', maxWidth: 220, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{toText(j.error)}</div>}
                                        </td>
                                        <td style={{ whiteSpace: 'nowrap', textAlign: 'right' }}>
                                            <button className="wb-btn" disabled={!j.can_rerun || ACTIVE.has(state)} onClick={() => rerun(j)}
                                                title={j.can_rerun ? 'Re-run with current configuration' : 'Source file or extraction no longer available'}>
                                                <RotateCw size={14} />Re-run
                                            </button>
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                )}
            </div>
        </Modal>
    );
}
