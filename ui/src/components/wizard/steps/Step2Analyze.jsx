import React, { useEffect, useState, useCallback, useRef, useMemo } from 'react';
import { useWizard } from '../../../context/WizardContext';
import { createJob, createLocalJob, connectProgressWebSocket, getJob, getJobDiscovery, generateBrdReport, getBrdPreviewUrl, getBrdDownloadUrl, getBrdStatus, triggerFileDownload } from '../../../services/api';
import { parseAccessFile } from '../../../utils/accessParser';
import Access2JavaLoader from '../Access2JavaLoader';
// import DiscoverySidebar from './discovery/DiscoverySidebar';
import StatCard from './discovery/StatCard';
import ObjectDistributionChart from './discovery/ObjectDistributionChart';
import ComplexityScore from './discovery/ComplexityScore';
import KeyInsights from './discovery/KeyInsights';
import RelationshipDiagram from './discovery/RelationshipDiagram';
import ModernizedOutput from './discovery/ModernizedOutput';
import FileGenerationChart from './discovery/FileGenerationChart';
import TopComplexObjects from './discovery/TopComplexObjects';
import TopTablesList from './discovery/TopTablesList';
import DiscoverySummary from './discovery/DiscoverySummary';
import DiscoveryDetailView from './discovery/DiscoveryDetailView';
import { Database, Layout, FileText, PlaySquare, Code, CheckCircle2, PanelLeftOpen, Download, ExternalLink } from 'lucide-react';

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
    const activeJobIdRef = useRef(state.analysisJobId);
    const [ws, setWs] = useState(null);
    const [isAnalyzing, setIsAnalyzing] = useState(true);
    const [analysisError, setAnalysisError] = useState(null);
    const [brdLoading, setBrdLoading] = useState(false);
    const [brdError, setBrdError] = useState(null);
    const [brdReadyUrl, setBrdReadyUrl] = useState(null);
    const [liveStatusText, setLiveStatusText] = useState('Connecting to backend analysis engine...');
    const [dynamicTimeDisplay, setDynamicTimeDisplay] = useState('');
    const analysisStartTimestampRef = useRef(state.analysisStartTime || Date.now());

    // Sync activeJobIdRef on job change and resume BRD if completed
    useEffect(() => {
        activeJobIdRef.current = state.analysisJobId;
        setBrdReadyUrl(null);
        setBrdError(null);

        if (state.analysisJobId) {
            getBrdStatus(state.analysisJobId).then((data) => {
                if (data && data.status === 'completed') {
                    setBrdReadyUrl(data.preview_url || getBrdPreviewUrl(state.analysisJobId));
                }
            }).catch((e) => console.debug('Initial BRD status check notice:', e));
        } else {
            startedRef.current = false;
            hasFetchedDiscoveryRef.current = false;
            setParsedData(null);
        }
    }, [state.analysisJobId]);

    const getDbName = () => {
        if (selectedFile?.name) return selectedFile.name;
        if (fileMetadata?.name) return fileMetadata.name;
        if (localSource?.path) {
            const parts = localSource.path.split(/[/\\]/);
            return parts[parts.length - 1];
        }
        return 'AccessDatabase.accdb';
    };

    const dbName = getDbName();

    // Bounded status monitoring with real-time feedback to pre-opened tab
    const pollBrdStatusUntilDone = async (jobId, newTab = null) => {
        const POLL_INTERVAL_MS = 1500;
        const MAX_MONITOR_MS = 180000; // 3 minutes bounded monitoring
        const startTimestamp = Date.now();

        while (Date.now() - startTimestamp < MAX_MONITOR_MS) {
            await new Promise((resolve) => setTimeout(resolve, POLL_INTERVAL_MS));
            try {
                const statusData = await getBrdStatus(jobId);

                // Keep pre-opened tab informed of live progress
                if (newTab && !newTab.closed) {
                    try {
                        const statusEl = newTab.document.getElementById('brd-status-text');
                        if (statusEl && statusData.stage_message) {
                            statusEl.innerText = statusData.stage_message;
                        }
                    } catch {}
                }

                if (statusData.status === 'completed') {
                    const previewUrl = statusData.preview_url || getBrdPreviewUrl(jobId);
                    setBrdReadyUrl(previewUrl);

                    if (newTab) {
                        if (!newTab.closed) {
                            try {
                                newTab.location.href = previewUrl;
                            } catch {}
                        } else {
                            setBrdError('BRD generated successfully! Pop-up was blocked or the preview tab was closed. Use the "Open BRD Document" link below.');
                        }
                    }
                    return { success: true, previewUrl, downloadUrl: statusData.download_url };
                }

                if (statusData.status === 'failed') {
                    if (newTab && !newTab.closed) {
                        try { newTab.close(); } catch {}
                    }
                    const errorMsg = statusData.error || 'Unable to generate the BRD report. Please retry.';
                    setBrdError(errorMsg);
                    return { success: false, error: errorMsg };
                }
            } catch (err) {
                console.warn('BRD status polling warning:', err);
            }
        }

        // Monitoring timeout reached without failure: server is still actively working
        const monitorTimeoutMsg = 'BRD generation is still running on the server. Please check back shortly or retry.';
        setBrdError(monitorTimeoutMsg);
        if (newTab && !newTab.closed) {
            try {
                const statusEl = newTab.document.getElementById('brd-status-text');
                if (statusEl) {
                    statusEl.innerText = 'Synthesis still processing on server. Please check back shortly...';
                }
            } catch {}
        }
        return { success: false, error: monitorTimeoutMsg, timedOut: true };
    };

    const handleGenerateBrd = async () => {
        // Prevent duplicate concurrent requests
        if (brdLoading) return;
        if (!state.analysisJobId) {
            setBrdError('Complete the analysis before opening the BRD.');
            return;
        }

        // Fast path: if artifact already verified and ready for this job, open immediately
        if (brdReadyUrl) {
            window.open(brdReadyUrl, '_blank');
            return;
        }

        setBrdLoading(true);
        setBrdError(null);

        // Pre-open a blank tab synchronously within user click event to prevent browser popup blocking
        let newTab = null;
        try {
            newTab = window.open('about:blank', '_blank');
            if (newTab) {
                newTab.document.title = 'Generating BRD…';
                newTab.document.body.innerHTML = `
                    <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh;font-family:system-ui,-apple-system,sans-serif;color:#3730A3;background:#F8FAFC;text-align:center;padding:2rem;">
                        <div style="width:36px;height:36px;border:3px solid #C7D2FE;border-top-color:#4F46E5;border-radius:50%;animation:spin 1s linear infinite;margin-bottom:1rem;"></div>
                        <h2 style="margin:0 0 0.5rem;font-size:1.2rem;font-weight:700;">Generating BRD Report…</h2>
                        <p id="brd-status-text" style="margin:0;color:#6B7280;font-size:0.875rem;">Synthesizing project facts and active target specifications.</p>
                        <style>@keyframes spin{to{transform:rotate(360deg)}}</style>
                    </div>`;
            }
        } catch (e) {
            console.warn('Popup window.open failed:', e);
        }

        try {
            const genRes = await generateBrdReport(state.analysisJobId);
            if (genRes.status === 'completed') {
                const previewUrl = genRes.preview_url || getBrdPreviewUrl(state.analysisJobId);
                setBrdReadyUrl(previewUrl);

                if (newTab && !newTab.closed) {
                    try {
                        newTab.location.href = previewUrl;
                    } catch {}
                } else {
                    setBrdError('BRD generated successfully! Pop-up was blocked or the preview tab was closed. Use the "Open BRD Document" link below.');
                }
            } else if (genRes.status === 'generating') {
                await pollBrdStatusUntilDone(state.analysisJobId, newTab);
            } else {
                throw new Error(genRes.detail || 'Unable to generate the BRD report. Please retry.');
            }
        } catch (error) {
            if (newTab && !newTab.closed) {
                try { newTab.close(); } catch {}
            }
            setBrdError(error.message || 'Unable to generate the BRD report. Please retry.');
        } finally {
            setBrdLoading(false);
        }
    };

    const handleDownloadBrd = async () => {
        // Prevent duplicate concurrent requests
        if (brdLoading) return;
        if (!state.analysisJobId) {
            setBrdError('Complete the analysis before downloading the BRD.');
            return;
        }

        // Fast path: if artifact already verified and ready, download immediately via direct link trigger
        if (brdReadyUrl) {
            triggerFileDownload(getBrdDownloadUrl(state.analysisJobId));
            return;
        }

        setBrdLoading(true);
        setBrdError(null);

        try {
            const genRes = await generateBrdReport(state.analysisJobId);
            if (genRes.status === 'completed') {
                const previewUrl = genRes.preview_url || getBrdPreviewUrl(state.analysisJobId);
                setBrdReadyUrl(previewUrl);
                triggerFileDownload(getBrdDownloadUrl(state.analysisJobId));
            } else if (genRes.status === 'generating') {
                const pollRes = await pollBrdStatusUntilDone(state.analysisJobId, null);
                if (pollRes.success) {
                    triggerFileDownload(getBrdDownloadUrl(state.analysisJobId));
                }
            } else {
                throw new Error(genRes.detail || 'Unable to generate the BRD report. Please retry.');
            }
        } catch (error) {
            setBrdError(error.message || 'Unable to download the BRD report. Please retry.');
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
        if (selectedFile && !parsedData) {
            parseAccessFile(selectedFile).then(data => {
                if (data) {
                    setParsedData(data);
                    // Only provide initial speculative baseline if backend result is not yet available
                    if (!state.analysisComplete && !state.analysisResult) {
                        actions.updateAnalysisProgress(data);
                    }
                }
            }).catch(e => console.warn('Binary parser notice:', e));
        }
    }, [selectedFile, parsedData, actions, state.analysisComplete, state.analysisResult]);

    // Finalize discovery completion and freeze exact duration
    const finalizeAnalysisCompletion = useCallback(async (jobId) => {
        if (!jobId) return;
        const completedAt = Date.now();
        const startedAt = state.analysisStartedAt || state.analysisStartTime || analysisStartTimestampRef.current;
        const durationSecs = Math.max(1, Math.floor((completedAt - startedAt) / 1000));
        const finalDuration = formatDuration(durationSecs);

        try {
            const discovery = await getJobDiscovery(jobId);
            if (jobId !== activeJobIdRef.current) return;
            if (discovery) {
                actions.setAnalysisResult(discovery);
                actions.updateAnalysisProgress({
                    tables: { count: discovery.statistics?.tables ?? (Array.isArray(discovery.tables) ? discovery.tables.length : 0), status: 'completed', items: discovery.tables || [] },
                    queries: { count: discovery.statistics?.queries ?? (Array.isArray(discovery.queries) ? discovery.queries.length : 0), status: 'completed', items: discovery.queries || [] },
                    forms: { count: discovery.statistics?.forms ?? (Array.isArray(discovery.forms) ? discovery.forms.length : 0), status: 'completed', items: discovery.forms || [] },
                    reports: { count: discovery.statistics?.reports ?? (Array.isArray(discovery.reports) ? discovery.reports.length : 0), status: 'completed', items: discovery.reports || [] },
                    macros: { count: discovery.statistics?.macros ?? (Array.isArray(discovery.macros) ? discovery.macros.length : 0), status: 'completed', items: discovery.macros || [] },
                    vba: { count: discovery.statistics?.vba_modules ?? discovery.statistics?.vba ?? (Array.isArray(discovery.modules) ? discovery.modules.length : 0), status: 'completed', items: discovery.modules || [] },
                    dependencies: { count: discovery.statistics?.dependencies ?? 0, status: 'completed' },
                });
            }
        } catch (err) {
            console.warn('Failed to fetch job discovery:', err);
        }

        if (typeof actions.completeAnalysisTimer === 'function') {
            actions.completeAnalysisTimer(completedAt, finalDuration);
        } else if (typeof actions.setAnalysisDuration === 'function') {
            actions.setAnalysisDuration(finalDuration);
            actions.setAnalysisComplete(true);
        }
        setDynamicTimeDisplay(finalDuration);
        setIsAnalyzing(false);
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
        if (!message) return;
        if (message.id && activeJobIdRef.current && message.id !== activeJobIdRef.current) return;

        const { state: jobState, statistics, message: statusMsg, stage } = message;
        const normalizedJobState = String(jobState || '').toLowerCase();

        if (statusMsg || stage) {
            setLiveStatusText(statusMsg || `Analyzing ${stage}...`);
        }

        if (statistics) {
            const buildItems = (arr) => (Array.isArray(arr) && arr.length > 0 ? arr : undefined);
            actions.updateAnalysisProgress({
                tables: { count: statistics.tables ?? 0, status: 'completed', items: buildItems(statistics.table_names) },
                queries: { count: statistics.queries ?? 0, status: 'completed', items: buildItems(statistics.query_names) },
                forms: { count: statistics.forms ?? 0, status: 'completed', items: buildItems(statistics.form_names) },
                reports: { count: statistics.reports ?? 0, status: 'completed', items: buildItems(statistics.report_names) },
                macros: { count: statistics.macros ?? 0, status: 'completed', items: buildItems(statistics.macro_names) },
                vba: { count: statistics.vba_modules ?? statistics.vba ?? 0, status: 'completed', items: buildItems(statistics.module_names) },
                dependencies: { count: statistics.dependencies ?? 0, status: 'completed' },
            });
        }

        const isFinishedAnalyzing = [
            'supportability_analyzed',
            'generating_database',
            'generating_backend',
            'generating_frontend',
            'generating_reports',
            'validating_build',
            'self_healing_repair',
            'completed'
        ].includes(normalizedJobState) || (message.percentage && message.percentage >= 48);

        if (isFinishedAnalyzing) {
            finalizeAnalysisCompletion(message.id || activeJobIdRef.current);
        }

        if (normalizedJobState === 'failed') {
            setAnalysisError(message.error || 'Analysis failed');
            setIsAnalyzing(false);
        }
    }, [actions, finalizeAnalysisCompletion]);

    // Step 2 Lifecycle Part 1: Start conversion job on mount if no active job ID
    useEffect(() => {
        if ((selectedFile || localSource) && !state.analysisJobId) {
            if (startedRef.current) return;
            startedRef.current = true;
            setIsAnalyzing(true);
            setAnalysisError(null);

            const runCreate = async () => {
                try {
                    const config = state.config || {};
                    const job = localSource
                        ? await createLocalJob(localSource.path, config)
                        : selectedFile
                            ? await createJob(selectedFile, config)
                            : null;

                    if (job && job.id) {
                        actions.setAnalysisJob(job.id);
                    } else {
                        setTimeout(() => {
                            actions.setAnalysisComplete(true);
                            setIsAnalyzing(false);
                        }, 4000);
                    }
                } catch (err) {
                    console.warn('Backend job notice (using local binary scan):', err.message);
                    setAnalysisError(err.message || 'Failed to start conversion job');
                    setIsAnalyzing(false);
                }
            };

            runCreate();
        }
    }, [selectedFile, localSource, state.analysisJobId, state.config, actions]);

    // Step 2 Lifecycle Part 2: Dedicated job monitoring (Polling + WebSocket)
    useEffect(() => {
        const jobId = state.analysisJobId;
        if (!jobId) return;

        // If already completed and has matching discovery, avoid duplicate monitoring
        if (state.analysisComplete && analysisResult && analysisResult.job_id === jobId) {
            setIsAnalyzing(false);
            return;
        }

        let isMounted = true;
        let pollingTimer = null;
        let websocket = null;

        const checkJobStatus = async () => {
            try {
                const updatedJob = await getJob(jobId);
                if (!isMounted || !updatedJob) return;
                processJobUpdate(updatedJob);
                const normalizedJobState = String(updatedJob.state || '').toLowerCase();
                const isFinishedAnalyzing = [
                    'supportability_analyzed',
                    'generating_database',
                    'generating_backend',
                    'generating_frontend',
                    'generating_reports',
                    'validating_build',
                    'self_healing_repair',
                    'completed'
                ].includes(normalizedJobState) || (updatedJob.percentage && updatedJob.percentage >= 48);

                if (isFinishedAnalyzing) {
                    if (pollingTimer) clearInterval(pollingTimer);
                    finalizeAnalysisCompletion(jobId);
                } else if (normalizedJobState === 'failed') {
                    if (pollingTimer) clearInterval(pollingTimer);
                    if (typeof actions.failAnalysisTimer === 'function') {
                        actions.failAnalysisTimer(updatedJob.error || 'Analysis failed');
                    }
                    setAnalysisError(updatedJob.error || 'Analysis failed');
                    setIsAnalyzing(false);
                }
            } catch (e) {
                // transient polling error
            }
        };

        // Immediate poll right away
        checkJobStatus();

        // WebSocket stream connection
        try {
            websocket = connectProgressWebSocket(jobId, (msg) => {
                if (isMounted) {
                    processJobUpdate(msg);
                    const normalizedJobState = String(msg.state || '').toLowerCase();
                    const isFinishedAnalyzing = [
                        'supportability_analyzed',
                        'generating_database',
                        'generating_backend',
                        'generating_frontend',
                        'generating_reports',
                        'validating_build',
                        'self_healing_repair',
                        'completed'
                    ].includes(normalizedJobState) || (msg.percentage && msg.percentage >= 48);

                    if (isFinishedAnalyzing) {
                        if (pollingTimer) clearInterval(pollingTimer);
                        finalizeAnalysisCompletion(jobId);
                    }
                }
            });
            setWs(websocket);
        } catch (e) {
            console.debug('WebSocket connection notice:', e);
        }

        // Reliable backup polling every 1.5s
        pollingTimer = setInterval(checkJobStatus, 1500);

        return () => {
            isMounted = false;
            if (pollingTimer) clearInterval(pollingTimer);
            if (websocket) {
                try { websocket.close(); } catch {}
            }
        };
    }, [state.analysisJobId, state.analysisComplete, analysisResult, processJobUpdate, finalizeAnalysisCompletion, actions]);

    // Authoritative dynamic counts: analysisResult is the single source of truth
    const getCount = (key) => {
        // 1. Authoritative Backend Analysis Result (Highest Priority)
        if (analysisResult) {
            if (key === 'vba') {
                if (analysisResult.statistics?.vba_modules !== undefined) return analysisResult.statistics.vba_modules;
                if (analysisResult.statistics?.vba !== undefined) return analysisResult.statistics.vba;
                if (Array.isArray(analysisResult.modules)) return analysisResult.modules.length;
            } else {
                if (analysisResult.statistics?.[key] !== undefined) return analysisResult.statistics[key];
                if (Array.isArray(analysisResult[key])) return analysisResult[key].length;
            }
        }

        // 2. Live progress updates from backend polling / WebSocket
        if (analysisProgress?.[key]?.count !== undefined && analysisProgress[key].count !== 0) {
            return analysisProgress[key].count;
        }
        if (analysisProgress?.[key]?.items && Array.isArray(analysisProgress[key].items) && analysisProgress[key].items.length > 0) {
            return analysisProgress[key].items.length;
        }

        // 3. Fallback client-side regex binary scan ONLY if backend has not finished
        if (parsedData?.[key]?.count !== undefined && !state.analysisComplete) {
            return parsedData[key].count;
        }

        // 4. Default to analysisProgress count
        if (analysisProgress?.[key]?.count !== undefined) {
            return analysisProgress[key].count;
        }

        return 0;
    };

    const getItems = (key) => {
        // 1. Authoritative Backend Analysis Result (Highest Priority)
        if (analysisResult) {
            if (key === 'vba') {
                if (Array.isArray(analysisResult.modules) && analysisResult.modules.length > 0) return analysisResult.modules;
                if (Array.isArray(analysisResult.vba) && analysisResult.vba.length > 0) return analysisResult.vba;
            } else if (Array.isArray(analysisResult[key]) && analysisResult[key].length > 0) {
                return analysisResult[key];
            }
        }

        // 2. Live progress updates from backend polling / WebSocket
        if (analysisProgress?.[key]?.items && Array.isArray(analysisProgress[key].items) && analysisProgress[key].items.length > 0) {
            return analysisProgress[key].items;
        }

        // 3. Fallback client-side regex scan ONLY if backend has not finished
        if (parsedData?.[key]?.items && Array.isArray(parsedData[key].items) && parsedData[key].items.length > 0 && !state.analysisComplete) {
            return parsedData[key].items;
        }

        return [];
    };

    const migrationScope = state.migrationScope || { frontend: true, backend: true, database: true };

    const effectiveProgress = {
        tables: {
            count: migrationScope.database ? getCount('tables') : 0,
            items: migrationScope.database ? getItems('tables') : []
        },
        queries: {
            count: migrationScope.database ? getCount('queries') : 0,
            items: migrationScope.database ? getItems('queries') : []
        },
        forms: {
            count: migrationScope.frontend ? getCount('forms') : 0,
            items: migrationScope.frontend ? getItems('forms') : []
        },
        reports: {
            count: migrationScope.frontend ? getCount('reports') : 0,
            items: migrationScope.frontend ? getItems('reports') : []
        },
        macros: {
            count: migrationScope.backend ? getCount('macros') : 0,
            items: migrationScope.backend ? getItems('macros') : []
        },
        vba: {
            count: migrationScope.backend ? getCount('vba') : 0,
            items: migrationScope.backend ? getItems('vba') : []
        },
        relationships: migrationScope.database ? (analysisResult?.relationships || []) : []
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

    const isStillWaiting = !state.analysisComplete && isAnalyzing;

    if (isStillWaiting && (selectedFile || localSource)) {
        return (
            <div style={{ width: '100%', height: '100%', minHeight: '500px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Access2JavaLoader 
                    isVisible={true}
                    databaseName={dbName}
                    fileSize={getFileSize()}
                    scannedData={effectiveProgress}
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
                    <>
                        {/* Top Header Row */}
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', width: '100%' }}>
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
                                <div>
                                    <h2 style={{ fontSize: 'clamp(1.125rem, 2vw, 1.375rem)', fontWeight: 800, color: '#15133A', marginBottom: '0.125rem' }}>Discovery Overview</h2>
                                    <p style={{ color: '#64748B', fontSize: 'clamp(0.75rem, 1.2vw, 0.8125rem)' }}>Complete inventory of your MS Access application</p>
                                </div>
                            </div>
                            
                            {/* Horizontal metadata pill cards */}
                            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'nowrap' }}>
                                <div className="card" style={{ padding: '0.4rem 0.875rem', borderRadius: '12px', border: '1px solid #e2e8f0', backgroundColor: '#ffffff', display: 'flex', flexDirection: 'column', width: 'auto', flexShrink: 0 }}>
                                    <span style={{ fontSize: '0.625rem', color: '#64748B', textTransform: 'uppercase', letterSpacing: '0.04em' }}>Database</span>
                                    <span style={{ fontSize: '0.8125rem', fontWeight: 700, color: '#15133A', whiteSpace: 'nowrap' }}>{dbName}</span>
                                </div>
                                {/* <div className="card" style={{ padding: '0.4rem 0.875rem', borderRadius: '12px', border: '1px solid #e2e8f0', backgroundColor: '#ffffff', display: 'flex', flexDirection: 'column', width: 'auto', flexShrink: 0 }}>
                                    <span style={{ fontSize: '0.625rem', color: '#64748B', textTransform: 'uppercase', letterSpacing: '0.04em' }}>File Size</span>
                                    <span style={{ fontSize: '0.8125rem', fontWeight: 700, color: '#15133A', whiteSpace: 'nowrap' }}>{getFileSize()}</span>
                                </div> */}
                                <div className="card" style={{ padding: '0.4rem 0.875rem', borderRadius: '12px', border: '1px solid #e2e8f0', backgroundColor: '#ffffff', display: 'flex', flexDirection: 'column', width: 'auto', flexShrink: 0 }}>
                                    <span style={{ fontSize: '0.625rem', color: '#64748B', textTransform: 'uppercase', letterSpacing: '0.04em' }}>Analysis Time</span>
                                    <span style={{ fontSize: '0.8125rem', fontWeight: 700, color: '#3730A3', whiteSpace: 'nowrap' }}>{getAnalysisTime()}</span>
                                </div>
                                <div className="card" style={{ padding: '0.4rem 0.875rem', borderRadius: '12px', border: '1px solid #e2e8f0', backgroundColor: '#ffffff', display: 'flex', flexDirection: 'column', width: 'auto', flexShrink: 0 }}>
                                    <span style={{ fontSize: '0.625rem', color: '#64748B', textTransform: 'uppercase', letterSpacing: '0.04em' }}>Last Scanned</span>
                                    <span style={{ fontSize: '0.8125rem', fontWeight: 700, color: '#15133A', whiteSpace: 'nowrap' }}>{getLastScanned()}</span>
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
                                </div>
                            </div>
                        </div>

                        {/* BRD Ready Visible Link Banner */}
                        {brdReadyUrl && (
                            <div style={{
                                padding: '0.625rem 1rem',
                                background: '#ecfdf5',
                                border: '1px solid #a7f3d0',
                                borderRadius: '10px',
                                color: '#065f46',
                                fontSize: '0.8125rem',
                                fontWeight: 500,
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'space-between',
                                width: '100%',
                                boxShadow: '0 1px 3px rgba(0,0,0,0.04)',
                            }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
                                    <span>📄 <strong>BRD Document Ready:</strong></span>
                                    <a
                                        href={brdReadyUrl}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        style={{
                                            color: '#047857',
                                            fontWeight: 700,
                                            textDecoration: 'underline',
                                            display: 'inline-flex',
                                            alignItems: 'center',
                                            gap: '0.25rem',
                                        }}
                                    >
                                        Open BRD Document ↗
                                    </a>
                                    <button
                                        onClick={handleDownloadBrd}
                                        style={{
                                            color: '#047857',
                                            fontWeight: 700,
                                            background: '#d1fae5',
                                            border: '1px solid #6ee7b7',
                                            borderRadius: '6px',
                                            padding: '0.25rem 0.6rem',
                                            cursor: 'pointer',
                                            display: 'inline-flex',
                                            alignItems: 'center',
                                            gap: '0.25rem',
                                            fontSize: '0.75rem',
                                        }}
                                        title="Download BRD Report (HTML)"
                                    >
                                        <Download size={13} /> Download BRD
                                    </button>
                                </div>
                                <button
                                    onClick={() => setBrdReadyUrl(null)}
                                    style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#065f46', fontWeight: 700, fontSize: '1rem', lineHeight: 1, padding: '0 0.25rem' }}
                                    title="Dismiss"
                                >×</button>
                            </div>
                        )}

                        {/* BRD Error Display */}
                        {brdError && (
                            <div style={{
                                padding: '0.625rem 1rem',
                                background: '#fef2f2',
                                border: '1px solid #fecaca',
                                borderRadius: '10px',
                                color: '#b91c1c',
                                fontSize: '0.8125rem',
                                fontWeight: 500,
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'space-between',
                                width: '100%',
                            }}>
                                <span>⚠️ {brdError}</span>
                                <button
                                    onClick={() => setBrdError(null)}
                                    style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#b91c1c', fontWeight: 700, fontSize: '1rem', lineHeight: 1, padding: '0 0.25rem' }}
                                >×</button>
                            </div>
                        )}

                        {/* Target Scope Switcher / Filter Bar */}
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', margin: '0.75rem 0', background: '#ffffff', padding: '0.75rem 1.25rem', borderRadius: '12px', border: '1px solid #e2e8f0', boxShadow: '0 1px 3px rgba(0,0,0,0.05)', flexWrap: 'wrap', gap: '0.75rem', width: '100%', boxSizing: 'border-box' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <span style={{ fontSize: '0.78rem', fontWeight: 800, color: '#334155', textTransform: 'uppercase', letterSpacing: '0.04em' }}>Discovery Scope:</span>
                                <span style={{ fontSize: '0.7rem', color: '#64748b' }}>(Show inventory for selected tiers)</span>
                            </div>
                            <div style={{ display: 'flex', gap: '0.5rem' }}>
                                {[
                                    { key: 'frontend', label: 'Frontend (Forms & Reports)', icon: '⚛️', color: '#0284c7', bg: '#e0f2fe' },
                                    { key: 'backend', label: 'Backend (Macros & Modules)', icon: '☕', color: '#d97706', bg: '#fef3c7' },
                                    { key: 'database', label: 'Database (Tables & Queries)', icon: '🗄️', color: '#059669', bg: '#dcfce7' },
                                ].map(item => {
                                    const isSelected = migrationScope[item.key];
                                    return (
                                        <button
                                            key={item.key}
                                            type="button"
                                            onClick={() => {
                                                const activeCount = [migrationScope.frontend, migrationScope.backend, migrationScope.database].filter(Boolean).length;
                                                if (isSelected && activeCount <= 1) return;
                                                actions.setMigrationScope({ [item.key]: !isSelected });
                                            }}
                                            style={{
                                                display: 'inline-flex',
                                                alignItems: 'center',
                                                gap: '0.4rem',
                                                padding: '0.35rem 0.75rem',
                                                borderRadius: '18px',
                                                fontSize: '0.78rem',
                                                fontWeight: 700,
                                                border: isSelected ? `2px solid ${item.color}` : '1.5px dashed #cbd5e1',
                                                background: isSelected ? item.bg : '#f8fafc',
                                                color: isSelected ? item.color : '#94a3b8',
                                                cursor: 'pointer',
                                                transition: 'all 0.15s ease-in-out'
                                            }}
                                        >
                                            <span>{item.icon}</span>
                                            <span>{item.label}</span>
                                            <span style={{
                                                width: '16px', height: '16px', borderRadius: '50%',
                                                background: isSelected ? item.color : '#cbd5e1',
                                                color: '#fff', fontSize: '0.6rem', display: 'inline-flex',
                                                alignItems: 'center', justifyContent: 'center', marginLeft: '0.15rem'
                                            }}>
                                                {isSelected ? '✓' : '+'}
                                            </span>
                                        </button>
                                    );
                                })}
                            </div>
                        </div>

                        {/* Stat Cards Grid - 100% Dynamic */}
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: isAutoFit ? '0.625rem' : '0.875rem', width: '100%' }}>
                            {migrationScope.database && (
                                <>
                                    <StatCard title="Tables" value={effectiveProgress.tables.count} subtitle="Total Tables" icon={Database} iconColor="#6366f1" items={effectiveProgress.tables.items} onSelectTab={setActiveTab} />
                                    <StatCard title="Queries" value={effectiveProgress.queries.count} subtitle="Total Queries" icon={Database} iconColor="#10b981" items={effectiveProgress.queries.items} onSelectTab={setActiveTab} />
                                </>
                            )}
                            {migrationScope.frontend && (
                                <>
                                    <StatCard title="Forms" value={effectiveProgress.forms.count} subtitle="Total Forms" icon={Layout} iconColor="#f59e0b" items={effectiveProgress.forms.items} onSelectTab={setActiveTab} />
                                    <StatCard title="Reports" value={effectiveProgress.reports.count} subtitle="Total Reports" icon={FileText} iconColor="#3b82f6" items={effectiveProgress.reports.items} onSelectTab={setActiveTab} />
                                </>
                            )}
                            {migrationScope.backend && (
                                <>
                                    <StatCard title="Macros" value={effectiveProgress.macros.count} subtitle="Total Macros" icon={PlaySquare} iconColor="#ec4899" items={effectiveProgress.macros.items} onSelectTab={setActiveTab} />
                                    <StatCard title="Modules" value={effectiveProgress.vba.count} subtitle="Total VBA Modules" icon={Code} iconColor="#6366f1" items={effectiveProgress.vba.items} onSelectTab={setActiveTab} />
                                </>
                            )}
                        </div>

                        {/* Middle Cards Grid */}
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: isAutoFit ? '0.75rem' : '1rem', width: '100%' }}>
                            <ObjectDistributionChart data={effectiveProgress} />
                            {migrationScope.database && (
                                <TopTablesList progress={effectiveProgress} result={analysisResult} />
                            )}
                            <KeyInsights progress={effectiveProgress} result={analysisResult} scope={migrationScope} />
                        </div>

                        {/* Lower Middle Cards Grid */}
                        {migrationScope.database && (
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))', gap: isAutoFit ? '0.75rem' : '1rem', width: '100%' }}>
                                <RelationshipDiagram data={effectiveProgress} />
                            </div>
                        )}
                    </>
                )}
            </div>
        </div>
    );
}
