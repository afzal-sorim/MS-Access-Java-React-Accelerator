import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
    Activity, AlertCircle, ArrowDownUp, CheckCircle2, ChevronDown, ChevronUp,
    Copy, Database, Download, HardDrive, History, LoaderCircle, RefreshCw,
    RotateCw, Search, SearchX, Terminal, Trash2, X,
} from 'lucide-react';
import Modal from './Modal';
import {
    clearAnalysisCache, connectProgressWebSocket, downloadResult, getAnalysisCache,
    getBuildLogs, getHistory, regenerateJob,
} from './apiClient';

const TERMINAL = new Set(['COMPLETED', 'FAILED', 'CANCELLED', 'READY_TO_GENERATE', 'SUPPORTABILITY_ANALYZED']);
const FILTERS = ['ALL', 'ACTIVE', 'COMPLETED', 'FAILED'];
const OBJECT_TYPES = [
    { key: 'tables', label: 'Tables', short: 'T' },
    { key: 'queries', label: 'Queries', short: 'Q' },
    { key: 'forms', label: 'Forms', short: 'F' },
    { key: 'reports', label: 'Reports', short: 'R' },
    { key: 'vba_modules', label: 'VBA modules', short: 'VBA' },
];

const isActive = (state) => Boolean(state) && !TERMINAL.has(state);

const toText = (value) => {
    if (value == null || value === '') return '';
    if (typeof value === 'string') return value;
    if (typeof value === 'object') {
        const message = toText(value.message) || toText(value.detail) || toText(value.code);
        return message || JSON.stringify(value);
    }
    return String(value);
};

const getProjectName = (job) => {
    if (job.project_name) return job.project_name;
    const source = job.source_file || '';
    return source.replace(/\.[^.]+$/, '') || 'Conversion';
};

const getTimestamp = (job) => {
    const timestamp = Date.parse(job.created_at || '');
    return Number.isFinite(timestamp) ? timestamp : 0;
};

const relativeTime = (timestamp) => {
    if (!timestamp) return 'Time unavailable';
    const seconds = Math.round((timestamp - Date.now()) / 1000);
    const magnitude = Math.abs(seconds);
    if (magnitude < 60) return 'Just now';
    if (magnitude < 3600) return `${Math.round(magnitude / 60)} min${magnitude < 120 ? '' : 's'} ago`;
    if (magnitude < 86400) return `${Math.round(magnitude / 3600)} hr${magnitude < 7200 ? '' : 's'} ago`;
    if (magnitude < 172800) return seconds < 0 ? 'Yesterday' : 'Tomorrow';
    return `${Math.round(magnitude / 86400)} days ago`;
};

const statusTone = (state) => {
    if (state === 'COMPLETED') return 'success';
    if (state === 'FAILED' || state === 'CANCELLED') return 'failed';
    if (isActive(state)) return 'active';
    return 'neutral';
};

