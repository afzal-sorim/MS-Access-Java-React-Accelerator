import React, { useState, useEffect, useMemo, useCallback, useRef } from 'react';
import {
    SandpackProvider,
    SandpackLayout,
    SandpackPreview,
    SandpackCodeEditor,
} from '@codesandbox/sandpack-react';
import { getJobFrontendFiles, getJobPreviewData } from './apiClient';

// Axios adapter that answers the generated app's /api calls from the job's real
// extracted Access rows (window.__A2J_DATA__), since the preview has no backend.
const DATA_ADAPTER = `
// Suppress Permissions Policy unload violation warnings in sandboxed iframe
const origAddEventListener = window.addEventListener;
window.addEventListener = function(type, listener, options) {
  if (type === 'unload' || type === 'beforeunload') return;
  return origAddEventListener.call(this, type, listener, options);
};
Object.defineProperty(window, 'onunload', { set: () => {}, get: () => null, configurable: true });
Object.defineProperty(window, 'onbeforeunload', { set: () => {}, get: () => null, configurable: true });

const RAW = window.__A2J_DATA__ || {};
const norm = (s) => String(s).toLowerCase().replace(/[^a-z0-9]/g, '');
const camel = (s) => {
  const p = String(s).replace(/[^A-Za-z0-9]+/g, ' ').trim().split(' ');
  return p.map((w, i) => (i ? w.charAt(0).toUpperCase() + w.slice(1) : w.charAt(0).toLowerCase() + w.slice(1))).join('');
};
const tables = {};
Object.keys(RAW).forEach((name) => {
  const rows = (RAW[name] || []).map((r) => {
    const o = { ...r };
    Object.keys(r).forEach((k) => { o[camel(k)] = r[k]; });
    return o;
  });
  tables[norm(name)] = { name, rows, keys: Object.keys(RAW[name][0] || {}) };
});
const pkOf = (t) => {
  const keys = t.keys;
  const k = keys.find((x) => norm(x) === 'id') || keys.find((x) => /id$/i.test(x)) || keys[0];
  return k ? [k, camel(k)] : [];
};
let seq = 1000000;
window.__a2jAdapter = (config) => new Promise((resolve, reject) => {
  const base = (config.baseURL || '').replace(/\\/$/, '');
  let url = String(config.url || '');
  if (base && url.indexOf('http') !== 0) url = base + (url.charAt(0) === '/' ? '' : '/') + url;
  const path = url.replace(/^https?:\\/\\/[^/]+/, '').replace(/\\?.*$/, '');
  const parts = path.split('/').filter(Boolean);
  if (parts[0] === 'api') parts.shift();
  const t = tables[norm(parts[0] || '')];
  const method = String(config.method || 'get').toLowerCase();
  const done = (status, data) => {
    const res = { data, status, statusText: 'OK', headers: {}, config, request: {} };
    if (status >= 400) { const e = new Error('Request failed with status code ' + status); e.response = res; e.config = config; reject(e); }
    else resolve(res);
  };
  if (!t) { done(method === 'get' ? 200 : 404, method === 'get' ? [] : { message: 'Unknown resource' }); return; }
  const idVal = parts[1] != null ? decodeURIComponent(parts[1]) : null;
  const pk = pkOf(t);
  const find = () => t.rows.findIndex((r) => pk.some((k) => String(r[k]) === idVal));
  let body = config.data;
  if (typeof body === 'string') { try { body = JSON.parse(body); } catch (e) { body = {}; } }
  if (method === 'get') {
    if (idVal == null) { done(200, t.rows); return; }
    const i = find();
    if (i < 0) done(404, { message: 'Not found' }); else done(200, t.rows[i]);
  } else if (method === 'post') {
    const row = { ...(body || {}) };
    if (pk[1] && row[pk[1]] == null) row[pk[1]] = ++seq;
    t.rows.push(row);
    done(201, row);
  } else if (method === 'put' || method === 'patch') {
    const i = find();
    if (i < 0) { done(404, { message: 'Not found' }); return; }
    t.rows[i] = { ...t.rows[i], ...(body || {}) };
    done(200, t.rows[i]);
  } else if (method === 'delete') {
    const i = find();
    if (i >= 0) t.rows.splice(i, 1);
    done(204, null);
  } else done(405, { message: 'Method not allowed' });
});
`;

