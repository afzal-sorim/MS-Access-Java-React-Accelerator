import React, { useEffect, useState, useCallback, useRef, useMemo } from 'react';
import { useWizard, filterHiddenTables } from './WizardContext';
import { createJob, createLocalJob, connectProgressWebSocket, getJob, getJobDiscovery, generateBrdReport, getBrdPreviewUrl, getBrdDownloadUrl } from './apiClient';
import { parseAccessFile } from './accessParser';
import { getScope, isInScope, configWithScope } from './migrationScope';
import AnalysisProgressLoader from './AnalysisProgressLoader';
// import DiscoverySidebar from './DiscoverySidebar';
import StatCard from './StatCard';
import ObjectDistributionChart from './ObjectDistributionChart';
import ComplexityScore from './ComplexityScore';
import KeyInsights from './KeyInsights';
import RelationshipDiagram from './RelationshipDiagram';

// Discovery is done as soon as supportability analysis finished. Any later
// pipeline state (code generation / build) also means analysis data is ready -
// polling can easily miss the short SUPPORTABILITY_ANALYZED window.
const ANALYSIS_DONE_STATES = new Set([
    'supportability_analyzed', 'ready_to_generate', 'generating_database',
    'generating_backend', 'generating_frontend', 'resolving_dependencies',
    'building', 'repairing', 'testing', 'validating', 'completed',
]);
import ObjectCardsDiagram from './ObjectCardsDiagram';
import ModernizedOutput from './ModernizedOutput';
import FileGenerationChart from './FileGenerationChart';
import TopComplexObjects from './TopComplexObjects';
import TopTablesList from './TopTablesList';
import DiscoverySummary from './DiscoverySummary';
import DiscoveryDetailView from './DiscoveryDetailView';
import { Database, Layout, FileText, PlaySquare, Code, CheckCircle2, PanelLeftOpen, Download, ExternalLink, Settings, Timer, CalendarDays, Atom } from 'lucide-react';
import './discovery3d.css';
import { requireCredentials, openSettings } from './credentials';

// Exact duration formatter: HH:MM:SS
function formatDuration(totalSeconds) {
    const s = Math.max(0, Math.floor(totalSeconds));
    const hrs = String(Math.floor(s / 3600)).padStart(2, '0');
    const mins = String(Math.floor((s % 3600) / 60)).padStart(2, '0');
    const secs = String(s % 60).padStart(2, '0');
    return `${hrs}:${mins}:${secs}`;
}

