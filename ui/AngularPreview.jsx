import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
    buildAngularSandbox,
    angularPreviewUrl,
    getJobFrontendFiles,
} from './apiClient';
import { getFrameworkMeta } from './frameworkRegistry';

const DEVICE_WIDTHS = {
    desktop: '100%',
    tablet: '768px',
    mobile: '390px',
};

export default function AngularPreview({ jobId }) {
    const fwMeta = getFrameworkMeta('angular');
    const [status, setStatus] = useState('idle'); // idle | installing | building | ready | error
    const [message, setMessage] = useState('Initializing Angular Sandbox...');
    const [errors, setErrors] = useState([]);
    const [logs, setLogs] = useState('');
    const [angularVersion, setAngularVersion] = useState(null);
    const [previewMode, setPreviewMode] = useState(null);
    const [runtimeErrors, setRuntimeErrors] = useState([]);
    const [showLogs, setShowLogs] = useState(false);

    const [viewMode, setViewMode] = useState('preview'); // preview | code
    const [device, setDevice] = useState('desktop');
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [reloadKey, setReloadKey] = useState(0);

    const [files, setFiles] = useState({});
    const [selectedFile, setSelectedFile] = useState('');
    const containerRef = useRef(null);

    const triggerBuild = useCallback(async (rebuild = false) => {
        if (!jobId) return;
        setStatus(rebuild ? 'installing' : 'building');
        setMessage(rebuild ? 'Rebuilding Angular project...' : 'Compiling Angular application...');
        setErrors([]);
        setRuntimeErrors([]);

        try {
            const res = await buildAngularSandbox(jobId, rebuild);
            setStatus(res.status || 'error');
            setMessage(res.message || '');
            setErrors(Array.isArray(res.errors) ? res.errors : []);
            setLogs(res.logs || '');
            setAngularVersion(res.angular_version || null);
            setPreviewMode(res.preview_mode || null);
            if (res.status === 'ready') {
                setReloadKey((k) => k + 1);
            }
        } catch (err) {
            setStatus('error');
            setMessage(err?.message || 'Failed to build Angular sandbox');
            setErrors([err?.message || 'Network or server error while building Angular sandbox']);
        }
    }, [jobId]);

    useEffect(() => {
        triggerBuild(false);
    }, [triggerBuild]);

    useEffect(() => {
        if (!jobId) return;
        getJobFrontendFiles(jobId)
            .then((fetched) => {
                const map = fetched || {};
                setFiles(map);
                const keys = Object.keys(map).sort();
                if (keys.length > 0) {
                    const preferred = keys.find((k) => k.endsWith('app.component.ts')) || keys[0];
                    setSelectedFile(preferred);
                }
            })
            .catch(() => setFiles({}));
    }, [jobId]);

    useEffect(() => {
        const onMessage = (event) => {
            if (event?.data?.type === 'a2j-angular-error' && event.data.message) {
                setRuntimeErrors((prev) =>
                    prev.includes(event.data.message) ? prev : [...prev, event.data.message]
                );
            }
        };
        window.addEventListener('message', onMessage);
        return () => window.removeEventListener('message', onMessage);
    }, []);

    const toggleFullscreen = () => {
        if (!containerRef.current) return;
        if (!document.fullscreenElement) {
            containerRef.current.requestFullscreen?.().then(() => setIsFullscreen(true)).catch(() => {});
        } else {
            document.exitFullscreen?.().then(() => setIsFullscreen(false)).catch(() => {});
        }
    };

    const fileKeys = Object.keys(files).sort();
    const previewSrc = status === 'ready' ? `${angularPreviewUrl(jobId)}?v=${reloadKey}` : null;

    return (
        <div
            ref={containerRef}
            style={{
                border: '1px solid #E2E8F0',
                borderRadius: '12px',
                background: '#FFFFFF',
                overflow: 'hidden',
                boxShadow: '0 4px 16px rgba(15, 23, 42, 0.06)',
            }}
        >
            {/* Toolbar */}
            <div
                style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    flexWrap: 'wrap',
                    gap: '0.5rem',
                    padding: '0.65rem 1rem',
                    background: '#F8FAFC',
                    borderBottom: '1px solid #E2E8F0',
                }}
            >
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                    <span
                        style={{
                            fontSize: '0.75rem',
                            fontWeight: 700,
                            color: fwMeta.badgeColor,
                            background: fwMeta.badgeBg,
                            border: `1px solid ${fwMeta.badgeColor}33`,
                            padding: '0.2rem 0.55rem',
                            borderRadius: '999px',
                        }}
                    >
                        {fwMeta.sandboxName}{angularVersion ? ` (${angularVersion})` : ''}
                    </span>
                    <span style={{ fontSize: '0.78rem', color: '#475569', fontWeight: 500 }}>
                        {status === 'ready' ? '● Ready' : status === 'error' ? '● Build Failed' : `● ${message}`}
                    </span>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', flexWrap: 'wrap' }}>
                    {/* View Mode */}
                    <button
                        type="button"
                        onClick={() => setViewMode('preview')}
                        style={{
                            padding: '0.3rem 0.65rem',
                            fontSize: '0.75rem',
                            fontWeight: 600,
                            borderRadius: '6px',
                            border: '1px solid #CBD5E1',
                            background: viewMode === 'preview' ? '#0B2A5B' : '#FFFFFF',
                            color: viewMode === 'preview' ? '#FFFFFF' : '#334155',
                            cursor: 'pointer',
                        }}
                    >
                        Preview
                    </button>
                    <button
                        type="button"
                        onClick={() => setViewMode('code')}
                        style={{
                            padding: '0.3rem 0.65rem',
                            fontSize: '0.75rem',
                            fontWeight: 600,
                            borderRadius: '6px',
                            border: '1px solid #CBD5E1',
                            background: viewMode === 'code' ? '#0B2A5B' : '#FFFFFF',
                            color: viewMode === 'code' ? '#FFFFFF' : '#334155',
                            cursor: 'pointer',
                        }}
                    >
                        Code ({fileKeys.length})
                    </button>

                    {/* Device Switcher */}
                    {viewMode === 'preview' && (
                        <>
                            {['desktop', 'tablet', 'mobile'].map((d) => (
                                <button
                                    key={d}
                                    type="button"
                                    onClick={() => setDevice(d)}
                                    style={{
                                        padding: '0.3rem 0.55rem',
                                        fontSize: '0.72rem',
                                        fontWeight: 600,
                                        borderRadius: '6px',
                                        border: '1px solid #CBD5E1',
                                        background: device === d ? '#EFF6FF' : '#FFFFFF',
                                        color: device === d ? '#2563EB' : '#475569',
                                        cursor: 'pointer',
                                        textTransform: 'capitalize',
                                    }}
                                >
                                    {d}
                                </button>
                            ))}
                        </>
                    )}

                    <button
                        type="button"
                        onClick={() => setReloadKey((k) => k + 1)}
                        disabled={status !== 'ready'}
                        style={{
                            padding: '0.3rem 0.6rem',
                            fontSize: '0.75rem',
                            fontWeight: 600,
                            borderRadius: '6px',
                            border: '1px solid #CBD5E1',
                            background: '#FFFFFF',
                            color: '#334155',
                            cursor: status === 'ready' ? 'pointer' : 'not-allowed',
                            opacity: status === 'ready' ? 1 : 0.5,
                        }}
                    >
                        Refresh
                    </button>

                    <button
                        type="button"
                        onClick={() => triggerBuild(true)}
                        disabled={status === 'installing' || status === 'building'}
                        style={{
                            padding: '0.3rem 0.6rem',
                            fontSize: '0.75rem',
                            fontWeight: 600,
                            borderRadius: '6px',
                            border: '1px solid #CBD5E1',
                            background: '#FFFFFF',
                            color: '#334155',
                            cursor: 'pointer',
                        }}
                    >
                        Rebuild
                    </button>

                    <button
                        type="button"
                        onClick={toggleFullscreen}
                        style={{
                            padding: '0.3rem 0.6rem',
                            fontSize: '0.75rem',
                            fontWeight: 600,
                            borderRadius: '6px',
                            border: '1px solid #CBD5E1',
                            background: '#FFFFFF',
                            color: '#334155',
                            cursor: 'pointer',
                        }}
                    >
                        {isFullscreen ? 'Exit Fullscreen' : 'Fullscreen'}
                    </button>
                </div>
            </div>

            {/* Preview Mode Banner */}
            {status === 'ready' && (
                <div
                    role="status"
                    style={{
                        padding: '0.55rem 1rem',
                        background: '#FFFBEB',
                        borderBottom: '1px solid #FDE68A',
                        color: '#92400E',
                        fontSize: '0.78rem',
                    }}
                >
                    {previewMode === 'mock-access-data'
                        ? 'Mock preview: API requests use extracted Access data and do not connect to Spring Boot.'
                        : `Preview mode: ${previewMode || 'not reported by the server'}.`}
                </div>
            )}

            {/* Runtime Error Banner */}
            {runtimeErrors.length > 0 && (
                <div
                    style={{
                        padding: '0.6rem 1rem',
                        background: '#FEF2F2',
                        borderBottom: '1px solid #FECACA',
                        color: '#991B1B',
                        fontSize: '0.78rem',
                    }}
                >
                    <strong>Runtime Error:</strong> {runtimeErrors[runtimeErrors.length - 1]}
                </div>
            )}

            {/* Main Area */}
            {viewMode === 'code' ? (
                <div style={{ display: 'flex', height: '560px', background: '#0F172A', color: '#E2E8F0' }}>
                    <div
                        style={{
                            width: '260px',
                            borderRight: '1px solid #1E293B',
                            overflowY: 'auto',
                            padding: '0.5rem',
                            fontSize: '0.75rem',
                        }}
                    >
                        {fileKeys.map((k) => (
                            <div
                                key={k}
                                onClick={() => setSelectedFile(k)}
                                style={{
                                    padding: '0.35rem 0.5rem',
                                    borderRadius: '4px',
                                    cursor: 'pointer',
                                    background: selectedFile === k ? '#1E293B' : 'transparent',
                                    color: selectedFile === k ? '#60A5FA' : '#CBD5E1',
                                    whiteSpace: 'nowrap',
                                    overflow: 'hidden',
                                    textOverflow: 'ellipsis',
                                }}
                                title={k}
                            >
                                {k}
                            </div>
                        ))}
                    </div>
                    <pre
                        style={{
                            flex: 1,
                            margin: 0,
                            padding: '1rem',
                            overflow: 'auto',
                            fontSize: '0.78rem',
                            lineHeight: 1.5,
                            fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
                        }}
                    >
                        {files[selectedFile] || '// Select a file to inspect'}
                    </pre>
                </div>
            ) : status === 'installing' || status === 'building' ? (
                <div
                    style={{
                        height: '560px',
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: '0.75rem',
                        color: '#475569',
                    }}
                >
                    <div style={{ fontSize: '1rem', fontWeight: 700, color: '#0B2A5B' }}>{message}</div>
                    <div style={{ fontSize: '0.82rem', color: '#64748B' }}>
                        Running Angular CLI in isolated job sandbox ({jobId})...
                    </div>
                </div>
            ) : status === 'error' ? (
                <div style={{ padding: '1.25rem', minHeight: '360px', background: '#FFFBFB' }}>
                    <div style={{ fontSize: '0.95rem', fontWeight: 700, color: '#B91C1C', marginBottom: '0.5rem' }}>
                        {message || 'Angular Compilation Failed'}
                    </div>
                    {errors.length > 0 && (
                        <ul
                            style={{
                                margin: '0.5rem 0 1rem',
                                paddingLeft: '1.25rem',
                                color: '#7F1D1D',
                                fontSize: '0.8rem',
                                fontFamily: 'monospace',
                            }}
                        >
                            {errors.map((e, i) => (
                                <li key={i} style={{ marginBottom: '0.25rem' }}>{e}</li>
                            ))}
                        </ul>
                    )}
                    {logs && (
                        <div>
                            <button
                                type="button"
                                onClick={() => setShowLogs((s) => !s)}
                                style={{
                                    padding: '0.3rem 0.65rem',
                                    fontSize: '0.75rem',
                                    borderRadius: '6px',
                                    border: '1px solid #CBD5E1',
                                    background: '#FFFFFF',
                                    cursor: 'pointer',
                                }}
                            >
                                {showLogs ? 'Hide Build Logs' : 'Show Full Build Logs'}
                            </button>
                            {showLogs && (
                                <pre
                                    style={{
                                        marginTop: '0.75rem',
                                        padding: '0.75rem',
                                        background: '#0F172A',
                                        color: '#E2E8F0',
                                        borderRadius: '8px',
                                        maxHeight: '280px',
                                        overflow: 'auto',
                                        fontSize: '0.74rem',
                                    }}
                                >
                                    {logs}
                                </pre>
                            )}
                        </div>
                    )}
                </div>
            ) : status === 'ready' && previewSrc ? (
                <div
                    style={{
                        background: '#E2E8F0',
                        display: 'flex',
                        justifyContent: 'center',
                        padding: device === 'desktop' ? 0 : '1rem',
                        height: isFullscreen ? 'calc(100vh - 54px)' : '600px',
                    }}
                >
                    <iframe
                        key={previewSrc}
                        src={previewSrc}
                        title={`Angular Sandbox Preview (${jobId})`}
                        sandbox="allow-scripts allow-same-origin allow-forms allow-modals"
                        style={{
                            width: DEVICE_WIDTHS[device] || '100%',
                            height: '100%',
                            border: 'none',
                            background: '#FFFFFF',
                            borderRadius: device === 'desktop' ? 0 : '8px',
                            boxShadow: device === 'desktop' ? 'none' : '0 8px 24px rgba(15, 23, 42, 0.15)',
                        }}
                    />
                </div>
            ) : (
                <div
                    style={{
                        height: '560px',
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: '0.75rem',
                        color: '#475569',
                    }}
                >
                    <div style={{ fontSize: '1rem', fontWeight: 700, color: '#0B2A5B' }}>
                        {message || 'Preparing Angular Preview...'}
                    </div>
                    <div style={{ fontSize: '0.82rem', color: '#64748B' }}>
                        Loading Angular build assets ({jobId})...
                    </div>
                </div>
            )}
        </div>
    );
}
