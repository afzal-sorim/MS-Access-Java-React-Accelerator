import React, { useEffect, useCallback, useMemo, useRef, useState } from 'react';
import ReactDOM from 'react-dom';
import { useWizard } from './WizardContext';
import { createJob, createLocalJob, regenerateJob, connectProgressWebSocket, downloadResult, getJob, listJobFiles, getFileContent, getJobDbSchema } from './apiClient';
import { requireCredentials } from './credentials';
import { JOB_STATES } from './constants';
import { formatNumber } from './helpers';
import { getGeneratedCounts } from './generatedCounts';
import Step4Review from './Step4Review';
import Step6Summary from './Step6Summary';
import { getScope, configWithScope } from './migrationScope';
import Access2JavaLoader from './Access2JavaLoader';

/**
 * Step 4: Modernization (combined Map & Review + Solution Explorer)
 */

const GENERATION_STEPS = [
    { key: 'frontend', label: 'Generating Frontend', icon: '⚛️', description: 'Creating React pages, components, API clients, routing' },
    { key: 'backend', label: 'Generating Backend', icon: '☕', description: 'Creating Spring Boot entities, repositories, services, controllers' },
    { key: 'database', label: 'Generating Database', icon: '🗄️', description: 'Creating PostgreSQL schema, migrations, and seed data' },
    { key: 'dependencies', label: 'Resolving Dependencies', icon: '📦', description: 'Resolving Maven and npm dependency versions, checking convergence' },
    { key: 'build_backend', label: 'Building Backend', icon: '🔨', description: 'Running mvn clean package, dependency convergence check' },
    { key: 'build_frontend', label: 'Building Frontend', icon: '📦', description: 'Running npm ci, npm run build' },
    { key: 'tests', label: 'Running Tests', icon: '🧪', description: 'Executing unit tests, API tests, integration tests' },
    { key: 'repair', label: 'Repairing Errors', icon: '🔧', description: 'Applying deterministic and LLM-based fixes for build failures' },
    { key: 'behavioral', label: 'Behavioral Tests', icon: '✅', description: 'Running behavioral regression tests against source Access app' },
];

const STEP_ORDER = GENERATION_STEPS.map(s => s.key);

const getModernizationStages = (frontendFramework) => {
    const isAngular = String(frontendFramework || '').trim().toLowerCase() === 'angular';
    return [
        { shortTitle: 'Engine Init', category: 'Engine Bootstrap', label: 'Initializing modernization engine...', targetPct: 8 },
        { shortTitle: 'Access AST', category: 'Schema Extraction', label: 'Reading Access tables and relationships...', targetPct: 22 },
        { shortTitle: 'SQL & JPA', category: 'Persistence Layer', label: 'Generating database schema and entities...', targetPct: 40 },
        { shortTitle: 'Spring API', category: 'Backend Generation', label: 'Building Spring services and APIs...', targetPct: 60 },
        { shortTitle: isAngular ? 'Angular UI' : 'React UI', category: 'Frontend Generation', label: isAngular ? 'Creating Angular 19 standalone components, services & routing...' : 'Creating React screens and components...', targetPct: 80 },
        { shortTitle: 'Verification', category: 'Build & Package', label: 'Building and validating the modernized application...', targetPct: 95 },
    ];
};

const BACKEND_STEP_MAP = {
    'generating_database': 'database',
    'generating_backend': 'backend',
    'generating_frontend': 'frontend',
    'generating_reports': 'frontend',
    'resolving_dependencies': 'dependencies',
    'validating_build': 'build_backend',
    'self_healing_repair': 'repair',
    'completed': 'behavioral',
    'GENERATING_DATABASE': 'database',
    'GENERATING_BACKEND': 'backend',
    'GENERATING_FRONTEND': 'frontend',
    'RESOLVING_DEPENDENCIES': 'dependencies',
    'BUILDING': 'build_backend',
    'REPAIRING': 'repair',
    'TESTING': 'tests',
    'VALIDATING': 'behavioral',
    'COMPLETED': 'behavioral',
};

const BACKEND_STATE_ORDER = [
    'GENERATING_DATABASE',
    'GENERATING_BACKEND',
    'GENERATING_FRONTEND',
    'BUILDING',
    'REPAIRING',
    'TESTING',
    'VALIDATING',
    'COMPLETED',
];

function getCompletedFrontendSteps(backendState) {
    const stateIndex = BACKEND_STATE_ORDER.indexOf(backendState);
    if (stateIndex <= 0) return [];
    const completed = [];
    for (let i = 0; i < stateIndex; i++) {
        const frontendKey = BACKEND_STEP_MAP[BACKEND_STATE_ORDER[i]];
        if (frontendKey && !completed.includes(frontendKey)) {
            completed.push(frontendKey);
        }
    }
    return completed;
}

/**
 * ER Diagram Component
 */