export default function Step2Analyze() {
    const { state, actions } = useWizard();
    const { analysisProgress, analysisResult, selectedFile, localSource, fileMetadata } = state;
    const activeTab = state.discoveryTab || 'Overview';
    const setActiveTab = (tab) => {
        if (typeof actions.setDiscoveryTab === 'function') {
            actions.setDiscoveryTab(tab);
        }
    };
    const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
    const [isAutoFit, setIsAutoFit] = useState(false);
    const [parsedData, setParsedData] = useState(null);

    const startedRef = useRef(false);
    const hasFetchedDiscoveryRef = useRef(false);
    const [ws, setWs] = useState(null);
    const [isAnalyzing, setIsAnalyzing] = useState(true);
    const [analysisError, setAnalysisError] = useState(null);
    const [brdLoading, setBrdLoading] = useState(false);
    const [brdError, setBrdError] = useState(null);
    const [liveStatusText, setLiveStatusText] = useState('Connecting to backend analysis engine...');
    const [dynamicTimeDisplay, setDynamicTimeDisplay] = useState('');
    const analysisStartTimestampRef = useRef(state.analysisStartTime || Date.now());

    const getDbName = () => {
        if (selectedFile?.vbaBundle?.length > 1) return `${selectedFile.vbaBundle.length} VBA files`;
        if (selectedFile?.name) return selectedFile.name;
        if (fileMetadata?.name) return fileMetadata.name;
        if (localSource?.path) {
            const parts = localSource.path.split(/[/\\]/);
            return parts[parts.length - 1];
        }
        return 'AccessDatabase.accdb';
    };

    const dbName = getDbName();

    const ensureBrd = async () => {
        await generateBrdReport(state.analysisJobId, getScope(state));
    };

    const handleGenerateBrd = async () => {
        if (brdLoading) return;
        if (!state.analysisJobId) {
            setBrdError('Complete the analysis before opening the BRD.');
            return;
        }
        setBrdLoading(true);
        setBrdError(null);
        try {
            await ensureBrd();
            window.open(getBrdPreviewUrl(state.analysisJobId), '_blank', 'noopener,noreferrer');
        } catch (error) {
            setBrdError(error.message || 'Unable to generate the BRD report.');
        } finally {
            setBrdLoading(false);
        }
    };

    const handleDownloadBrd = async () => {
        if (brdLoading) return;
        if (!state.analysisJobId) {
            setBrdError('Complete the analysis before downloading the BRD.');
            return;
        }
        if (!(await requireCredentials('download / export the BRD'))) return;
        setBrdLoading(true);
        setBrdError(null);
        try {
            await ensureBrd();
            window.open(getBrdDownloadUrl(state.analysisJobId), '_blank');
        } catch (error) {
            setBrdError(error.message || 'Unable to download the BRD report.');
        } finally {
            setBrdLoading(false);
        }
    };

    const getFileSize = () => {
        if (selectedFile?.size) {
            return (selectedFile.size / (1024 * 1024)).toFixed(2) + ' MB';
        }
        if (fileMetadata?.size) {
            return (fileMetadata.size / (1024 * 1024)).toFixed(2) + ' MB';
        }
        // if (fileMetadata?.formattedSize) return fileMetadata.formattedSize;
        // return '3.23 MB';
    };

    // Client-side quick binary parser for immediate baseline discovery
    useEffect(() => {
        if (selectedFile && !parsedData && !selectedFile.vbaBundle) {
            parseAccessFile(selectedFile).then(data => {
                if (data) {
                    setParsedData(data);
                    if (!state.analysisComplete) {
                        actions.updateAnalysisProgress(data);
                    }
                }
            }).catch(e => console.warn('Binary parser notice:', e));
        }
    }, [selectedFile, parsedData, actions, state.analysisComplete]);

    // Finalize discovery completion and freeze exact duration
    const finalizeAnalysisCompletion = useCallback((jobId) => {
        const completedAt = Date.now();
        const startedAt = state.analysisStartedAt || state.analysisStartTime || analysisStartTimestampRef.current;
        const durationSecs = Math.max(0, Math.floor((completedAt - startedAt) / 1000));
        const finalDuration = formatDuration(durationSecs);

        if (typeof actions.completeAnalysisTimer === 'function') {
            actions.completeAnalysisTimer(completedAt, finalDuration);
        } else if (typeof actions.setAnalysisDuration === 'function') {
            actions.setAnalysisDuration(finalDuration);
            actions.setAnalysisComplete(true);
        }
        setDynamicTimeDisplay(finalDuration);
        setIsAnalyzing(false);

        if (jobId) {
            getJobDiscovery(jobId).then(discovery => {
                if (discovery) {
                    actions.setAnalysisResult(discovery);
                    actions.updateAnalysisProgress({
                        tables: { count: discovery.statistics.tables, status: 'completed', items: discovery.tables },
                        hiddenTables: {
                            count: discovery.statistics.hidden_tables || discovery.statistics.system_tables || discovery.hidden_tables?.length || discovery.system_tables?.length || 0,
                            status: 'completed',
                            items: discovery.hidden_tables?.length ? discovery.hidden_tables : (discovery.system_tables || []),
                        },
                        queries: { count: discovery.statistics.queries, status: 'completed', items: discovery.queries },
                        forms: { count: discovery.statistics.forms, status: 'completed', items: discovery.forms },
                        reports: { count: discovery.statistics.reports, status: 'completed', items: discovery.reports },
                        macros: { count: discovery.statistics.macros, status: 'completed', items: discovery.macros },
                        vba: {
                            count: discovery.statistics?.vba_modules ?? discovery.statistics?.vba ?? discovery.statistics?.modules ?? discovery.statistics?.vbaModules ?? (discovery.modules?.length || discovery.vba_modules?.length || 0),
                            status: 'completed',
                            items: discovery.modules || discovery.vba_modules || discovery.vba || []
                        },
                        dependencies: { count: discovery.statistics.dependencies, status: 'completed' },
                    });
                }
            }).catch(() => {});
        }
    }, [state.analysisStartedAt, state.analysisStartTime, actions]);

    // Live ticking timer that reflects exact elapsed time from Next click to completion
    useEffect(() => {
        // STOP IMMEDIATELY if analysis is complete or completed duration is present
        if (state.analysisComplete || state.analysisStatus === 'COMPLETED' || state.analysisDuration) {
            if (state.analysisDuration) {
                setDynamicTimeDisplay(state.analysisDuration);
            } else {
                const completedAt = state.analysisCompletedAt || Date.now();
                const startedAt = state.analysisStartedAt || state.analysisStartTime || analysisStartTimestampRef.current;
                const finalDuration = formatDuration(Math.max(1, Math.floor((completedAt - startedAt) / 1000)));
                setDynamicTimeDisplay(finalDuration);
                if (typeof actions.completeAnalysisTimer === 'function') {
                    actions.completeAnalysisTimer(completedAt, finalDuration);
                }
            }
            return;
        }

        // If analysis failed, do not tick
        if (state.analysisStatus === 'FAILED') {
            return;
        }

        const startedAt = state.analysisStartedAt || state.analysisStartTime || analysisStartTimestampRef.current;

        const updateTimer = () => {
            const diffSecs = Math.max(0, Math.floor((Date.now() - startedAt) / 1000));
            setDynamicTimeDisplay(formatDuration(diffSecs));
        };

        updateTimer();
        const interval = setInterval(updateTimer, 1000);
        return () => clearInterval(interval);
    }, [state.analysisComplete, state.analysisStatus, state.analysisDuration, state.analysisStartedAt, state.analysisStartTime, actions]);

    // Handle WebSocket & polling progress messages from backend conversion engine
    const processJobUpdate = useCallback((message) => {
        const { state: jobState, statistics, result, message: statusMsg, stage } = message;
        const normalizedJobState = String(jobState || '').toLowerCase();

        if (statusMsg || stage) {
            setLiveStatusText(statusMsg || `Analyzing ${stage}...`);
        }

        if (statistics) {
            const buildItems = (arr) => (Array.isArray(arr) && arr.length > 0 ? arr : undefined);
            const cnt = (arr, fb) => (Array.isArray(arr) && arr.length > 0 ? arr.length : (fb ?? 0));
            actions.updateAnalysisProgress({
                tables: { count: cnt(statistics.table_names, statistics.tables), status: 'completed', items: buildItems(statistics.table_names) },
                queries: { count: cnt(statistics.query_names, statistics.queries), status: 'completed', items: buildItems(statistics.query_names) },
                forms: { count: cnt(statistics.form_names, statistics.forms), status: 'completed', items: buildItems(statistics.form_names) },
                reports: { count: cnt(statistics.report_names, statistics.reports), status: 'completed', items: buildItems(statistics.report_names) },
                macros: { count: cnt(statistics.macro_names, statistics.macros), status: 'completed', items: buildItems(statistics.macro_names) },
                vba: { count: cnt(statistics.module_names, statistics.vba_modules), status: 'completed', items: buildItems(statistics.module_names) },
                dependencies: { count: statistics.dependencies ?? 0, status: 'completed' },
            });
        }

        if (ANALYSIS_DONE_STATES.has(normalizedJobState)) {
            finalizeAnalysisCompletion(message.id || state.analysisJobId);
        } else if (statistics && Object.keys(statistics).length > 0 && !state.analysisComplete) {
            // intermediate progress
        }

        if (normalizedJobState === 'failed') {
            setAnalysisError(message.error || 'Analysis failed');
            setIsAnalyzing(false);
        }
    }, [actions]);

    // Start the analysis job on mount and hold loader until ready
    useEffect(() => {
        let pollingInterval = null;

        const startAnalysis = async () => {
            if (startedRef.current) return;
            startedRef.current = true;
            setIsAnalyzing(true);
            setAnalysisError(null);

            try {
                const config = configWithScope(state);
                const job = localSource
                    ? await createLocalJob(localSource.path, config)
                    : selectedFile
                        ? await createJob(selectedFile, config, state.companionFile)
                        : null;

                if (job && job.id) {
                    actions.setAnalysisJob(job.id);
                    // Snapshot the config used for this job so Step 5 can reuse the
                    // already-generated output when nothing changed (avoids a full re-run).
                    try {
                        window.sessionStorage.setItem('msaccess_wizard_analysis_config', JSON.stringify({ jobId: job.id, config }));
                    } catch (e) {}
                    
                    // WebSocket + polling are handled by the job-watcher effect
                    // below (keyed on state.analysisJobId) so a state change
                    // cannot silently cancel them.
                } else {
                    // Fallback to local parsing completion if no backend is running
                    setTimeout(() => {
                        actions.setAnalysisComplete(true);
                        setIsAnalyzing(false);
                    }, 4000);
                }
            } catch (err) {
                console.warn('Backend job notice (using local binary scan):', err.message);
                setTimeout(() => {
                    actions.setAnalysisComplete(true);
                    setIsAnalyzing(false);
                }, 4000);
            }
        };

        if (state.analysisJobId && state.analysisComplete && !hasFetchedDiscoveryRef.current && !analysisResult?.tables) {
            hasFetchedDiscoveryRef.current = true;
            getJobDiscovery(state.analysisJobId).then(discovery => {
                if (discovery) {
                    actions.setAnalysisResult(discovery);
                    actions.updateAnalysisProgress({
                        tables: { count: discovery.statistics.tables, status: 'completed', items: discovery.tables },
                        hiddenTables: {
                            count: discovery.statistics.hidden_tables || discovery.statistics.system_tables || discovery.hidden_tables?.length || discovery.system_tables?.length || 0,
                            status: 'completed',
                            items: discovery.hidden_tables?.length ? discovery.hidden_tables : (discovery.system_tables || []),
                        },
                        queries: { count: discovery.statistics.queries, status: 'completed', items: discovery.queries },
                        forms: { count: discovery.statistics.forms, status: 'completed', items: discovery.forms },
                        reports: { count: discovery.statistics.reports, status: 'completed', items: discovery.reports },
                        macros: { count: discovery.statistics.macros, status: 'completed', items: discovery.macros },
                        vba: {
                            count: discovery.statistics?.vba_modules ?? discovery.statistics?.vba ?? discovery.statistics?.modules ?? discovery.statistics?.vbaModules ?? (discovery.modules?.length || discovery.vba_modules?.length || 0),
                            status: 'completed',
                            items: discovery.modules || discovery.vba_modules || discovery.vba || []
                        },
                        dependencies: { count: discovery.statistics.dependencies, status: 'completed' },
                    });
                }
            }).catch(() => {});
        }

        if ((selectedFile || localSource) && !state.analysisJobId) {
            startAnalysis();
        } else if (state.analysisComplete) {
            setIsAnalyzing(false);
        }

        return () => {};
    }, [selectedFile, localSource, processJobUpdate, state.analysisJobId, state.analysisComplete, actions]);

    // Job watcher: WebSocket + reliable polling for the active analysis job.
    // Lives in its own effect so it survives unrelated state updates and is
    // re-established whenever it gets torn down before the job finishes.
    const processJobUpdateRef = useRef(processJobUpdate);
    const finalizeRef = useRef(finalizeAnalysisCompletion);
    useEffect(() => { processJobUpdateRef.current = processJobUpdate; }, [processJobUpdate]);
    useEffect(() => { finalizeRef.current = finalizeAnalysisCompletion; }, [finalizeAnalysisCompletion]);

    useEffect(() => {
        const jobId = state.analysisJobId;
        if (!jobId || state.analysisComplete || state.analysisStatus === 'FAILED') return undefined;

        let stopped = false;
        let websocket = null;
        try {
            websocket = connectProgressWebSocket(jobId, (msg) => {
                if (!stopped) processJobUpdateRef.current(msg);
            });
            setWs(websocket);
        } catch (e) {
            // polling below still covers progress
        }

        const poll = async () => {
            try {
                const updatedJob = await getJob(jobId);
                if (stopped || !updatedJob) return;
                processJobUpdateRef.current(updatedJob);
                const normalizedJobState = String(updatedJob.state || '').toLowerCase();
                if (ANALYSIS_DONE_STATES.has(normalizedJobState)) {
                    stopped = true;
                    clearInterval(intervalId);
                    finalizeRef.current(jobId);
                } else if (normalizedJobState === 'failed') {
                    stopped = true;
                    clearInterval(intervalId);
                    if (typeof actions.failAnalysisTimer === 'function') {
                        actions.failAnalysisTimer(updatedJob.error || 'Analysis failed');
                    }
                    setAnalysisError(updatedJob.error || 'Analysis failed');
                    setIsAnalyzing(false);
                }
            } catch (e) {
                // ignore transient polling errors
            }
        };
        const intervalId = setInterval(poll, 1500);
        poll();

        return () => {
            stopped = true;
            clearInterval(intervalId);
            try { if (websocket) websocket.close(); } catch (e) {}
        };
    }, [state.analysisJobId, state.analysisComplete, state.analysisStatus, actions]);

    // Dynamic counts
    const getCount = (key) => {
        if (analysisProgress?.[key]?.count !== undefined && analysisProgress[key].count !== 0) {
            return analysisProgress[key].count;
        }
        if (analysisProgress?.[key]?.items && Array.isArray(analysisProgress[key].items) && analysisProgress[key].items.length > 0) {
            return analysisProgress[key].items.length;
        }
        if (parsedData?.[key]?.count !== undefined) {
            return parsedData[key].count;
        }
        if (analysisResult?.[key] && Array.isArray(analysisResult[key]) && analysisResult[key].length > 0) {
            return analysisResult[key].length;
        }
        if (typeof analysisResult?.[key]?.count === 'number') {
            return analysisResult[key].count;
        }
        if (analysisResult?.statistics?.[key] !== undefined) {
            return analysisResult.statistics[key];
        }
        return 0;
    };

    const getItems = (key) => {
        if (analysisResult?.[key] && Array.isArray(analysisResult[key]) && analysisResult[key].length > 0) {
            return analysisResult[key];
        }
        if (analysisProgress?.[key]?.items && Array.isArray(analysisProgress[key].items) && analysisProgress[key].items.length > 0) {
            return analysisProgress[key].items;
        }
        if (analysisResult?.[key] && Array.isArray(analysisResult[key])) {
            return analysisResult[key];
        }
        if (analysisResult?.[key]?.items && Array.isArray(analysisResult[key].items)) {
            return analysisResult[key].items;
        }
        if (parsedData?.[key]?.items && Array.isArray(parsedData[key].items) && parsedData[key].items.length > 0) {
            return parsedData[key].items;
        }
        return [];
    };

    const effectiveProgress = {
        tables: (() => {
            const raw = getItems('tables');
            const items = filterHiddenTables(raw);
            const removed = raw.length - items.length;
            return { count: Math.max(0, getCount('tables') - removed), items };
        })(),
        hiddenTables: {
            count: getCount('hidden_tables') || getCount('system_tables'),
            items: getItems('hidden_tables').length ? getItems('hidden_tables') : getItems('system_tables'),
        },
        queries: {
            count: getCount('queries'),
            items: getItems('queries')
        },
        forms: {
            count: getCount('forms'),
            items: getItems('forms')
        },
        reports: {
            count: getCount('reports'),
            items: getItems('reports')
        },
        macros: {
            count: getCount('macros'),
            items: getItems('macros')
        },
        vba: {
            count: getCount('vba'),
            items: getItems('vba')
        },
        relationships: analysisResult?.relationships || []
    };

    const totalObjectsCount = effectiveProgress.tables.count + effectiveProgress.queries.count + effectiveProgress.forms.count + effectiveProgress.reports.count + effectiveProgress.macros.count + effectiveProgress.vba.count;

    const getAnalysisTime = () => {
        if (state.analysisDuration) return state.analysisDuration;
        if (state.analysisComplete || state.analysisStatus === 'COMPLETED') {
            if (dynamicTimeDisplay) return dynamicTimeDisplay;
            const completedAt = state.analysisCompletedAt || Date.now();
            const startedAt = state.analysisStartedAt || state.analysisStartTime || analysisStartTimestampRef.current;
            return formatDuration(Math.max(1, Math.floor((completedAt - startedAt) / 1000)));
        }
        if (dynamicTimeDisplay) return dynamicTimeDisplay;
        if (state.analysisStartedAt || state.analysisStartTime) {
            const startedAt = state.analysisStartedAt || state.analysisStartTime;
            const diffSecs = Math.max(0, Math.floor((Date.now() - startedAt) / 1000));
            return formatDuration(diffSecs);
        }
        return '00:00:00';
    };

    const getLastScanned = () => {
        const d = new Date();
        const month = d.toLocaleString('en-US', { month: 'short' });
        const day = d.getDate();
        const year = d.getFullYear();
        let hours = d.getHours();
        const minutes = String(d.getMinutes()).padStart(2, '0');
        const ampm = hours >= 12 ? 'PM' : 'AM';
        hours = hours % 12;
        hours = hours ? hours : 12;
        return `${month} ${day}, ${year}, ${String(hours).padStart(2, '0')}:${minutes} ${ampm}`;
    };

    effectiveProgress.dbName = dbName;
    effectiveProgress.fileSize = getFileSize();
    effectiveProgress.lastScan = getLastScanned();
    effectiveProgress.analysisTime = getAnalysisTime();
    effectiveProgress.scanDuration = getAnalysisTime();

    // Migration scope (Step 1 checkboxes): hide categories the user did not select.
    const scope = getScope(state);
    const emptyCat = { status: 'complete', count: 0, items: [] };
    const scopedProgress = {
        ...effectiveProgress,
        tables: scope.database ? effectiveProgress.tables : emptyCat,
        hiddenTables: scope.database ? effectiveProgress.hiddenTables : emptyCat,
        queries: scope.backend ? effectiveProgress.queries : emptyCat,
        macros: scope.backend ? effectiveProgress.macros : emptyCat,
        vba: scope.backend ? effectiveProgress.vba : emptyCat,
        forms: scope.frontend ? effectiveProgress.forms : emptyCat,
        reports: scope.frontend ? effectiveProgress.reports : emptyCat,
    };
    if (activeTab !== 'Overview' && !isInScope(scope, activeTab)) {
        setTimeout(() => setActiveTab('Overview'), 0);
    }

    const isStillWaiting = !state.analysisComplete && isAnalyzing;

    if (isStillWaiting && (selectedFile || localSource)) {
        return (
            <div style={{ width: '100%', height: '100%', minHeight: '500px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <AnalysisProgressLoader
                    databaseName={dbName}
                    isComplete={state.analysisComplete}
                />
            </div>
        );
    }

    return (
        <div style={{ display: 'flex', flexDirection: 'column', height: '100%', width: '100%', overflow: 'hidden', boxSizing: 'border-box' }}>
            {/* Main Content Dashboard with Dynamic Auto-Fit Zooming */}
            <div style={{ 
                display: 'flex', flexDirection: 'column', gap: isAutoFit ? '0.75rem' : '1.25rem', flex: 1, 
                padding: '0.25rem 0.5rem 1.5rem 0.5rem', 
                overflowY: 'auto', overflowX: 'hidden', width: '100%', boxSizing: 'border-box',
                zoom: isAutoFit ? '85%' : '100%',
                transition: 'all 0.25s ease'
            }}>
                {activeTab !== 'Overview' ? (
                    <DiscoveryDetailView 
                        activeTab={activeTab} 
                        onBack={() => setActiveTab('Overview')} 
                        progress={effectiveProgress} 
                        result={analysisResult} 
                    />
                ) : (
                    <div className="d3-root" style={{ display: 'flex', flexDirection: 'column', gap: isAutoFit ? '0.75rem' : '1.25rem' }}>
                        {/* Top Header Row: title + pills on left, compact 3D cubes on right */}
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', width: '100%' }}>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', flex: '0 1 auto', minWidth: 0 }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                                {isSidebarCollapsed && (
                                    <button 
                                        onClick={() => setIsSidebarCollapsed(false)}
                                        title="Show Sidebar"
                                        style={{ display: 'flex', alignItems: 'center', gap: '0.375rem', padding: '0.5rem 0.75rem', borderRadius: '10px', border: '1px solid #e2e8f0', backgroundColor: '#ffffff', color: '#4f46e5', fontWeight: 600, fontSize: '0.8125rem', cursor: 'pointer', boxShadow: '0 2px 4px rgba(0,0,0,0.02)' }}
                                    >
                                        <PanelLeftOpen size={16} /> Show Sidebar
                                    </button>
                                )}
                                <div className="d3-title-icon"><Database size={24} /></div>
                                <div>
                                    <h2 style={{ fontSize: 'clamp(1.25rem, 2.2vw, 1.75rem)', fontWeight: 800, color: '#15133A', marginBottom: '0.125rem' }}>Discovery Overview</h2>
                                    <p style={{ color: '#64748B', fontSize: 'clamp(0.75rem, 1.2vw, 0.8125rem)' }}>Complete inventory of your MS Access application</p>
                                </div>
                            </div>
                            
                            {/* Horizontal metadata pill cards */}
                            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'nowrap' }}>
                                <div className="d3-glass d3-pill" style={{ flexShrink: 0 }}>
                                    <Database size={18} color="#1e293b" />
                                    <div style={{ display: 'flex', flexDirection: 'column' }}>
                                        <span className="d3-pill-label">Database</span>
                                        <span className="d3-pill-value">{dbName}</span>
                                    </div>
                                </div>
                                {/* <div className="card" style={{ padding: '0.4rem 0.875rem', borderRadius: '12px', border: '1px solid #e2e8f0', backgroundColor: '#ffffff', display: 'flex', flexDirection: 'column', width: 'auto', flexShrink: 0 }}>
                                    <span style={{ fontSize: '0.625rem', color: '#64748B', textTransform: 'uppercase', letterSpacing: '0.04em' }}>File Size</span>
                                    <span style={{ fontSize: '0.8125rem', fontWeight: 700, color: '#15133A', whiteSpace: 'nowrap' }}>{getFileSize()}</span>
                                </div> */}
                                <div className="d3-glass d3-pill" style={{ flexShrink: 0 }}>
                                    <Timer size={18} color="#1e293b" />
                                    <div style={{ display: 'flex', flexDirection: 'column' }}>
                                        <span className="d3-pill-label">Analysis Time</span>
                                        <span className="d3-pill-value">{getAnalysisTime()}</span>
                                    </div>
                                </div>
                                <div className="d3-glass d3-pill" style={{ flexShrink: 0 }}>
                                    <CalendarDays size={18} color="#1e293b" />
                                    <div style={{ display: 'flex', flexDirection: 'column' }}>
                                        <span className="d3-pill-label">Last Scanned</span>
                                        <span className="d3-pill-value">{getLastScanned()}</span>
                                    </div>
                                </div>
                                <div style={{ display: 'flex', gap: '0.375rem', alignItems: 'center' }}>
                                    <button
                                        onClick={handleDownloadBrd}
                                        disabled={brdLoading}
                                        title="Download BRD Report"
                                        style={{
                                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                                            backgroundColor: '#ffffff',
                                            color: '#3730A3',
                                            borderRadius: '12px', border: '1px solid #e2e8f0',
                                            padding: '0.55rem', width: '38px', height: '38px',
                                            cursor: brdLoading ? 'not-allowed' : 'pointer',
                                            opacity: brdLoading ? 0.5 : 1,
                                            boxShadow: '0 2px 4px rgba(0,0,0,0.02)',
                                            transition: 'all 0.15s ease'
                                        }}
                                    >
                                        <Download size={18} />
                                    </button>
                                    <button
                                        onClick={handleGenerateBrd}
                                        disabled={brdLoading}
                                        title="View Business Requirements Document"
                                        style={{
                                            display: 'flex', alignItems: 'center', gap: '0.375rem',
                                            backgroundColor: '#ffffff',
                                            color: '#3730A3',
                                            borderRadius: '12px', border: '1px solid #e2e8f0',
                                            padding: '0.55rem 0.875rem', fontSize: '0.8125rem', fontWeight: 700,
                                            cursor: brdLoading ? 'not-allowed' : 'pointer', whiteSpace: 'nowrap', flexShrink: 0,
                                            opacity: brdLoading ? 0.5 : 1,
                                            boxShadow: '0 2px 4px rgba(0,0,0,0.02)',
                                            transition: 'all 0.15s ease'
                                        }}
                                    >
                                        <ExternalLink size={15} />
                                        <span>{brdLoading ? 'Opening...' : 'View BRD'}</span>
                                    </button>
                                    <button
                                        onClick={openSettings}
                                        title="Settings (download / export credentials)"
                                        aria-label="Settings"
                                        style={{
                                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                                            backgroundColor: '#ffffff', color: '#3730A3',
                                            borderRadius: '12px', border: '1px solid #e2e8f0',
                                            padding: '0.55rem', width: '38px', height: '38px', cursor: 'pointer',
                                            boxShadow: '0 2px 4px rgba(0,0,0,0.02)', transition: 'all 0.15s ease'
                                        }}
                                    >
                                        <Settings size={18} />
                                    </button>
                                </div>
                            </div>
                        </div>
                        <div className="d3-stage d3-stage-compact" aria-hidden="true">
                            <div className="d3-block-wrap">
                                <div className="d3-cube3 access">
                                    <div className="f front d3-dbface">
                                        <Database className="d3-db-icon" />
                                        <span className="d3-db-badge">A</span>
                                    </div>
                                    <div className="f top" />
                                    <div className="f side" />
                                </div>
                                <div className="d3-platform access" />
                            </div>
                            <div className="d3-arrows"><span>›</span><span>›</span><span>›</span></div>
                            <div className="d3-block-wrap">
                                <div className="d3-cube3 react">
                                    <div className="f front"><Atom size={46} /></div>
                                    <div className="f top" />
                                    <div className="f side" />
                                </div>
                                <div className="d3-platform react" />
                            </div>
                        </div>
                        </div>

                        {/* Stat count row */}
                        <div className="d3-panels" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: isAutoFit ? '0.625rem' : '0.75rem', width: '100%' }}>
                            {scope.database && <StatCard title="Tables" value={effectiveProgress.tables.count} subtitle="Total Tables" icon={Database} iconColor="#6366f1" items={effectiveProgress.tables.items} onSelectTab={setActiveTab} />}
                            {scope.database && <StatCard title="Hidden Tables" value={effectiveProgress.hiddenTables.count} subtitle="Opt-in on Modernization · unchecked by default" icon={Database} iconColor="#64748b" items={effectiveProgress.hiddenTables.items} onSelectTab={setActiveTab} />}
                            {scope.backend && <StatCard title="Queries" value={effectiveProgress.queries.count} subtitle="Total Queries" icon={Database} iconColor="#10b981" items={effectiveProgress.queries.items} onSelectTab={setActiveTab} />}
                            {scope.frontend && <StatCard title="Forms" value={effectiveProgress.forms.count} subtitle="Total Forms" icon={Layout} iconColor="#f59e0b" items={effectiveProgress.forms.items} onSelectTab={setActiveTab} />}
                            {scope.frontend && <StatCard title="Reports" value={effectiveProgress.reports.count} subtitle="Total Reports" icon={FileText} iconColor="#3b82f6" items={effectiveProgress.reports.items} onSelectTab={setActiveTab} />}
                            {scope.backend && <StatCard title="Macros" value={effectiveProgress.macros.count} subtitle="Total Macros" icon={PlaySquare} iconColor="#ec4899" items={effectiveProgress.macros.items} onSelectTab={setActiveTab} />}
                            {scope.backend && <StatCard title="Modules" value={effectiveProgress.vba.count} subtitle="Total VBA Modules" icon={Code} iconColor="#6366f1" items={effectiveProgress.vba.items} onSelectTab={setActiveTab} />}
                        </div>

                        {/* Middle Cards Grid */}
                        <div className="d3-panels" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: isAutoFit ? '0.75rem' : '1rem', width: '100%' }}>
                            <ObjectDistributionChart data={scopedProgress} />
                            {scope.database && <TopTablesList progress={effectiveProgress} result={analysisResult} />}
                            <KeyInsights progress={scopedProgress} result={analysisResult} />
                        </div>

                        {/* Lower Middle Cards Grid */}
                        {scope.database && (
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))', gap: isAutoFit ? '0.75rem' : '1rem', width: '100%' }}>
                            <RelationshipDiagram data={effectiveProgress} />
                        </div>
                        )}

                        {/* Frontend objects (Forms / Reports) card view */}
                        {scope.frontend && (
                            <ObjectCardsDiagram
                                title="Frontend Objects"
                                subtitle="Forms and reports extracted from the Access file"
                                groups={[
                                    { kind: 'form', label: 'Forms', items: effectiveProgress.forms.items },
                                    { kind: 'report', label: 'Reports', items: effectiveProgress.reports.items },
                                ]}
                            />
                        )}

                        {/* Backend objects (Macros / VBA Modules) card view */}
                        {scope.backend && (
                            <ObjectCardsDiagram
                                title="Backend Logic Objects"
                                subtitle="Macros and VBA modules extracted from the Access file"
                                groups={[
                                    { kind: 'macro', label: 'Macros', items: effectiveProgress.macros.items },
                                    { kind: 'module', label: 'Modules', items: effectiveProgress.vba.items },
                                ]}
                            />
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
