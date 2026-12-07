/**
 * API service layer for the MS Access Converter Wizard.
 * Communicates with the FastAPI backend.
 */

const configuredApiUrl = (
    import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL || ''
).trim().replace(/\/+$/, '');
const apiOrigin = configuredApiUrl
    ? (/^https?:\/\//i.test(configuredApiUrl)
        ? configuredApiUrl
        : configuredApiUrl.startsWith('/')
            ? configuredApiUrl
            : `${typeof window === 'undefined' ? 'https:' : window.location.protocol}//${configuredApiUrl}`)
    : '';
const apiRoot = apiOrigin.replace(/\/api$/i, '').replace(/\/+$/, '');
export const API_BASE_URL = apiRoot ? `${apiRoot}/api` : '/api';

/**
 * Fetch wrapper with HTTP status and JSON response validation.
 */
export async function apiFetch(endpoint, options = {}, responseType = 'json', { allowStatuses = [] } = {}) {
    const url = `${API_BASE_URL}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;
    const response = await fetch(url, options);

    if (!response.ok && !allowStatuses.includes(response.status)) {
        let detail = '';
        try {
            const errorData = await response.clone().json();
            detail = errorData?.detail || errorData?.error || '';
        } catch {
            detail = (await response.text()).trim().slice(0, 500);
        }
        throw new Error(detail || `API request failed with HTTP ${response.status}`);
    }

    if (response.ok && responseType === 'json') {
        const contentType = response.headers.get('content-type') || '';
        if (!/(?:application|text)\/(?:[\w.-]+\+)?json\b/i.test(contentType)) {
            throw new Error(`Invalid JSON response from ${endpoint}: received ${contentType || 'no content type'}`);
        }
        try {
            const body = await response.clone().json();
            if (body === null || typeof body !== 'object') {
                throw new Error('Expected a JSON object or array');
            }
        } catch (error) {
            throw new Error(`Invalid JSON response from ${endpoint}: ${error.message}`);
        }
    }

    return response;
}

// --- Job Endpoints ---

// --- Operations / LLM usage ---

export async function getOpsSummary() {
    return (await apiFetch('/ops/summary')).json();
}

export async function getOpsJobs(limit = 20) {
    return (await apiFetch(`/ops/jobs?limit=${limit}`)).json();
}

export async function getLlmCalls(jobId = null, limit = 30) {
    const q = jobId ? `?job_id=${encodeURIComponent(jobId)}&limit=${limit}` : `?limit=${limit}`;
    return (await apiFetch(`/ops/llm-calls${q}`)).json();
}

export async function printOpsToTerminal() {
    return (await apiFetch('/ops/print', { method: 'POST' })).json();
}

export async function forgotPassword(email) {
    const response = await apiFetch('/auth/forgot-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email }),
    });
    return response.json();
}

export async function resetPassword(token, newPassword) {
    const response = await apiFetch('/auth/reset-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token, new_password: newPassword }),
    });
    return response.json();
}

export async function getVersions() {
    const response = await apiFetch('/versions');
    return response.json();
}

export async function createJob(file, config, companionFile = null) {
    // Standalone VBA sources (.bas/.cls/.frm/.txt/.vba/.zip) use their own endpoint.
    if (file?.vbaBundle?.length) {
        return createVbaJob(file.vbaBundle, config);
    }
    const formData = new FormData();
    formData.append('file', file);
    if (companionFile) formData.append('companion_file', companionFile);
    formData.append('config_json', JSON.stringify(config));

    const response = await apiFetch(`/jobs`, {
        method: 'POST',
        body: formData,
    });

    return response.json();
}

export async function createVbaJob(files, config) {
    const formData = new FormData();
    files.forEach(f => formData.append('files', f));
    formData.append('config_json', JSON.stringify(config));
    const response = await apiFetch(`/jobs/vba`, { method: 'POST', body: formData });
    return response.json();
}

export async function getLocalAccessCapability() {
    const response = await apiFetch('/local-access/capability');
    return response.json();
}

export async function listLocalAccessSources() {
    const response = await apiFetch('/local-access/sources');
    return response.json();
}

export async function validateLocalPath(path) {
    const response = await apiFetch('/local-access/validate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path }),
    });
    return response.json();
}

export async function createLocalJob(path, config) {
    const response = await apiFetch('/jobs/local', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            path,
            config: config,
        }),
    });
    return response.json();
}

// Regenerate from an already-analysed job (skips MS Access extraction).
export async function regenerateJob(jobId, config) {
    const response = await apiFetch(`/jobs/${jobId}/regenerate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ config }),
    });
    return response.json();
}