// The preview runs in a cross-origin Sandpack iframe, so the host page cannot read
// its DOM. This helper is injected into the generated app (as a hidden file) and
// answers "a2j-capture-request" messages from the host with a PNG of the rendered page.
const CAPTURE_HELPER = `
import { toBlob } from 'html-to-image';

var MAX_PIXELS = 32000000;

window.addEventListener('message', function (event) {
  var msg = event.data;
  if (!msg || msg.type !== 'a2j-capture-request') return;
  if (event.source !== window.parent) return;
  var target = event.source;
  var origin = event.origin;
  var id = msg.id;

  function reply(payload, transfer) {
    try { target.postMessage(payload, origin, transfer || []); }
    catch (e) { target.postMessage(payload, origin); }
  }

  var root = document.body;
  var width = Math.max(root.scrollWidth, window.innerWidth);
  var height = Math.max(root.scrollHeight, window.innerHeight);
  var ratio = Math.max(1, Math.min(2, Math.sqrt(MAX_PIXELS / (width * height))));

  Promise.resolve(document.fonts && document.fonts.ready)
    .then(function () {
      return toBlob(root, {
        width: width,
        height: height,
        pixelRatio: ratio,
        cacheBust: true,
        backgroundColor: '#ffffff'
      });
    })
    .then(function (blob) {
      if (!blob) throw new Error('Nothing to capture');
      return blob.arrayBuffer();
    })
    .then(function (buffer) {
      reply({ type: 'a2j-capture-result', id: id, ok: true, buffer: buffer }, [buffer]);
    })
    .catch(function (err) {
      reply({ type: 'a2j-capture-result', id: id, ok: false, error: String((err && err.message) || err) });
    });
});
`;

