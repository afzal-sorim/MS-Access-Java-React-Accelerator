import React, { useEffect, useState, useMemo } from 'react';
import ReactDOM from 'react-dom';
import { useWizard, isHiddenTable, filterHiddenTables } from './WizardContext';
import { getReport, getJobDiscovery } from './apiClient';
import { formatNumber } from './helpers';
import { getScope, isInScope } from './migrationScope';
import {
    FolderTree, Layers, Table2, CheckCircle2, AlertTriangle, XCircle, Search, Check, ChevronDown,
    ChevronLeft, ChevronRight, MoreHorizontal, X, Database, Pencil, Server, Hash, FileText, ShieldCheck, LayoutGrid,
} from 'lucide-react';
import './modernizationReview.css';

/**
 * Step 4: Map & Review
 * Redesigned for maximum effectiveness and executive view.
 */
const REVIEW_TABS = [
    { key: 'tables', label: 'Tables', icon: '🗃️' },
    { key: 'queries', label: 'Queries', icon: '🔍' },
    { key: 'forms', label: 'Forms', icon: '📋' },
    { key: 'reports', label: 'Reports', icon: '📊' },
    { key: 'modules', label: 'Modules', icon: '💻' },
    { key: 'macros', label: 'Macros', icon: '⚡' },
    { key: 'externalDependencies', label: 'External Dependencies', icon: '🔗' },
];

const TARGET_OPTIONS = {
    tables: [
        'PostgreSQL Table',
        'PostgreSQL Table (Enum/Lookup)',
        'PostgreSQL Table (Audit)',
        'PostgreSQL View',
        'Skip – Do Not Migrate',
    ],
    queries: [
        'JPA Repository Method',
        'JPA Repository / Custom Query',
        'Native SQL @Query',
        'Spring Service Method',
        'Database View',
        'Manual Migration',
    ],
    forms: [
        'React Page + Form',
        'React Page + DataGrid',
        'React Dashboard Page',
        'React Modal / Dialog',
        'React Sub-Component',
        'Manual Migration',
    ],
    reports: [
        'Report Service + PDF/Excel',
        'PDF Report Service',
        'Excel Export Service',
        'React Data View',
        'Manual Migration',
    ],
    modules: [
        'Spring Service / Utility',
        'Spring Service Method',
        'Spring Scheduled Task',
        'Spring Event Listener',
        'Manual Migration',
    ],
    macros: [
        'React Navigation / API Call',
        'Application Startup',
        'Spring Scheduled Task',
        'React Event Handler',
        'Manual Migration',
    ],
    externalDependencies: [
        'Manual Review',
        'Spring Integration Service',
        'PostgreSQL (Migration)',
        'REST API Client',
        'Skip – Do Not Migrate',
    ],
};

const CONVERSION_OPTIONS = {
    tables: ['ENTITY', 'ENUM_LOOKUP', 'AUDIT_TABLE', 'VIEW', 'SKIP'],
    queries: ['REPOSITORY_METHOD', 'NATIVE_QUERY', 'SERVICE_METHOD', 'VIEW', 'MANUAL'],
    forms: ['PAGE_FORM', 'PAGE_DATAGRID', 'PAGE_DASHBOARD', 'MODAL', 'SUB_COMPONENT', 'MANUAL'],
    reports: ['REPORT_SERVICE', 'PDF_SERVICE', 'EXCEL_SERVICE', 'DATA_VIEW', 'MANUAL'],
    modules: ['SERVICE_METHOD', 'SCHEDULED_TASK', 'EVENT_LISTENER', 'UTILITY', 'MANUAL'],
    macros: ['NAVIGATION', 'STARTUP_WORKFLOW', 'SCHEDULED_TASK', 'EVENT_HANDLER', 'MANUAL'],
    externalDependencies: ['MANUAL', 'INTEGRATION_SERVICE', 'ENTITY', 'REST_CLIENT', 'SKIP'],
};

const FORM_TARGET_BY_CONVERSION = {
    PAGE_FORM: 'React Page + Form',
    PAGE_DATAGRID: 'React Page + DataGrid',
    PAGE_DASHBOARD: 'React Dashboard Page',
    MODAL: 'React Modal / Dialog',
    SUB_COMPONENT: 'React Sub-Component',
    MANUAL: 'Manual Migration',
};

const FORM_CONVERSION_BY_TARGET = Object.fromEntries(
    Object.entries(FORM_TARGET_BY_CONVERSION).map(([conversion, target]) => [target, conversion])
);

function normalizeFormMapping(conversion, target) {
    const normalizedConversion = String(conversion || '').toUpperCase().replace(/\s+/g, '_');
    const inferredTarget = FORM_TARGET_BY_CONVERSION[normalizedConversion];

    return {
        conversion: FORM_TARGET_BY_CONVERSION[normalizedConversion] ? normalizedConversion : (target ? FORM_CONVERSION_BY_TARGET[target] || 'PAGE_FORM' : 'PAGE_FORM'),
        target: inferredTarget || FORM_TARGET_BY_CONVERSION[FORM_CONVERSION_BY_TARGET[target] || 'PAGE_FORM'],
    };
}



/** Slide-Over Mapping Drawer Component */
const STATUS_OPTIONS = ['SUPPORTED', 'SUPPORTED_WITH_REVIEW', 'UNSUPPORTED'];
const RISK_OPTIONS = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'];