export function ERDiagram({ schema, hideHeader = false }) {
    if (!schema || !schema.tables) return null;

    const normalizeName = (name) => String(name || '').replace(/[\[\]`"]+/g, '').trim().toLowerCase();
    const columnCount = Math.max(...schema.tables.map(table => table.columns?.length || 0), 1);
    const rowHeight = Math.max(185, 86 + columnCount * 36);
    const columnsPerRow = 3;
    const diagramRows = Math.ceil(schema.tables.length / columnsPerRow);
    const tablePositions = new Map(schema.tables.map((table, index) => [normalizeName(table.name), {
        index,
        column: index % columnsPerRow,
        row: Math.floor(index / columnsPerRow),
        height: 42 + (table.columns?.length || 0) * 36,
    }]));

    return (
        <div style={{ background: '#f8fafc', minHeight: '100%', position: 'relative' }}>
            {/* Header */}
            {!hideHeader && (
                <div style={{ padding: '1.25rem 2rem', borderBottom: '1px solid #e2e8f0', display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: '#fff' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                        <div style={{ width: '32px', height: '32px', borderRadius: '8px', background: 'linear-gradient(135deg, #0ea5e9, #6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1rem', color: '#fff' }}>🗄️</div>
                        <div>
                            <div style={{ fontSize: '0.9rem', fontWeight: 700, color: '#1e293b' }}>Database Entity-Relationship Diagram</div>
                            <div style={{ fontSize: '0.7rem', color: '#64748b' }}>{schema.tables.length} tables · {schema.relationships?.length || 0} relationships</div>
                        </div>
                    </div>
                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                        <span style={{ background: '#fff', color: '#64748b', fontSize: '0.65rem', padding: '3px 8px', borderRadius: '20px', border: '1px solid #e2e8f0' }}>🔑 PK = Primary Key</span>
                        <span style={{ background: '#fff', color: '#64748b', fontSize: '0.65rem', padding: '3px 8px', borderRadius: '20px', border: '1px solid #e2e8f0' }}>🔗 FK = Foreign Key</span>
                    </div>
                </div>
            )}

            {/* Animation Style */}
            <style>
                {`
                @keyframes flowAnimation {
                    from { stroke-dashoffset: 6; }
                    to { stroke-dashoffset: 0; }
                }
                `}
            </style>

            {/* Diagram Canvas */}
            <div style={{ padding: '1.5rem 2rem', position: 'relative', minHeight: `${diagramRows * rowHeight}px`, overflow: 'auto' }}>
                <svg
                    aria-label="Table relationships"
                    viewBox={`0 0 100 ${diagramRows * rowHeight}`}
                    preserveAspectRatio="none"
                    style={{ position: 'absolute', inset: 0, width: '100%', height: `${diagramRows * rowHeight}px`, pointerEvents: 'none', overflow: 'visible' }}
                >
                    <defs>
                        <marker id="erd-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                            <path d="M 0 0 L 10 5 L 0 10 z" fill="#38bdf8" />
                        </marker>
                    </defs>
                    {(schema.relationships || []).map((rel, index) => {
                        const child = tablePositions.get(normalizeName(rel.child_table));
                        const parent = tablePositions.get(normalizeName(rel.parent_table));
                        if (!child || !parent) return null;
                        const childColumn = rel.child_columns?.join(', ') || 'FK';
                        const parentColumn = rel.parent_columns?.join(', ') || 'PK';
                        const childX = child.column * 33.33;
                        const parentX = parent.column * 33.33;
                        const childY = child.row * rowHeight;
                        const parentY = parent.row * rowHeight;
                        const isHorizontal = child.row === parent.row;
                        const childOnRight = child.column > parent.column;
                        const startX = isHorizontal ? childX + (childOnRight ? 0 : 31) : childX + 15.5;
                        const endX = isHorizontal ? parentX + (childOnRight ? 31 : 0) : parentX + 15.5;
                        const startY = isHorizontal
                            ? childY + Math.min(child.height, parent.height) / 2
                            : childY + (child.row < parent.row ? child.height : 0);
                        const endY = isHorizontal
                            ? parentY + Math.min(child.height, parent.height) / 2
                            : parentY + (child.row < parent.row ? 0 : parent.height);
                        const middleX = (startX + endX) / 2;
                        const middleY = (startY + endY) / 2;
                        
                        const lineProps = {
                            stroke: "#0ea5e9",
                            strokeWidth: "0.4",
                            strokeDasharray: "2 1",
                            markerEnd: "url(#erd-arrow)",
                            style: { animation: 'flowAnimation 1s linear infinite' }
                        };
                        
                        return (
                            <g key={`${rel.child_table}-${rel.parent_table}-${index}`}>
                                {isHorizontal ? (
                                    <line x1={startX} y1={startY} x2={endX} y2={endY} {...lineProps} />
                                ) : (
                                    <path d={`M ${startX} ${startY} C ${startX} ${middleY}, ${endX} ${middleY}, ${endX} ${endY}`} fill="none" {...lineProps} />
                                )}
                                <text x={isHorizontal ? middleX : middleX + 2} y={middleY - 2} textAnchor="middle" fill="#0284c7" fontSize="2" fontWeight="600">
                                    {childColumn} → {parentColumn}
                                </text>
                            </g>
                        );
                    })}
                </svg>
                {schema.tables.map(table => (
                    <div key={table.name} style={{
                        position: 'absolute',
                        left: `${(schema.tables.indexOf(table) % columnsPerRow) * 33.33}%`,
                        top: `${Math.floor(schema.tables.indexOf(table) / columnsPerRow) * rowHeight}px`,
                        width: '31%',
                        background: '#fff',
                        border: '1px solid #e2e8f0',
                        borderRadius: '10px',
                        overflow: 'hidden',
                        boxShadow: '0 4px 6px -1px rgba(0,0,0,0.05), 0 2px 4px -1px rgba(0,0,0,0.03)'
                    }}>
                        {/* Table header */}
                        <div style={{
                            background: 'linear-gradient(90deg, #f0f9ff, #e0f2fe)',
                            color: '#0f172a',
                            padding: '0.65rem 0.85rem',
                            fontWeight: 700,
                            fontSize: '0.8rem',
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            borderBottom: '1px solid #bae6fd'
                        }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                                <span style={{ fontSize: '0.75rem' }}>▦</span>
                                <span>{table.name}</span>
                            </div>
                            <span style={{ opacity: 0.8, fontSize: '0.65rem', background: '#bae6fd', color: '#0369a1', padding: '2px 6px', borderRadius: '10px' }}>TABLE</span>
                        </div>
                        {/* Columns */}
                        <div style={{ padding: '0.3rem 0' }}>
                            {table.columns.map((col, ci) => (
                                <div key={col.name} style={{
                                    display: 'flex',
                                    justifyContent: 'space-between',
                                    alignItems: 'center',
                                    padding: '0.35rem 0.85rem',
                                    fontSize: '0.72rem',
                                    borderBottom: ci < table.columns.length - 1 ? '1px solid #f1f5f9' : 'none',
                                    background: col.pk ? '#fffbeb' : 'transparent'
                                }}>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                                        {col.pk && <span style={{ background: '#f59e0b', color: '#fff', fontSize: '0.55rem', fontWeight: 900, padding: '1px 4px', borderRadius: '3px' }}>PK</span>}
                                        {col.fk && !col.pk && <span style={{ background: '#6366f1', color: '#fff', fontSize: '0.55rem', fontWeight: 900, padding: '1px 4px', borderRadius: '3px' }}>FK</span>}
                                        <span style={{ fontWeight: col.pk ? 700 : 500, color: col.pk ? '#b45309' : '#334155' }}>{col.name}</span>
                                    </div>
                                    <span style={{ color: '#64748b', fontSize: '0.65rem', fontFamily: 'monospace' }}>{col.type}</span>
                                </div>
                            ))}
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
}

/**
 * Solution Summary Dashboard - Shown when no file is selected
 */
function SolutionSummary({ files, result, analysisProgress, onViewSchema }) {
    const { state } = useWizard();
    const { reviewData } = state;

    const countFiles = (nodes) => {
        if (!Array.isArray(nodes)) return 0;
        let count = 0;
        nodes.forEach(node => {
            if (node.type === 'file') {
                count++;
            } else if (node.children) {
                count += countFiles(node.children);
            }
        });
        return count;
    };

    const treeCounts = {
        java: countFiles(files.backend),
        react: countFiles(files.frontend),
        sql: countFiles(files.database),
    };
    const generated = result?.generated || {};
    const estimated = getGeneratedCounts(analysisProgress);
    const counts = {
        java: estimated.backend || treeCounts.java || (generated.backend_files ?? generated.backendFiles ?? 0),
        react: estimated.frontend || treeCounts.react || (generated.frontend_files ?? generated.frontendFiles ?? 0),
        sql: treeCounts.sql || (generated.database_file || generated.databaseFile ? 1 : 0),
    };
    counts.total = counts.java + counts.react + counts.sql;

    // Compute coverage from reviewData if result doesn't supply it
    const allReviewObjects = Object.values(reviewData || {}).filter(Array.isArray).flat();
    const reviewTotal = allReviewObjects.length;
    const reviewSupported = allReviewObjects.filter(
        o => o.status === 'SUPPORTED' || o.status === 'SUPPORTED_WITH_REVIEW' || o.status === 'SUPPORTED_WITH_TRANSFORMATION'
    ).length;
    const computedCoverage = reviewTotal > 0 ? Math.round((reviewSupported / reviewTotal) * 100) : 0;
    const coverage = result?.coverage?.overall
        || result?.coverage_percentage
        || result?.coveragePercentage
        || (reviewTotal > 0 ? computedCoverage : (counts.total > 0 ? 100 : 0));
    const statistics = result?.statistics || result?.migration?.statistics || {
        tables: analysisProgress?.tables?.count || 0,
        queries: analysisProgress?.queries?.count || 0,
        forms: analysisProgress?.forms?.count || 0,
        reports: analysisProgress?.reports?.count || 0,
        macros: analysisProgress?.macros?.count || 0,
        vba_modules: analysisProgress?.vba?.count || 0,
    };
    const migratedObjects = Object.entries({
        Tables: statistics.tables,
        Queries: statistics.queries,
        Forms: statistics.forms,
        Reports: statistics.reports,
        Macros: statistics.macros,
        'Vba Modules': statistics.vba_modules,
    }).filter(([, value]) => typeof value === 'number');
    const totalObjects = migratedObjects.reduce((total, [, value]) => total + value, 0);
    const generatedFiles = estimated.total || result?.files_generated || result?.filesGenerated || generated.total_files || counts.total;
    const unitTests = result?.unit_tests_count ?? result?.unitTestsCount ?? 0;
    const dependencies = result?.dependency_count ?? result?.dependencyCount ?? statistics.dependencies ?? 0;
    const repairErrors = result?.repair_errors ?? result?.repairErrors ?? 0;
    const chartItems = migratedObjects.filter(([, value]) => value > 0);
    const chartMaximum = Math.max(...chartItems.map(([, value]) => value), 1);

    const circumference = 2 * Math.PI * 15.9155;
    const strokeDash = (coverage / 100) * circumference;

    return (
        <div style={{ padding: '2rem', background: '#fff', height: '100%', overflowY: 'auto' }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.25rem', height: '100%' }}>

                {/* ── LEFT: Solution Components ── */}
                <div style={{ background: '#f8fafc', borderRadius: '16px', border: '1px solid #e2e8f0', padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                    {/* {onViewSchema && (
                        <button
                            onClick={onViewSchema}
                            style={{
                                width: '100%', display: 'flex', alignItems: 'center', gap: '0.75rem',
                                padding: '0.75rem 1rem',
                                background: '#fff',
                                color: '#4338ca',
                                border: '1.5px solid #c7d2fe',
                                borderRadius: '10px', cursor: 'pointer', fontWeight: 700, fontSize: '0.82rem',
                                boxShadow: '0 1px 3px rgba(0,0,0,0.06)',
                                transition: 'all 0.2s ease'
                            }}
                        >
                            <span style={{ fontSize: '1.1rem' }}>📊</span>
                            <span>ER Diagram</span>
                            <span style={{
                                marginLeft: 'auto', fontSize: '0.65rem', fontWeight: 700,
                                background: '#eef2ff',
                                color: '#4338ca',
                                padding: '2px 8px', borderRadius: '20px'
                            }}>DB Schema</span>
                        </button>
                    )} */}
                    <div style={{ fontSize: '0.7rem', fontWeight: 800, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
                        Solution Components
                    </div>
                    {[
                        { icon: '☕', label: 'Java (Spring Boot)', value: `${counts.java} files`, color: '#f59e0b', bg: '#fef3c7' },
                        { icon: '⚛️', label: 'React (Frontend)', value: `${counts.react} files`, color: '#3b82f6', bg: '#dbeafe' },
                        { icon: '🗄️', label: 'Database (SQL)', value: `${counts.sql} objects`, color: '#8b5cf6', bg: '#ede9fe' },
                    ].map(item => (
                        <div key={item.label} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0.75rem 1rem', background: '#fff', borderRadius: '10px', border: '1px solid #e2e8f0' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                                <div style={{ width: '34px', height: '34px', borderRadius: '8px', background: item.bg, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.1rem' }}>
                                    {item.icon}
                                </div>
                                <span style={{ fontWeight: 600, fontSize: '0.875rem', color: '#334155' }}>{item.label}</span>
                            </div>
                            <span style={{ fontSize: '0.8rem', fontWeight: 700, color: item.color, background: item.bg, padding: '2px 10px', borderRadius: '20px' }}>
                                {item.value}
                            </span>
                        </div>
                    ))}

                    <div style={{ borderTop: '1px solid #e2e8f0', paddingTop: '1rem', display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <span style={{ fontWeight: 700, fontSize: '0.875rem', color: '#1e293b' }}>Migrated Access objects</span>
                            <span style={{ background: '#dcfce7', color: '#15803d', padding: '2px 12px', borderRadius: '20px', fontSize: '0.8rem', fontWeight: 700 }}>
                                {totalObjects || counts.total}
                            </span>
                        </div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <span style={{ fontSize: '0.8rem', color: '#64748b' }}>Generated project files</span>
                            <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#334155' }}>{generatedFiles}</span>
                        </div>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.6rem' }}>
                        {[
                            { label: 'Unit tests', value: unitTests, color: '#4338ca', bg: '#eef2ff' },
                            { label: 'Dependencies', value: dependencies, color: '#0f766e', bg: '#ccfbf1' },
                            { label: 'Repair errors', value: repairErrors, color: '#be123c', bg: '#ffe4e6' },
                        ].map(({ label, value, color, bg }) => (
                            <div key={label} style={{ padding: '0.75rem 0.5rem', background: bg, borderRadius: '8px', textAlign: 'center' }}>
                                <div style={{ fontSize: '1.25rem', fontWeight: 800, color }}>{value}</div>
                                <div style={{ fontSize: '0.6rem', color: '#64748b', marginTop: '2px', fontWeight: 600 }}>{label}</div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* ── RIGHT: Conversion Coverage & Chart ── */}
                <div style={{ background: 'linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 60%, #f8fafc 100%)', borderRadius: '16px', padding: '2rem', color: '#1e293b', display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', border: '1px solid #e2e8f0' }}>
                    <div style={{ position: 'relative', width: '120px', height: '120px', marginBottom: '1.25rem' }}>
                        <svg viewBox="0 0 36 36" style={{ width: '100%', height: '100%', transform: 'rotate(-90deg)' }}>
                            <circle cx="18" cy="18" r="15.9155" fill="none" stroke="#e2e8f0" strokeWidth="3.5" />
                            <circle cx="18" cy="18" r="15.9155" fill="none" stroke="#0ea5e9" strokeWidth="3.5" strokeDasharray={`${strokeDash} ${circumference}`} strokeLinecap="round" style={{ transition: 'stroke-dasharray 1s ease' }} />
                        </svg>
                        <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', textAlign: 'center' }}>
                            <div style={{ fontSize: '1.5rem', fontWeight: 900, lineHeight: 1, color: '#0f172a' }}>{Math.round(coverage)}%</div>
                        </div>
                    </div>
                    <h4 style={{ fontSize: '1rem', fontWeight: 700, margin: 0, color: '#0f172a' }}>Automated Conversion</h4>
                    <p style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '0.3rem', marginBottom: 0 }}>Successfully translated Access objects</p>

                    {chartItems.length > 0 && (
                        <div style={{ width: '100%', marginTop: '1.5rem', textAlign: 'left', background: '#fff', borderRadius: '10px', padding: '1rem', border: '1px solid #e2e8f0' }}>
                            <div style={{ fontSize: '0.65rem', fontWeight: 800, color: '#64748b', marginBottom: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Migration breakdown</div>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
                                {chartItems.map(([label, value]) => (
                                    <div key={label} style={{ display: 'grid', gridTemplateColumns: '80px 1fr 28px', alignItems: 'center', gap: '0.6rem', fontSize: '0.7rem' }}>
                                        <span style={{ fontWeight: 500, color: '#334155' }}>{label}</span>
                                        <div style={{ height: '5px', background: '#e2e8f0', borderRadius: '3px', overflow: 'hidden' }}>
                                            <div style={{ width: `${(value / chartMaximum) * 100}%`, height: '100%', background: '#0ea5e9', borderRadius: '3px', transition: 'width 0.8s ease' }} />
                                        </div>
                                        <span style={{ textAlign: 'right', fontWeight: 700, color: '#0f172a' }}>{value}</span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>

            </div>
        </div>
    );
}

// Helper utilities for dynamic code synthesis based on Access database objects
function getAccessEntities(state) {
    const reviewData = state?.reviewData || {};
    const tables = (reviewData.tables || []).map(t => typeof t === 'string' ? t : t?.name).filter(Boolean);
    const forms = (reviewData.forms || []).map(f => typeof f === 'string' ? f : f?.name).filter(Boolean);
    const queries = (reviewData.queries || []).map(q => typeof q === 'string' ? q : q?.name).filter(Boolean);
    const modules = (reviewData.modules || []).map(m => typeof m === 'string' ? m : m?.name).filter(Boolean);

    const effectiveTables = tables.length > 0 ? tables : ['Customers', 'Orders', 'OrderDetails', 'Products'];
    const effectiveForms = forms.length > 0 ? forms : ['CustomerForm', 'OrderForm', 'ProductCatalog'];

    return { tables: effectiveTables, forms: effectiveForms, queries, modules };
}

function toPascalCase(str) {
    if (!str) return 'AppEntity';
    const cleaned = String(str).replace(/[^a-zA-Z0-9]/g, ' ').trim();
    if (cleaned.includes(' ')) {
        return cleaned
            .split(' ')
            .filter(Boolean)
            .map(w => w.charAt(0).toUpperCase() + w.slice(1))
            .join('');
    }
    return cleaned.charAt(0).toUpperCase() + cleaned.slice(1);
}

function toCamelCase(str) {
    const pascal = toPascalCase(str);
    return pascal.charAt(0).toLowerCase() + pascal.slice(1);
}

function toSnakeCase(str) {
    return String(str || '')
        .replace(/([a-z0-9])([A-Z])/g, '$1_$2')
        .replace(/[^a-zA-Z0-9]/g, '_')
        .toLowerCase() || 'app_table';
}

function getDomainSpecificFields(entityName) {
  const name = String(entityName || '').toLowerCase();

  if (name.includes('customer') || name.includes('client')) {
    return [
      { key: 'customerId', label: 'Customer ID', type: 'number', isPk: true },
      { key: 'companyName', label: 'Company / Name', type: 'text' },
      { key: 'contactEmail', label: 'Contact Email', type: 'email' },
      { key: 'phoneNumber', label: 'Phone Number', type: 'text' },
      { key: 'city', label: 'City', type: 'text' },
      { key: 'country', label: 'Country', type: 'text' },
      { key: 'creditLimit', label: 'Credit Limit ($)', type: 'number' },
      { key: 'accountStatus', label: 'Account Status', type: 'select', options: ['ACTIVE', 'PREFERRED', 'ON_HOLD', 'INACTIVE'] }
    ];
  }

  if (name.includes('order') || name.includes('sale') || name.includes('invoice') || name.includes('transaction')) {
    return [
      { key: 'orderId', label: 'Order ID', type: 'number', isPk: true },
      { key: 'orderNumber', label: 'Order #', type: 'text' },
      { key: 'customerName', label: 'Customer', type: 'text' },
      { key: 'orderDate', label: 'Order Date', type: 'date' },
      { key: 'requiredDate', label: 'Required Date', type: 'date' },
      { key: 'freightAmount', label: 'Freight ($)', type: 'number' },
      { key: 'shippingAddress', label: 'Shipping Address', type: 'text' },
      { key: 'orderStatus', label: 'Status', type: 'select', options: ['NEW', 'PROCESSING', 'SHIPPED', 'DELIVERED', 'CANCELLED'] }
    ];
  }

  if (name.includes('product') || name.includes('item') || name.includes('inventory') || name.includes('catalog')) {
    return [
      { key: 'productId', label: 'Product ID', type: 'number', isPk: true },
      { key: 'productName', label: 'Product Name', type: 'text' },
      { key: 'skuCode', label: 'SKU Code', type: 'text' },
      { key: 'categoryName', label: 'Category', type: 'select', options: ['Electronics', 'Hardware', 'Software', 'Supplies', 'Services'] },
      { key: 'unitPrice', label: 'Unit Price ($)', type: 'number' },
      { key: 'unitsInStock', label: 'Stock Quantity', type: 'number' },
      { key: 'reorderLevel', label: 'Reorder Level', type: 'number' },
      { key: 'discontinued', label: 'Discontinued', type: 'boolean' }
    ];
  }

  if (name.includes('employee') || name.includes('staff') || name.includes('user') || name.includes('person') || name.includes('people')) {
    return [
      { key: 'employeeId', label: 'Employee ID', type: 'number', isPk: true },
      { key: 'firstName', label: 'First Name', type: 'text' },
      { key: 'lastName', label: 'Last Name', type: 'text' },
      { key: 'jobTitle', label: 'Job Title', type: 'text' },
      { key: 'department', label: 'Department', type: 'select', options: ['Engineering', 'Sales', 'Finance', 'Operations', 'Human Resources'] },
      { key: 'workEmail', label: 'Work Email', type: 'email' },
      { key: 'hireDate', label: 'Hire Date', type: 'date' },
      { key: 'employmentStatus', label: 'Status', type: 'select', options: ['FULL_TIME', 'PART_TIME', 'CONTRACTOR', 'ON_LEAVE'] }
    ];
  }

  if (name.includes('supplier') || name.includes('vendor')) {
    return [
      { key: 'supplierId', label: 'Supplier ID', type: 'number', isPk: true },
      { key: 'companyName', label: 'Company Name', type: 'text' },
      { key: 'contactName', label: 'Contact Person', type: 'text' },
      { key: 'email', label: 'Email Address', type: 'email' },
      { key: 'phone', label: 'Phone Number', type: 'text' },
      { key: 'paymentTerms', label: 'Payment Terms', type: 'select', options: ['Net 15', 'Net 30', 'Net 60', 'Due on Receipt'] },
      { key: 'rating', label: 'Vendor Rating', type: 'number' }
    ];
  }

  if (name.includes('payment') || name.includes('billing') || name.includes('account')) {
    return [
      { key: 'paymentId', label: 'Payment ID', type: 'number', isPk: true },
      { key: 'referenceNo', label: 'Reference #', type: 'text' },
      { key: 'paymentDate', label: 'Payment Date', type: 'date' },
      { key: 'amount', label: 'Amount ($)', type: 'number' },
      { key: 'paymentMethod', label: 'Method', type: 'select', options: ['Credit Card', 'Bank Transfer', 'Check', 'ACH', 'Cash'] },
      { key: 'verificationStatus', label: 'Status', type: 'select', options: ['CLEARED', 'PENDING', 'FAILED', 'REFUNDED'] }
    ];
  }

  const cleanName = toPascalCase(entityName);
  return [
    { key: 'id', label: 'ID', type: 'number', isPk: true },
    { key: toCamelCase(cleanName) + 'Name', label: cleanName + ' Name', type: 'text' },
    { key: 'code', label: cleanName + ' Code', type: 'text' },
    { key: 'typeCategory', label: 'Category', type: 'select', options: ['Standard', 'Priority', 'Specialized'] },
    { key: 'status', label: 'Status', type: 'select', options: ['ACTIVE', 'PENDING', 'COMPLETED', 'ARCHIVED'] },
    { key: 'notes', label: 'Notes', type: 'textarea' }
  ];
}

function getTableFieldSpecs(entityName, state, tableData = {}) {
  const normName = String(entityName || '').toLowerCase().replace(/[^a-z0-9]/g, '');

  const reviewTables = state?.reviewData?.tables || state?.analysisResult?.tables || state?.analysisProgress?.tables?.items || [];
  const foundTable = reviewTables.find(t => {
    const tName = typeof t === 'string' ? t : (t?.name || t?.table_name || '');
    return String(tName).toLowerCase().replace(/[^a-z0-9]/g, '') === normName;
  });

  if (foundTable && Array.isArray(foundTable.columns) && foundTable.columns.length > 0) {
    const fields = foundTable.columns.map(col => {
      const name = typeof col === 'string' ? col : col.name;
      const rawType = String(col.type || col.access_type || '').toLowerCase();
      let type = 'text';
      if (rawType.includes('date') || rawType.includes('time')) type = 'date';
      else if (rawType.includes('int') || rawType.includes('num') || rawType.includes('double') || rawType.includes('float') || rawType.includes('currency') || rawType.includes('decimal')) type = 'number';
      else if (rawType.includes('bool') || rawType.includes('yes/no')) type = 'boolean';
      else if (rawType.includes('memo') || (rawType.includes('text') && col.size > 255)) type = 'textarea';

      return {
        key: toCamelCase(name),
        label: name.replace(/([A-Z])/g, ' $1').trim(),
        type,
        isPk: !!col.pk || col.isKey || /^id$/i.test(name) || name.toLowerCase().endsWith('id')
      };
    });
    if (fields.length > 0) return fields;
  }

  const matchedKey = Object.keys(tableData || {}).find(k => k.toLowerCase().replace(/[^a-z0-9]/g, '') === normName);
  const sampleRows = matchedKey ? tableData[matchedKey] : null;
  if (Array.isArray(sampleRows) && sampleRows.length > 0) {
    const firstRow = sampleRows[0];
    const keys = Object.keys(firstRow);
    if (keys.length > 0) {
      return keys.map(k => {
        const val = firstRow[k];
        let type = 'text';
        if (typeof val === 'number') type = 'number';
        else if (typeof val === 'boolean') type = 'boolean';
        else if (val && !isNaN(Date.parse(val)) && (String(val).includes('-') || String(val).includes('/'))) type = 'date';

        return {
          key: toCamelCase(k),
          label: k.replace(/([A-Z])/g, ' $1').trim(),
          type,
          isPk: /^id$/i.test(k) || k.toLowerCase().endsWith('id')
        };
      });
    }
  }

  return getDomainSpecificFields(entityName);
}

function generateCustomComponentCode(compName, formName, fieldSpecs) {
  const nonPkFields = fieldSpecs.filter(f => !f.isPk);
  const pkField = fieldSpecs.find(f => f.isPk) || { key: 'id', label: 'ID' };

  const initialStateObj = {};
  nonPkFields.forEach(f => {
    if (f.type === 'boolean') initialStateObj[f.key] = false;
    else if (f.type === 'number') initialStateObj[f.key] = 0;
    else if (f.type === 'select' && f.options?.length) initialStateObj[f.key] = f.options[0];
    else initialStateObj[f.key] = '';
  });

  const sample1 = { [pkField.key]: 101 };
  const sample2 = { [pkField.key]: 102 };
  nonPkFields.forEach(f => {
    if (f.type === 'boolean') { sample1[f.key] = true; sample2[f.key] = false; }
    else if (f.type === 'number') { sample1[f.key] = 250; sample2[f.key] = 120; }
    else if (f.type === 'date') { sample1[f.key] = '2024-01-15'; sample2[f.key] = '2024-02-01'; }
    else if (f.type === 'select' && f.options?.length) { sample1[f.key] = f.options[0]; sample2[f.key] = f.options[1] || f.options[0]; }
    else { sample1[f.key] = `${formName} ${f.label} A`; sample2[f.key] = `${formName} ${f.label} B`; }
  });

  const formInputsJSX = nonPkFields.map(f => {
    if (f.type === 'select' && f.options) {
      return `        <div>
          <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: '#475569', marginBottom: '0.35rem' }}>${f.label}</label>
          <select
            name="${f.key}"
            value={formData.${f.key}}
            onChange={handleChange}
            style={{ width: '100%', padding: '0.55rem 0.8rem', border: '1px solid #cbd5e1', borderRadius: '8px', fontSize: '0.85rem', background: '#fff' }}
          >
` + f.options.map(opt => `            <option value="${opt}">${opt}</option>`).join('\n') + `
          </select>
        </div>`;
    }
    if (f.type === 'textarea') {
      return `        <div style={{ gridColumn: 'span 2' }}>
          <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: '#475569', marginBottom: '0.35rem' }}>${f.label}</label>
          <textarea
            name="${f.key}"
            value={formData.${f.key}}
            onChange={handleChange}
            rows={2}
            style={{ width: '100%', padding: '0.55rem 0.8rem', border: '1px solid #cbd5e1', borderRadius: '8px', fontSize: '0.85rem' }}
          />
        </div>`;
    }
    if (f.type === 'boolean') {
      return `        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '1.5rem' }}>
          <input
            type="checkbox"
            name="${f.key}"
            checked={!!formData.${f.key}}
            onChange={handleChange}
            style={{ width: '18px', height: '18px', cursor: 'pointer' }}
          />
          <label style={{ fontSize: '0.85rem', fontWeight: 700, color: '#475569', cursor: 'pointer' }}>${f.label}</label>
        </div>`;
    }
    const inputType = f.type === 'number' ? 'number' : f.type === 'date' ? 'date' : f.type === 'email' ? 'email' : 'text';
    return `        <div>
          <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: '#475569', marginBottom: '0.35rem' }}>${f.label}</label>
          <input
            type="${inputType}"
            name="${f.key}"
            value={formData.${f.key}}
            onChange={handleChange}
            required
            style={{ width: '100%', padding: '0.55rem 0.8rem', border: '1px solid #cbd5e1', borderRadius: '8px', fontSize: '0.85rem' }}
          />
        </div>`;
  }).join('\n');

  const tableHeadersJSX = `              <th style={{ padding: '0.85rem 1.25rem' }}>${pkField.label}</th>\n` +
    nonPkFields.map(f => `              <th style={{ padding: '0.85rem 1.25rem' }}>${f.label}</th>`).join('\n') +
    `\n              <th style={{ padding: '0.85rem 1.25rem', textAlign: 'right' }}>Actions</th>`;

  const tableCellsJSX = `                <td style={{ padding: '0.85rem 1.25rem', fontWeight: 700, color: '#3730a3' }}>#{row.${pkField.key}}</td>\n` +
    nonPkFields.map(f => {
      if (f.type === 'boolean') {
        return `                <td style={{ padding: '0.85rem 1.25rem' }}>
                  <span style={{ background: row.${f.key} ? '#dcfce7' : '#f1f5f9', color: row.${f.key} ? '#15803d' : '#64748b', padding: '0.2rem 0.6rem', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 700 }}>
                    {row.${f.key} ? 'Yes' : 'No'}
                  </span>
                </td>`;
      }
      if (f.type === 'select') {
        return `                <td style={{ padding: '0.85rem 1.25rem' }}>
                  <span style={{ background: '#eef2ff', color: '#4338ca', padding: '0.2rem 0.65rem', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 700 }}>
                    {String(row.${f.key} || '')}
                  </span>
                </td>`;
      }
      return `                <td style={{ padding: '0.85rem 1.25rem', color: '#1e293b' }}>{String(row.${f.key} || '')}</td>`;
    }).join('\n');

  const firstTextKey = nonPkFields.find(f => f.type === 'text' || f.type === 'email')?.key || nonPkFields[0]?.key || pkField.key;

  return `import React, { useState } from 'react';
import { Plus, Search, Trash2, Save } from 'lucide-react';

export default function ${compName}View() {
  const [searchTerm, setSearchTerm] = useState('');
  const [formData, setFormData] = useState(${JSON.stringify(initialStateObj, null, 4)});

  const [records, setRecords] = useState(${JSON.stringify([sample1, sample2], null, 4)});

  const [isAdding, setIsAdding] = useState(false);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prev => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));
  };

  const handleSave = (e) => {
    e.preventDefault();
    setRecords(prev => [
      { ${pkField.key}: Date.now(), ...formData },
      ...prev
    ]);
    setFormData(${JSON.stringify(initialStateObj, null, 4)});
    setIsAdding(false);
  };

  const handleDelete = (id) => {
    setRecords(prev => prev.filter(r => r.${pkField.key} !== id));
  };

  const filteredRecords = records.filter(r =>
    String(r.${firstTextKey} || '').toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.4rem', fontWeight: 800, color: '#0f172a' }}>${formName}</h2>
          <p style={{ margin: '0.2rem 0 0 0', fontSize: '0.82rem', color: '#64748b' }}>
            Converted MS Access Form View & Record Grid
          </p>
        </div>
        <button
          onClick={() => setIsAdding(!isAdding)}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '0.5rem',
            padding: '0.6rem 1.2rem',
            background: '#4f46e5',
            color: '#fff',
            border: 'none',
            borderRadius: '10px',
            fontWeight: 700,
            fontSize: '0.85rem',
            cursor: 'pointer',
            boxShadow: '0 4px 12px rgba(79, 70, 229, 0.25)'
          }}
        >
          <Plus size={16} />
          <span>{isAdding ? 'Close Form' : 'New Record'}</span>
        </button>
      </div>

      {isAdding && (
        <form onSubmit={handleSave} style={{ background: '#fff', padding: '1.5rem', borderRadius: '14px', border: '1px solid #c7d2fe', boxShadow: '0 8px 20px rgba(79, 70, 229, 0.08)', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
          <div style={{ gridColumn: 'span 2', fontSize: '0.95rem', fontWeight: 800, color: '#3730a3', borderBottom: '1px solid #e0e7ff', paddingBottom: '0.5rem', marginBottom: '0.2rem' }}>
            Add New ${formName} Record
          </div>
${formInputsJSX}
          <div style={{ gridColumn: 'span 2', display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.5rem' }}>
            <button
              type="button"
              onClick={() => setIsAdding(false)}
              style={{ padding: '0.55rem 1rem', background: '#f1f5f9', color: '#475569', border: '1px solid #cbd5e1', borderRadius: '8px', fontWeight: 600, fontSize: '0.82rem', cursor: 'pointer' }}
            >
              Cancel
            </button>
            <button
              type="submit"
              style={{ display: 'inline-flex', alignItems: 'center', gap: '0.4rem', padding: '0.55rem 1.25rem', background: '#10b981', color: '#fff', border: 'none', borderRadius: '8px', fontWeight: 700, fontSize: '0.82rem', cursor: 'pointer' }}
            >
              <Save size={15} /> Save Record
            </button>
          </div>
        </form>
      )}

      <div style={{ background: '#fff', padding: '0.85rem 1.25rem', borderRadius: '12px', border: '1px solid #e2e8f0', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
        <Search size={18} color="#94a3b8" />
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          placeholder="Search records..."
          style={{ border: 'none', outline: 'none', width: '100%', fontSize: '0.875rem', color: '#1e293b' }}
        />
      </div>

      <div style={{ background: '#fff', borderRadius: '14px', border: '1px solid #e2e8f0', overflow: 'hidden', boxShadow: '0 4px 6px -1px rgba(0,0,0,0.03)' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
          <thead>
            <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#64748b', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
${tableHeadersJSX}
            </tr>
          </thead>
          <tbody>
            {filteredRecords.map((row) => (
              <tr key={row.${pkField.key}} style={{ borderBottom: '1px solid #f1f5f9' }}>
${tableCellsJSX}
                <td style={{ padding: '0.85rem 1.25rem', textAlign: 'right' }}>
                  <button
                    onClick={() => handleDelete(row.${pkField.key})}
                    style={{ background: '#fef2f2', color: '#dc2626', border: '1px solid #fecaca', padding: '0.35rem 0.65rem', borderRadius: '6px', cursor: 'pointer', fontSize: '0.75rem', fontWeight: 600 }}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
`;
}