export default function ReactPreview({ jobId }) {
    const [rawFiles, setRawFiles] = useState(null);
    const [tableData, setTableData] = useState({});
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [reloadKey, setReloadKey] = useState(0);

    // Toolbar states
    const [device, setDevice] = useState('desktop');
    const [viewMode, setViewMode] = useState('preview');

    // "Copy Image" state: idle | working | done | error
    const [copyState, setCopyState] = useState({ status: 'idle', message: '' });
    const frameRef = useRef(null);

    const loadData = useCallback(async () => {
        if (!jobId) return;
        setLoading(true);
        setError(null);

        try {
            const [fetchedFiles, fetchedData] = await Promise.all([
                getJobFrontendFiles(jobId),
                getJobPreviewData(jobId).catch((e) => {
                    console.warn('Preview data unavailable:', e);
                    return {};
                }),
            ]);
            setTableData(fetchedData || {});
            
            if (!fetchedFiles || Object.keys(fetchedFiles).length === 0) {
                setError('No frontend source files found for this job. Make sure code generation completed.');
            } else {
                setRawFiles(fetchedFiles);
            }
        } catch (err) {
            console.error('Failed to prepare React preview:', err);
            setError(err.message || 'Failed to load frontend files for preview');
        } finally {
            setLoading(false);
        }
    }, [jobId]);

    useEffect(() => {
        loadData();
    }, [loadData, reloadKey]);

    // Clear the "Copied" / error message after a few seconds.
    useEffect(() => {
        if (copyState.status !== 'done' && copyState.status !== 'error') return undefined;
        const t = setTimeout(() => setCopyState({ status: 'idle', message: '' }), 3500);
        return () => clearTimeout(t);
    }, [copyState]);

    // Ask the generated app (inside the Sandpack iframe) for a PNG of what it renders.
    const captureFromPreview = useCallback(() => new Promise((resolve, reject) => {
        const iframe = frameRef.current?.querySelector('iframe');
        if (!iframe || !iframe.contentWindow) {
            reject(new Error('Preview is not visible. Switch to Preview or Split view.'));
            return;
        }
        const id = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
        let timer = null;
        const onMessage = (event) => {
            if (event.source !== iframe.contentWindow) return;
            const data = event.data;
            if (!data || data.type !== 'a2j-capture-result' || data.id !== id) return;
            cleanup();
            if (data.ok) resolve(new Blob([data.buffer], { type: 'image/png' }));
            else reject(new Error(data.error || 'Capture failed'));
        };
        function cleanup() {
            clearTimeout(timer);
            window.removeEventListener('message', onMessage);
        }
        timer = setTimeout(() => {
            cleanup();
            reject(new Error('Preview did not respond. Wait for it to finish loading, then try again.'));
        }, 20000);
        window.addEventListener('message', onMessage);
        iframe.contentWindow.postMessage({ type: 'a2j-capture-request', id }, '*');
    }), []);

    const handleCopyImage = useCallback(async () => {
        if (copyState.status === 'working') return;
        setCopyState({ status: 'working', message: 'Capturing preview...' });

        // Pass the pending blob to the clipboard so the browser keeps the click's
        // user-activation while the capture is still running.
        const blobPromise = captureFromPreview();
        try {
            if (!navigator.clipboard || !window.ClipboardItem) {
                throw new Error('Image clipboard is not available in this browser or context');
            }
            await navigator.clipboard.write([new window.ClipboardItem({ 'image/png': blobPromise })]);
            setCopyState({ status: 'done', message: 'Image copied to clipboard' });
        } catch (clipErr) {
            // Clipboard blocked (e.g. plain http) - fall back to downloading the PNG.
            try {
                const blob = await blobPromise;
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `generated-ui-${jobId || 'preview'}.png`;
                document.body.appendChild(a);
                a.click();
                a.remove();
                setTimeout(() => URL.revokeObjectURL(url), 1000);
                setCopyState({ status: 'done', message: 'Clipboard unavailable - image downloaded instead' });
            } catch (captureErr) {
                setCopyState({ status: 'error', message: captureErr.message || 'Could not capture the preview' });
            }
        }
    }, [captureFromPreview, copyState.status, jobId]);

    const sandpackFiles = useMemo(() => {
        if (!rawFiles) return null;
        
        const files = {};
        for (const [filePath, content] of Object.entries(rawFiles)) {
            let cleanPath = filePath.replace(/^frontend[/\\]/, '').replace(/\\/g, '/');
            // Sandpack requires file paths WITHOUT leading slashes
            cleanPath = cleanPath.replace(/^\/+/, '');

            // Normalize non-src code/style files into src/ so all relative imports resolve cleanly
            if (!cleanPath.startsWith('src/') && /\.(m?jsx?|tsx?|css)$/.test(cleanPath)) {
                cleanPath = 'src/' + cleanPath;
            }
            const codeContent = typeof content === 'string' ? content : (content?.code || '');
            files[cleanPath] = { code: codeContent };
        }

        // Sandpack's "react" template bundles as CommonJS, where `import.meta` is a
        // SyntaxError. Rewrite Vite-style `import.meta.env` / `import.meta` usages
        // in generated sources to a plain shim object so the preview can run.
        // There is no backend inside the preview, so sample-data fallback is on.
        const ENV_SHIM = '({ MODE: "development", DEV: true, PROD: false, SSR: false, BASE_URL: "/", VITE_USE_MOCK_DATA: "true" })';
        for (const path of Object.keys(files)) {
            if (!/\.(m?jsx?|tsx?)$/.test(path)) continue;
            let src = files[path].code;
            if (typeof src !== 'string') continue;

            if (src.includes('import.meta')) {
                src = src
                    .replace(/import\.meta\.env/g, ENV_SHIM)
                    .replace(/import\.meta\.url/g, 'globalThis.location.href')
                    .replace(/import\.meta/g, `({ env: ${ENV_SHIM} })`);
            }

            if (src.includes('.module.css')) {
                src = src.replace(
                    /import\s+([A-Za-z0-9_$]+)\s+from\s+['"][^'"]+\.module\.css['"];?/g,
                    'const $1 = new Proxy({}, { get: (target, prop) => String(prop) });'
                );
            }

            files[path].code = src;
        }

        // Add adapter and capture helper inside src/
        files['src/__a2j_capture.js'] = { code: CAPTURE_HELPER, hidden: true };
        files['src/__a2j_data.js'] = {
            code: `window.__A2J_DATA__ = ${JSON.stringify(tableData || {})};\n${DATA_ADAPTER}`,
            hidden: true,
        };

        // Make root App.js load the real generated App dynamically with data/capture initialized
        const appCandidates = ['src/App.jsx', 'src/App.tsx', 'src/App.js', 'src/App.ts'];
        const appPath =
            appCandidates.find((p) => files[p]?.code) ||
            Object.keys(files).find((p) => /(?:^|\/)App\.(jsx|tsx|js|ts)$/i.test(p) && files[p]?.code);

        if (appPath) {
            files['App.js'] = {
                code:
                    `import "./src/__a2j_data.js";\n` +
                    `import "./src/__a2j_capture.js";\n` +
                    `import GeneratedApp from "./${appPath}";\n` +
                    `export default function App() {\n` +
                    `  return <GeneratedApp />;\n` +
                    `}\n`,
            };
        } else {
            // Fallback: dynamically render generated page/component files if App.* is absent
            const componentPaths = Object.keys(files)
                .filter((p) => /\.(jsx|tsx)$/i.test(p) && !/(__a2j_|\/(main|index)\.(jsx|tsx)$)/i.test(p))
                .sort((a, b) => {
                    const score = (p) => (p.includes('/pages/') ? 0 : p.includes('/components/') ? 1 : 2);
                    return score(a) - score(b);
                });

            if (componentPaths.length === 1) {
                files['App.js'] = {
                    code:
                        `import "./src/__a2j_data.js";\n` +
                        `import "./src/__a2j_capture.js";\n` +
                        `import DynamicView from "./${componentPaths[0]}";\n` +
                        `export default function App() {\n` +
                        `  return <DynamicView />;\n` +
                        `}\n`,
                };
            } else if (componentPaths.length > 1) {
                const imports = componentPaths
                    .map((p, idx) => `import Comp${idx} from "./${p}";`)
                    .join('\n');
                const entries = componentPaths
                    .map((p, idx) => `  { name: ${JSON.stringify(p.replace(/^src\//, ''))}, Component: Comp${idx} }`)
                    .join(',\n');
                files['App.js'] = {
                    code:
                        `import React, { useState } from "react";\n` +
                        `import "./src/__a2j_data.js";\n` +
                        `import "./src/__a2j_capture.js";\n` +
                        `${imports}\n\n` +
                        `const VIEWS = [\n${entries}\n];\n\n` +
                        `export default function App() {\n` +
                        `  const [activeIdx, setActiveIdx] = useState(0);\n` +
                        `  const ActiveComponent = VIEWS[activeIdx]?.Component;\n` +
                        `  return (\n` +
                        `    <div style={{ fontFamily: "system-ui, sans-serif" }}>\n` +
                        `      <div style={{ display: "flex", gap: "8px", padding: "10px 14px", background: "#f8fafc", borderBottom: "1px solid #e2e8f0", flexWrap: "wrap" }}>\n` +
                        `        {VIEWS.map((v, i) => (\n` +
                        `          <button\n` +
                        `            key={v.name}\n` +
                        `            onClick={() => setActiveIdx(i)}\n` +
                        `            style={{ padding: "6px 12px", borderRadius: "6px", border: "1px solid #cbd5e1", cursor: "pointer", fontSize: "12px", fontWeight: 600, background: i === activeIdx ? "#2563eb" : "#fff", color: i === activeIdx ? "#fff" : "#334155" }}\n` +
                        `          >\n` +
                        `            {v.name}\n` +
                        `          </button>\n` +
                        `        ))}\n` +
                        `      </div>\n` +
                        `      <div>{ActiveComponent ? <ActiveComponent /> : null}</div>\n` +
                        `    </div>\n` +
                        `  );\n` +
                        `}\n`,
                };
            } else {
                let fallbackHtml = files['dist/index.html']?.code || files['index.html']?.code || '';
                if (fallbackHtml) {
                    // Inline any matching local CSS/JS assets from `files` so srcdoc never
                    // requests `/assets/...` from Sandpack's origin (which returns text/html 404).
                    fallbackHtml = fallbackHtml.replace(
                        /<link[^>]+rel=["']stylesheet["'][^>]+href=["']([^"']+)["'][^>]*\/?>/gi,
                        (tag, href) => {
                            const clean = href.replace(/^\.?\//, '');
                            const asset = files[`dist/${clean}`]?.code || files[clean]?.code;
                            return asset ? `<style>${asset}</style>` : '';
                        }
                    );
                    fallbackHtml = fallbackHtml.replace(
                        /<script[^>]+src=["']([^"']+)["'][^>]*><\/script>/gi,
                        (tag, src) => {
                            const clean = src.replace(/^\.?\//, '');
                            const asset = files[`dist/${clean}`]?.code || files[clean]?.code;
                            return asset ? `<script type="module">${asset}</script>` : '';
                        }
                    );
                    files['App.js'] = {
                        code:
                            `import "./src/__a2j_data.js";\n` +
                            `import "./src/__a2j_capture.js";\n` +
                            `const HTML_DOC = ${JSON.stringify(fallbackHtml)};\n` +
                            `export default function App() {\n` +
                            `  return (\n` +
                            `    <iframe\n` +
                            `      title="Generated UI Preview"\n` +
                            `      srcDoc={HTML_DOC}\n` +
                            `      style={{ width: "100%", height: "100vh", border: "none", display: "block" }}\n` +
                            `      sandbox="allow-scripts allow-same-origin allow-forms"\n` +
                            `    />\n` +
                            `  );\n` +
                            `}\n`,
                    };
                } else {
                    files['App.js'] = {
                        code:
                            `import "./src/__a2j_data.js";\n` +
                            `import "./src/__a2j_capture.js";\n` +
                            `export default function App() {\n` +
                            `  return (\n` +
                            `    <div style={{ padding: "24px", fontFamily: "system-ui, sans-serif", color: "#334155" }}>\n` +
                            `      <h3 style={{ margin: "0 0 8px" }}>No renderable React components found</h3>\n` +
                            `      <p style={{ margin: 0, fontSize: "14px", color: "#64748b" }}>Loaded files: ${Object.keys(files).join(', ')}</p>\n` +
                            `    </div>\n` +
                            `  );\n` +
                            `}\n`,
                    };
                }
            }
        }

        // Route axios through the real-data adapter (match any apiClient.js path).
        const clientKey = Object.keys(files).find((p) => /apiClient\.js$/.test(p));
        if (clientKey && typeof files[clientKey].code === 'string') {
            files[clientKey].code = files[clientKey].code.replace(
                /axios\.create\(\{/,
                'axios.create({\n  adapter: window.__a2jAdapter,'
            );
        }

        if (files['index.html']) {
            files['public/index.html'] = { code: files['index.html'].code };
            files['index.html'] = { code: files['index.html'].code };
        }

        // We explicitly delete package.json and vite.config.js so Sandpack uses its default
        // reliable browser bundler behavior for the "react" template, passing deps via customSetup.
        delete files['package.json'];
        delete files['vite.config.js'];
        
        return files;
    }, [rawFiles, tableData]);

    // Device container widths
    const deviceStyles = {
        desktop: { width: '100%', height: '700px', borderRadius: '12px' },
        laptop: { maxWidth: '1024px', width: '100%', height: '680px', borderRadius: '14px', margin: '0 auto', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.15), 0 10px 10px -5px rgba(0,0,0,0.08)' },
        tablet: { maxWidth: '768px', width: '100%', height: '680px', borderRadius: '24px', border: '10px solid #1e293b', margin: '0 auto', boxShadow: '0 25px 35px -5px rgba(0,0,0,0.2)' },
        mobile: { maxWidth: '380px', width: '100%', height: '680px', borderRadius: '36px', border: '12px solid #1e293b', margin: '0 auto', boxShadow: '0 25px 40px -5px rgba(0,0,0,0.25)' },
    };

    if (loading) {
        return (
            <div style={{
                background: '#fff',
                borderRadius: '16px',
                border: '1px solid #e2e8f0',
                padding: '4rem 2rem',
                textAlign: 'center',
                boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.05)',
            }}>
                <div className="spinner" style={{ width: '40px', height: '40px', borderWidth: '3px', margin: '0 auto 1.5rem', borderColor: '#e0e7ff', borderTopColor: '#4f46e5' }} />
                <h3 style={{ fontSize: '1.25rem', fontWeight: 700, color: '#1e293b', margin: '0 0 0.5rem 0' }}>
                    Loading Real Generated UI
                </h3>
                <p style={{ color: '#64748b', fontSize: '0.9rem', maxWidth: '460px', margin: '0 auto 1.5rem', lineHeight: 1.6 }}>
                    Fetching the exact React pages, components, and CSS styles generated for this job...
                </p>
            </div>
        );
    }

    if (error || !sandpackFiles) {
        return (
            <div style={{
                background: '#fff',
                borderRadius: '16px',
                border: '1px solid #fee2e2',
                padding: '3rem 2rem',
                textAlign: 'center',
                boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.05)',
            }}>
                <div style={{ width: '52px', height: '52px', borderRadius: '50%', background: '#fee2e2', color: '#ef4444', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.5rem', margin: '0 auto 1rem' }}>
                    ⚠️
                </div>
                <h3 style={{ fontSize: '1.2rem', fontWeight: 700, color: '#991b1b', margin: '0 0 0.5rem 0' }}>
                    Preview Not Ready
                </h3>
                <p style={{ color: '#64748b', fontSize: '0.9rem', maxWidth: '500px', margin: '0 auto 1.5rem' }}>
                    {error || 'Generated frontend components could not be loaded.'}
                </p>
                <button
                    onClick={() => setReloadKey(k => k + 1)}
                    className="btn btn-primary"
                    style={{ padding: '0.6rem 1.5rem' }}
                >
                    🔄 Retry Loading Preview
                </button>
            </div>
        );
    }

    const fileCount = Object.keys(sandpackFiles).length;

    return (
        <div style={{
            background: '#0f172a',
            borderRadius: '18px',
            border: '1px solid #334155',
            overflow: 'hidden',
            boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.3), 0 8px 10px -6px rgba(0, 0, 0, 0.2)',
            marginTop: '1.5rem',
            animation: 'fadeIn 0.3s ease-out',
        }}>
            {/* ── Sleek Glassmorphic Toolbar ── */}
            <div style={{
                background: 'rgba(15, 23, 42, 0.92)',
                backdropFilter: 'blur(12px)',
                padding: '0.85rem 1.5rem',
                borderBottom: '1px solid #334155',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexWrap: 'wrap',
                gap: '1rem',
            }}>
                {/* Left: Info badge */}
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
                    <div style={{
                        width: '34px',
                        height: '34px',
                        borderRadius: '9px',
                        background: 'linear-gradient(135deg, #0ea5e9, #6366f1)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        fontSize: '1.1rem',
                        boxShadow: '0 4px 10px rgba(99, 102, 241, 0.35)',
                    }}>
                        ⚙️
                    </div>
                    <div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <span style={{ fontWeight: 800, fontSize: '0.95rem', color: '#f8fafc', letterSpacing: '-0.01em' }}>
                                Real Generated UI
                            </span>
                        </div>
                        <div style={{ fontSize: '0.72rem', color: '#94a3b8', marginTop: '2px' }}>
                            {fileCount} files loaded · Direct Vite output
                        </div>
                    </div>
                </div>

                {/* Center: Responsive Device Toggles */}
                <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    background: '#1e293b',
                    padding: '3px',
                    borderRadius: '10px',
                    border: '1px solid #334155',
                }}>
                    {[
                        { key: 'desktop', label: 'Desktop', icon: '🖥️' },
                        { key: 'laptop', label: 'Laptop', icon: '💻' },
                        { key: 'tablet', label: 'Tablet', icon: '📱' },
                        { key: 'mobile', label: 'Mobile', icon: '📲' },
                    ].map(d => (
                        <button
                            key={d.key}
                            onClick={() => setDevice(d.key)}
                            style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '0.35rem',
                                padding: '0.4rem 0.75rem',
                                border: 'none',
                                borderRadius: '7px',
                                cursor: 'pointer',
                                fontSize: '0.75rem',
                                fontWeight: 600,
                                background: device === d.key ? '#3b82f6' : 'transparent',
                                color: device === d.key ? '#fff' : '#94a3b8',
                                transition: 'all 0.15s ease',
                                boxShadow: device === d.key ? '0 2px 6px rgba(59, 130, 246, 0.4)' : 'none',
                            }}
                        >
                            <span style={{ fontSize: '0.85rem' }}>{d.icon}</span>
                            <span>{d.label}</span>
                        </button>
                    ))}
                </div>

                {/* Right: View Mode & Controls */}
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                    <div style={{
                        display: 'flex',
                        background: '#1e293b',
                        padding: '3px',
                        borderRadius: '10px',
                        border: '1px solid #334155',
                    }}>
                        {[
                            { key: 'preview', label: 'Preview', icon: '👁️' },
                            { key: 'split', label: 'Split', icon: '◫' },
                            { key: 'code', label: 'Code', icon: '💻' },
                        ].map(m => (
                            <button
                                key={m.key}
                                onClick={() => setViewMode(m.key)}
                                style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '0.35rem',
                                    padding: '0.4rem 0.75rem',
                                    border: 'none',
                                    borderRadius: '7px',
                                    cursor: 'pointer',
                                    fontSize: '0.75rem',
                                    fontWeight: 600,
                                    background: viewMode === m.key ? '#4f46e5' : 'transparent',
                                    color: viewMode === m.key ? '#fff' : '#94a3b8',
                                    transition: 'all 0.15s ease',
                                    boxShadow: viewMode === m.key ? '0 2px 6px rgba(79, 70, 229, 0.4)' : 'none',
                                }}
                            >
                                <span>{m.icon}</span>
                                <span>{m.label}</span>
                            </button>
                        ))}
                    </div>

                    <button
                        onClick={handleCopyImage}
                        disabled={viewMode === 'code' || copyState.status === 'working'}
                        title={viewMode === 'code'
                            ? 'Switch to Preview or Split view to copy an image'
                            : 'Copy an image of the generated UI to the clipboard'}
                        style={{
                            background: copyState.status === 'done' ? '#065f46' : '#1e293b',
                            border: `1px solid ${copyState.status === 'done' ? '#10b981' : '#334155'}`,
                            borderRadius: '10px',
                            color: copyState.status === 'done' ? '#d1fae5' : '#e2e8f0',
                            padding: '0.45rem 0.75rem',
                            cursor: viewMode === 'code' || copyState.status === 'working' ? 'not-allowed' : 'pointer',
                            opacity: viewMode === 'code' ? 0.5 : 1,
                            display: 'flex',
                            alignItems: 'center',
                            gap: '0.35rem',
                            fontSize: '0.75rem',
                            fontWeight: 600,
                            transition: 'all 0.15s ease',
                        }}
                    >
                        <span>{copyState.status === 'done' ? '✓' : '📋'}</span>
                        <span>
                            {copyState.status === 'working' ? 'Capturing...'
                                : copyState.status === 'done' ? 'Copied'
                                : 'Copy Image'}
                        </span>
                    </button>

                    <button
                        onClick={() => setReloadKey(k => k + 1)}
                        style={{
                            background: '#1e293b',
                            border: '1px solid #334155',
                            borderRadius: '10px',
                            color: '#94a3b8',
                            padding: '0.45rem 0.75rem',
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '0.35rem',
                            fontSize: '0.75rem',
                            fontWeight: 600,
                        }}
                    >
                        <span>↺</span>
                        <span>Reset</span>
                    </button>
                </div>
            </div>

            {/* ── Copy Image status ── */}
            {copyState.message && copyState.status !== 'working' && (
                <div
                    role="status"
                    style={{
                        padding: '0.45rem 1.5rem',
                        fontSize: '0.75rem',
                        fontWeight: 600,
                        background: copyState.status === 'error' ? '#450a0a' : '#052e16',
                        color: copyState.status === 'error' ? '#fecaca' : '#bbf7d0',
                        borderBottom: '1px solid #334155',
                    }}
                >
                    {copyState.status === 'error' ? '⚠️ ' : '✓ '}{copyState.message}
                </div>
            )}

            {/* ── Sandbox Body & Frame ── */}
            <div style={{
                background: '#090d16',
                padding: device === 'desktop' ? '0' : '2rem 1.5rem',
                minHeight: '700px',
                display: 'flex',
                justifyContent: 'center',
                alignItems: 'center',
                overflowX: 'auto',
                transition: 'padding 0.3s ease',
            }}>
                <div ref={frameRef} style={{
                    ...deviceStyles[device],
                    transition: 'all 0.3s cubic-bezier(0.16, 1, 0.3, 1)',
                    background: '#fff',
                    overflow: 'hidden',
                }}>
                    <SandpackProvider
                        key={`${jobId}-${reloadKey}`}
                        template="react"
                        theme="dark"
                        files={sandpackFiles}
                        customSetup={{
                            dependencies: {
                                "react": "^18.2.0",
                                "react-dom": "^18.2.0",
                                "react-router-dom": "^6.22.3",
                                "axios": "^1.2.0",
                                "html-to-image": "1.11.11",
                                "lucide-react": "^0.300.0",
                                "recharts": "^2.10.0"
                            },
                        }}
                        options={{
                            recompileMode: 'delayed',
                            recompileDelay: 400,
                            activeFile: 'src/App.jsx',
                            visibleFiles: ['src/App.jsx', 'src/main.jsx'],
                        }}
                    >
                        <SandpackLayout style={{
                            height: '100%',
                            minHeight: deviceStyles[device].height,
                            border: 'none',
                            borderRadius: device === 'desktop' ? '0' : 'inherit',
                        }}>
                            {(viewMode === 'code' || viewMode === 'split') && (
                                <SandpackCodeEditor
                                    showLineNumbers
                                    showInlineErrors
                                    showTabs
                                    closableTabs
                                    style={{
                                        height: deviceStyles[device].height,
                                        width: viewMode === 'code' ? '100%' : '48%',
                                    }}
                                />
                            )}
                            {(viewMode === 'preview' || viewMode === 'split') && (
                                <SandpackPreview
                                    showNavigator
                                    showRefreshButton
                                    showOpenInCodeSandbox={false}
                                    style={{
                                        height: deviceStyles[device].height,
                                        width: viewMode === 'preview' ? '100%' : '52%',
                                        background: '#fff',
                                    }}
                                />
                            )}
                        </SandpackLayout>
                    </SandpackProvider>
                </div>
            </div>
        </div>
    );
}
