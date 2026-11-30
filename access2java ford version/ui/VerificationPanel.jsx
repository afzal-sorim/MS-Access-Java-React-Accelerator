import React, { useCallback, useEffect, useState } from 'react';
import { getVerification, runVerification, verificationReportUrl, verificationScreenshotUrl } from './apiClient';

const STATUS_COLOR = {
    PASS: '#16a34a', FAIL: '#dc2626', BLOCKED: '#d97706', PARTIAL: '#ca8a04',
    NEEDS_REVIEW: '#2563eb', SKIPPED: '#6b7280', NOT_TESTED: '#6b7280', STALE: '#9333ea',
};

const Stat = ({ label, group }) => (
    <div style={{ flex: '1 1 150px', padding: '0.6rem 0.8rem', border: '1px solid #e5e7eb', borderRadius: 8 }}>
        <div style={{ fontSize: 12, color: '#6b7280' }}>{label}</div>
        <div style={{ fontSize: 22, fontWeight: 700 }}>{group ? group.display : 'n/a'}</div>
        {group && (
            <div style={{ fontSize: 11, color: '#6b7280' }}>
                {group.verified}/{group.eligible} functionalities · checks {group.test_level?.passed ?? 0}/{group.test_level?.applicable ?? 0}
            </div>
        )}
    </div>
);