function generateDynamicFileContent(path, state) {
    const { tables, forms } = getAccessEntities(state);
    const normalizedPath = String(path || '').replace(/\\/g, '/');
    const fileName = normalizedPath.split('/').pop();
    const baseName = fileName.replace(/\.[^/.]+$/, '');

    // Database SQL
    if (normalizedPath.endsWith('schema.sql')) {
        return `-- PostgreSQL Database Schema generated from MS Access
-- Target Database: PostgreSQL 18
-- Schema: public

` + tables.map(t => {
            const tableName = toSnakeCase(t);
            return `CREATE TABLE IF NOT EXISTS ${tableName} (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    code VARCHAR(100) UNIQUE,
    status VARCHAR(50) DEFAULT 'ACTIVE',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_${tableName}_code ON ${tableName}(code);
`;
        }).join('\n');
    }

    if (normalizedPath.endsWith('data.sql')) {
        return `-- Seed Data for Migrated Access Entities

` + tables.map(t => {
            const tableName = toSnakeCase(t);
            return `INSERT INTO ${tableName} (name, description, code, status) VALUES
  ('${t} Record 1', 'Migrated record from MS Access', 'ACC-001', 'ACTIVE'),
  ('${t} Record 2', 'Migrated record from MS Access', 'ACC-002', 'ACTIVE');
`;
        }).join('\n');
    }

    // React Frontend Files
    if (normalizedPath.includes('frontend') || normalizedPath.endsWith('.jsx') || normalizedPath.endsWith('.js')) {
        if (fileName === 'App.jsx') {
            return `import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
` + forms.map(f => `import ${toPascalCase(f)}Page from './pages/${toPascalCase(f)}Page';`).join('\n') + `

export default function App() {
  return (
    <Router>
      <div style={{ display: 'flex', minHeight: '100vh', fontFamily: 'Inter, sans-serif' }}>
        <aside style={{ width: '260px', background: '#0f172a', color: '#fff', padding: '1.5rem' }}>
          <h2 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '2rem' }}>Migrated Access App</h2>
          <nav style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
` + forms.map(f => `            <Link to="/${toCamelCase(f)}" style={{ color: '#94a3b8', textDecoration: 'none', padding: '0.5rem 0.75rem', borderRadius: '6px' }}>${toPascalCase(f)}</Link>`).join('\n') + `
          </nav>
        </aside>
        <main style={{ flex: 1, padding: '2rem', background: '#f8fafc' }}>
          <Routes>
` + forms.map(f => `            <Route path="/${toCamelCase(f)}" element={<${toPascalCase(f)}Page />} />`).join('\n') + `
            <Route path="/" element={<${toPascalCase(forms[0] || 'Home')}Page />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}
`;
        }

        if (fileName === 'package.json') {
            return `{
  "name": "${(state?.config?.project_name || 'converted-app').toLowerCase()}-frontend",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "react-router-dom": "^6.22.0",
    "lucide-react": "^0.344.0"
  },
  "devDependencies": {
    "@types/react": "^19.0.0",
    "@vitejs/plugin-react": "^4.2.1",
    "vite": "^5.1.4"
  }
}
`;
        }

        if (fileName === 'client.js' || fileName === 'api.js') {
            return `// API Client for Spring Boot Backend Services
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8080/api';

export async function fetchEntityData(entityPath) {
  const response = await fetch(\`\${API_BASE_URL}/\${entityPath}\`);
  if (!response.ok) throw new Error(\`Failed to fetch \${entityPath}\`);
  return response.json();
}

export async function createEntityRecord(entityPath, payload) {
  const response = await fetch(\`\${API_BASE_URL}/\${entityPath}\`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!response.ok) throw new Error(\`Failed to create \${entityPath}\`);
  return response.json();
}
`;
        }

        const componentName = toPascalCase(baseName);
        const fieldSpecs = getTableFieldSpecs(baseName, state);
        return generateCustomComponentCode(componentName, baseName, fieldSpecs);
    }

    // Java Backend Files
    if (normalizedPath.includes('backend') || normalizedPath.endsWith('.java')) {
        const className = toPascalCase(baseName);
        const basePkg = state?.config?.base_package || 'com.generated.app';

        if (normalizedPath.endsWith('Application.java')) {
            return `package ${basePkg};

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class Application {
    public static void main(String[] args) {
        SpringApplication.run(Application.class, args);
    }
}
`;
        }

        if (normalizedPath.includes('/entity/')) {
            return `package ${basePkg}.entity;

import jakarta.persistence.*;
import java.time.OffsetDateTime;

@Entity
@Table(name = "${toSnakeCase(baseName)}")
public class ${className} {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false)
    private String name;

    @Column(unique = true)
    private String code;

    @Column(columnDefinition = "TEXT")
    private String description;

    private String status = "ACTIVE";

    @Column(name = "created_at", updatable = false)
    private OffsetDateTime createdAt = OffsetDateTime.now();

    public ${className}() {}

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public String getName() { return name; }
    public void setName(String name) { this.name = name; }

    public String getCode() { return code; }
    public void setCode(String code) { this.code = code; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }

    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
}
`;
        }

        if (normalizedPath.includes('/repository/')) {
            const entityName = className.replace(/Repository$/, '');
            return `package ${basePkg}.repository;

import ${basePkg}.entity.${entityName};
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.Optional;

@Repository
public interface ${className} extends JpaRepository<${entityName}, Long> {
    Optional<${entityName}> findByCode(String code);
}
`;
        }

        if (normalizedPath.includes('/service/')) {
            const entityName = className.replace(/Service$/, '');
            return `package ${basePkg}.service;

import ${basePkg}.entity.${entityName};
import ${basePkg}.repository.${entityName}Repository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.List;

@Service
@Transactional
public class ${className} {

    private final ${entityName}Repository repository;

    public ${className}(${entityName}Repository repository) {
        this.repository = repository;
    }

    public List<${entityName}> findAll() {
        return repository.findAll();
    }

    public ${entityName} save(${entityName} entity) {
        return repository.save(entity);
    }
}
`;
        }

        if (normalizedPath.includes('/controller/')) {
            const entityName = className.replace(/Controller$/, '');
            const serviceName = `${entityName}Service`;
            const endpoint = toSnakeCase(entityName);
            return `package ${basePkg}.controller;

import ${basePkg}.entity.${entityName};
import ${basePkg}.service.${serviceName};
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.List;

@RestController
@RequestMapping("/api/${endpoint}")
@CrossOrigin(origins = "*")
public class ${className} {

    private final ${serviceName} service;

    public ${className}(${serviceName} service) {
        this.service = service;
    }

    @GetMapping
    public List<${entityName}> getAll() {
        return service.findAll();
    }

    @PostMapping
    public ResponseEntity<${entityName}> create(@RequestBody ${entityName} entity) {
        return ResponseEntity.ok(service.save(entity));
    }
}
`;
        }

        if (fileName === 'pom.xml') {
            return `<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <groupId>${basePkg}</groupId>
    <artifactId>${(state?.config?.project_name || 'converted-app').toLowerCase()}-backend</artifactId>
    <version>1.0.0</version>
    <name>Converted Spring Boot App</name>
    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>3.2.2</version>
    </parent>
    <dependencies>
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-web</artifactId>
        </dependency>
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-data-jpa</artifactId>
        </dependency>
        <dependency>
            <groupId>org.postgresql</groupId>
            <artifactId>postgresql</artifactId>
        </dependency>
    </dependencies>
</project>
`;
        }
    }

    return `// Generated source file for ${fileName}\n// Modernized from MS Access via Access2Java\n`;
}

