import React, { useEffect, useMemo, useState } from 'react';
import Modal from './Modal';
import { getSourceMap, getSourceObject, getFileContent } from './apiClient';

const KIND_LABELS = {
    tables: 'Tables', queries: 'Queries', forms: 'Forms',
    reports: 'Reports', macros: 'Macros', vba_modules: 'VBA Modules',
};

function CodeView({ text }) {
    const lines = (text ?? '').split('\n');
    return (
        <pre className="wb-code">
            {lines.map((l, i) => (
                <div key={i}><span className="ln">{i + 1}</span>{l}</div>
            ))}
        </pre>
    );
}

/** Access source object (left) next to the code generated from it (right). */
export default function SideBySidePreview({ jobId, onClose }) {
    const [map, setMap] = useState(null);
    const [error, setError] = useState(null);
    const [filter, setFilter] = useState('');
    const [selected, setSelected] = useState(null);
    const [source, setSource] = useState(null);
    const [file, setFile] = useState(null);
    const [generated, setGenerated] = useState(null);

    useEffect(() => {
        getSourceMap(jobId).then(setMap).catch((e) => setError(e.message));
    }, [jobId]);

    const grouped = useMemo(() => {
        const q = filter.trim().toLowerCase();
        const g = {};
        for (const o of map?.objects || []) {
            if (q && !o.name.toLowerCase().includes(q)) continue;
            (g[o.kind] ||= []).push(o);
        }
        return g;
    }, [map, filter]);

    useEffect(() => {
        if (!selected) return;
        let cancelled = false;
        setSource(null);
        getSourceObject(jobId, selected.kind, selected.name)
            .then((d) => !cancelled && setSource(d.content))
            .catch((e) => !cancelled && setSource(`-- Could not load source: ${e.message}`));
        setFile(selected.generated[0] || null);
        return () => { cancelled = true; };
    }, [jobId, selected]);

    useEffect(() => {
        if (!file) { setGenerated(null); return; }
        let cancelled = false;
        setGenerated(null);
        getFileContent(jobId, file)
            .then((d) => !cancelled && setGenerated(d.content))
            .catch((e) => !cancelled && setGenerated(`// Could not load file: ${e.message}`));
        return () => { cancelled = true; };
    }, [jobId, file]);

    return (
        <Modal
            title="Side-by-side preview"
            subtitle={map ? `${map.objects.length} Access objects · ${map.generated_total} generated files` : 'Access source vs generated code'}
            onClose={onClose}
        >
            <aside className="wb-sidebar">
                <input className="wb-search" placeholder="Filter objects…" value={filter} onChange={(e) => setFilter(e.target.value)} />
                <div className="wb-list">
                    {error && <div className="wb-empty wb-error">{error}</div>}
                    {!map && !error && <div className="wb-empty">Loading…</div>}
                    {Object.entries(KIND_LABELS).map(([kind, label]) => grouped[kind]?.length ? (
                        <div key={kind}>
                            <div className="wb-group">{label} ({grouped[kind].length})</div>
                            {grouped[kind].map((o) => (
                                <button
                                    key={`${kind}:${o.name}`}
                                    className={`wb-item ${selected?.kind === kind && selected?.name === o.name ? 'active' : ''}`}
                                    onClick={() => setSelected(o)}
                                    title={o.generated.length ? `${o.generated.length} generated file(s)` : 'No generated file matched'}
                                >
                                    <span style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>{o.name}</span>
                                    <span className={`wb-badge ${o.generated.length ? '' : 'zero'}`}>{o.generated.length}</span>
                                </button>
                            ))}
                        </div>
                    ) : null)}
                </div>
            </aside>
            {!selected ? <div className="wb-empty">Select an Access object to compare it with the generated code.</div> : (
                <div className="wb-split">
                    <div className="wb-pane">
                        <div className="wb-pane-title">Access · {KIND_LABELS[selected.kind]} · {selected.name}</div>
                        {source === null ? <div className="wb-empty">Loading…</div> : <CodeView text={source || '(no source captured)'} />}
                    </div>
                    <div className="wb-pane">
                        <div className="wb-pane-title">
                            Generated
                            {selected.generated.length > 0 && (
                                <select className="wb-select" value={file || ''} onChange={(e) => setFile(e.target.value)}>
                                    {selected.generated.map((f) => <option key={f} value={f}>{f}</option>)}
                                </select>
                            )}
                        </div>
                        {!selected.generated.length
                            ? <div className="wb-empty">No generated file maps to this object — see the manual review report.</div>
                            : generated === null ? <div className="wb-empty">Loading…</div> : <CodeView text={generated} />}
                    </div>
                </div>
            )}
        </Modal>
    );
}