export async function getJob(jobId) {
    const response = await apiFetch(`/jobs/${encodeURIComponent(jobId)}`);
    return response.json();
}

export async function listJobs(limit = 50) {
    const response = await apiFetch(`/jobs?limit=${limit}`);
    return response.json();
}

export async function getReport(jobId) {
    const response = await apiFetch(`/jobs/${jobId}/report`);
    return response.json();
}

export async function getVerification(jobId, detail = false) {
    const response = await apiFetch(`/jobs/${jobId}/verification${detail ? '?detail=true' : ''}`);
    return response.json();
}

/** Execute verification; `ui` also runs the Selenium browser verification (same engine as the CLI --ui). */
export async function runVerification(jobId, rerun = '', ui = false) {
    const params = new URLSearchParams();
    if (rerun) params.set('rerun', rerun);
    if (ui) params.set('ui', 'true');
    const qs = params.toString();
    const response = await apiFetch(`/jobs/${jobId}/verification/run${qs ? `?${qs}` : ''}`, { method: 'POST' });
    return response.json();
}

/** URL of a screenshot captured by the browser verification of one run (names come from the stored run). */
export function verificationScreenshotUrl(jobId, runId, name) {
    return `${API_BASE_URL}/jobs/${encodeURIComponent(jobId)}/verification/screenshot/${encodeURIComponent(runId)}/${encodeURIComponent(name)}`;
}

/** Self-contained HTML verification report (screenshots embedded) of the latest run. */
export function verificationReportUrl(jobId, download = false) {
    return `${API_BASE_URL}/jobs/${encodeURIComponent(jobId)}/verification/report${download ? '?download=true' : ''}`;
}

export function downloadResult(jobId, projectName = 'ConvertedApplication') {
    const url = `${API_BASE_URL}/jobs/${encodeURIComponent(jobId)}/download`;
    const a = document.createElement('a');
    a.href = url;
    a.download = `${projectName || 'ConvertedApplication'}.zip`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
}

/**
 * Get full real extracted discovery objects (tables, queries, forms, reports, macros, modules)
 * Corresponds to GET /api/jobs/{job_id}/discovery
 */
export async function getJobDiscovery(jobId) {
    const response = await apiFetch(`/jobs/${encodeURIComponent(jobId)}/discovery`);
    const discovery = await response.json();
    if (discovery && typeof discovery === 'object') {
        const stats = { ...(discovery.statistics || {}) };
        const pairs = [['tables', 'tables'], ['hidden_tables', 'hidden_tables'], ['system_tables', 'system_tables'], ['queries', 'queries'], ['forms', 'forms'],
                       ['reports', 'reports'], ['macros', 'macros'], ['vba_modules', 'modules']];
        for (const [statKey, listKey] of pairs) {
            if (Array.isArray(discovery[listKey])) stats[statKey] = discovery[listKey].length;
        }
        discovery.statistics = stats;
    }
    return discovery;
}

/**
 * List all generated files for a job.
 */
export async function listJobFiles(jobId) {
    const response = await apiFetch(`/jobs/${encodeURIComponent(jobId)}/files`);
    return response.json();
}

/**
 * Get content of a specific generated file.
 */
export async function getFileContent(jobId, path) {
    for (let attempt = 0; attempt < 4; attempt++) {
        const response = await apiFetch(
            `/jobs/${encodeURIComponent(jobId)}/file-content?path=${encodeURIComponent(path)}`,
            {},
            'json',
            { allowStatuses: [429] },
        );
        if (response.status === 429) {
            const wait = Number(response.headers.get('Retry-After')) || 1;
            await new Promise((r) => setTimeout(r, Math.min(wait, 5) * 1000));
            continue;
        }
        if (!response.ok) {
            throw new Error('Failed to fetch file content');
        }
        return response.json();
    }
    throw new Error('Failed to fetch file content (rate limited)');
}

/**
 * Fetch a deterministically generated SQL file (schema.sql = DDL only,
 * data.sql = INSERT data) built by Python from the job's schema.sql (no LLM).
 */
export async function getGeneratedSql(jobId, fileName, sampleRows = 5) {
    const response = await apiFetch(
        `/jobs/${encodeURIComponent(jobId)}/sql/${encodeURIComponent(fileName)}?sample_rows=${sampleRows}`,
        {},
        'text',
    );
    return response.text();
}

/**
 * Real extracted Access rows ({table: [rows]}) used to power the UI preview.
 */