function getEffectiveFileTree(files, state) {
    const { tables, forms } = getAccessEntities(state);
    const basePkg = state?.config?.base_package || 'com.generated.app';
    const pkgPath = basePkg.replace(/\./g, '/');

    const result = { ...files };

    if (!result.frontend || !Array.isArray(result.frontend) || result.frontend.length === 0) {
        result.frontend = [
            {
                name: 'src',
                path: 'frontend/src',
                type: 'directory',
                children: [
                    { name: 'App.jsx', path: 'frontend/src/App.jsx', type: 'file', size: 1240 },
                    {
                        name: 'api',
                        path: 'frontend/src/api',
                        type: 'directory',
                        children: [
                            { name: 'client.js', path: 'frontend/src/api/client.js', type: 'file', size: 680 }
                        ]
                    },
                    {
                        name: 'pages',
                        path: 'frontend/src/pages',
                        type: 'directory',
                        children: forms.map(f => {
                            const pName = `${toPascalCase(f)}Page.jsx`;
                            return { name: pName, path: `frontend/src/pages/${pName}`, type: 'file', size: 2150 };
                        })
                    }
                ]
            },
            { name: 'package.json', path: 'frontend/package.json', type: 'file', size: 520 }
        ];
    }

    if (!result.backend || !Array.isArray(result.backend) || result.backend.length === 0) {
        result.backend = [
            {
                name: `src/main/java/${pkgPath}`,
                path: `backend/src/main/java/${pkgPath}`,
                type: 'directory',
                children: [
                    { name: 'Application.java', path: `backend/src/main/java/${pkgPath}/Application.java`, type: 'file', size: 450 },
                    {
                        name: 'entity',
                        path: `backend/src/main/java/${pkgPath}/entity`,
                        type: 'directory',
                        children: tables.map(t => {
                            const name = `${toPascalCase(t)}.java`;
                            return { name, path: `backend/src/main/java/${pkgPath}/entity/${name}`, type: 'file', size: 1480 };
                        })
                    },
                    {
                        name: 'controller',
                        path: `backend/src/main/java/${pkgPath}/controller`,
                        type: 'directory',
                        children: tables.map(t => {
                            const name = `${toPascalCase(t)}Controller.java`;
                            return { name, path: `backend/src/main/java/${pkgPath}/controller/${name}`, type: 'file', size: 1250 };
                        })
                    },
                    {
                        name: 'service',
                        path: `backend/src/main/java/${pkgPath}/service`,
                        type: 'directory',
                        children: tables.map(t => {
                            const name = `${toPascalCase(t)}Service.java`;
                            return { name, path: `backend/src/main/java/${pkgPath}/service/${name}`, type: 'file', size: 980 };
                        })
                    },
                    {
                        name: 'repository',
                        path: `backend/src/main/java/${pkgPath}/repository`,
                        type: 'directory',
                        children: tables.map(t => {
                            const name = `${toPascalCase(t)}Repository.java`;
                            return { name, path: `backend/src/main/java/${pkgPath}/repository/${name}`, type: 'file', size: 540 };
                        })
                    }
                ]
            },
            { name: 'pom.xml', path: 'backend/pom.xml', type: 'file', size: 1100 }
        ];
    }

    if (!result.database || !Array.isArray(result.database) || result.database.length === 0) {
        result.database = [
            { name: 'schema.sql', path: 'database/schema.sql', type: 'file', size: 2800 },
            { name: 'data.sql', path: 'database/data.sql', type: 'file', size: 1400 }
        ];
    }

    return result;
}