function MappingDrawer({ object, tab, onSave, onClose }) {
    const initialMapping = tab === 'forms'
        ? normalizeFormMapping(object.conversion, object.target)
        : { target: object.target || '', conversion: object.conversion || '' };
    const [target, setTarget] = useState(initialMapping.target);
    const [conversion, setConversion] = useState(initialMapping.conversion);
    const [status, setStatus] = useState(object.status || STATUS_OPTIONS[0]);
    const [risk, setRisk] = useState(String(object.risk || RISK_OPTIONS[0]).toUpperCase());

    const [notes, setNotes] = useState(object.notes || '');

    const targetOptions = TARGET_OPTIONS[tab] || [];
    const conversionOptions = CONVERSION_OPTIONS[tab] || [];

    const handleSave = () => {
        onSave({ target, conversion, status, risk, notes });
    };

    return (
        <div className="slide-over-backdrop" onClick={onClose}>
            <div className="slide-over-panel" onClick={(e) => e.stopPropagation()}>
                <div className="slide-over-header">
                    <div>
                        <h3 style={{ margin: 0, fontSize: '1.25rem', fontWeight: 700, color: 'var(--color-text)' }}>
                            Mapping Configuration
                        </h3>
                        <p style={{ margin: '0.25rem 0 0', fontSize: '0.875rem', color: 'var(--color-text-muted)' }}>
                            {object.name}
                        </p>
                    </div>
                    <button
                        onClick={onClose}
                        style={{
                            background: 'none', border: 'none', cursor: 'pointer',
                            fontSize: '1.5rem', color: 'var(--color-text-light)', padding: '0.25rem',
                        }}
                    >×</button>
                </div>

                <div className="slide-over-body">
                    {object.reason && (
                        <div style={{
                            padding: '1rem', borderRadius: '8px',
                            background: '#eff6ff', border: '1px solid #bfdbfe',
                            color: '#1e3a8a', fontSize: '0.875rem', lineHeight: 1.5,
                        }}>
                            <div style={{ fontWeight: 700, marginBottom: '0.25rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                🤖 AI Analysis Rationale
                            </div>
                            {object.reason}
                        </div>
                    )}

                    <div>
                        <label className="form-label" style={{ display: 'block', fontWeight: 500, marginBottom: '0.375rem', fontSize: '0.8125rem' }}>Target Architecture</label>
                        <select className="form-control" style={{ width: '100%' }} value={target} onChange={(e) => {
                            const newTarget = e.target.value;
                            setTarget(newTarget);
                            if (tab === 'forms' && FORM_CONVERSION_BY_TARGET[newTarget]) {
                                setConversion(FORM_CONVERSION_BY_TARGET[newTarget]);
                            }
                        }}>
                            {!targetOptions.includes(target) && target && <option value={target}>{target} (current)</option>}
                            {targetOptions.map(opt => <option key={opt} value={opt}>{opt}</option>)}
                        </select>
                    </div>

                    <div>
                        <label className="form-label" style={{ display: 'block', fontWeight: 500, marginBottom: '0.375rem', fontSize: '0.8125rem' }}>Conversion Strategy</label>
                        <select className="form-control" style={{ width: '100%' }} value={conversion} onChange={(e) => setConversion(e.target.value)}>
                            {!conversionOptions.includes(conversion) && conversion && <option value={conversion}>{conversion.replace(/_/g, ' ')} (current)</option>}
                            {conversionOptions.map(opt => <option key={opt} value={opt}>{opt.replace(/_/g, ' ')}</option>)}
                        </select>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                        <div>
                            <label className="form-label" style={{ display: 'block', fontWeight: 500, marginBottom: '0.375rem', fontSize: '0.8125rem' }}>Status Override</label>
                            <select className="form-control" style={{ width: '100%' }} value={status} onChange={(e) => setStatus(e.target.value)}>
                                {STATUS_OPTIONS.map(opt => <option key={opt} value={opt}>{opt.replace(/_/g, ' ')}</option>)}
                            </select>
                        </div>
                        <div>
                            <label className="form-label" style={{ display: 'block', fontWeight: 500, marginBottom: '0.375rem', fontSize: '0.8125rem' }}>Risk Level</label>
                            <select className="form-control" style={{ width: '100%' }} value={risk} onChange={(e) => setRisk(e.target.value)}>
                                {RISK_OPTIONS.map(opt => <option key={opt} value={opt}>{opt}</option>)}
                            </select>
                        </div>
                    </div>

                    <div>
                        <label className="form-label" style={{ display: 'block', fontWeight: 500, marginBottom: '0.375rem', fontSize: '0.8125rem' }}>Custom Notes</label>
                        <textarea
                            className="form-control" rows={4} style={{ width: '100%' }} value={notes}
                            onChange={(e) => setNotes(e.target.value)}
                            placeholder="Add implementation notes, caveats, or instructions for manual migration..."
                        />
                    </div>
                </div>

                <div className="slide-over-footer">
                    <button className="btn btn-secondary" onClick={onClose}>Cancel</button>
                    <button className="btn btn-primary" onClick={handleSave}>Save Changes</button>
                </div>
            </div>
        </div>
    );
}

function DescriptionPopover({ object, summary, category }) {
    const [showModal, setShowModal] = useState(false);
    const categoryLabels = {
        tables: 'database table',
        forms: 'data-entry form',
        queries: 'data query',
        reports: 'report definition',
        modules: 'VBA module',
        macros: 'automation macro',
        externalDependencies: 'external dependency',
    };
    const typeLabel = categoryLabels[category] || 'Access object';
    const migrationDetail = object.target
        ? `The recommended migration target is ${object.target}${object.conversion ? ` using the ${object.conversion.replace(/_/g, ' ').toLowerCase()} strategy` : ''}.`
        : 'The migration target still needs to be confirmed during implementation.';

    // Use aiReason if available, fallback to reason
    const detail = object.aiReason || object.reason || `The analyzer classified ${object.name} as a ${typeLabel} based on its Access structure and dependencies.`;

    return (
        <>
            <div
                style={{ cursor: 'pointer', borderBottom: '1px dotted #64748b', display: 'inline-block', width: '100%' }}
                onClick={() => setShowModal(true)}
            >
                {summary}
            </div>
            {showModal && ReactDOM.createPortal(
                <div
                    onClick={() => setShowModal(false)}
                    style={{
                        position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh',
                        backgroundColor: 'rgba(15, 23, 42, 0.4)', zIndex: 9999,
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        backdropFilter: 'blur(4px)',
                        padding: '2rem', boxSizing: 'border-box'
                    }}
                >
                    <div
                        onClick={e => e.stopPropagation()}
                        style={{
                            width: 'min(650px, 95vw)', background: '#fff', borderRadius: '16px',
                            padding: '2.5rem', boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
                            position: 'relative', textAlign: 'left',
                            maxHeight: 'calc(100vh - 4rem)', overflowY: 'auto'
                        }}
                    >
                        <button
                            onClick={() => setShowModal(false)}
                            style={{ position: 'absolute', top: '1.25rem', right: '1.25rem', background: 'none', border: 'none', fontSize: '1.5rem', cursor: 'pointer', color: '#64748b' }}
                        >×</button>

                        <div style={{ marginBottom: '1.5rem', color: '#3730a3', fontWeight: 800, fontSize: '1.25rem', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                            <span style={{ fontSize: '1.75rem' }}>🤖</span>
                            AI Analysis for {object.name}
                        </div>

                        <div style={{ display: 'grid', gap: '1.5rem', color: '#334155', fontSize: '0.95rem', lineHeight: 1.6 }}>
                            <div>
                                <strong style={{ color: '#1e293b', display: 'block', marginBottom: '0.5rem', fontSize: '1rem' }}>Reasoning:</strong>
                                <div style={{ background: '#f8fafc', padding: '1.25rem', borderRadius: '12px', border: '1px solid #e2e8f0', whiteSpace: 'pre-line', maxHeight: '250px', overflowY: 'auto', fontSize: '0.9rem', color: '#334155' }}>
                                    {detail}
                                </div>
                            </div>

                            {object.humanAction && (
                                <div>
                                    <strong style={{ color: '#b45309', display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem', fontSize: '1rem' }}>
                                        ⚠️ Required Human Action:
                                    </strong>
                                    <div style={{ background: '#fffbeb', padding: '1rem', borderRadius: '10px', border: '1px solid #fde68a', color: '#92400e', fontSize: '0.875rem', fontWeight: 500 }}>
                                        {object.humanAction}
                                    </div>
                                </div>
                            )}

                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem', padding: '1.25rem', background: '#f1f5f9', borderRadius: '12px' }}>
                                <div><strong style={{ color: '#475569', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Object Profile</strong><div style={{ color: '#1e293b', fontWeight: 600, marginTop: '0.25rem' }}>{typeLabel}</div></div>
                                <div><strong style={{ color: '#475569', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Data Context</strong><div style={{ color: '#1e293b', fontWeight: 600, marginTop: '0.25rem' }}>{object.recordCount !== '—' ? object.recordCount : 'Not available'}</div></div>
                            </div>

                            <div>
                                <strong style={{ color: '#1e293b', display: 'block', marginBottom: '0.5rem', fontSize: '1rem' }}>Migration Plan:</strong>
                                <div style={{ color: '#4f46e5', fontWeight: 700, padding: '0.75rem 1rem', background: '#eef2ff', borderRadius: '8px', borderLeft: '4px solid #4f46e5' }}>
                                    {migrationDetail}
                                </div>
                            </div>
                        </div>

                        <div style={{ marginTop: '2.5rem', display: 'flex', justifyContent: 'flex-end' }}>
                            <button
                                className="btn btn-primary"
                                onClick={() => setShowModal(false)}
                                style={{ padding: '0.75rem 2.5rem', fontSize: '1rem', fontWeight: 700, borderRadius: '10px' }}
                            >Close</button>
                        </div>
                    </div>
                </div>,
                document.body
            )}
        </>
    );
}

export default function Step4Review({ onOpenExplorer, onOpenErDiagram }) {
    const { state, actions } = useWizard();
    const { reviewData: rawReviewData, reviewTab, selectedObjects, analysisJobId } = state;
    // Apply Step 1 Migration Scope: only show categories the user selected.
    const scope = getScope(state);
    const reviewData = useMemo(() => {
        const out = {};
        Object.entries(rawReviewData || {}).forEach(([k, v]) => {
            if (!Array.isArray(v)) return; // skip metadata such as _jobId
            out[k] = isInScope(scope, k) ? v : [];
        });
        return out;
    }, [rawReviewData, scope.frontend, scope.backend, scope.database]);
    const visibleTabs = REVIEW_TABS.filter(t => isInScope(scope, t.key));

    // Counts follow the user's Step 1 scope: reset a tab that is out of scope.
    useEffect(() => {
        if (reviewTab && reviewTab !== 'all' && !visibleTabs.some(t => t.key === reviewTab)) {
            actions.setReviewTab('all');
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [reviewTab, scope.frontend, scope.backend, scope.database]);
    
    const [loading, setLoading] = useState(false);
    const [loadError, setLoadError] = useState('');
    const [filterStatus, setFilterStatus] = useState('all');
    const [searchQuery, setSearchQuery] = useState('');
    const [page, setPage] = useState(1);
    const [rowsPerPage, setRowsPerPage] = useState(8);
    const [detailId, setDetailId] = useState(null);
    const [detailTab, setDetailTab] = useState('Details');
    const [drawerObj, setDrawerObj] = useState(null);
    const [moreOpen, setMoreOpen] = useState(false);
    const [validated, setValidated] = useState(false);

    useEffect(() => { setPage(1); }, [reviewTab, filterStatus, searchQuery]);

    // Load (or reload) whenever the analysed job changes - review data left
    // over from a previous job must not hide the new job's tables.
    // Recover the job id when the wizard state lost it (e.g. Step 2 fell back
    // to the local scan) so this page and the Solution Explorer can load.
    useEffect(() => {
        if (analysisJobId) return;
        try {
            const snap = JSON.parse(window.sessionStorage.getItem('msaccess_wizard_analysis_config') || 'null');
            if (snap?.jobId) {
                actions.setAnalysisJob(snap.jobId);
                actions.setAnalysisComplete(true);
            }
        } catch (e) { /* ignore */ }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [analysisJobId]);

    const countAll = (data) => Object.values(data || {}).reduce((n, v) => n + (Array.isArray(v) ? v.length : 0), 0);

    // Build review data from the objects Step 2 (Discovery) already found.
    const buildFromStep2 = () => {
        const res = state.analysisResult || {};
        const prog = state.analysisProgress || {};
        const pick = (resKey, progKey) => {
            const list = (Array.isArray(res[resKey]) && res[resKey].length) ? res[resKey] : (prog[progKey]?.items || []);
            return (Array.isArray(list) ? list : [])
                .map(x => (typeof x === 'string' ? { name: x } : x))
                .filter(x => x && x.name);
        };
        const groups = [
            ['tables', 'tables', 'TABLE', 'ENTITY'],
            ['queries', 'queries', 'QUERY', 'REPOSITORY_METHOD'],
            ['forms', 'forms', 'FORM', 'PAGE_FORM'],
            ['reports', 'reports', 'REPORT', 'REPORT_SERVICE'],
            ['macros', 'macros', 'MACRO', 'NAVIGATION'],
            ['modules', 'vba', 'VBA', 'SERVICE_METHOD'],
        ];
        const supportability = [];
        let tables = [];
        groups.forEach(([resKey, progKey, category, conversion]) => {
            const items = pick(resKey, progKey);
            if (resKey === 'tables') tables = items;
            else items.forEach(o => supportability.push({
                object: o.name, category, status: 'SUPPORTED_WITH_REVIEW', risk: 'MEDIUM',
                confidence: 0.7, conversion, reason: `${o.name} was discovered during analysis.`,
            }));
        });
        const hiddenTables = res.hidden_tables?.length ? res.hidden_tables
            : res.system_tables?.length ? res.system_tables
                : prog.hiddenTables?.items || prog.systemTables?.items || [];
        return {
            supportability,
            tables_detail: tables.map(t => ({
                name: t.name,
                row_count: t.row_count ?? t.rowCount ?? t.record_count ?? null,
                columns: Array.isArray(t.columns) ? t.columns.length : (t.columns || 0),
                is_linked: !!t.is_linked,
            })),
            hidden_tables: hiddenTables,
        };
    };

    // Merge missing categories from Step 2 into backend results.
    const mergeWithStep2 = (transformed) => {
        const local = transformReportData(buildFromStep2());
        const out = { ...transformed };
        Object.keys(local).forEach(k => {
            if (!(out[k] || []).length && (local[k] || []).length) out[k] = local[k];
        });
        return out;
    };

    const step2Signature = `${state.analysisResult ? 'r' : ''}-${state.analysisProgress?.tables?.count || 0}-${state.analysisProgress?.queries?.count || 0}-${state.analysisProgress?.forms?.count || 0}`;

    useEffect(() => {
        const key = analysisJobId || 'local';
        if (rawReviewData?._jobId === key && countAll(rawReviewData) > 0) return;
        if (!analysisJobId) {
            const local = transformReportData(buildFromStep2());
            if (countAll(local) > 0) {
                actions.setReviewData({ ...local, _jobId: 'local' });
                actions.selectAllObjects(Object.values(local).flat().filter(o => o.selected));
            }
            return;
        }
        loadReviewData();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [analysisJobId, step2Signature]);

    const loadReviewData = async (attempt = 0) => {
        if (!analysisJobId) return;
        setLoading(true);
        setLoadError('');
        try {
            // Report = supportability analysis; discovery = raw extracted objects.
            // Discovery guarantees the table list even when the report has no
            // TABLE rows (or is not written yet).
            const [reportRes, discoveryRes] = await Promise.allSettled([
                getReport(analysisJobId),
                getJobDiscovery(analysisJobId),
            ]);
            const report = reportRes.status === 'fulfilled' ? (reportRes.value || {}) : {};
            const discovery = discoveryRes.status === 'fulfilled' ? (discoveryRes.value || {}) : {};
            if (reportRes.status !== 'fulfilled' && discoveryRes.status !== 'fulfilled') {
                throw reportRes.reason || discoveryRes.reason;
            }
            // Fall back to the discovery already loaded on Step 2 when the
            // backend calls return no tables (report not written yet, etc.).
            const step2Tables = (state.analysisResult?.tables?.length ? state.analysisResult.tables : null)
                || state.analysisProgress?.tables?.items || [];
            const discoveryTables = (discovery.tables || []).length ? discovery.tables : step2Tables;
            report.hidden_tables = discovery.hidden_tables?.length ? discovery.hidden_tables
                : discovery.system_tables?.length ? discovery.system_tables
                    : state.analysisResult?.hidden_tables?.length ? state.analysisResult.hidden_tables
                        : state.analysisResult?.system_tables?.length ? state.analysisResult.system_tables
                            : state.analysisProgress?.hiddenTables?.items || state.analysisProgress?.systemTables?.items || [];
            if (!(report.tables_detail || []).length && discoveryTables.length) {
                report.tables_detail = discoveryTables
                    .map(t => (typeof t === 'string' ? { name: t } : t))
                    .filter(t => t && t.name)
                    .map(t => ({
                        name: t.name,
                        row_count: t.row_count ?? t.rowCount ?? t.record_count ?? null,
                        columns: Array.isArray(t.columns) ? t.columns.length : (t.columns || 0),
                        is_linked: !!t.is_linked,
                    }));
            }
            const transformed = mergeWithStep2(transformReportData(report));
            const total = countAll(transformed);
            if (total === 0 && attempt < 5) {
                // Results not persisted yet - retry instead of caching an empty view.
                setTimeout(() => loadReviewData(attempt + 1), 3000);
                return;
            }
            actions.setReviewData({ ...transformed, _jobId: analysisJobId });
            actions.selectAllObjects(Object.values(transformed).flat().filter(o => o.selected));
        } catch (err) {
            console.error('Failed to load review data:', err);
            const local = transformReportData(buildFromStep2());
            if (countAll(local) > 0) {
                actions.setReviewData({ ...local, _jobId: analysisJobId });
                actions.selectAllObjects(Object.values(local).flat().filter(o => o.selected));
                return;
            }
            // Report may not be ready yet right after analysis - retry a few times.
            if (attempt < 5) {
                setTimeout(() => loadReviewData(attempt + 1), 3000);
                return;
            }
            setLoadError('Analysis results are not available yet for this job.');
        } finally {
            setLoading(false);
        }
    };

    // Transformation logic (simplified for brevity)
    const transformReportData = (report) => {
        const hiddenTables = (report.hidden_tables?.length ? report.hidden_tables : report.system_tables) || [];
        const hiddenNames = new Set(hiddenTables.map(table =>
            String(typeof table === 'string' ? table : table?.name || '').toLowerCase()
        ).filter(Boolean));
        // Normalise category casing ("table", "Query", ...) so counts match.
        // Keep hidden tables in a separate opt-in list rather than selecting them by default.
        const supportability = (report.supportability || []).map(s => ({
            ...s,
            category: String(s.category || '').toUpperCase(),
        })).filter(s => !(s.category === 'TABLE' && (
            isHiddenTable(s.object) || hiddenNames.has(String(s.object || '').toLowerCase())
        )));
        report = {
            ...report,
            tables_detail: filterHiddenTables(report.tables_detail || []).filter(
                table => !hiddenNames.has(String(table.name || '').toLowerCase())
            ),
        };
        const funcSummaries = report.functionality_summaries || [];
        const summaryMap = new Map(funcSummaries.map(s => [s.object_name, s]));

        const enhanceReason = (item) => {
            const summary = summaryMap.get(item.object);
            const status = item.status;
            const originalReason = summary?.what_it_does || summary?.description || item.reason || item.details;
            const isManual = item.conversion === 'MANUAL' || (item.target && item.target.toLowerCase().includes('manual'));

            if (status === 'UNSUPPORTED' || status === 'FAILED_EXTRACTION' || isManual) {
                let strongReasoning = summary?.reason || `Architectural Limitation: This object has been flagged for Manual Migration. `;

                if (!summary?.reason) {
                    if (item.category === 'QUERY' && (originalReason?.includes('CROSSTAB') || originalReason?.includes('PIVOT'))) {
                        strongReasoning += `Automated AI migration is prohibited for CROSSTAB/Pivot structures because they rely on the JET/ACE dynamic column engine. Generating a 1:1 JPA equivalent would lead to unstable schema types and "N+1" performance issues. A human architect must redesign this as a Spring Boot aggregate service and a React DataGrid view.`;
                    } else if (item.category?.includes('VBA') || item.category === 'MODULE') {
                        strongReasoning += `The logic contains deep dependencies on Windows COM/OLE APIs or local file-system hooks (e.g., Outlook/Excel automation). AI cannot safely modernize these to a web-based Spring Boot architecture without risking a complete break in business workflows. Human intervention is required to implement modern API-based alternatives (like Microsoft Graph).`;
                    } else if (item.category === 'FORM' && originalReason?.includes('unbound')) {
                        strongReasoning += `This form uses complex event-driven logic that does not follow standard CRUD patterns. Attempting an automated AI conversion would result in "hallucinated" React states that do not match your original business rules. Manual reconstruction ensures that specific user-interaction sequences are preserved correctly.`;
                    } else {
                        strongReasoning += `${originalReason || 'Proprietary desktop-centric patterns detected.'}\n\nWhy Manual and not AI?\n1. Architectural Integrity: AI-driven "best-guess" conversion of monolithic desktop logic into distributed web code frequently results in brittle, unmaintainable "spaghetti" code.\n2. Security Risk: Legacy Access objects often use insecure data handling patterns. Manual review ensures we implement modern JWT/OAuth2 standards rather than migrating vulnerabilities.\n3. Business Logic Fidelity: Automated tools lack the domain context to distinguish between "legacy dead code" and "critical edge-case logic."`;
                    }
                }

                return strongReasoning;
            }
            return originalReason;
        };

        const tableDetails = new Map((report.tables_detail || []).map(t => [String(t.name).toLowerCase(), t]));
        const tableRecordCount = (name, summary) => {
            const d = tableDetails.get(String(name).toLowerCase());
            if (d && d.row_count !== null && d.row_count !== undefined) return formatNumber(d.row_count);
            return summary?.detail_counts || '—';
        };
        const supportTables = supportability.filter(s => String(s.category).toUpperCase() === 'TABLE');
        const seenTables = new Set(supportTables.map(s => String(s.object).toLowerCase()));
        // Tables extracted but missing from supportability still count and show.
        const extraTables = (report.tables_detail || [])
            .filter(t => !seenTables.has(String(t.name).toLowerCase()))
            .map(t => ({ object: t.name, category: 'TABLE', status: 'SUPPORTED', risk: 'LOW', confidence: 0.9, conversion: 'ENTITY',
                         reason: `${t.name} is a ${t.is_linked ? 'linked' : 'local'} table with ${t.columns} column(s).` }));

        const visibleTables = [...supportTables, ...extraTables].map((s, i) => {
                const summary = summaryMap.get(s.object);
                return {
                    id: `table-${i}`, name: s.object, category: 'tables', recordCount: tableRecordCount(s.object, summary), target: 'PostgreSQL Table', status: s.status, risk: s.risk, confidence: s.confidence, reason: enhanceReason(s), conversion: s.conversion, selected: true,
                    aiReason: summary?.description, humanAction: summary?.human_action
                };
            });
        const hiddenReviewTables = hiddenTables.map((table, i) => {
            const item = typeof table === 'string' ? { name: table } : table;
            const name = item?.name;
            const rowCount = item?.row_count ?? item?.records;
            const columnCount = Array.isArray(item?.columns) ? item.columns.length : (item?.columns || 0);
            return {
                id: `hidden-table-${i}`,
                name,
                category: 'tables',
                recordCount: rowCount === undefined || rowCount === null ? '—' : formatNumber(rowCount),
                target: 'PostgreSQL Table',
                status: 'SUPPORTED_WITH_REVIEW',
                risk: item?.is_system ? 'HIGH' : 'MEDIUM',
                confidence: 1,
                reason: `${item?.excluded_reason || 'Access table marked hidden'}. Select this table to include it in migration.`,
                conversion: 'ENTITY',
                selected: false,
                isHidden: true,
                columnCount,
                aiReason: item?.description,
                humanAction: 'Optional: select to migrate this hidden table.',
            };
        }).filter(table => table.name);

        return {
            tables: [...visibleTables, ...hiddenReviewTables],
            queries: supportability.filter(s => s.category === 'QUERY').map((s, i) => {
                const summary = summaryMap.get(s.object);
                return {
                    id: `query-${i}`, name: s.object, category: 'queries', recordCount: summary?.detail_counts || '—', target: 'JPA Repository / Custom Query', status: s.status, risk: s.risk, confidence: s.confidence, reason: enhanceReason(s), conversion: s.conversion, selected: true,
                    aiReason: summary?.description, humanAction: summary?.human_action
                };
            }),
            forms: supportability.filter(s => s.category === 'FORM').map((s, i) => {
                const summary = summaryMap.get(s.object);
                const mapping = normalizeFormMapping(s.conversion, s.target);
                const itemWithMapping = { ...s, ...mapping };
                return {
                    id: `form-${i}`, name: s.object, category: 'forms', recordCount: summary?.detail_counts || '—', target: mapping.target, status: s.status, risk: s.risk, confidence: s.confidence, reason: enhanceReason(itemWithMapping), conversion: mapping.conversion, selected: true,
                    aiReason: summary?.description, humanAction: summary?.human_action
                };
            }),
            reports: supportability.filter(s => s.category === 'REPORT').map((s, i) => {
                const summary = summaryMap.get(s.object);
                return {
                    id: `report-${i}`, name: s.object, category: 'reports', recordCount: summary?.detail_counts || '—', target: 'Report Service + PDF/Excel', status: s.status, risk: s.risk, confidence: s.confidence, reason: enhanceReason(s), conversion: s.conversion, selected: true,
                    aiReason: summary?.description, humanAction: summary?.human_action
                };
            }),
            modules: supportability.filter(s => s.category === 'VBA' || s.category === 'VBA_MODULE' || s.category === 'VBA_FUNCTION' || s.category === 'VBA_SUB').map((s, i) => {
                const summary = summaryMap.get(s.object);
                return {
                    id: `module-${i}`, name: s.object, category: 'modules', recordCount: summary?.detail_counts || '—', target: 'Spring Service / Utility', status: s.status, risk: s.risk, confidence: s.confidence, reason: enhanceReason(s), conversion: s.conversion, selected: true,
                    aiReason: summary?.description, humanAction: summary?.human_action
                };
            }),
            macros: supportability.filter(s => s.category === 'MACRO').map((s, i) => {
                const summary = summaryMap.get(s.object);
                return {
                    id: `macro-${i}`, name: s.object, category: 'macros', recordCount: summary?.detail_counts || '—', target: 'React Navigation / API Call', status: s.status, risk: s.risk, confidence: s.confidence, reason: enhanceReason(s), conversion: s.conversion, selected: true,
                    aiReason: summary?.description, humanAction: summary?.human_action
                };
            }),
            externalDependencies: (report.externalDependencies || []).map((dep, i) => {
                const name = dep.name || dep.type;
                const summary = summaryMap.get(name);
                return {
                    id: `ext-${i}`, name: name, category: 'externalDependencies', recordCount: summary?.detail_counts || '—', target: dep.migrationStrategy || 'Manual Review', status: 'UNSUPPORTED', risk: dep.riskLevel || 'HIGH', confidence: 0, reason: enhanceReason({ ...dep, object: name, status: 'UNSUPPORTED', conversion: 'MANUAL' }), conversion: 'MANUAL', selected: false,
                    aiReason: summary?.description, humanAction: summary?.human_action
                };
            }),
        };
    };


    const isUnsupported = (obj) =>
        obj.status === 'UNSUPPORTED' ||
        obj.status === 'FAILED_EXTRACTION' ||
        obj.conversion === 'MANUAL' ||
        (obj.target && obj.target.toLowerCase().includes('manual'));

    const isSupported = (obj) =>
        obj.status === 'SUPPORTED' &&
        obj.conversion !== 'MANUAL' &&
        !(obj.target && obj.target.toLowerCase().includes('manual'));

    const isReview = (obj) => !isSupported(obj) && !isUnsupported(obj);

    // Filter logic helper for counts
    const matchesStatusFilter = (obj, status) => {
        if (status === 'all') return true;
        if (status === 'SUPPORTED') return isSupported(obj);
        if (status === 'SUPPORTED_WITH_REVIEW') return isReview(obj);
        if (status === 'UNSUPPORTED') return isUnsupported(obj);
        if (status === 'selected') return selectedObjects.has(obj.id);
        return true;
    };

    const currentObjects = useMemo(() => {
        const objects = reviewTab === 'all'
            ? Object.values(reviewData).flat()
            : (reviewData[reviewTab] || []);

        return objects.filter(obj => {
            const matchesSearch = !searchQuery ||
                obj.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
                obj.target.toLowerCase().includes(searchQuery.toLowerCase());

            const matchesStatus = matchesStatusFilter(obj, filterStatus);

            return matchesSearch && matchesStatus;
        });
    }, [reviewData, reviewTab, filterStatus, searchQuery, selectedObjects]);

    // Summary Card Counts: filtered by current Object Type (reviewTab)
    const objectsForSummary = useMemo(() => {
        return reviewTab === 'all'
            ? Object.values(reviewData).flat()
            : (reviewData[reviewTab] || []);
    }, [reviewData, reviewTab]);

    const totalObjectsCount = objectsForSummary.length;
    const unsupportedCount = objectsForSummary.filter(isUnsupported).length;
    const supportedCount = objectsForSummary.filter(isSupported).length;
    const reviewCount = objectsForSummary.filter(isReview).length;

    // Tab Counts: filtered by current Status (filterStatus)
    const getTabCount = (tabKey) => {
        const objects = reviewData[tabKey] || [];
        return objects.filter(obj => matchesStatusFilter(obj, filterStatus)).length;
    };

    // Calculate true counts for each category (Tier 2 tabs) - independent of selection
    const categoryCounts = useMemo(() => {
        const counts = {};
        REVIEW_TABS.forEach(tab => {
            const objects = reviewData[tab.key] || [];
            counts[tab.key] = {
                category: tab.key,
                total: objects.length,
                fullySupported: objects.filter(isSupported).length,
                needsReview: objects.filter(isReview).length,
                manualSkipped: objects.filter(isUnsupported).length,
            };
        });
        return counts;
    }, [reviewData]);

    // Calculate aggregate totals for all categories
    const globalCounts = useMemo(() => {
        const allObjects = Object.values(reviewData).flat();
        return {
            total: allObjects.length,
            fullySupported: allObjects.filter(isSupported).length,
            needsReview: allObjects.filter(isReview).length,
            manualSkipped: allObjects.filter(isUnsupported).length,
        };
    }, [reviewData]);

    // Tier 1 Summary Data: reflects current category if one is selected, else global
    const summaryData = useMemo(() => {
        if (reviewTab === 'all') {
            return globalCounts;
        }
        return categoryCounts[reviewTab] || { total: 0, fullySupported: 0, needsReview: 0, manualSkipped: 0 };
    }, [reviewTab, globalCounts, categoryCounts]);

    const currentSelectedCount = useMemo(() => {
        return currentObjects.filter(o => o.status !== 'UNSUPPORTED' && o.status !== 'FAILED_EXTRACTION' && selectedObjects.has(o.id)).length;
    }, [currentObjects, selectedObjects]);
    const selectedHiddenCount = useMemo(
        () => (reviewData.tables || []).filter(o => o.isHidden && selectedObjects.has(o.id)).length,
        [reviewData.tables, selectedObjects]
    );

    const handleSelectAll = () => {
        const selectable = currentObjects.filter(o => o.status !== 'UNSUPPORTED' && o.status !== 'FAILED_EXTRACTION');
        actions.selectAllObjects(selectable);
    };

    const handleGlobalSelectAll = () => {
        const allObjectsFlat = Object.values(reviewData).flat();
        const allSelectable = allObjectsFlat.filter(o => o.status !== 'UNSUPPORTED' && o.status !== 'FAILED_EXTRACTION');
        actions.selectAllObjects(allSelectable);
    };

    const handleDeselectAll = () => {
        actions.deselectAllObjects(currentObjects.map(o => o.id));
    };

    const handleTargetChange = (objectId, newTarget) => {
        // Need to find which tab this object belongs to
        const obj = currentObjects.find(o => o.id === objectId);
        const targetTab = obj?.category || reviewTab;

        const mapping = targetTab === 'forms' && FORM_CONVERSION_BY_TARGET[newTarget]
            ? { target: newTarget, conversion: FORM_CONVERSION_BY_TARGET[newTarget] }
            : { target: newTarget };
        actions.updateObjectMapping(targetTab, objectId, mapping);
    };


    const getObjectDescription = (object) => {
        const recordSummary = object.recordCount && object.recordCount !== '—'
            ? `Contains ${object.recordCount} records.`
            : 'Record count is available after source inspection.';

        const category = object.category || reviewTab;

        if (category === 'tables') {
            return `${object.name} is a database table. ${recordSummary}`;
        }
        if (category === 'forms') {
            return `${object.name} is an Access form for entering and viewing records. ${recordSummary}`;
        }
        if (category === 'queries') {
            return `${object.name} is an Access query used to retrieve or transform records.`;
        }
        if (category === 'reports') {
            return `${object.name} is an Access report generated from application records.`;
        }
        if (category === 'modules') {
            return `${object.name} is a VBA module containing application logic.`;
        }
        if (category === 'macros') {
            return `${object.name} is an Access macro that automates application actions.`;
        }
        return `${object.name} is an external dependency requiring migration review.`;
    };

    // ---------- Redesigned layout ----------
    const pct = (n) => (summaryData.total ? Math.round((n / summaryData.total) * 100) : 0);
    const totalPages = Math.max(1, Math.ceil(currentObjects.length / rowsPerPage));
    const safePage = Math.min(page, totalPages);
    const pageObjects = currentObjects.slice((safePage - 1) * rowsPerPage, safePage * rowsPerPage);
    const detailObj = Object.values(reviewData).flat().find(o => o.id === detailId) || null;
    const readyCount = summaryData.fullySupported + summaryData.needsReview;
    const readyPct = pct(readyCount);
    const mappedCount = objectsForSummary.filter(o => o.target).length;
    const tabLabel = (key) => (REVIEW_TABS.find(t => t.key === key)?.label || 'Object');
    const singular = (key) => ({ tables: 'Table', queries: 'Query', forms: 'Form', reports: 'Report', modules: 'Module', macros: 'Macro', externalDependencies: 'Dependency' }[key] || 'Object');

    const statusInfo = (obj) => {
        if (isUnsupported(obj)) return { label: 'Manual', cls: 'danger', Icon: XCircle };
        if (isReview(obj)) return { label: 'Review', cls: 'warning', Icon: AlertTriangle };
        return { label: 'Supported', cls: 'success', Icon: CheckCircle2 };
    };

    // Build detail-panel content dynamically from the analysed Access object.
    const snake = (s) => String(s || '').replace(/([a-z0-9])([A-Z])/g, '$1_$2').replace(/[^A-Za-z0-9]+/g, '_').replace(/^_+|_+$/g, '').toLowerCase();
    const findSourceMeta = (obj) => {
        const res = state.analysisResult || {};
        const key = obj.category === 'modules' ? 'modules' : obj.category;
        const list = Array.isArray(res[key]) ? res[key] : [];
        return list.find(x => x && typeof x === 'object' && x.name === obj.name) || null;
    };
    const ARCH_BY_CATEGORY = {
        tables: { arch: 'PostgreSQL', kind: 'table', nameFn: snake },
        queries: { arch: 'Spring Data JPA', kind: 'repository method', nameFn: (n) => `${snake(n).replace(/^qry_?/, '')}Query` },
        forms: { arch: 'React', kind: 'page / form', nameFn: (n) => `${String(n).replace(/^frm_?/i, '')}Page` },
        reports: { arch: 'Spring Boot', kind: 'report service', nameFn: (n) => `${String(n).replace(/^rpt_?/i, '')}ReportService` },
        modules: { arch: 'Spring Boot', kind: 'service', nameFn: (n) => `${String(n).replace(/^(mod|bas)_?/i, '')}Service` },
        macros: { arch: 'React', kind: 'navigation / action', nameFn: (n) => `${String(n).replace(/^mcr_?/i, '')}Action` },
        externalDependencies: { arch: 'Manual Review', kind: 'integration', nameFn: (n) => n },
    };
    const buildDetail = (obj) => {
        const cfg = ARCH_BY_CATEGORY[obj.category] || ARCH_BY_CATEGORY.externalDependencies;
        const meta = findSourceMeta(obj);
        const columns = Array.isArray(meta?.columns) ? meta.columns : [];
        const hasCount = obj.recordCount !== undefined && obj.recordCount !== null && obj.recordCount !== '—' && obj.recordCount !== '';
        const confidence = typeof obj.confidence === 'number' ? Math.round(obj.confidence * 100) : null;
        const rows = [
            { icon: Database, label: obj.category === 'tables' ? 'Target Table' : 'Target Name', value: cfg.nameFn(obj.name), editable: true },
            { icon: Server, label: 'Target Architecture', value: cfg.arch },
            { icon: Layers, label: 'Target Mapping', value: obj.target || '—' },
        ];
        if (obj.category === 'tables') {
            rows.push({ icon: Hash, label: 'Record Count', value: hasCount ? obj.recordCount : '—' });
            if (columns.length) rows.push({ icon: LayoutGrid, label: 'Columns', value: columns.length });
            if (meta && 'is_linked' in meta) rows.push({ icon: FolderTree, label: 'Source', value: meta.is_linked ? 'Linked table' : 'Local table' });
        } else if (hasCount) {
            rows.push({ icon: Hash, label: 'Details', value: obj.recordCount });
        }
        if (obj.conversion) rows.push({ icon: FileText, label: 'Conversion', value: obj.conversion.replace(/_/g, ' ') });
        if (obj.risk) rows.push({ icon: AlertTriangle, label: 'Risk', value: String(obj.risk) });
        if (confidence !== null) rows.push({ icon: ShieldCheck, label: 'Confidence', value: `${confidence}%` });

        const st = statusInfo(obj);
        const readyText = st.cls === 'success'
            ? `Fully supported. Will be migrated to ${cfg.arch} as a ${cfg.kind}.`
            : st.cls === 'warning'
                ? `Supported with review. Verify the ${cfg.kind} mapping to ${cfg.arch} before generation.`
                : `Cannot be migrated automatically to ${cfg.arch}. Manual work required.`;

        const targetLabel = obj.category === 'tables' ? 'Target table valid' : `Target ${cfg.kind} valid`;
        const compatLabel = { tables: 'Schema compatible', queries: 'SQL compatible', forms: 'Controls compatible', reports: 'Layout compatible', modules: 'VBA logic compatible', macros: 'Actions compatible' }[obj.category] || 'Integration compatible';
        const checks = [
            ['Mapping configured', !!obj.target],
            [targetLabel, !isUnsupported(obj)],
            [compatLabel, isSupported(obj)],
            ['Ready for migration', !isUnsupported(obj) && selectedObjects.has(obj.id)],
        ];
        return { cfg, rows, readyText, checks, columns, st };
    };

    const handleMapDefault = () => {
        currentObjects.forEach(obj => {
            if (!selectedObjects.has(obj.id)) return;
            const opts = TARGET_OPTIONS[obj.category] || [];
            if (opts[0]) actions.updateObjectMapping(obj.category, obj.id, { target: opts[0] });
        });
    };

    const handleValidate = () => {
        setValidated(true);
        setTimeout(() => setValidated(false), 2500);
    };

    const handleDrawerSave = (changes) => {
        if (!drawerObj) return;
        actions.updateObjectMapping(drawerObj.category, drawerObj.id, changes);
        setDrawerObj(null);
    };

    const kpis = [
        { key: 'all', label: 'Total Objects', value: summaryData.total, Icon: Table2, cls: 'primary', pill: null },
        { key: 'SUPPORTED', label: 'Fully Supported', value: summaryData.fullySupported, Icon: Layers, cls: 'success', pill: `${pct(summaryData.fullySupported)}%` },
        { key: 'SUPPORTED_WITH_REVIEW', label: 'Needs Review', value: summaryData.needsReview, Icon: AlertTriangle, cls: 'warning', pill: `${pct(summaryData.needsReview)}%` },
        { key: 'UNSUPPORTED', label: 'Manual / Skipped', value: summaryData.manualSkipped, Icon: XCircle, cls: 'danger', pill: `${pct(summaryData.manualSkipped)}%` },
    ];

    const chips = [
        { key: 'all', label: 'All Objects', count: totalObjectsCount },
        { key: 'SUPPORTED', label: 'Supported', count: supportedCount },
        { key: 'SUPPORTED_WITH_REVIEW', label: 'Needs Review', count: reviewCount },
        { key: 'UNSUPPORTED', label: 'Manual/Skipped', count: unsupportedCount },
    ];

    const selectableCurrent = currentObjects.filter(o => o.status !== 'UNSUPPORTED' && o.status !== 'FAILED_EXTRACTION');
    const allCurrentSelected = selectableCurrent.length > 0 && currentSelectedCount === selectableCurrent.length;

    return (
        <div className={`mr-root ${detailObj ? 'with-detail' : ''}`}>
            <div className="mr-main">
                {/* Header */}
                <div className="mr-header">
                    <div className="mr-header-left">
                        <div className="mr-header-icon"><Layers size={24} /></div>
                        <div>
                            <h2 className="mr-title">Map &amp; Review Objects</h2>
                            <p className="mr-subtitle">Map Access database objects to PostgreSQL and review migration readiness.</p>
                        </div>
                    </div>
                    <div className="mr-header-right">
                        <div className="mr-validation">
                            <span className={`mr-badge ${summaryData.manualSkipped === 0 ? 'success' : 'warning'}`}>
                                {summaryData.manualSkipped === 0 ? <CheckCircle2 size={14} /> : <AlertTriangle size={14} />}
                                Validation: {summaryData.manualSkipped === 0 ? 'Passed' : 'Attention'}
                            </span>
                            <span className="mr-divider" />
                            <span className="mr-ready">{readyCount} / {summaryData.total} objects ready</span>
                        </div>
                        <button type="button" className="mr-icon-btn" title="Open Solution Explorer" onClick={onOpenExplorer}>
                            <FolderTree size={18} />
                        </button>
                    </div>
                </div>

                {loadError && !loading && (
                    <div className="alert alert-warning" style={{ textAlign: 'center', padding: '1.5rem', marginBottom: '1.5rem' }}>
                        <p style={{ margin: '0 0 0.75rem' }}>{loadError}</p>
                        <button className="btn btn-primary" onClick={() => loadReviewData()}>Retry</button>
                    </div>
                )}

                {loading && (
                    <div className="alert alert-info" style={{ textAlign: 'center', padding: '3rem' }}>
                        <div className="spinner" style={{ margin: '0 auto 1rem' }} />
                        <p>Loading analysis results...</p>
                    </div>
                )}

                {!loading && (
                    <>
                        {/* KPI cards */}
                        <div className="mr-kpis">
                            {kpis.map(({ key, label, value, Icon, cls, pill }) => (
                                <button
                                    type="button"
                                    key={key}
                                    className={`mr-kpi ${cls} ${filterStatus === key ? 'active' : ''}`}
                                    onClick={() => setFilterStatus(key)}
                                >
                                    <div className="mr-kpi-head">
                                        <span className={`mr-kpi-icon ${cls}`}><Icon size={16} /></span>
                                        <span className={`mr-kpi-label ${cls}`}>{label}</span>
                                    </div>
                                    <div className="mr-kpi-body">
                                        <span className="mr-kpi-value">{value}</span>
                                        {pill && <span className={`mr-pill ${cls}`}>{pill}</span>}
                                    </div>
                                </button>
                            ))}
                        </div>

                        {/* View tabs */}
                        <div className="mr-tabs">
                            <button type="button" className={`mr-tab ${reviewTab === 'all' ? 'active' : ''}`} onClick={() => actions.setReviewTab('all')}>
                                <LayoutGrid size={16} /> Overview
                            </button>
                            {visibleTabs.map(tab => (
                                <button
                                    type="button"
                                    key={tab.key}
                                    className={`mr-tab ${reviewTab === tab.key ? 'active' : ''}`}
                                    onClick={() => actions.setReviewTab(tab.key)}
                                >
                                    <span>{tab.icon}</span> {tab.label}
                                    <span className="mr-tab-count">{getTabCount(tab.key)}</span>
                                </button>
                            ))}
                        </div>

                        <div className="mr-card">
                            {/* Search + status chips */}
                            <div className="mr-filterbar">
                                <div className="mr-search">
                                    <Search size={16} />
                                    <input
                                        type="text"
                                        placeholder="Search objects by name, type, or description..."
                                        value={searchQuery}
                                        onChange={(e) => setSearchQuery(e.target.value)}
                                    />
                                    {searchQuery && <button type="button" onClick={() => setSearchQuery('')}><X size={14} /></button>}
                                </div>
                                <div className="mr-chips">
                                    {chips.map(c => (
                                        <button
                                            type="button"
                                            key={c.key}
                                            className={`mr-chip ${filterStatus === c.key ? 'active' : ''}`}
                                            onClick={() => setFilterStatus(c.key)}
                                        >
                                            {c.label} ({c.count})
                                        </button>
                                    ))}
                                </div>
                            </div>
                        </div>

                        <div className="mr-card">
                            {/* Action toolbar */}
                            <div className="mr-toolbar">
                                <div className="mr-toolbar-left">
                                    <label className="mr-selected">
                                        <input
                                            type="checkbox"
                                            checked={allCurrentSelected}
                                            onChange={() => (allCurrentSelected ? handleDeselectAll() : handleSelectAll())}
                                        />
                                        {currentSelectedCount} selected
                                    </label>
                                    <button type="button" className="mr-btn outline" onClick={handleMapDefault} disabled={currentSelectedCount === 0}>
                                        <Database size={14} /> Map to PostgreSQL
                                    </button>
                                    <span className="mr-vsep" />
                                    <button type="button" className={`mr-btn outline ${validated ? 'done' : ''}`} onClick={handleValidate}>
                                        <Check size={14} /> {validated ? 'Validated' : 'Validate'}
                                    </button>
                                    <div className="mr-more">
                                        <button type="button" className="mr-btn" onClick={() => setMoreOpen(v => !v)}>
                                            More Actions <ChevronDown size={14} />
                                        </button>
                                        {moreOpen && (
                                            <div className="mr-menu" onMouseLeave={() => setMoreOpen(false)}>
                                                <button type="button" onClick={() => { handleGlobalSelectAll(); setMoreOpen(false); }}>Select all globally</button>
                                                <button type="button" onClick={() => { handleDeselectAll(); setMoreOpen(false); }}>Deselect current</button>
                                                <button type="button" onClick={() => { setFilterStatus('selected'); setMoreOpen(false); }}>Show selected ({selectedObjects.size})</button>
                                                {onOpenExplorer && <button type="button" onClick={() => { onOpenExplorer(); setMoreOpen(false); }}>Open Solution Explorer</button>}
                                                {onOpenErDiagram && <button type="button" onClick={() => { onOpenErDiagram(); setMoreOpen(false); }}>Open ER Diagram</button>}
                                            </div>
                                        )}
                                    </div>
                                </div>
                                <div className="mr-toolbar-stats">
                                    Objects: <b>{totalObjectsCount}</b>
                                    <span>Mapped: <b>{mappedCount}</b></span>
                                    <span>Hidden selected: <b>{selectedHiddenCount}</b></span>
                                    <span>Ready: <span className="mr-pill success">{readyPct}%</span></span>
                                </div>
                            </div>

                            {/* Grid */}
                            <div className="mr-table-wrap">
                                <table className="mr-table">
                                    <thead>
                                        <tr>
                                            <th style={{ width: 44 }}>
                                                <input
                                                    type="checkbox"
                                                    checked={allCurrentSelected}
                                                    onChange={() => (allCurrentSelected ? handleDeselectAll() : handleSelectAll())}
                                                />
                                            </th>
                                            <th>Object (Access)</th>
                                            <th>Records</th>
                                            <th>Target</th>
                                            <th>Description</th>
                                            <th style={{ width: 44 }} />
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {pageObjects.map(obj => {
                                            const isInactive = obj.status === 'UNSUPPORTED' || obj.status === 'FAILED_EXTRACTION';
                                            const isSelected = selectedObjects.has(obj.id);
                                            return (
                                                <tr
                                                    key={obj.id}
                                                    className={detailId === obj.id ? 'active' : ''}
                                                    onClick={() => setDetailId(obj.id)}
                                                >
                                                    <td onClick={e => e.stopPropagation()}>
                                                        {!isInactive && (
                                                            <input type="checkbox" checked={isSelected} onChange={() => actions.toggleObjectSelection(obj.id)} />
                                                        )}
                                                    </td>
                                                    <td>
                                                        <div className="mr-obj">
                                                            <Table2 size={16} className="mr-obj-icon" />
                                                            <span className="mr-obj-name">{obj.name}</span>
                                                            {obj.isHidden && <span className="mr-pill warning">Hidden · opt-in</span>}
                                                        </div>
                                                    </td>
                                                    <td><span className="mr-count">{obj.recordCount}</span></td>
                                                    <td onClick={e => e.stopPropagation()}>
                                                        <div className="mr-select">
                                                            <Database size={14} />
                                                            <select
                                                                value={obj.target}
                                                                onChange={(e) => handleTargetChange(obj.id, e.target.value)}
                                                                disabled={isInactive}
                                                            >
                                                                {!(TARGET_OPTIONS[obj.category] || []).includes(obj.target) && obj.target && <option value={obj.target}>{obj.target}</option>}
                                                                {(TARGET_OPTIONS[obj.category] || []).map(opt => <option key={opt} value={opt}>{opt}</option>)}
                                                            </select>
                                                        </div>
                                                    </td>
                                                    <td onClick={e => e.stopPropagation()} style={{ minWidth: 240, fontSize: '0.78rem', color: '#475569' }}>
                                                        <DescriptionPopover object={obj} category={obj.category} summary={getObjectDescription(obj)} />
                                                    </td>
                                                    <td onClick={e => e.stopPropagation()}>
                                                        <button type="button" className="mr-dots" title="Edit mapping" onClick={() => setDrawerObj(obj)}>
                                                            <MoreHorizontal size={16} />
                                                        </button>
                                                    </td>
                                                </tr>
                                            );
                                        })}
                                    </tbody>
                                </table>
                                {currentObjects.length === 0 && (
                                    <div className="mr-empty">No objects found matching your criteria.</div>
                                )}
                            </div>

                            {/* Pagination */}
                            <div className="mr-pager">
                                <span className="mr-pager-info">
                                    Showing {currentObjects.length === 0 ? 0 : (safePage - 1) * rowsPerPage + 1}–{Math.min(safePage * rowsPerPage, currentObjects.length)} of {currentObjects.length} objects
                                </span>
                                <div className="mr-pages">
                                    <button type="button" disabled={safePage <= 1} onClick={() => setPage(safePage - 1)}><ChevronLeft size={14} /></button>
                                    {Array.from({ length: totalPages }, (_, i) => i + 1)
                                        .filter(p => p === 1 || p === totalPages || Math.abs(p - safePage) <= 2)
                                        .map(p => (
                                            <button type="button" key={p} className={p === safePage ? 'active' : ''} onClick={() => setPage(p)}>{p}</button>
                                        ))}
                                    <button type="button" disabled={safePage >= totalPages} onClick={() => setPage(safePage + 1)}><ChevronRight size={14} /></button>
                                </div>
                                <label className="mr-rpp">
                                    Rows per page:
                                    <select value={rowsPerPage} onChange={(e) => { setRowsPerPage(Number(e.target.value)); setPage(1); }}>
                                        {[8, 15, 25, 50].map(n => <option key={n} value={n}>{n}</option>)}
                                    </select>
                                </label>
                            </div>
                        </div>
                    </>
                )}
            </div>

            {/* Detail panel */}
            {detailObj && (() => {
                const st = statusInfo(detailObj);
                return (
                    <aside className="mr-detail">
                        <div className="mr-detail-head">
                            <div className="mr-header-icon small"><Table2 size={20} /></div>
                            <div style={{ flex: 1, minWidth: 0 }}>
                                <div className="mr-detail-name">{detailObj.name}</div>
                                <div className="mr-detail-type">Access {singular(detailObj.category)} → {(ARCH_BY_CATEGORY[detailObj.category] || {}).arch || 'Target'}</div>
                            </div>
                            <button type="button" className="mr-close" onClick={() => setDetailId(null)}><X size={18} /></button>
                        </div>

                        <div className="mr-detail-tabs">
                            {['Details', 'Mapping', 'Fields', 'Preview'].map(t => (
                                <button type="button" key={t} className={detailTab === t ? 'active' : ''} onClick={() => setDetailTab(t)}>{t}</button>
                            ))}
                        </div>

                        {detailTab === 'Details' && (() => {
                            const d = buildDetail(detailObj);
                            return (
                            <>
                                <div className={`mr-ready-box ${st.cls}`}>
                                    <st.Icon size={22} />
                                    <div>
                                        <div className="mr-ready-title">
                                            {st.cls === 'success' ? 'Migration Ready' : st.cls === 'warning' ? 'Review Required' : 'Manual Migration'}
                                        </div>
                                        <div className="mr-ready-text">{d.readyText}</div>
                                    </div>
                                </div>

                                <div className="mr-info">
                                    {d.rows.map(r => (
                                        <div className="mr-info-row" key={r.label}>
                                            <span><r.icon size={14} /> {r.label}</span>
                                            <b>{r.value}</b>
                                            {r.editable && (
                                                <button type="button" className="mr-edit" onClick={() => setDrawerObj(detailObj)} title="Edit mapping"><Pencil size={13} /></button>
                                            )}
                                        </div>
                                    ))}
                                    <div className="mr-info-row"><span><ShieldCheck size={14} /> Support Status</span><span className={`mr-status ${st.cls}`}><st.Icon size={12} /> {st.label}</span></div>
                                </div>

                                <div className="mr-section-title"><FileText size={15} /> Description</div>
                                <div className="mr-desc">
                                    <DescriptionPopover object={detailObj} category={detailObj.category} summary={getObjectDescription(detailObj)} />
                                </div>

                                <div className="mr-section-title"><ShieldCheck size={15} /> Validation</div>
                                <ul className="mr-checks">
                                    {d.checks.map(([label, ok]) => (
                                        <li key={label} className={ok ? 'ok' : 'warn'}>
                                            {ok ? <CheckCircle2 size={16} /> : <AlertTriangle size={16} />} {label}
                                        </li>
                                    ))}
                                </ul>
                            </>
                            );
                        })()}

                        {detailTab === 'Mapping' && (
                            <div className="mr-info">
                                <div className="mr-info-row"><span>Source</span><b>{detailObj.name}</b></div>
                                <div className="mr-info-row"><span>Category</span><b>{tabLabel(detailObj.category)}</b></div>
                                <div className="mr-info-row"><span>Target</span><b>{detailObj.target}</b></div>
                                <div className="mr-info-row"><span>Conversion</span><b>{detailObj.conversion?.replace(/_/g, ' ') || '—'}</b></div>
                                <div className="mr-info-row"><span>Risk</span><b>{String(detailObj.risk || '—')}</b></div>
                                <button type="button" className="mr-btn primary" style={{ marginTop: '0.75rem' }} onClick={() => setDrawerObj(detailObj)}>
                                    <Pencil size={14} /> Edit Mapping
                                </button>
                            </div>
                        )}

                        {(detailTab === 'Fields' || detailTab === 'Preview') && (
                            <div className="mr-desc">
                                {detailTab === 'Fields'
                                    ? 'Field-level details are available in the Solution Explorer.'
                                    : 'Preview of generated code is available in the Solution Explorer.'}
                                {onOpenExplorer && (
                                    <div style={{ marginTop: '0.75rem' }}>
                                        <button type="button" className="mr-btn outline" onClick={onOpenExplorer}><FolderTree size={14} /> Open Solution Explorer</button>
                                    </div>
                                )}
                            </div>
                        )}
                    </aside>
                );
            })()}

            {drawerObj && (
                <MappingDrawer
                    object={drawerObj}
                    tab={drawerObj.category}
                    onSave={handleDrawerSave}
                    onClose={() => setDrawerObj(null)}
                />
            )}
        </div>
    );
}