export default function HistoryPanel({ config, onClose }) {
    const [jobs, setJobs] = useState(null);
    const [error, setError] = useState('');
    const [cacheError, setCacheError] = useState('');
    const [live, setLive] = useState({});
    const [cache, setCache] = useState(null);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState('');
    const [filter, setFilter] = useState('ALL');
    const [sortNewest, setSortNewest] = useState(true);
    const [expandedJobId, setExpandedJobId] = useState(null);
    const [buildLogs, setBuildLogs] = useState({});
    const [logsLoading, setLogsLoading] = useState({});
    const [logsError, setLogsError] = useState({});
    const [notice, setNotice] = useState('');
    const [rerunningId, setRerunningId] = useState(null);
    const sockets = useRef({});
    const loadedLogs = useRef(new Set());

    const load = useCallback(async () => {
        setLoading(true);
        setError('');
        setCacheError('');
        const [historyResult, cacheResult] = await Promise.allSettled([
            getHistory(100),
            getAnalysisCache(),
        ]);

        if (historyResult.status === 'fulfilled') {
            const data = historyResult.value;
            const rows = Array.isArray(data) ? data : data?.jobs;
            if (Array.isArray(rows)) {
                setJobs(rows);
            } else {
                setError('The history response was not in the expected format.');
            }
        } else {
            setError(historyResult.reason?.message || 'Could not load conversion history.');
        }

        if (cacheResult.status === 'fulfilled') {
            setCache(cacheResult.value);
        } else {
            setCache(null);
            setCacheError(cacheResult.reason?.message || 'Analysis cache status is unavailable.');
        }
        setLoading(false);
    }, []);

    useEffect(() => {
        load();
        return () => Object.values(sockets.current).forEach((socket) => socket.close());
    }, [load]);

    const watch = useCallback((jobId) => {
        if (sockets.current[jobId]) return;
        const socket = connectProgressWebSocket(jobId, (message) => {
            if (!message || typeof message !== 'object') return;
            const state = typeof message.state === 'string' ? message.state.toUpperCase() : '';
            const percent = Number(message.percentage);
            const text = [message.message, message.step].find((item) => typeof item === 'string' && item);
            setLive((previous) => ({
                ...previous,
                [jobId]: {
                    percent: Number.isFinite(percent) ? percent : (previous[jobId]?.percent ?? 0),
                    message: text || previous[jobId]?.message || '',
                    state: state || previous[jobId]?.state,
                },
            }));
            if (['COMPLETED', 'FAILED', 'CANCELLED'].includes(state)) {
                socket.close();
                delete sockets.current[jobId];
                load();
            }
        });
        sockets.current[jobId] = socket;
    }, [load]);

    useEffect(() => {
        (jobs || [])
            .filter((job) => isActive(String(job.state || '').toUpperCase()))
            .forEach((job) => watch(job.id));
    }, [jobs, watch]);

    const visibleJobs = useMemo(() => {
        const query = search.trim().toLowerCase();
        return (jobs || [])
            .filter((job) => {
                const state = String(live[job.id]?.state || job.state || '').toUpperCase();
                const searchable = [
                    job.id,
                    getProjectName(job),
                    job.source_file,
                    job.rerun_of ? `re-run of ${job.rerun_of}` : 'original run',
                ].join(' ').toLowerCase();
                if (query && !searchable.includes(query)) return false;
                if (filter === 'ACTIVE') return isActive(state);
                if (filter === 'COMPLETED') return state === 'COMPLETED';
                if (filter === 'FAILED') return state === 'FAILED' || state === 'CANCELLED';
                return true;
            })
            .sort((left, right) => (getTimestamp(left) - getTimestamp(right)) * (sortNewest ? -1 : 1));
    }, [filter, jobs, live, search, sortNewest]);

    const clearCache = async () => {
        if (!window.confirm('Clear all cached analyses? The next run of each application will re-analyse it with MS Access.')) return;
        try {
            const result = await clearAnalysisCache();
            setNotice(`Cleared ${result.removed ?? 0} cached analysis entr${result.removed === 1 ? 'y' : 'ies'}.`);
            await load();
        } catch (requestError) {
            setError(requestError.message || 'Could not clear the analysis cache.');
        }
    };

    const rerun = async (job) => {
        setError('');
        setRerunningId(job.id);
        try {
            const currentConfig = { ...(config || {}) };
            delete currentConfig.project_name;
            const created = await regenerateJob(job.id, currentConfig);
            if (!created?.id) throw new Error('The re-run request did not return a job ID.');
            setNotice(`Started re-run ${created.id.slice(0, 8)} from ${job.id.slice(0, 8)}.`);
            setExpandedJobId(created.id);
            await load();
            watch(created.id);
        } catch (requestError) {
            setError(requestError.message || 'Could not re-run this conversion.');
        } finally {
            setRerunningId(null);
        }
    };

    const toggleLogs = async (jobId) => {
        if (expandedJobId === jobId) {
            setExpandedJobId(null);
            return;
        }
        setExpandedJobId(jobId);
        if (loadedLogs.current.has(jobId)) return;

        setLogsLoading((previous) => ({ ...previous, [jobId]: true }));
        setLogsError((previous) => ({ ...previous, [jobId]: '' }));
        try {
            const logs = await getBuildLogs(jobId);
            if (!Array.isArray(logs)) throw new Error('The build log response was not in the expected format.');
            setBuildLogs((previous) => ({ ...previous, [jobId]: logs }));
            loadedLogs.current.add(jobId);
        } catch (requestError) {
            setLogsError((previous) => ({
                ...previous,
                [jobId]: requestError.message || 'Could not load build logs.',
            }));
        } finally {
            setLogsLoading((previous) => ({ ...previous, [jobId]: false }));
        }
    };

    const copyJobId = async (jobId) => {
        try {
            await navigator.clipboard.writeText(jobId);
            setNotice(`Copied job ID ${jobId}.`);
        } catch {
            setError('Could not copy the job ID. Select and copy it manually.');
        }
    };

    const resetFilters = () => {
        setSearch('');
        setFilter('ALL');
    };

    return (
        <Modal
            title={(
                <span className="history-title">
                    <span className="history-title-icon"><History size={16} /></span>
                    <span>Conversion history</span>
                    <span className="history-count">{jobs ? `${jobs.length} run${jobs.length === 1 ? '' : 's'}` : 'Loading'}</span>
                </span>
            )}
            subtitle="Re-run reuses the stored Access extraction with the current configuration."
            onClose={onClose}
            width="min(1040px, calc(100vw - 24px))"
            className="history-modal"
            actions={(
                <>
                    <span className={`history-cache-pill ${cacheError ? 'is-error' : ''}`}>
                        <HardDrive size={14} />
                        <span>Analysis cache:</span>
                        <strong>
                            {cacheError
                                ? 'unavailable'
                                : cache
                                    ? cache.enabled
                                        ? `${(cache.entries || []).length} app(s) · ${((cache.total_bytes || 0) / 1048576).toFixed(1)} MB`
                                        : 'disabled'
                                    : 'loading'}
                        </strong>
                    </span>
                    {cache?.entries?.length > 0 && (
                        <button className="history-button" onClick={clearCache} title="Clear cached Access analyses">
                            <Trash2 size={14} />Clear cache
                        </button>
                    )}
                    <button className="history-button" onClick={load} disabled={loading} title="Refresh conversion history">
                        <RefreshCw size={14} className={loading ? 'history-spin' : ''} />Refresh
                    </button>
                </>
            )}
        >
            <section className="history-panel">
                <div className="history-toolbar">
                    <label className="history-search">
                        <Search size={15} aria-hidden="true" />
                        <input
                            type="search"
                            value={search}
                            onChange={(event) => setSearch(event.target.value)}
                            placeholder="Search by job ID or project…"
                            aria-label="Search conversion history"
                        />
                        {search && (
                            <button type="button" onClick={() => setSearch('')} aria-label="Clear search">
                                <X size={14} />
                            </button>
                        )}
                    </label>
                    <div className="history-controls">
                        <div className="history-filters" role="group" aria-label="Filter runs by status">
                            {FILTERS.map((item) => (
                                <button
                                    key={item}
                                    type="button"
                                    className={filter === item ? 'is-active' : ''}
                                    onClick={() => setFilter(item)}
                                    aria-pressed={filter === item}
                                >
                                    {item[0] + item.slice(1).toLowerCase()}
                                </button>
                            ))}
                        </div>
                        <button className="history-sort" onClick={() => setSortNewest((value) => !value)} title="Toggle chronological sort">
                            <ArrowDownUp size={13} />{sortNewest ? 'Newest' : 'Oldest'}
                        </button>
                    </div>
                </div>

                {error && <div className="history-error" role="alert">{toText(error)}</div>}
                {cacheError && <div className="history-warning" role="status">{toText(cacheError)}</div>}

                <div className="history-table-scroll">
                    {jobs === null ? (
                        <div className="history-empty"><LoaderCircle size={20} className="history-spin" />Loading conversions…</div>
                    ) : visibleJobs.length === 0 ? (
                        <div className="history-empty">
                            <SearchX size={22} />
                            <strong>{jobs.length ? 'No matching conversion runs' : 'No conversions yet'}</strong>
                            <span>{jobs.length ? 'Try another search or clear the status filter.' : 'Your completed and in-progress runs will appear here.'}</span>
                            {jobs.length > 0 && <button className="history-reset" onClick={resetFilters}>Reset filters</button>}
                        </div>
                    ) : (
                        <table className="history-table">
                            <thead>
                                <tr>
                                    <th>Job</th>
                                    <th>Project / source</th>
                                    <th>Started</th>
                                    <th>Objects</th>
                                    <th>Status</th>
                                    <th className="history-actions-heading">Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {visibleJobs.map((job) => {
                                    const jobId = String(job.id);
                                    const progress = live[jobId];
                                    const state = String(progress?.state || job.state || 'UNKNOWN').toUpperCase();
                                    const tone = statusTone(state);
                                    const statistics = job.statistics || {};
                                    const expanded = expandedJobId === jobId;
                                    const timestamp = getTimestamp(job);
                                    const lineage = job.rerun_of
                                        ? `re-run of ${String(job.rerun_of).slice(0, 8)}`
                                        : 'Original run';

                                    return (
                                        <React.Fragment key={jobId}>
                                            <tr className={expanded ? 'is-expanded' : ''} onClick={() => toggleLogs(jobId)}>
                                                <td className="history-job-cell">
                                                    <div className="history-job-id">
                                                        <button
                                                            className="history-id-toggle"
                                                            onClick={(event) => {
                                                                event.stopPropagation();
                                                                toggleLogs(jobId);
                                                            }}
                                                            aria-expanded={expanded}
                                                        >
                                                            {expanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                                                            <code title={jobId}>{jobId.slice(0, 8)}</code>
                                                        </button>
                                                        <button
                                                            className="history-copy"
                                                            title="Copy full job ID"
                                                            aria-label={`Copy job ID ${jobId}`}
                                                            onClick={(event) => {
                                                                event.stopPropagation();
                                                                copyJobId(jobId);
                                                            }}
                                                        >
                                                            <Copy size={12} />
                                                        </button>
                                                    </div>
                                                    <span className={`history-lineage ${job.rerun_of ? 'is-rerun' : ''}`}>{lineage}</span>
                                                    {job.from_cache && <span className="history-from-cache">⚡ analysis from cache</span>}
                                                </td>
                                                <td>
                                                    <div className="history-project">
                                                        <span className="history-project-icon"><Database size={14} /></span>
                                                        <span className="history-project-text">
                                                            <strong title={getProjectName(job)}>{getProjectName(job)}</strong>
                                                            <small title={job.source_file || ''}>{job.source_file || 'Source unavailable'}</small>
                                                        </span>
                                                    </div>
                                                </td>
                                                <td>
                                                    <time className="history-date" dateTime={job.created_at || undefined}>
                                                        {timestamp ? new Date(timestamp).toLocaleString() : '—'}
                                                    </time>
                                                    <span className="history-relative">{relativeTime(timestamp)}</span>
                                                </td>
                                                <td>
                                                    <div className="history-object-badges">
                                                        {OBJECT_TYPES.map((objectType) => {
                                                            const count = Number(statistics[objectType.key] || 0);
                                                            return (
                                                                <span
                                                                    key={objectType.key}
                                                                    className={`history-object-badge history-object-${objectType.short.toLowerCase()} ${count ? '' : 'is-zero'}`}
                                                                    title={`${count} ${objectType.label}`}
                                                                >
                                                                    {count}<small>{objectType.short}</small>
                                                                </span>
                                                            );
                                                        })}
                                                    </div>
                                                </td>
                                                <td className="history-status-cell">
                                                    <span className={`history-status is-${tone}`}>
                                                        {tone === 'success'
                                                            ? <CheckCircle2 size={13} />
                                                            : tone === 'failed'
                                                                ? <AlertCircle size={13} />
                                                                : tone === 'active'
                                                                    ? <Activity size={13} className="history-pulse" />
                                                                    : <span className="history-status-dot" />}
                                                        {state.replaceAll('_', ' ')}
                                                    </span>
                                                    {isActive(state) && progress && (
                                                        <>
                                                            <div className="history-progress">
                                                                <span style={{ width: `${Math.min(100, Math.max(0, progress.percent))}%` }} />
                                                            </div>
                                                            <small className="history-status-note">{progress.message || 'Processing…'}</small>
                                                        </>
                                                    )}
                                                    {tone === 'failed' && job.error && (
                                                        <small className="history-status-note is-error" title={toText(job.error)}>{toText(job.error)}</small>
                                                    )}
                                                </td>
                                                <td className="history-action-cell" onClick={(event) => event.stopPropagation()}>
                                                    <button
                                                        className="history-button history-rerun"
                                                        disabled={!job.can_rerun || isActive(state) || rerunningId === jobId}
                                                        onClick={() => rerun(job)}
                                                        title={job.can_rerun ? 'Re-run using the stored extraction' : 'Source or stored extraction is unavailable'}
                                                    >
                                                        {rerunningId === jobId ? <LoaderCircle size={13} className="history-spin" /> : <RotateCw size={13} />}
                                                        <span>Re-run</span>
                                                    </button>
                                                    <button
                                                        className={`history-log-button ${expanded ? 'is-active' : ''}`}
                                                        onClick={() => toggleLogs(jobId)}
                                                        title="Toggle execution logs"
                                                        aria-label={`${expanded ? 'Hide' : 'Show'} logs for ${jobId}`}
                                                        aria-expanded={expanded}
                                                    >
                                                        <Terminal size={14} />
                                                    </button>
                                                </td>
                                            </tr>
                                            {expanded && (
                                                <tr className="history-log-row">
                                                    <td colSpan={6}>
                                                        <div className="history-log-panel">
                                                            <div className="history-log-header">
                                                                <span><Terminal size={14} />Execution trace <strong>{jobId}</strong></span>
                                                                <div>
                                                                    {job.can_download && (
                                                                        <button
                                                                            className="history-download"
                                                                            onClick={() => downloadResult(jobId, getProjectName(job))}
                                                                        >
                                                                            <Download size={13} />Download ZIP
                                                                        </button>
                                                                    )}
                                                                    <button className="history-close-logs" onClick={() => setExpandedJobId(null)}>Close logs</button>
                                                                </div>
                                                            </div>
                                                            <div className="history-log-content">
                                                                {logsLoading[jobId] ? (
                                                                    <div className="history-log-empty"><LoaderCircle size={15} className="history-spin" />Loading build logs…</div>
                                                                ) : logsError[jobId] ? (
                                                                    <div className="history-log-error">{logsError[jobId]}</div>
                                                                ) : buildLogs[jobId]?.length ? (
                                                                    buildLogs[jobId].map((log) => {
                                                                        const logState = String(log.status || 'INFO').toLowerCase();
                                                                        const text = toText(log.error) || toText(log.output) || 'No output recorded.';
                                                                        return (
                                                                            <div className={`history-log-entry is-${logState}`} key={log.id}>
                                                                                <div className="history-log-meta">
                                                                                    <time>{log.started_at ? new Date(log.started_at).toLocaleTimeString() : '—'}</time>
                                                                                    <span>{[log.phase, log.step, log.status].filter(Boolean).join(' · ')}</span>
                                                                                </div>
                                                                                <pre>{text}</pre>
                                                                            </div>
                                                                        );
                                                                    })
                                                                ) : job.error ? (
                                                                    <div className="history-log-error">{toText(job.error)}</div>
                                                                ) : (
                                                                    <div className="history-log-empty">No build logs have been recorded for this run.</div>
                                                                )}
                                                            </div>
                                                        </div>
                                                    </td>
                                                </tr>
                                            )}
                                        </React.Fragment>
                                    );
                                })}
                            </tbody>
                        </table>
                    )}
                </div>

                <footer className="history-footer">
                    <span><span className="history-footer-dot" />Showing {visibleJobs.length} of {jobs?.length ?? 0} runs</span>
                    <span>{notice || 'Click a row or Logs to inspect the execution trace.'}</span>
                </footer>
            </section>
        </Modal>
    );
}