/** Selenium (browser) verification: status, how the app was started, and a screenshot per check. */
const UiVerification = ({ jobId, ui, fallbackRun }) => {
    const [zoom, setZoom] = useState(null);
    if (!ui) {
        return (
            <p style={{ color: '#6b7280', fontSize: 13 }}>
                UI (Selenium) verification has not been executed for this job. Tick “Include UI verification” and run.
            </p>
        );
    }
    const shotRun = ui.run_id || ui.carried_over_from || fallbackRun;
    const fe = ui.frontend || {};
    const checks = ui.checks || [];
    return (
        <div style={{ marginTop: 12 }}>
            <h4 style={{ margin: '0 0 6px' }}>
                UI verification (Selenium){' '}
                <span style={{ background: STATUS_COLOR[ui.status] || '#6b7280', color: '#fff', borderRadius: 10, padding: '1px 8px', fontSize: 12 }}>
                    {ui.status}
                </span>
            </h4>
            {ui.reason && <p style={{ margin: '4px 0', fontSize: 13 }}>{ui.reason}</p>}
            <p style={{ margin: '4px 0', fontSize: 12, color: '#6b7280' }}>
                {[ui.base_url || fe.url, fe.framework, fe.discovered_from, ui.duration_s != null ? `${ui.duration_s}s` : null]
                    .filter(Boolean).join(' · ')}
            </p>
            {checks.length > 0 && (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, marginTop: 8 }}>
                    {checks.map(c => (
                        <div key={c.test_id} style={{ width: 220, border: '1px solid #e5e7eb', borderRadius: 8, padding: 6, fontSize: 12 }}>
                            <div style={{ color: STATUS_COLOR[c.status] || '#111', fontWeight: 600 }}>{c.status}</div>
                            <div style={{ wordBreak: 'break-word' }}>{c.description}</div>
                            {c.error && <div style={{ color: '#6b7280', wordBreak: 'break-word' }}>{c.error}</div>}
                            {c.screenshot && shotRun ? (
                                <img
                                    src={verificationScreenshotUrl(jobId, shotRun, c.screenshot)}
                                    alt={`Screenshot: ${c.description}`}
                                    loading="lazy"
                                    onClick={() => setZoom({ src: verificationScreenshotUrl(jobId, shotRun, c.screenshot), title: c.description })}
                                    style={{ width: '100%', marginTop: 6, border: '1px solid #e5e7eb', borderRadius: 4, cursor: 'zoom-in' }}
                                />
                            ) : (
                                <div style={{ color: '#9ca3af', marginTop: 6 }}>no screenshot</div>
                            )}
                        </div>
                    ))}
                </div>
            )}
            {(ui.api_calls || []).length > 0 && (
                <div style={{ marginTop: 10 }}>
                    <b style={{ fontSize: 13 }}>
                        API calls: {ui.api_summary?.passed ?? 0} succeeded, {ui.api_summary?.failed ?? 0} failed of {ui.api_summary?.total ?? ui.api_calls.length}
                    </b>
                    <div style={{ maxHeight: 260, overflow: 'auto' }}>
                        <table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }}>
                            <thead>
                                <tr>{['Method', 'URL', 'HTTP', 'Result', 'Error'].map(h => <th key={h} style={{ textAlign: 'left', borderBottom: '1px solid #e5e7eb' }}>{h}</th>)}</tr>
                            </thead>
                            <tbody>
                                {ui.api_calls.map((c, i) => (
                                    <tr key={i} style={{ borderBottom: '1px solid #f3f4f6' }}>
                                        <td>{c.method}</td><td style={{ wordBreak: 'break-all' }}>{c.url}</td><td>{c.status}</td>
                                        <td style={{ color: STATUS_COLOR[c.result] || '#111', fontWeight: 600 }}>{c.result}</td><td>{c.error}</td>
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
                    style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.75)', display: 'flex', flexDirection: 'column',
                        alignItems: 'center', justifyContent: 'center', zIndex: 1000, cursor: 'zoom-out', padding: 16 }}
                >
                    <div style={{ color: '#fff', marginBottom: 8 }}>{zoom.title}</div>
                    <img src={zoom.src} alt={zoom.title} style={{ maxWidth: '95vw', maxHeight: '85vh', background: '#fff' }} />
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

    return (
        <div id="s6-verified-fl" className="s6-section-box" style={{ marginTop: '1rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
                <h3 style={{ margin: 0 }}>Dynamic Verified Functional Logic</h3>
                <div style={{ display: 'flex', gap: 8 }}>
                    {data?.available && <button onClick={toggleEvidence}>{showEvidence ? 'Hide evidence' : 'Show evidence'}</button>}
                    {data?.available && (
                        <>
                            <a href={verificationReportUrl(jobId)} target="_blank" rel="noreferrer">View report</a>
                            <a href={verificationReportUrl(jobId, true)}>Download report</a>
                        </>
                    )}
                    <label style={{ fontSize: 13 }} title="Starts the generated frontend, drives a real browser and stores screenshots">
                        <input type="checkbox" checked={withUi} onChange={e => setWithUi(e.target.checked)} disabled={busy} />
                        {' '}Include UI verification
                    </label>
                    <button onClick={run} disabled={busy}>{busy ? 'Executing…' : (data?.available ? 'Re-run verification' : 'Run verification')}</button>
                </div>
            </div>
            {error && <div style={{ color: '#dc2626', marginTop: 6 }}>{error}</div>}
            {!data?.available && !busy && (
                <p style={{ color: '#6b7280' }}>No verification has been executed for this job yet. Nothing is reported until real tests run.</p>
            )}
            {data?.available && (
                <>
                    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 10 }}>
                        <Stat label="Overall Verified FL" group={fl} />
                        <Stat label="Frontend FL" group={mod.frontend?.fl} />
                        <Stat label="Backend FL" group={mod.backend?.fl} />
                        <Stat label="Database FL" group={mod.database?.fl} />
                    </div>
                    <p style={{ fontSize: 13, margin: '10px 0 4px' }}>
                        <b>{fl.discovered}</b> functionalities discovered · <b>{fl.eligible}</b> applicable · <b>{fl.verified}</b> verified ·{' '}
                        {fl.failed} failed · {fl.blocked} blocked · {fl.partial} partial · {fl.needs_review} needs review · {fl.excluded} not applicable
                    </p>
                    {tl && (
                        <p style={{ fontSize: 13, margin: '4px 0' }}>
                            Check level: {tl.passed}/{tl.applicable} applicable checks passed ({tl.display}) · {tl.failed} failed · {tl.blocked} blocked ·{' '}
                            {tl.needs_review} needs review · {tl.not_applicable} not applicable
                        </p>
                    )}
                    <p style={{ fontSize: 12, color: '#6b7280', margin: '4px 0' }}>
                        Verified FL = functionalities whose applicable checks all passed ÷ applicable functionalities. Blocked, failed and needs-review are never counted as passed.
                        Run {data.run_id}. Toolchain: java {tc.java ? 'yes' : 'missing'}, maven {tc.maven ? 'yes' : 'missing'}, node {tc.node ? 'yes' : 'missing'}, playwright {tc.playwright ? 'yes' : 'missing'}.
                    </p>
                    <UiVerification jobId={jobId} ui={data.ui_verification} fallbackRun={data.run_id} />
                    {(data.stale_modules || []).length > 0 && (
                        <p style={{ color: '#9333ea', fontSize: 13 }}>Stale (generated code changed since last run): {data.stale_modules.join(', ')}</p>
                    )}
                    {showEvidence && (
                        <div style={{ maxHeight: 420, overflow: 'auto', marginTop: 8 }}>
                            <table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }}>
                                <thead>
                                    <tr>{['Functionality', 'Source', 'Target', 'Scenario', 'Expected', 'Actual', 'Status', 'Error', 'Time', 'Log'].map(h => <th key={h} style={{ textAlign: 'left', borderBottom: '1px solid #e5e7eb' }}>{h}</th>)}</tr>
                                </thead>
                                <tbody>
                                    {rows.map(({ f, t }) => (
                                        <tr key={t.test_id} style={{ borderBottom: '1px solid #f3f4f6', verticalAlign: 'top' }}>
                                            <td>{f.id}</td><td>{f.source}</td><td>{f.target}</td>
                                            <td>{t.description}</td><td>{t.expected}</td><td>{t.actual}</td>
                                            <td style={{ color: STATUS_COLOR[t.status] || '#111', fontWeight: 600 }}>{t.status}</td>
                                            <td>{t.error}</td><td>{t.timestamp}</td><td>{t.log_ref}</td>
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