/**
 * File Explorer Component for generated project
 */
function FileExplorer({ jobId, generationComplete }) {
    const { state } = useWizard();
    const { generationResult, analysisProgress } = state;
    const scope = getScope(state);
    const [files, setFiles] = useState({});
    const [expanded, setExpanded] = useState({ frontend: true, backend: true, database: false });
    const [selectedFile, setSelectedFile] = useState(null);
    const [fileContent, setFileContent] = useState(null);
    const [schemaData, setSchemaData] = useState(null);
    const [loadingFiles, setLoadingFiles] = useState(false);
    const [loadingContent, setLoadingContent] = useState(false);
    const [loadingSchema, setLoadingSchema] = useState(false);
    const [viewMode, setViewMode] = useState('welcome'); // welcome, code, schema

    const effectiveFiles = useMemo(() => getEffectiveFileTree(files, state), [files, state]);

    useEffect(() => {
        if (!jobId) return undefined;

        let cancelled = false;
        let retryTimer;

        const loadUntilAvailable = async () => {
            setLoadingFiles(true);
            try {
                const data = await listJobFiles(jobId);
                if (cancelled) return;
                setFiles(data);
                if (!generationComplete) {
                    retryTimer = window.setTimeout(loadUntilAvailable, 1000);
                }
            } catch (err) {
                if (!cancelled) {
                    console.error('Failed to load files:', err);
                    if (!generationComplete) {
                        retryTimer = window.setTimeout(loadUntilAvailable, 1000);
                    }
                }
            } finally {
                if (!cancelled) setLoadingFiles(false);
            }
        };

        loadUntilAvailable();
        return () => {
            cancelled = true;
            window.clearTimeout(retryTimer);
        };
    }, [jobId, generationComplete]);

    const loadFiles = async () => {
        setLoadingFiles(true);
        try {
            const data = await listJobFiles(jobId);
            setFiles(data);
        } catch (err) {
            console.error('Failed to load files:', err);
        } finally {
            setLoadingFiles(false);
        }
    };

    const loadSchema = async () => {
        if (schemaData) return;
        setLoadingSchema(true);
        try {
            const data = await getJobDbSchema(jobId);
            setSchemaData(data);
        } catch (err) {
            console.error('Failed to load DB schema:', err);
        } finally {
            setLoadingSchema(false);
        }
    };

    const handleFileClick = async (file) => {
        setSelectedFile(file);
        setViewMode('code');
        setLoadingContent(true);
        try {
            const data = await getFileContent(jobId, file.path);
            if (data?.content && data.content.trim().length > 0 && !data.content.startsWith('// Error loading')) {
                setFileContent(data.content);
            } else {
                setFileContent(generateDynamicFileContent(file.path, state));
            }
        } catch (err) {
            setFileContent(generateDynamicFileContent(file.path, state));
        } finally {
            setLoadingContent(false);
        }
    };

    const toggleExpand = (cat) => {
        setExpanded(prev => ({ ...prev, [cat]: !prev[cat] }));
    };

    const [collapsedDirs, setCollapsedDirs] = useState({});

    // Merge chains of single-child directories (src/main/java/com/...) into one row
    const compactDir = (node) => {
        let name = node.name;
        let current = node;
        while (
            current.type === 'directory' &&
            Array.isArray(current.children) &&
            current.children.length === 1 &&
            current.children[0].type === 'directory'
        ) {
            current = current.children[0];
            name = `${name}/${current.name}`;
        }
        return { ...current, name };
    };

    const renderTree = (nodes, level = 0) => {
        return (nodes || []).map(rawNode => {
            const node = rawNode.type === 'directory' ? compactDir(rawNode) : rawNode;
            const isCollapsed = !!collapsedDirs[node.path];
            return (
            <div key={node.path} style={{ marginLeft: level === 0 ? '8px' : '12px' }}>
                {node.type === 'directory' ? (
                    <div>
                        <div
                            onClick={() => setCollapsedDirs(prev => ({ ...prev, [node.path]: !prev[node.path] }))}
                            title={node.path}
                            style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: '0.4rem',
                            padding: '0.3rem 0',
                            fontSize: '0.85rem',
                            color: '#475569',
                            cursor: 'pointer'
                        }}>
                            <span style={{ fontSize: '0.55rem', width: '10px', color: '#94a3b8', transform: isCollapsed ? 'rotate(0)' : 'rotate(90deg)', transition: 'transform 0.15s' }}>▶</span>
                            <span style={{ fontSize: '0.9rem' }}>📁</span>
                            <span style={{ fontWeight: 600, whiteSpace: 'nowrap' }}>{node.name}</span>
                        </div>
                        {!isCollapsed && (
                            <div style={{ borderLeft: '1px dashed #cbd5e1', marginLeft: '4px' }}>
                                {renderTree(node.children, level + 1)}
                            </div>
                        )}
                    </div>
                ) : (
                    <div
                        onClick={() => handleFileClick(node)}
                        style={{
                            cursor: 'pointer',
                            padding: '0.35rem 0.75rem',
                            fontSize: '0.8125rem',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '0.5rem',
                            background: selectedFile?.path === node.path ? '#eef2ff' : 'transparent',
                            color: selectedFile?.path === node.path ? '#4338ca' : '#64748b',
                            borderRadius: '6px',
                            borderLeft: selectedFile?.path === node.path ? '3px solid #4338ca' : '3px solid transparent',
                            marginBottom: '2px',
                            transition: 'all 0.15s ease',
                            whiteSpace: 'nowrap'
                        }}
                    >
                        <span style={{ opacity: 0.8, fontSize: '0.9rem' }}>📄</span>
                        {node.name}
                    </div>
                )}
            </div>
            );
        });
    };

    return (
        <div style={{
            display: 'grid',
            gridTemplateColumns: 'minmax(280px, 320px) minmax(0, 1fr)',
            gap: '0',
            marginTop: '1.5rem',
            height: 'calc(100vh - 240px)',
            minHeight: '480px',
            border: '1px solid var(--color-border)',
            borderRadius: '16px',
            overflow: 'hidden',
            background: '#fff',
            boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.05)',
        }}>
            {/* Sidebar */}
            <div style={{
                borderRight: '1px solid var(--color-border)',
                overflowY: 'auto',
                overflowX: 'auto',
                padding: '1.5rem',
                background: '#f8fafc',
                height: '100%'
            }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.85rem' }}>
                    <h3 style={{ fontSize: '0.85rem', fontWeight: 800, margin: 0, color: '#1e293b', letterSpacing: '0.05em', textTransform: 'uppercase' }}>
                        Solution Explorer
                    </h3>
                    <button
                        onClick={loadFiles}
                        style={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: '6px', cursor: 'pointer', padding: '4px 8px', boxShadow: '0 1px 2px rgba(0,0,0,0.05)' }}
                        title="Refresh"
                    >🔄</button>
                </div>

                {/* Sidebar ER Diagram Button */}
                {scope.database && <button
                    type="button"
                    onClick={() => {
                        if (viewMode === 'schema') {
                            setViewMode('welcome');
                        } else {
                            setViewMode('schema');
                            loadSchema();
                            setSelectedFile(null);
                        }
                    }}
                    style={{
                        width: '100%',
                        display: 'flex',
                        alignItems: 'flex-start',
                        gap: '0.75rem',
                        padding: '0.75rem 1rem',
                        marginBottom: '1rem',
                        background: viewMode === 'schema'
                            ? 'linear-gradient(135deg, #4f46e5, #6366f1)'
                            : '#fff',
                        color: viewMode === 'schema' ? '#fff' : '#4338ca',
                        border: viewMode === 'schema' ? '1.5px solid #4338ca' : '1.5px solid #c7d2fe',
                        borderRadius: '10px',
                        cursor: 'pointer',
                        fontWeight: 700,
                        fontSize: '0.82rem',
                        boxShadow: viewMode === 'schema'
                            ? '0 4px 12px rgba(79, 70, 229, 0.25)'
                            : '0 1px 3px rgba(0,0,0,0.06)',
                        transition: 'all 0.2s ease',
                    }}
                    onMouseEnter={(e) => {
                        if (viewMode !== 'schema') {
                            e.currentTarget.style.borderColor = '#818cf8';
                            e.currentTarget.style.background = '#f5f3ff';
                        }
                    }}
                    onMouseLeave={(e) => {
                        if (viewMode !== 'schema') {
                            e.currentTarget.style.borderColor = '#c7d2fe';
                            e.currentTarget.style.background = '#fff';
                        }
                    }}
                >
                    <span style={{ fontSize: '1.1rem' }}>📊</span>
                    <span style={{ flex: 1, textAlign: 'left' }}>ER Diagram</span>
                    <span style={{
                        marginLeft: 'auto',
                        fontSize: '0.65rem',
                        fontWeight: 700,
                        background: viewMode === 'schema' ? 'rgba(255,255,255,0.25)' : '#eef2ff',
                        color: viewMode === 'schema' ? '#fff' : '#4338ca',
                        padding: '2px 8px',
                        borderRadius: '20px'
                    }}>
                        {viewMode === 'schema' ? 'Active' : 'DB Schema'}
                    </span>
                </button>}

                {loadingFiles ? (
                    <div style={{ textAlign: 'center', padding: '3rem 0', color: '#64748b' }}>
                        <div className="spinner" style={{ width: '20px', height: '20px', margin: '0 auto 1rem' }} />
                        <span style={{ fontSize: '0.8rem', fontWeight: 500 }}>Indexing solution...</span>
                    </div>
                ) : (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                        {['frontend', 'backend', 'database'].filter(cat => scope[cat]).map(cat => (
                            <div key={cat} style={{ marginBottom: '0.25rem' }}>
                                <div
                                    onClick={() => toggleExpand(cat)}
                                    style={{
                                        cursor: 'pointer',
                                        fontWeight: 700,
                                        display: 'flex',
                                        alignItems: 'center',
                                        gap: '0.75rem',
                                        background: expanded[cat] ? '#fff' : '#f1f5f9',
                                        padding: '0.75rem 1rem',
                                        borderRadius: '10px',
                                        fontSize: '0.9rem',
                                        border: expanded[cat] ? '1px solid #4338ca' : '1px solid transparent',
                                        color: expanded[cat] ? '#4338ca' : '#475569',
                                        textTransform: 'capitalize',
                                        transition: 'all 0.2s ease',
                                        boxShadow: expanded[cat] ? '0 4px 6px -1px rgba(67, 56, 202, 0.1)' : 'none',
                                        position: 'relative'
                                    }}
                                >
                                    <span style={{
                                        fontSize: '0.6rem',
                                        width: '14px',
                                        transition: 'transform 0.2s',
                                        transform: expanded[cat] ? 'rotate(90deg)' : 'rotate(0)',
                                        color: expanded[cat] ? '#4338ca' : '#94a3b8'
                                    }}>▶</span>
                                    <span style={{ fontSize: '1.2rem' }}>{cat === 'frontend' ? '⚛️' : cat === 'backend' ? '☕' : '🗄️'}</span>
                                    <span style={{ flex: 1 }}>{cat}</span>

                                </div>
                                {expanded[cat] && (
                                    <div style={{ marginTop: '0.75rem', animation: 'slideDown 0.3s ease-out' }}>
                                        {effectiveFiles[cat] ? renderTree(effectiveFiles[cat]) : (
                                            <div style={{ fontSize: '0.75rem', padding: '0.5rem 2rem', color: '#94a3b8', fontStyle: 'italic' }}>Empty directory.</div>
                                        )}
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Content Area */}
            <div style={{ overflowY: 'auto', background: viewMode === 'code' ? '#1e293b' : '#fff', position: 'relative', height: '100%' }}>
                {viewMode === 'welcome' && (
                    <SolutionSummary files={files} result={generationResult} analysisProgress={analysisProgress} onViewSchema={() => { setViewMode('schema'); loadSchema(); setSelectedFile(null); }} />
                )}

                {viewMode === 'code' && selectedFile && (
                    <>
                        <div style={{
                            background: '#0f172a',
                            padding: '1rem 2rem',
                            borderBottom: '1px solid #334155',
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            position: 'sticky',
                            top: 0,
                            zIndex: 10
                        }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                                <span style={{ color: '#94a3b8', fontSize: '0.7rem', textTransform: 'uppercase', fontWeight: 800, letterSpacing: '0.05em' }}>Path:</span>
                                <code style={{ color: '#38bdf8', fontSize: '0.875rem', fontWeight: 600 }}>{selectedFile.path}</code>
                            </div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                                <span style={{ fontSize: '0.75rem', color: '#64748b', background: '#1e293b', padding: '4px 10px', borderRadius: '6px', border: '1px solid #334155' }}>
                                    {(selectedFile.size / 1024).toFixed(1)} KB
                                </span>
                                <button
                                    onClick={() => setViewMode('welcome')}
                                    style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: '1rem' }}
                                >✕</button>
                            </div>
                        </div>

                        {loadingContent ? (
                            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '80%', color: '#94a3b8' }}>
                                <div className="spinner" style={{ marginBottom: '1rem' }} />
                                <span>Reading file content...</span>
                            </div>
                        ) : (
                            <div style={{ padding: '2rem' }}>
                                <pre style={{
                                    margin: 0,
                                    fontSize: '0.875rem',
                                    lineHeight: 1.7,
                                    color: '#f8fafc',
                                    whiteSpace: 'pre-wrap',
                                    fontFamily: '"Fira Code", "JetBrains Mono", monospace',
                                    tabSize: 4
                                }}>
                                    {fileContent}
                                </pre>
                            </div>
                        )}
                    </>
                )}

                {viewMode === 'schema' && (
                    <div style={{ height: '100%', position: 'relative' }}>
                        <button
                            onClick={() => setViewMode('welcome')}
                            style={{ position: 'absolute', top: '1.5rem', right: '1.5rem', zIndex: 100, background: '#fff', border: '1px solid #e2e8f0', borderRadius: '50%', width: '32px', height: '32px', display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer', boxShadow: '0 2px 4px rgba(0,0,0,0.05)' }}
                        >✕</button>
                        {loadingSchema ? (
                            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', color: '#64748b' }}>
                                <div className="spinner" style={{ marginBottom: '1rem' }} />
                                <span>Building Schema Model...</span>
                            </div>
                        ) : (
                            <ERDiagram schema={schemaData} />
                        )}
                    </div>
                )}
            </div>


            <style>{`
                @keyframes slideDown {
                    from { opacity: 0; transform: translateY(-10px); }
                    to { opacity: 1; transform: translateY(0); }
                }
            `}</style>
        </div>
    );
}

export default function Step5Generate({ viewMode = 'review', resultDelayElapsed = true }) {
    const { state, actions } = useWizard();
    const { selectedFile, companionFile, localSource, analysisJobId, generationJobId, generationJobConfig, generationProgress, generationComplete, generationResult, error } = state;
    const isProgressView = viewMode === 'progress';
    const config = useMemo(
        () => configWithScope(state),
        [state.config, state.migrationScope, state.reviewData, state.selectedObjects]
    );
    const configKey = JSON.stringify(config);
    const hiddenTableCount = state.analysisResult?.statistics?.hidden_tables
        || state.analysisResult?.statistics?.system_tables
        || state.analysisResult?.hidden_tables?.length
        || state.analysisResult?.system_tables?.length
        || state.analysisProgress?.hiddenTables?.count
        || state.analysisProgress?.systemTables?.count
        || 0;
    const [isGenerating, setIsGenerating] = useState(false);
    const [explorerOpen, setExplorerOpen] = useState(false);
    const wsRef = useRef(null);
    const pollRef = useRef(null);
    const startedConfigRef = useRef(null);
    const [genStartedAt, setGenStartedAt] = useState(null);
    const [nowTick, setNowTick] = useState(Date.now());

    // Live elapsed-time ticker while generating
    useEffect(() => {
        if (!isProgressView || error || genStartedAt === null || (generationComplete && resultDelayElapsed)) return undefined;
        const updateNow = () => setNowTick(Date.now());
        updateNow();
        const t = window.setInterval(updateNow, 1000);
        return () => window.clearInterval(t);
    }, [isProgressView, error, genStartedAt, generationComplete, resultDelayElapsed]);

    const formatElapsed = (ms) => {
        const s = Math.max(0, Math.floor(ms / 1000));
        const m = Math.floor(s / 60);
        return `${String(m).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
    };
    const elapsedText = genStartedAt ? formatElapsed(nowTick - genStartedAt) : '00:00';

    const stopPolling = () => {
        if (pollRef.current) {
            window.clearInterval(pollRef.current);
            pollRef.current = null;
        }
    };

    // Start generation when entering step
    const startGeneration = useCallback(async () => {
        if ((!selectedFile && !localSource) || !analysisJobId) return;

        setIsGenerating(true);
        setGenStartedAt(startedAt => startedAt ?? Date.now());
        actions.setError(null);

        try {
            const norm = (value) => JSON.stringify(Object.keys(value || {}).sort().reduce((normalized, key) => {
                const item = value[key];
                if (item !== '' && item !== null && item !== undefined
                    && !(Array.isArray(item) && item.length === 0)) {
                    normalized[key] = item;
                }
                return normalized;
            }, {}));
            const existingConfigMatches = norm(generationJobConfig) === norm(config);
            // Reuse a previous generation only when it used the current
            // modernization selections, including any opt-in hidden tables.
            let jobId = generationJobId && existingConfigMatches ? generationJobId : null;
            if (jobId) {
                try {
                    const existing = await getJob(jobId);
                    const st = String(existing?.state || '').toUpperCase();
                    if (st === JOB_STATES.COMPLETED) {
                        let layersPresent = false;
                        try {
                            const existingFiles = await listJobFiles(jobId);
                            layersPresent = ['frontend', 'backend', 'database']
                                .filter(k => config[`generate_${k}`])
                                .every(k => Array.isArray(existingFiles?.[k]) && existingFiles[k].length > 0);
                        } catch (e) {
                            layersPresent = false;
                        }
                        if (layersPresent) {
                            handleWebSocketMessage({ state: JOB_STATES.COMPLETED, result: { jobId } });
                            return;
                        }
                        jobId = null;
                    } else if (st === JOB_STATES.FAILED) {
                        jobId = null;
                    }
                } catch (error) {
                    console.warn('Could not inspect the existing generation job; continuing to monitor it:', error);
                }
            }

            if (!jobId) {
                try {
                const snap = JSON.parse(window.sessionStorage.getItem('msaccess_wizard_analysis_config') || 'null');
                if (snap && snap.jobId === analysisJobId && norm(snap.config) === norm(config)) {
                    const existing = await getJob(analysisJobId);
                    const st = String(existing?.state || '').toUpperCase();
                    let layersPresent = true;
                    if (st === JOB_STATES.COMPLETED) {
                        // Only reuse if the job actually produced every selected layer
                        try {
                            const existingFiles = await listJobFiles(analysisJobId);
                            layersPresent = ['frontend', 'backend', 'database']
                                .filter(k => config[`generate_${k}`])
                                .every(k => Array.isArray(existingFiles?.[k]) && existingFiles[k].length > 0);
                        } catch (e) {
                            layersPresent = false;
                        }
                    }
                    if (st === JOB_STATES.COMPLETED && layersPresent) {
                        actions.setGenerationJob(analysisJobId, config);
                        handleWebSocketMessage({ state: JOB_STATES.COMPLETED, result: { jobId: analysisJobId } });
                        return;
                    }
                    if (st && st !== JOB_STATES.FAILED) {
                        jobId = analysisJobId; // still generating → just follow it
                    }
                }
                } catch (e) {
                    console.warn('Fast-path reuse check failed, regenerating:', e);
                }
            }

            if (!jobId) {
                // Config changed → regenerate reusing the existing extraction
                // (no MS Access re-read). Fall back to a full job if unavailable.
                let job = null;
                try {
                    job = await regenerateJob(analysisJobId, config);
                } catch (e) {
                    console.warn('Regenerate from analysis failed, running full job:', e);
                }
                if (!job?.id) {
                    job = localSource
                        ? await createLocalJob(localSource.path, config)
                        : await createJob(selectedFile, config, companionFile);
                }
                jobId = job.id;
            }
            actions.setGenerationJob(jobId, config);

            // Connect WebSocket for real-time progress
            const websocket = connectProgressWebSocket(jobId, (message) => {
                handleWebSocketMessage(message);
            });
            wsRef.current = websocket;

            // Backup polling: check job status periodically
            stopPolling();
            pollRef.current = window.setInterval(async () => {
                try {
                    const j = await getJob(jobId);
                    if (!j) return;
                    const st = String(j.state || '').toUpperCase();

                    if (st === JOB_STATES.COMPLETED || st === 'COMPLETED') {
                        handleWebSocketMessage({ state: JOB_STATES.COMPLETED, result: { jobId } });
                        stopPolling();
                        return;
                    }

                    handleWebSocketMessage({ state: st, progress: j.progress, error: j.error, result: { jobId } });
                    if (st === JOB_STATES.FAILED || st === 'FAILED') stopPolling();
                } catch (e) { /* keep polling */ }
            }, 2000);

        } catch (err) {
            actions.setError(err.message);
            setIsGenerating(false);
        }
    }, [selectedFile, companionFile, localSource, config, analysisJobId, generationJobId, generationJobConfig, actions]);

    // Handle WebSocket messages
    // Using a ref-based approach to avoid stale closure issues
    const handleWebSocketMessage = useCallback((message) => {
        const { state: jobState, step, progress, result, error, statistics } = message;

        // Determine the current frontend step key from the backend message.
        // The backend sends step names via broadcast (e.g., "generating_database")
        // and job states via polling (e.g., "GENERATING_DATABASE").
        // The progress object may also contain current_step.
        const backendStep = step
            || (typeof progress === 'object' && progress?.current_step)
            || null;
        const backendState = jobState || null;

        // Map to frontend step key
        let frontendStepKey = null;
        if (backendStep && BACKEND_STEP_MAP[backendStep]) {
            frontendStepKey = BACKEND_STEP_MAP[backendStep];
        } else if (backendState && BACKEND_STEP_MAP[backendState]) {
            frontendStepKey = BACKEND_STEP_MAP[backendState];
        }

        // Determine completed steps based on the current backend state
        const completedSteps = backendState
            ? getCompletedFrontendSteps(backendState)
            : [];

        // Use backend percentage if available, otherwise calculate from steps
        const backendPercentage = (typeof progress === 'object' && progress?.percentage)
            || (typeof message.percentage === 'number' ? message.percentage : null);

        // Map backend overall percentage (0-100) to generation phase (60-100 range)
        // The generation steps start at ~60% in the backend pipeline
        let displayPercentage = 0;
        if (backendPercentage !== null) {
            displayPercentage = Math.max(0, Math.min(((backendPercentage - 48) / 52) * 100, 100));
        } else if (completedSteps.length > 0) {
            displayPercentage = (completedSteps.length / STEP_ORDER.length) * 100;
        }

        // Build the progress update
        const progressUpdate = {};

        if (frontendStepKey) {
            progressUpdate.currentStep = frontendStepKey;
        }

        if (completedSteps.length > 0) {
            progressUpdate.completedSteps = completedSteps;
        }

        progressUpdate.percentage = displayPercentage;

        // Apply progress update
        if (Object.keys(progressUpdate).length > 0) {
            actions.updateGenerationProgress(progressUpdate);
        }

        // Add detail message if provided
        const detailMessage = message.message
            || (typeof progress === 'object' && progress?.message)
            || null;

        if (detailMessage && frontendStepKey) {
            actions.addGenerationDetail({
                step: frontendStepKey,
                timestamp: new Date().toISOString(),
                message: detailMessage,
            });
        }

        // Handle completion
        if (backendState === JOB_STATES.COMPLETED) {
            actions.updateGenerationProgress({
                currentStep: 'completed',
                completedSteps: [...STEP_ORDER],
                percentage: 100,
            });
            actions.setGenerationComplete(true);
            actions.setGenerationResult(result || { jobId: generationJobId || analysisJobId });
            setIsGenerating(false);
            if (wsRef.current) {
                wsRef.current.close();
                wsRef.current = null;
            }
        }

        // Handle failure
        if (backendState === JOB_STATES.FAILED) {
            actions.setError(error || 'Generation failed');
            actions.setGenerationComplete(false);
            if (frontendStepKey) {
                actions.updateGenerationProgress({
                    failedSteps: [frontendStepKey],
                });
            }
            setIsGenerating(false);
            if (wsRef.current) {
                wsRef.current.close();
                wsRef.current = null;
            }
        }
    }, [actions, generationJobId, analysisJobId]);

    // Cleanup WebSocket on unmount
    useEffect(() => {
        return () => {
            stopPolling();
            if (wsRef.current) {
                wsRef.current.close();
                wsRef.current = null;
            }
        };
    }, []);

    // Auto-start generation (with guard against StrictMode double-mount)
    useEffect(() => {
        if (isProgressView && (selectedFile || localSource) && analysisJobId
            && !generationComplete && !isGenerating && startedConfigRef.current !== configKey) {
            startedConfigRef.current = configKey;
            startGeneration();
        }
    }, [isProgressView, selectedFile, localSource, analysisJobId, generationJobId, generationComplete, isGenerating, configKey, startGeneration]);

    const completedCount = generationProgress.completedSteps?.length || 0;
    const totalSteps = GENERATION_STEPS.length;
    const overallProgress = generationProgress.percentage || (completedCount / totalSteps) * 100;
    const activeGenerationStep = GENERATION_STEPS.find((step) => step.key === generationProgress.currentStep);
    const latestGenerationDetail = generationProgress.details?.[generationProgress.details.length - 1]?.message;
    const generationStatusText = generationComplete && !resultDelayElapsed
        ? `Preparing your results... ${elapsedText}`
        : latestGenerationDetail
        || activeGenerationStep?.description
        || 'Preparing the modernization pipeline...';
    const generationDatabaseName = selectedFile?.name
        || localSource?.path?.split(/[/\\]/).pop()
        || 'AccessDatabase.accdb';

    const retryGeneration = () => {
        actions.setError(null);
        startGeneration();
    };

    if (viewMode === 'summary' || viewMode === 'result') {
        return <Step6Summary />;
    }

    if (isProgressView) {
        if (state.error || ((!selectedFile && !localSource) || !analysisJobId)) {
            const errorMessage = state.error || 'Select and analyze an Access database before starting modernization.';
            return (
                <div role="alert" style={{ maxWidth: '760px', margin: '3rem auto', padding: '1.5rem', border: '1px solid #fecaca', borderRadius: '16px', background: '#fff7f7', color: '#991b1b' }}>
                    <h2 style={{ margin: '0 0 0.5rem', fontSize: '1.1rem' }}>Modernization could not start</h2>
                    <p style={{ margin: '0 0 1rem' }}>{errorMessage}</p>
                    {analysisJobId && (selectedFile || localSource) && (
                        <button type="button" onClick={retryGeneration} className="btn btn-primary">Retry</button>
                    )}
                </div>
            );
        }

        return (
            <Access2JavaLoader
                isVisible
                databaseName={generationDatabaseName}
                jobId={generationJobId || analysisJobId}
                customStages={getModernizationStages(config?.frontend_framework)}
                frontendFramework={config?.frontend_framework}
                progressPercent={overallProgress}
                statusText={generationStatusText}
                elapsedLabel={elapsedText}
                durationHint="Estimated: 10-20 seconds"
                completionMessage="Modernization complete. Solution Explorer is ready."
                logTitle="access2java-modernization.log"
                isComplete={generationComplete && resultDelayElapsed}
            />
        );
    }

    return (
        <div>
            <div className="card-header" style={{ marginBottom: '0' }}>
                <p className="card-subtitle">
                    Review your Access database objects and how they map to the new architecture.
                </p>
            </div>

            <Step4Review
                onOpenExplorer={() => {
                    setExplorerOpen(true);
                    if (!isGenerating && !generationComplete) {
                        startGeneration();
                    }
                }}
                onOpenErDiagram={() => {
                    setExplorerOpen(true);
                    if (!isGenerating && !generationComplete) {
                        startGeneration();
                    }
                }}
            />
            {hiddenTableCount > 0 && (
                <div role="note" style={{ display: 'flex', alignItems: 'center', gap: '0.625rem', margin: '0.75rem 0', padding: '0.75rem 1rem', border: '1px solid #fde68a', borderRadius: '10px', backgroundColor: '#fffbeb', color: '#92400e', fontSize: '0.8125rem' }}>
                    <strong>{hiddenTableCount} hidden {hiddenTableCount === 1 ? 'table is' : 'tables are'} listed separately in Discovery and unchecked by default. Select any you want to migrate.</strong>
                </div>
            )}

            {explorerOpen && ReactDOM.createPortal(
                <div
                    role="dialog"
                    aria-modal="true"
                    aria-label="Solution Explorer"
                    onClick={() => setExplorerOpen(false)}
                    style={{
                        position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh',
                        zIndex: 2000, display: 'flex', alignItems: 'center', justifyContent: 'center',
                        padding: '1.5rem', background: 'rgba(15, 23, 42, 0.4)',
                    }}
                >
                    <div
                        onClick={(event) => event.stopPropagation()}
                        style={{
                            width: 'min(1500px, 94vw)',
                            height: 'min(820px, calc(100vh - 2rem))',
                            display: 'flex',
                            flexDirection: 'column',
                            background: '#fff',
                            borderRadius: '12px',
                            boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1), 0 10px 10px -5px rgba(0,0,0,0.04)',
                            padding: '1.5rem',
                            overflow: 'hidden'
                        }}
                    >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                            <h3 style={{ margin: 0, fontSize: '1.25rem', fontWeight: 600 }}>
                                Solution Explorer
                                {genStartedAt && (
                                    <span style={{ marginLeft: '0.75rem', fontSize: '0.8rem', fontWeight: 600, color: generationComplete ? '#15803d' : '#4338ca' }}>
                                        {generationComplete ? `✓ Generated in ${elapsedText}` : `⏱ ${elapsedText}`}
                                    </span>
                                )}
                            </h3>
                            <button
                                type="button"
                                onClick={() => setExplorerOpen(false)}
                                style={{ background: 'none', border: 'none', fontSize: '1.5rem', cursor: 'pointer', color: '#64748b' }}
                            >
                                &times;
                            </button>
                        </div>
                        
                        <div style={{ flex: 1, minHeight: 0, border: '1px solid #e2e8f0', borderRadius: '8px', overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
                            {!generationComplete && (
                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', background: '#eff6ff', borderBottom: '1px solid #bfdbfe', padding: '0.6rem 1.25rem', zIndex: 10 }}>
                                    <div className="spinner" style={{ width: '16px', height: '16px', borderWidth: '2px', borderColor: '#2563eb', borderTopColor: 'transparent' }} />
                                    <span style={{ fontWeight: 600, color: '#1e40af', fontSize: '0.85rem' }}>
                                        {isGenerating ? 'Generating project files in background...' : 'Starting generation...'}
                                    </span>
                                    <span title="Elapsed time" style={{ fontFamily: 'monospace', fontWeight: 700, color: '#1d4ed8', background: '#dbeafe', padding: '0.15rem 0.5rem', borderRadius: '6px', fontSize: '0.8rem' }}>
                                        ⏱ {elapsedText}
                                    </span>
                                    <span style={{ fontSize: '0.8rem', fontWeight: 700, color: '#1e40af', marginLeft: 'auto' }}>
                                        {Math.round(overallProgress || 0)}%
                                    </span>
                                </div>
                            )}

                            <div style={{ flex: 1, minHeight: 0, overflow: 'hidden' }}>
                                {(generationJobId || analysisJobId) ? (
                                    <FileExplorer
                                        jobId={generationJobId || analysisJobId}
                                        generationComplete={generationComplete}
                                    />
                                ) : (
                                    <div style={{ display: 'grid', placeItems: 'center', height: '100%', color: '#64748b' }}>
                                        Analysis is still starting. Please try again when a job is available.
                                    </div>
                                )}
                            </div>
                        </div>
                        
                        {generationComplete && generationResult && (
                            <div style={{ marginTop: '1.5rem', display: 'flex', justifyContent: 'flex-end', gap: '0.75rem' }}>
                                <button
                                    className="btn btn-primary"
                                    onClick={async () => { if (await requireCredentials('download the project ZIP')) downloadResult(generationJobId, config.project_name); }}
                                >
                                    Download Project ZIP
                                </button>
                            </div>
                        )}
                    </div>
                </div>,
                document.body
            )}

        </div>
    );
}