export async function getJobPreviewData(jobId) {
    const response = await apiFetch(`/jobs/${encodeURIComponent(jobId)}/preview-data`);
    const json = await response.json();
    return json.tables || {};
}

/**
 * Recursively fetch all generated frontend source files and contents for Sandpack.
 */
export async function getJobFrontendFiles(jobId) {
    const fileCategories = await listJobFiles(jobId);
    const frontendTree = fileCategories.frontend || [];

    const collectFiles = (nodes) => {
        let files = [];
        for (const node of nodes) {
            if (node.type === 'file') {
                files.push(node);
            } else if (node.type === 'directory' && node.children) {
                files = files.concat(collectFiles(node.children));
            }
        }
        return files;
    };

    const fileList = collectFiles(frontendTree);
    if (fileList.length === 0) {
        return {};
    }

    const loadOne = async (file) => {
        try {
            const res = await getFileContent(jobId, file.path);
            let cleanPath = String(file.path).replace(/^frontend[/\\]/, '').replace(/\\/g, '/');
            if (!cleanPath.startsWith('/')) cleanPath = '/' + cleanPath;
            return { path: cleanPath, content: res?.content };
        } catch (err) {
            console.warn(`Failed to fetch file content for ${file.path}:`, err);
            return null;
        }
    };

    const fileContents = [];
    const BATCH = 8;
    const valid = fileList.filter((f) => typeof f.path === 'string' && f.path);
    for (let i = 0; i < valid.length; i += BATCH) {
        fileContents.push(...await Promise.all(valid.slice(i, i + BATCH).map(loadOne)));
    }

    const sandpackFiles = {};
    for (const item of fileContents) {
        if (item && typeof item.content === 'string') {
            sandpackFiles[item.path] = item.content;
        }
    }

    return sandpackFiles;
}

/**
 * Get database schema for ER diagram.
 */
export async function getJobDbSchema(jobId) {
    const response = await apiFetch(`/jobs/${encodeURIComponent(jobId)}/db-schema`);
    return response.json();
}

/**
 * Connect to WebSocket for real-time job progress.
 * Corresponds to WS /ws/jobs/{job_id}
 */
export function connectProgressWebSocket(jobId, onMessage) {
    const apiUrl = new URL(API_BASE_URL, window.location.origin);
    const protocol = apiUrl.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${apiUrl.host}/ws/jobs/${encodeURIComponent(jobId)}`;
    const ws = new WebSocket(wsUrl);

    ws.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            onMessage(data);
        } catch (err) {
            console.error('Failed to parse WebSocket message:', err);
        }
    };

    return ws;
}

// --- BRD Report Endpoints ---

export async function generateBrdReport(jobId, scope) {
    const response = await apiFetch('/brd/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ job_id: jobId, scope: scope || undefined }),
    });
    return response.json();
}

export function getBrdPreviewUrl(jobId) {
    return `${API_BASE_URL}/brd/${encodeURIComponent(jobId)}/preview`;
}

export function getBrdDownloadUrl(jobId) {
    return `${API_BASE_URL}/brd/${encodeURIComponent(jobId)}/download`;
}

export function getBrdMarkdownUrl(jobId) {
    return `${API_BASE_URL}/brd/${encodeURIComponent(jobId)}/markdown`;
}

// --- Side-by-side preview ---

export async function getSourceMap(jobId) {
    const response = await apiFetch(`/jobs/${jobId}/source-map`);
    return response.json();
}

export async function getSourceObject(jobId, kind, name) {
    const response = await apiFetch(
        `/jobs/${jobId}/source-object?kind=${encodeURIComponent(kind)}&name=${encodeURIComponent(name)}`
    );
    return response.json();
}

// --- Git push ---

export async function pushToGit(jobId, payload) {
    const response = await apiFetch(`/jobs/${jobId}/git-push`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
    });
    return response.json();
}

// --- Conversion history ---

export async function getHistory(limit = 50) {
    const response = await apiFetch(`/history?limit=${limit}`);
    return response.json();
}

export async function getBuildLogs(jobId) {
    const response = await apiFetch(`/jobs/${encodeURIComponent(jobId)}/build-logs`);
    return response.json();
}

// --- Analysis cache ---

export async function getAnalysisCache() {
    const response = await apiFetch('/analysis-cache');
    return response.json();
}

export async function clearAnalysisCache(sourceHash) {
    const q = sourceHash ? `?source_hash=${encodeURIComponent(sourceHash)}` : '';
    const response = await apiFetch(`/analysis-cache${q}`, { method: 'DELETE' });
    return response.json();
}
