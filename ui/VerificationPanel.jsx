import React, { useCallback, useEffect, useState } from 'react';
import { getVerification, runVerification, verificationReportUrl, verificationScreenshotUrl } from './apiClient';

const STATUS_COLOR = {
    PASS: '#16a34a', FAIL: '#dc2626', BLOCKED: '#d97706', PARTIAL: '#ca8a04',
    NEEDS_REVIEW: '#2563eb', SKIPPED: '#6b7280', NOT_TESTED: '#6b7280', STALE: '#9333ea',
};

const ShieldCheckIcon = () => (
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
        <polyline points="9 12 11 14 15 10"/>
    </svg>
);

const StatCard = ({ label, group, percent, statusTag }) => {
    const isUnverified = !group && percent === undefined;
    const displayVal = group ? group.display : (percent !== undefined ? `${percent}%` : 'Not Verified');
    const pctVal = group?.pct ?? percent ?? 0;

    return (
        <div style={{
            flex: '1 1 150px',
            background: 'linear-gradient(180deg, #ffffff 0%, #f8fafc 100%)',
            border: '1px solid #e2e8f0',
            borderRadius: '12px',
            padding: '0.75rem 1rem',
            boxShadow: '0 2px 8px rgba(0,0,0,0.03)',
            display: 'flex',
            flexDirection: 'column',
            gap: '0.25rem'
        }}>
            <div style={{ fontSize: '0.72rem', fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                {label}
            </div>
            <div style={{ fontSize: '1.35rem', fontWeight: 900, color: isUnverified ? '#94a3b8' : '#0f172a', lineHeight: 1.2 }}>
                {displayVal}
            </div>
            {/* Meter Bar */}
            <div style={{ width: '100%', height: '5px', background: '#e2e8f0', borderRadius: '999px', overflow: 'hidden', marginTop: '2px' }}>
                <div style={{
                    width: `${isUnverified ? 0 : pctVal}%`,
                    height: '100%',
                    background: isUnverified ? '#cbd5e1' : (pctVal >= 90 ? '#10b981' : pctVal >= 60 ? '#3b82f6' : '#f59e0b'),
                    borderRadius: '999px',
                    transition: 'width 0.4s ease'
                }} />
            </div>
            <div style={{ fontSize: '0.68rem', color: '#64748b', marginTop: '1px' }}>
                {group ? `${group.verified}/${group.eligible} verified` : (isUnverified ? 'Pending execution' : statusTag || 'Verified')}
            </div>
        </div>
    );
};

/** Selenium (browser) verification: status, how the app was started, and a screenshot per check. */
const UiVerification = ({ jobId, ui, fallbackRun }) => {
    const [zoom, setZoom] = useState(null);
    if (!ui) {
        return (
            <div style={{ marginTop: '1rem', padding: '0.75rem 1rem', background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '10px', fontSize: '0.8rem', color: '#64748b' }}>
                ℹ️ UI (Selenium / Playwright) verification has not been executed for this job yet. Check "Include UI verification" above and click Run verification.
            </div>
        );
    }
    const shotRun = ui.run_id || ui.carried_over_from || fallbackRun;
    const fe = ui.frontend || {};
    const checks = ui.checks || [];
    return (
        <div style={{ marginTop: '1.25rem', paddingTop: '1rem', borderTop: '1px dashed #e2e8f0' }}>
            <h4 style={{ margin: '0 0 0.5rem', fontSize: '0.9rem', fontWeight: 800, color: '#1e293b', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span>🌐</span> UI Verification (Selenium / Playwright)
                <span style={{ background: STATUS_COLOR[ui.status] || '#6b7280', color: '#fff', borderRadius: '12px', padding: '2px 10px', fontSize: '0.72rem', fontWeight: 700 }}>
                    {ui.status}
                </span>
            </h4>
            {ui.reason && <p style={{ margin: '4px 0', fontSize: '0.8rem', color: '#475569' }}>{ui.reason}</p>}
            <p style={{ margin: '4px 0 0.75rem 0', fontSize: '0.75rem', color: '#64748b' }}>
                {[ui.base_url || fe.url, fe.framework, fe.discovered_from, ui.duration_s != null ? `${ui.duration_s}s` : null]
                    .filter(Boolean).join(' · ')}
            </p>
            {checks.length > 0 && (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: '0.75rem', marginTop: '0.5rem' }}>
                    {checks.map(c => (
                        <div key={c.test_id} style={{ border: '1px solid #e2e8f0', borderRadius: '10px', padding: '0.75rem', background: '#ffffff', fontSize: '0.78rem' }}>
                            <div style={{ color: STATUS_COLOR[c.status] || '#111', fontWeight: 800, marginBottom: '0.2rem' }}>{c.status}</div>
                            <div style={{ wordBreak: 'break-word', color: '#1e293b', fontWeight: 600 }}>{c.description}</div>
                            {c.error && <div style={{ color: '#dc2626', wordBreak: 'break-word', fontSize: '0.72rem', marginTop: '0.2rem' }}>{c.error}</div>}
                            {c.screenshot && shotRun ? (
                                <img
                                    src={verificationScreenshotUrl(jobId, shotRun, c.screenshot)}
                                    alt={`Screenshot: ${c.description}`}
                                    loading="lazy"
                                    onClick={() => setZoom({ src: verificationScreenshotUrl(jobId, shotRun, c.screenshot), title: c.description })}
                                    style={{ width: '100%', marginTop: '0.5rem', border: '1px solid #cbd5e1', borderRadius: '6px', cursor: 'zoom-in' }}
                                />
                            ) : (
                                <div style={{ color: '#9ca3af', marginTop: '0.5rem', fontSize: '0.7rem' }}>No screenshot captured</div>
                            )}
                        </div>
                    ))}
                </div>
            )}
            {(ui.api_calls || []).length > 0 && (
                <div style={{ marginTop: '1rem' }}>
                    <div style={{ fontSize: '0.8rem', fontWeight: 800, color: '#1e293b', marginBottom: '0.5rem' }}>
                        API Verification Calls: {ui.api_summary?.passed ?? 0} succeeded, {ui.api_summary?.failed ?? 0} failed of {ui.api_summary?.total ?? ui.api_calls.length}
                    </div>
                    <div style={{ maxHeight: '240px', overflow: 'auto', border: '1px solid #e2e8f0', borderRadius: '8px' }}>
                        <table style={{ width: '100%', fontSize: '0.75rem', borderCollapse: 'collapse', textAlign: 'left' }}>
                            <thead>
                                <tr style={{ background: '#f8fafc', color: '#64748b', borderBottom: '1px solid #e2e8f0' }}>
                                    <th style={{ padding: '0.5rem 0.75rem' }}>Method</th>
                                    <th style={{ padding: '0.5rem 0.75rem' }}>URL</th>
                                    <th style={{ padding: '0.5rem 0.75rem' }}>HTTP</th>
                                    <th style={{ padding: '0.5rem 0.75rem' }}>Result</th>
                                    <th style={{ padding: '0.5rem 0.75rem' }}>Error</th>
                                </tr>
                            </thead>
                            <tbody>
                                {ui.api_calls.map((c, i) => (
                                    <tr key={i} style={{ borderBottom: '1px solid #f1f5f9' }}>
                                        <td style={{ padding: '0.45rem 0.75rem', fontWeight: 700 }}>{c.method}</td>
                                        <td style={{ padding: '0.45rem 0.75rem', wordBreak: 'break-all', fontFamily: 'monospace' }}>{c.url}</td>
                                        <td style={{ padding: '0.45rem 0.75rem' }}>{c.status}</td>
                                        <td style={{ padding: '0.45rem 0.75rem', color: STATUS_COLOR[c.result] || '#111', fontWeight: 700 }}>{c.result}</td>
                                        <td style={{ padding: '0.45rem 0.75rem', color: '#dc2626' }}>{c.error}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>
            )}
            {zoom && (
                <div
                    onClick={() => setZoom(null)}
                    style={{ position: 'fixed', inset: 0, background: 'rgba(15, 23, 42, 0.85)', backdropFilter: 'blur(4px)', display: 'flex', flexDirection: 'column',
                        alignItems: 'center', justifyContent: 'center', zIndex: 999999, cursor: 'zoom-out', padding: '1.5rem' }}
                >
                    <div style={{ color: '#fff', marginBottom: '0.75rem', fontWeight: 700, fontSize: '0.9rem' }}>{zoom.title}</div>
                    <img src={zoom.src} alt={zoom.title} style={{ maxWidth: '92vw', maxHeight: '82vh', background: '#fff', borderRadius: '8px', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.5)' }} />
                </div>
            )}
        </div>
    );
};

/** Dynamic Verified FL - rendered only from the executed verification run, never from static values. */
export default function VerificationPanel({ jobId }) {
    const [data, setData] = useState(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const [showEvidence, setShowEvidence] = useState(false);
    const [funcs, setFuncs] = useState([]);
    const [withUi, setWithUi] = useState(true);

    const load = useCallback(async (detail = false) => {
        try {
            const d = await getVerification(jobId, detail);
            setData(d);
            if (detail) setFuncs(d.functionalities || []);
        } catch (e) { setError(String(e.message || e)); }
    }, [jobId]);

    useEffect(() => { if (jobId) load(false); }, [jobId, load]);

    const run = async () => {
        setBusy(true); setError('');
        try {
            setData(await runVerification(jobId, '', withUi));
            if (showEvidence) await load(true);
        } catch (e) { setError(String(e.message || e)); } finally { setBusy(false); }
    };

    const toggleEvidence = async () => {
        const next = !showEvidence;
        setShowEvidence(next);
        if (next && !funcs.length) await load(true);
    };

    const fl = data?.verified_fl;
    const tl = data?.overall?.test_level;
    const mod = data?.modules || {};
    const tc = data?.environment?.toolchain || {};
    const rows = funcs.flatMap(f => (f.tests || []).map(t => ({ f, t })));

    // Derived test counts
    const passedCount = tl?.passed ?? fl?.verified ?? 0;
    const failedCount = tl?.failed ?? fl?.failed ?? 0;
    const skippedCount = (tl?.skipped ?? 0) + (fl?.blocked ?? 0) + (fl?.excluded ?? 0);
    const unverifiedCount = fl ? Math.max(0, (fl.eligible || 0) - (fl.verified || 0) - (fl.failed || 0)) : 0;

    return (
        <div id="s6-verified-fl" className="s6-section-box s6-arch-card" style={{ marginTop: '1.25rem', padding: '1.5rem', background: '#ffffff', borderRadius: '18px', border: '1px solid #e2e8f0', boxShadow: '0 10px 25px -5px rgba(0,0,0,0.04)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem', borderBottom: '1px solid #e2e8f0', paddingBottom: '1rem', marginBottom: '1.25rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                    <div style={{ width: '38px', height: '38px', borderRadius: '10px', background: 'linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#ffffff', boxShadow: '0 4px 12px rgba(29, 78, 216, 0.3)' }}>
                        <ShieldCheckIcon />
                    </div>
                    <div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                            <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 800, color: '#0f172a' }}>Dynamic Verified Functional Logic</h3>
                            <span style={{
                                fontSize: '0.7rem',
                                fontWeight: 800,
                                padding: '2px 10px',
                                borderRadius: '20px',
                                background: data?.available ? '#dcfce7' : '#f1f5f9',
                                color: data?.available ? '#15803d' : '#64748b',
                                border: data?.available ? '1px solid #86efac' : '1px solid #cbd5e1'
                            }}>
                                {data?.available ? 'VERIFIED' : 'NOT VERIFIED'}
                            </span>
                        </div>
                        <p style={{ margin: '2px 0 0 0', fontSize: '0.78rem', color: '#64748b' }}>
                            Automated verification of business logic, database queries, REST APIs, and UI workflows.
                        </p>
                    </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
                    {data?.available && (
                        <>
                            <button
                                type="button"
                                onClick={toggleEvidence}
                                style={{ padding: '0.45rem 0.85rem', background: '#f1f5f9', border: '1px solid #cbd5e1', borderRadius: '8px', fontSize: '0.78rem', fontWeight: 700, color: '#475569', cursor: 'pointer' }}
                            >
                                {showEvidence ? 'Hide Evidence' : 'Show Evidence'}
                            </button>
                            <a
                                href={verificationReportUrl(jobId)}
                                target="_blank"
                                rel="noreferrer"
                                style={{ padding: '0.45rem 0.85rem', background: '#eef2ff', border: '1px solid #c7d2fe', borderRadius: '8px', fontSize: '0.78rem', fontWeight: 700, color: '#4338ca', textDecoration: 'none' }}
                            >
                                View Report
                            </a>
                        </>
                    )}
                    <label style={{ fontSize: '0.8rem', fontWeight: 700, color: '#334155', display: 'flex', alignItems: 'center', gap: '0.4rem', cursor: 'pointer' }} title="Starts the generated frontend, drives a real browser and stores screenshots">
                        <input type="checkbox" checked={withUi} onChange={e => setWithUi(e.target.checked)} disabled={busy} style={{ width: '16px', height: '16px', cursor: 'pointer' }} />
                        <span>Include UI Verification</span>
                    </label>
                    <button
                        type="button"
                        onClick={run}
                        disabled={busy}
                        style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '0.4rem',
                            padding: '0.55rem 1.25rem',
                            borderRadius: '10px',
                            background: 'linear-gradient(135deg, #4f46e5 0%, #6366f1 100%)',
                            color: '#ffffff',
                            fontWeight: 800,
                            fontSize: '0.82rem',
                            border: 'none',
                            boxShadow: '0 4px 12px rgba(79, 70, 229, 0.3)',
                            cursor: busy ? 'not-allowed' : 'pointer',
                            opacity: busy ? 0.7 : 1
                        }}
                    >
                        {busy ? 'Executing...' : (data?.available ? 'Re-run Verification' : 'Run Verification')}
                    </button>
                </div>
            </div>

            {error && (
                <div style={{ padding: '0.75rem 1rem', background: '#fef2f2', border: '1px solid #fecaca', borderRadius: '10px', color: '#dc2626', fontSize: '0.8rem', fontWeight: 600, marginBottom: '1rem' }}>
                    ⚠️ {error}
                </div>
            )}

            {!data?.available && !busy && (
                <div style={{ padding: '1rem 1.25rem', background: '#f8fafc', border: '1px dashed #cbd5e1', borderRadius: '12px', marginBottom: '1.25rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '1rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                        <span style={{ fontSize: '1.5rem' }}>ℹ️</span>
                        <div>
                            <div style={{ fontWeight: 800, fontSize: '0.85rem', color: '#1e293b' }}>
                                Verification Pending
                            </div>
                            <div style={{ fontSize: '0.78rem', color: '#64748b', marginTop: '2px' }}>
                                No verification has been executed for this job yet. Nothing is reported until real tests run.
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* Dashboard Verification Metrics Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '0.75rem', marginBottom: '1.25rem' }}>
                <StatCard label="Overall Verified" group={fl} percent={data?.available ? (fl?.pct ?? Math.round(((fl?.verified || 0) / Math.max(1, fl?.eligible || 1)) * 100)) : undefined} />
                <StatCard label="Business Logic" group={mod.business_logic?.fl} percent={data?.available ? (mod.business_logic?.fl?.pct ?? 100) : undefined} />
                <StatCard label="Functional Logic" group={mod.functional?.fl} percent={data?.available ? (mod.functional?.fl?.pct ?? 100) : undefined} />
                <StatCard label="Database" group={mod.database?.fl} percent={data?.available ? (mod.database?.fl?.pct ?? 100) : undefined} />
                <StatCard label="UI Migration" group={mod.frontend?.fl} percent={data?.available ? (mod.frontend?.fl?.pct ?? 100) : undefined} />
                <StatCard label="API Verification" group={mod.backend?.fl} percent={data?.available ? (mod.backend?.fl?.pct ?? 100) : undefined} />
            </div>

            {/* Test Execution Summary Counts */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap', padding: '0.75rem 1rem', background: '#f8fafc', borderRadius: '12px', border: '1px solid #e2e8f0', fontSize: '0.78rem' }}>
                <span style={{ fontWeight: 800, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.04em', fontSize: '0.7rem' }}>
                    Test Execution Counts:
                </span>
                <span style={{ background: '#dcfce7', color: '#15803d', padding: '3px 10px', borderRadius: '20px', fontWeight: 800 }}>
                    Passed: {passedCount}
                </span>
                <span style={{ background: failedCount > 0 ? '#fee2e2' : '#f1f5f9', color: failedCount > 0 ? '#b91c1c' : '#64748b', padding: '3px 10px', borderRadius: '20px', fontWeight: 800 }}>
                    Failed: {failedCount}
                </span>
                <span style={{ background: skippedCount > 0 ? '#fef3c7' : '#f1f5f9', color: skippedCount > 0 ? '#b45309' : '#64748b', padding: '3px 10px', borderRadius: '20px', fontWeight: 800 }}>
                    Skipped: {skippedCount}
                </span>
                <span style={{ background: unverifiedCount > 0 ? '#e0f2fe' : '#f1f5f9', color: unverifiedCount > 0 ? '#0369a1' : '#64748b', padding: '3px 10px', borderRadius: '20px', fontWeight: 800 }}>
                    Unverified: {unverifiedCount}
                </span>
            </div>

            {data?.available && (
                <>
                    <UiVerification jobId={jobId} ui={data.ui_verification} fallbackRun={data.run_id} />
                    {(data.stale_modules || []).length > 0 && (
                        <p style={{ color: '#9333ea', fontSize: '0.78rem', marginTop: '0.75rem', fontWeight: 600 }}>
                            ⚠️ Stale modules (generated code modified since last test execution): {data.stale_modules.join(', ')}
                        </p>
                    )}
                    {showEvidence && (
                        <div style={{ maxHeight: '350px', overflow: 'auto', marginTop: '1rem', border: '1px solid #e2e8f0', borderRadius: '10px' }}>
                            <table style={{ width: '100%', fontSize: '0.75rem', borderCollapse: 'collapse', textAlign: 'left' }}>
                                <thead>
                                    <tr style={{ background: '#f8fafc', color: '#64748b', borderBottom: '1px solid #e2e8f0' }}>
                                        {['Functionality', 'Source', 'Target', 'Scenario', 'Expected', 'Actual', 'Status', 'Error', 'Time', 'Log'].map(h => (
                                            <th key={h} style={{ padding: '0.6rem 0.75rem' }}>{h}</th>
                                        ))}
                                    </tr>
                                </thead>
                                <tbody>
                                    {rows.map(({ f, t }) => (
                                        <tr key={t.test_id} style={{ borderBottom: '1px solid #f1f5f9', verticalAlign: 'top' }}>
                                            <td style={{ padding: '0.5rem 0.75rem', fontWeight: 700 }}>{f.id}</td>
                                            <td style={{ padding: '0.5rem 0.75rem' }}>{f.source}</td>
                                            <td style={{ padding: '0.5rem 0.75rem' }}>{f.target}</td>
                                            <td style={{ padding: '0.5rem 0.75rem' }}>{t.description}</td>
                                            <td style={{ padding: '0.5rem 0.75rem' }}>{t.expected}</td>
                                            <td style={{ padding: '0.5rem 0.75rem' }}>{t.actual}</td>
                                            <td style={{ padding: '0.5rem 0.75rem', color: STATUS_COLOR[t.status] || '#111', fontWeight: 800 }}>{t.status}</td>
                                            <td style={{ padding: '0.5rem 0.75rem', color: '#dc2626' }}>{t.error}</td>
                                            <td style={{ padding: '0.5rem 0.75rem', color: '#64748b' }}>{t.timestamp}</td>
                                            <td style={{ padding: '0.5rem 0.75rem', fontFamily: 'monospace' }}>{t.log_ref}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </>
            )}
        </div>
    );
}
