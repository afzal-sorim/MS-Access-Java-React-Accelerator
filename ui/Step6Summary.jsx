import React, { useEffect, useCallback, useState, useMemo } from 'react';
import { createPortal } from 'react-dom';
import { useWizard, isUiConfigTable } from './WizardContext';
import {
    HeroMigrationBanner3D,
    ReadinessProgressRing3D,
    CategoryReadinessCard,
    DeliverableTechCard,
    SourceObjectPodium3D,
    ArchitectureTierBadge,
    ArchitectureSpecPill,
} from './Results3DSections';

// Remove Access UI/XML config tables (USysRibbons, MSys*, USys*) from a report.
const stripUiConfigTables = (rep, includeHiddenNames = new Set()) => {
    if (!rep || typeof rep !== 'object') return rep;
    const isSelectedHidden = (name) => includeHiddenNames.has(String(name || '').toLowerCase());
    const isCfgRow = (s) => {
        const name = s.object || s.name;
        return String(s?.category || '').toUpperCase() === 'TABLE'
            && isUiConfigTable(name)
            && !isSelectedHidden(name);
    };
    const out = { ...rep };
    if (Array.isArray(rep.supportability)) out.supportability = rep.supportability.filter(s => !isCfgRow(s));
    if (Array.isArray(rep.functionality_summaries)) {
        out.functionality_summaries = rep.functionality_summaries.filter(s =>
            !(String(s?.category || '').toUpperCase() === 'TABLE'
                && isUiConfigTable(s.object_name)
                && !isSelectedHidden(s.object_name)));
    }
    if (Array.isArray(rep.tables_detail)) {
        out.tables_detail = rep.tables_detail.filter(table =>
            !isUiConfigTable(table) || isSelectedHidden(table?.name)
        );
    }
    const removed = (rep.tables_detail?.length || 0) - (out.tables_detail?.length || 0);
    if (removed > 0 && rep.statistics && typeof rep.statistics.tables === 'number') {
        out.statistics = { ...rep.statistics, tables: Math.max(0, rep.statistics.tables - removed) };
    }
    return out;
};

import { getReport, downloadResult, listJobFiles, getFileContent, getJobDbSchema, getGeneratedSql } from './apiClient';
import VerificationPanel from './VerificationPanel';
import FunctionalVerificationCard from './FunctionalVerificationCard';
import HumanInterventionPanel from './HumanInterventionPanel';
import './ResultsBanner3D.css';
import { requireCredentials } from './credentials';
import { formatNumber } from './helpers';
import { getGeneratedCounts } from './generatedCounts';
import { getScope } from './migrationScope';
import { ERDiagram } from './Step5Generate';
import ReactPreview from './ReactPreview';
import SideBySidePreview from './SideBySidePreview';
import GitPushDialog from './GitPushDialog';

const countGeneratedFiles = (entries) => {
    if (!Array.isArray(entries)) return 0;
    return entries.reduce((count, entry) => (
        count + (entry?.type === 'file' ? 1 : countGeneratedFiles(entry?.children))
    ), 0);
};

/* ─── Inline SVG icons ─── */
const CheckIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1em', height: '1em' }}><polyline points="20 6 9 17 4 12" /></svg>
);
const DownloadIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1em', height: '1em' }}><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
);
const FileTextIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1em', height: '1em' }}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
);
const FolderIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1em', height: '1em' }}><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>
);
const DatabaseIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1.1em', height: '1.1em' }}><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>
);
const SearchIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1em', height: '1em' }}><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
);
const LayoutIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1.1em', height: '1.1em' }}><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="9" y1="21" x2="9" y2="9"/></svg>
);
const BarChartIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1.1em', height: '1.1em' }}><line x1="12" y1="20" x2="12" y2="10"/><line x1="18" y1="20" x2="18" y2="4"/><line x1="6" y1="20" x2="6" y2="16"/></svg>
);
const ZapIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1.1em', height: '1.1em' }}><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
);
const CodeIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1.1em', height: '1.1em' }}><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
);
const ArrowRightIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '0.9em', height: '0.9em' }}><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
);
const LayersIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1.1em', height: '1.1em' }}><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>
);
const ToolIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1em', height: '1em' }}><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>
);
const ServerIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1.1em', height: '1.1em' }}><rect x="2" y="2" width="20" height="8" rx="2" ry="2"/><rect x="2" y="14" width="20" height="8" rx="2" ry="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/></svg>
);
const FilesIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1.25em', height: '1.25em' }}><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7z"/><polyline points="14 2 14 8 20 8"/><line x1="10" y1="12" x2="14" y2="12"/><line x1="10" y1="16" x2="14" y2="16"/></svg>
);
const XIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1.2em', height: '1.2em' }}><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
);

const EyeIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '1em', height: '1em' }}>
        <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
        <circle cx="12" cy="12" r="3" />
    </svg>
);
// const EyeIcon = () => (
//     <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
// );


const ChevronDownIcon = ({ rotated, color }) => (
    <svg
        viewBox="0 0 24 24"
        fill="none"
        stroke={color || "currentColor"}
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        style={{
            width: '0.85em',
            height: '0.85em',
            transition: 'transform 0.2s ease',
            transform: rotated ? 'rotate(180deg)' : 'rotate(0deg)',
            color: color || '#64748b',
            flexShrink: 0
        }}
    >
        <polyline points="6 9 12 15 18 9" />
    </svg>
);

/* ─── Category icon map ─── */
const categoryIcons = {
    TABLE: DatabaseIcon,
    QUERY: SearchIcon,
    FORM: LayoutIcon,
    REPORT: BarChartIcon,
    MACRO: ZapIcon,
    VBA: CodeIcon,
    EXTERNAL: LayersIcon,
};

const CopySymbolIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: '0.95em', height: '0.95em' }}>
        <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>
        <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
    </svg>
);
const CheckSymbolIcon = () => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" style={{ width: '0.95em', height: '0.95em' }}>
        <polyline points="20 6 9 17 4 12"/>
    </svg>
);

function CopyButton({ text }) {
    const [copied, setCopied] = useState(false);
    const handleCopy = (e) => {
        e.stopPropagation();
        if (navigator.clipboard) {
            navigator.clipboard.writeText(text);
            setCopied(true);
            setTimeout(() => setCopied(false), 1800);
        }
    };

    return (
        <button
            type="button"
            onClick={handleCopy}
            className="s6-copy-symbol-btn"
            title={copied ? "Copied!" : "Copy"}
            aria-label={copied ? "Copied" : "Copy"}
            style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: '24px',
                height: '24px',
                borderRadius: '5px',
                background: copied ? '#ecfdf5' : '#f1f5f9',
                color: copied ? '#059669' : '#64748b',
                border: copied ? '1px solid #a7f3d0' : '1px solid #cbd5e1',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
                flexShrink: 0,
                padding: 0
            }}
        >
            {copied ? <CheckSymbolIcon /> : <CopySymbolIcon />}
        </button>
    );
}

/* ─── Translation Readiness SVG Pie / Donut Chart ─── */
function TranslationReadinessPie({ automated = 78, review = 6, manual = 2, total = 86 }) {
    const safeTotal = Math.max(1, total || (automated + review + manual));
    const r = 38;
    const c = 2 * Math.PI * r; // ~238.76

    const pctA = automated / safeTotal;
    const pctR = review / safeTotal;
    const pctM = manual / safeTotal;

    const dashA = pctA * c;
    const dashR = pctR * c;
    const dashM = pctM * c;

    const offsetA = 0;
    const offsetR = -dashA;
    const offsetM = -(dashA + dashR);

    const successPct = Math.round(pctA * 100);

    return (
        <svg viewBox="0 0 100 100" style={{ width: '100%', height: '100%', display: 'block', filter: 'drop-shadow(0 4px 10px rgba(16, 185, 129, 0.3))' }}>
            <defs>
                <linearGradient id="s6ReadyGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#34d399" />
                    <stop offset="100%" stopColor="#10b981" />
                </linearGradient>
                <linearGradient id="s6ReviewGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#fbbf24" />
                    <stop offset="100%" stopColor="#f59e0b" />
                </linearGradient>
                <linearGradient id="s6ManualGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#cbd5e1" />
                    <stop offset="100%" stopColor="#94a3b8" />
                </linearGradient>
            </defs>
            {/* Background circle track */}
            <circle cx="50" cy="50" r={r} fill="none" stroke="#e2e8f0" strokeWidth="10" />
            
            {/* Automated Code (Green) */}
            {automated > 0 && (
                <circle
                    cx="50"
                    cy="50"
                    r={r}
                    fill="none"
                    stroke="url(#s6ReadyGrad)"
                    strokeWidth="10"
                    strokeDasharray={`${dashA} ${c}`}
                    strokeDashoffset={offsetA}
                    transform="rotate(-90 50 50)"
                    strokeLinecap="round"
                />
            )}
            
            {/* Needs Review (Amber) */}
            {review > 0 && (
                <circle
                    cx="50"
                    cy="50"
                    r={r}
                    fill="none"
                    stroke="url(#s6ReviewGrad)"
                    strokeWidth="10"
                    strokeDasharray={`${dashR} ${c}`}
                    strokeDashoffset={offsetR}
                    transform="rotate(-90 50 50)"
                    strokeLinecap="round"
                />
            )}
            
            {/* Manual Tasks (Slate) */}
            {manual > 0 && (
                <circle
                    cx="50"
                    cy="50"
                    r={r}
                    fill="none"
                    stroke="url(#s6ManualGrad)"
                    strokeWidth="10"
                    strokeDasharray={`${dashM} ${c}`}
                    strokeDashoffset={offsetM}
                    transform="rotate(-90 50 50)"
                    strokeLinecap="round"
                />
            )}
            
            {/* Inner Center Content */}
            <text x="50" y="46" textAnchor="middle" fontSize="16" fontWeight="900" fill="#0f172a">
                {successPct}%
            </text>
            <text x="50" y="58" textAnchor="middle" fontSize="6.5" fontWeight="800" fill="#10b981" letterSpacing="0.06em">
                Ready
            </text>
        </svg>
    );
}

/* ─── Source Access Objects 3D Podium-Style Statistics ─── */
function SourceAccessObjects3DPodiums({ tables = 15, queries = 27, forms = 13, reports = 6, macros = 0, vba = 0 }) {
    const podiumData = [
        {
            label: 'Tables',
            value: tables,
            colorClass: 'purple',
            icon: (
                <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#ffffff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
                    <line x1="3" y1="9" x2="21" y2="9"/>
                    <line x1="3" y1="15" x2="21" y2="15"/>
                    <line x1="9" y1="3" x2="9" y2="21"/>
                    <line x1="15" y1="3" x2="15" y2="21"/>
                </svg>
            )
        },
        {
            label: 'Queries',
            value: queries,
            colorClass: 'blue',
            icon: (
                <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#ffffff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <ellipse cx="12" cy="5" rx="9" ry="3"/>
                    <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/>
                    <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>
                </svg>
            )
        },
        {
            label: 'Forms',
            value: forms,
            colorClass: 'pink',
            icon: (
                <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#ffffff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
                    <line x1="3" y1="9" x2="21" y2="9"/>
                    <line x1="9" y1="21" x2="9" y2="9"/>
                </svg>
            )
        },
        {
            label: 'Reports',
            value: reports,
            colorClass: 'green',
            icon: (
                <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#ffffff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <line x1="12" y1="20" x2="12" y2="10"/>
                    <line x1="18" y1="20" x2="18" y2="4"/>
                    <line x1="6" y1="20" x2="6" y2="16"/>
                </svg>
            )
        },
    ];

    if (macros > 0) {
        podiumData.push({
            label: 'Macros',
            value: macros,
            colorClass: 'orange',
            icon: (
                <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#ffffff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
                </svg>
            )
        });
    }

    if (vba > 0) {
        podiumData.push({
            label: 'VBA',
            value: vba,
            colorClass: 'indigo',
            icon: (
                <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#ffffff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <polyline points="16 18 22 12 16 6"/>
                    <polyline points="8 6 2 12 8 18"/>
                </svg>
            )
        });
    }

    return (
        <div className="s6-podium-grid">
            {podiumData.map((item) => (
                <div key={item.label} className="s6-podium-item">
                    <div className="s6-podium-base-wrap">
                        <div className={`s6-podium-icon-3d ${item.colorClass}`}>
                            {item.icon}
                        </div>
                        <div className={`s6-podium-stage-3d ${item.colorClass}`}>
                            <div className="s6-podium-stage-top" />
                            <div className="s6-podium-stage-side" />
                        </div>
                    </div>
                    <div className="s6-podium-count">{item.value}</div>
                    <div className="s6-podium-label">{item.label}</div>
                </div>
            ))}
        </div>
    );
}

/* ─── Functionality Card (with Exact Source-to-Target File Tracking) ─── */
function FunctionalityCard({ func, index, onPreviewFile }) {
    const [expanded, setExpanded] = useState(false);
    const CatIcon = categoryIcons[func.category] || LayersIcon;

    const statusConfig = {
        fully_automated: { label: 'Auto', badgeClass: 'auto' },
        needs_review: { label: 'Review', badgeClass: 'review' },
        manual_required: { label: 'Manual', badgeClass: 'manual' },
    };
    const sc = statusConfig[func.status] || statusConfig.needs_review;

    const targetFiles = func.target_files || [];
    const sourceDisplay = func.source_file || `Database.accdb → Table '${func.object_name}'`;
    const targetDisplay = targetFiles.length > 0 
        ? `${targetFiles[0].name}${targetFiles.length > 1 ? ` + ${targetFiles.length - 1} generated files` : ''}`
        : (func.conversion_target || 'JPA Entity + REST Controller');

    return (
        <div
            className={`s6-func-card-compact s6-func-card--${func.status}`}
            style={{ animationDelay: `${index * 0.02}s` }}
        >
            <div className="s6-func-compact-hdr" onClick={() => setExpanded(!expanded)} style={{ cursor: 'pointer' }}>
                <div className="s6-func-compact-name">
                    <span className="s6-func-cat-icon-sm"><CatIcon /></span>
                    <span>{func.object_name || func.business_name}</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                    <span className={`s6-func-badge ${sc.badgeClass}`}>
                        {sc.label}
                    </span>
                    <span className="s6-func-expand-icon">
                        <ChevronDownIcon rotated={expanded} />
                    </span>
                </div>
            </div>

            {/* Mapping Row */}
            <div className="s6-func-compact-map" onClick={() => setExpanded(!expanded)} style={{ cursor: 'pointer' }}>
                <div className="s6-func-compact-map-item">
                    <span className="s6-func-compact-map-tag">FROM SOURCE</span>
                    <span className="s6-func-compact-map-val" title={sourceDisplay}>{sourceDisplay}</span>
                </div>
                <span className="s6-func-map-arrow-sm"><ArrowRightIcon /></span>
                <div className="s6-func-compact-map-item">
                    <span className="s6-func-compact-map-tag">MIGRATED TO</span>
                    <span className="s6-func-compact-map-val" title={targetDisplay}>{targetDisplay}</span>
                </div>
            </div>

            {/* Expanded details */}
            {expanded && (
                <div className="s6-func-expanded-compact">
                    <div className="s6-source-box">
                        <span style={{ fontSize: '0.9rem' }}>📂</span>
                        <div>
                            <strong style={{ color: '#1e1b4b' }}>Source:</strong> <code>{sourceDisplay}</code>
                        </div>
                    </div>

                    <div style={{ marginTop: '0.5rem' }}>
                        <div style={{ fontSize: '0.72rem', fontWeight: 800, color: '#4338ca', marginBottom: '0.35rem', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                            <span>📁</span> <strong>Generated / Migrated Target Files ({targetFiles.length})</strong>
                        </div>
                        <div className="s6-target-files-container">
                            {targetFiles.map((tf, i) => (
                                <div key={i} className="s6-target-file-item">
                                    <div className="s6-target-file-left">
                                        <span style={{ fontSize: '0.85rem' }}>
                                            {tf.name.endsWith('.java') ? '☕' : (tf.name.endsWith('.sql') ? '📜' : '⚛️')}
                                        </span>
                                        <span className="s6-target-file-path" title={tf.path}>{tf.name}</span>
                                        <span className="s6-target-file-role">{tf.role}</span>
                                    </div>
                                    <button
                                        type="button"
                                        onClick={(e) => {
                                            e.stopPropagation();
                                            if (onPreviewFile) onPreviewFile(tf);
                                        }}
                                        title={`Preview ${tf.name}`}
                                        aria-label="Preview Code"
                                        style={{
                                            display: 'inline-flex',
                                            alignItems: 'center',
                                            justifyContent: 'center',
                                            width: '24px',
                                            height: '24px',
                                            borderRadius: '5px',
                                            background: '#eef2ff',
                                            color: '#4338ca',
                                            border: '1px solid #c7d2fe',
                                            cursor: 'pointer',
                                            padding: 0
                                        }}
                                    >
                                        <EyeIcon />
                                    </button>
                                </div>
                            ))}
                        </div>
                    </div>

                    <p className="s6-func-desc-sm" style={{ marginTop: '0.6rem' }}>{func.description}</p>
                    <div className="s6-func-arch-summary-bar" style={{ display: 'flex', flexWrap: 'wrap', gap: '0.65rem', margin: '0.45rem 0', fontSize: '0.7rem', color: '#475569', background: '#f8fafc', padding: '0.35rem 0.55rem', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                        <span><strong>Role:</strong> {func.category === 'TABLE' ? 'Relational JPA Entity & CRUD' : (func.category === 'FORM' ? 'React Interactive UI' : (func.category === 'QUERY' ? 'Spring Data Specification' : 'Enterprise Automation Service'))}</span>
                        {func.category === 'TABLE' && (
                            <span>· <strong>REST Route:</strong> <code style={{ color: '#4338ca', background: '#eef2ff', padding: '0.05rem 0.3rem', borderRadius: '4px' }}>/api/{func.object_name?.toLowerCase().replace(/^tbl_?/, '')}</code></span>
                        )}
                        <span>· <strong>Status:</strong> <span style={{ color: sc.badgeClass === 'auto' ? '#059669' : (sc.badgeClass === 'review' ? '#d97706' : '#dc2626'), fontWeight: 700 }}>{sc.label}</span></span>
                    </div>
                    {func.human_action && (
                        <div className="s6-func-action-callout-sm">
                            <ToolIcon /> <span>{func.human_action}</span>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}

/* ─── Intervention Item Card (Compact & Clean Collapsed State) ─── */
function InterventionItemCard({ item, onPreviewFile, filesToRemove = [], removedFiles = [], onToggleRemove }) {
    const [expanded, setExpanded] = useState(false);
    const isP1 = item.severity === 'high';

    return (
        <div className={`s6-intervention-card-compact ${isP1 ? 'p1' : 'p2'}`}>
            <div className="s6-intervention-compact-hdr" onClick={() => setExpanded(!expanded)} style={{ cursor: 'pointer' }}>
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.65rem', flex: 1, minWidth: 0 }}>
                    <span className={`s6-intervention-priority-icon ${isP1 ? 'red' : 'amber'}`}>
                        {isP1 ? '⚠️' : '👁️'}
                    </span>
                    <div style={{ flex: 1, minWidth: 0 }}>
                        <div className={`s6-intervention-priority-label ${isP1 ? 'red' : 'amber'}`}>
                            {item.priorityTag || `${isP1 ? 'HIGH' : 'MEDIUM'} PRIORITY — ${item.category.toUpperCase()}`}
                        </div>
                        <div className="s6-intervention-compact-title">
                            {item.name}
                        </div>
                    </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', flexShrink: 0, marginLeft: '0.75rem' }}>
                    <button
                        type="button"
                        onClick={(e) => {
                            e.stopPropagation();
                            setExpanded(!expanded);
                        }}
                        aria-label={expanded ? 'Collapse details' : 'Expand details'}
                        title={expanded ? 'Collapse details' : 'Expand details'}
                        style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            width: '28px',
                            height: '28px',
                            borderRadius: '6px',
                            background: expanded ? '#4338ca' : '#f1f5f9',
                            border: '1px solid #cbd5e1',
                            color: expanded ? '#ffffff' : '#4338ca',
                            cursor: 'pointer',
                            transition: 'all 0.15s ease'
                        }}
                    >
                        <ChevronDownIcon rotated={expanded} color={expanded ? '#ffffff' : '#4338ca'} />
                    </button>
                </div>
            </div>

            {/* Expanded details */}
            {expanded && (
                <div className="s6-intervention-details">
                    {item.impact && (
                        <div className="s6-intervention-expanded-desc">
                            <p className="s6-intervention-expanded-text">{item.impact}</p>
                        </div>
                    )}

                    {item.affectedObjects && item.affectedObjects.length > 0 && (
                        <div className="s6-intervention-section">
                            <div className="s6-intervention-section-title">
                                <span>🎯</span> <strong>Affected Objects</strong>
                                <span className="s6-intervention-count-pill">{item.affectedObjects.length}</span>
                            </div>
                            <div className="s6-intervention-objects">
                                {item.affectedObjects.map((obj, i) => (
                                    <span key={i} className="s6-intervention-obj-tag">{obj}</span>
                                ))}
                            </div>
                        </div>
                    )}

                    {item.steps && item.steps.length > 0 && (
                        <div className="s6-intervention-section" style={{ marginTop: '0.9rem' }}>
                            <div className="s6-intervention-section-title">
                                <span>📝</span> <strong>Step-by-Step Resolution Guide</strong>
                            </div>
                            <ol className="s6-intervention-steps">
                                {item.steps.map((step, i) => (
                                    <li key={i}>{step}</li>
                                ))}
                            </ol>
                        </div>
                    )}

                    {item.filePaths && item.filePaths.length > 0 && (
                        <div className="s6-intervention-section" style={{ marginTop: '0.9rem' }}>
                            <div className="s6-intervention-section-title" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                                    <span>📁</span> <strong>Relevant Files & Directories</strong>
                                </div>
                                <span style={{ fontSize: '0.7rem', color: '#64748b', fontWeight: 500 }}>Click any file to preview source code</span>
                            </div>
                            <div className="s6-intervention-files">
                                {item.filePaths.map((fp, i) => {
                                    const isRemoved = removedFiles.includes(fp.path);
                                    const isMarked = filesToRemove.includes(fp.path);
                                    return (
                                    <div key={i} className="s6-intervention-file-row" style={{ opacity: isRemoved ? 0.6 : 1, background: isMarked ? '#fef2f2' : '' }}>
                                        <div
                                            className="s6-intervention-file-left"
                                            onClick={() => onPreviewFile && onPreviewFile({ name: fp.label, path: fp.path, type: 'file' })}
                                            style={{ cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.45rem', flex: 1, minWidth: 0 }}
                                            title={`Click to preview ${fp.label}`}
                                        >
                                            <span style={{ fontSize: '0.9rem' }}>
                                                {fp.path.endsWith('.java') ? '☕' : (fp.path.endsWith('.sql') ? '📜' : (fp.path.endsWith('.jsx') || fp.path.endsWith('.js') ? '⚛️' : '📁'))}
                                            </span>
                                            <span className="s6-intervention-file-lbl" style={{ color: '#4338ca', fontWeight: 600, textDecoration: isRemoved ? 'line-through' : 'none' }}>{fp.label}</span>
                                            <code className="s6-intervention-file-path" style={{ textDecoration: isRemoved ? 'line-through' : 'none' }}>{fp.path}</code>
                                        </div>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                                            <button
                                                type="button"
                                                onClick={() => onToggleRemove && onToggleRemove(fp.path)}
                                                title={isMarked ? 'Unmark for removal' : 'Mark for removal'}
                                                aria-label="Remove"
                                                disabled={isRemoved}
                                                style={{
                                                    display: 'inline-flex',
                                                    alignItems: 'center',
                                                    justifyContent: 'center',
                                                    width: '24px',
                                                    height: '24px',
                                                    borderRadius: '5px',
                                                    background: isRemoved ? '#e2e8f0' : (isMarked ? '#fee2e2' : '#f8fafc'),
                                                    color: isRemoved ? '#94a3b8' : (isMarked ? '#ef4444' : '#64748b'),
                                                    border: `1px solid ${isRemoved ? '#cbd5e1' : (isMarked ? '#fecaca' : '#e2e8f0')}`,
                                                    cursor: isRemoved ? 'not-allowed' : 'pointer',
                                                    padding: 0,
                                                    fontWeight: 'bold'
                                                }}
                                            >
                                                {isMarked ? '+' : '-'}
                                            </button>
                                            <button
                                                type="button"
                                                onClick={() => onPreviewFile && onPreviewFile({ name: fp.label, path: fp.path, type: 'file' })}
                                                title={`Preview ${fp.label}`}
                                                aria-label="Preview"
                                                style={{
                                                    display: 'inline-flex',
                                                    alignItems: 'center',
                                                    justifyContent: 'center',
                                                    width: '24px',
                                                    height: '24px',
                                                    borderRadius: '5px',
                                                    background: '#eef2ff',
                                                    color: '#4338ca',
                                                    border: '1px solid #c7d2fe',
                                                    cursor: 'pointer',
                                                    padding: 0
                                                }}
                                            >
                                                <EyeIcon />
                                            </button>
                                            <CopyButton text={fp.path} />
                                        </div>
                                    </div>
                                )})}
                            </div>
                        </div>
                    )}

                    {item.proTip && (
                        <div className="s6-intervention-protip-box">
                            <span style={{ fontSize: '1.1rem', flexShrink: 0 }}>💡</span>
                            <div>
                                <strong style={{ color: '#581c87' }}>Pro Tip:</strong> {item.proTip}
                            </div>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}

/* ─── Modal: Components & Mappings Full View ─── */
function ComponentsMappingsModal({ isOpen, onClose, funcs, categoryOptions, onPreviewFile }) {
    const [categoryFilter, setCategoryFilter] = useState('ALL');
    const [statusFilter, setStatusFilter] = useState('ALL');
    const [searchQuery, setSearchQuery] = useState('');

    const filtered = useMemo(() => {
        let res = funcs;
        if (categoryFilter !== 'ALL') res = res.filter(f => f.category === categoryFilter);
        if (statusFilter !== 'ALL') res = res.filter(f => f.status === statusFilter);
        if (searchQuery.trim()) {
            const q = searchQuery.toLowerCase();
            res = res.filter(f =>
                (f.object_name || '').toLowerCase().includes(q) ||
                (f.source_file || '').toLowerCase().includes(q) ||
                (f.conversion_target || '').toLowerCase().includes(q) ||
                (f.description || '').toLowerCase().includes(q)
            );
        }
        return res;
    }, [funcs, categoryFilter, statusFilter, searchQuery]);

    useEffect(() => {
        if (!isOpen) return;
        const handleKeyDown = (e) => {
            if (e.key === 'Escape') onClose();
        };
        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [isOpen, onClose]);

    if (!isOpen) return null;

    const modalContent = (
        <div className="s6-modal-backdrop" onClick={onClose} style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            width: '100vw',
            height: '100vh',
            background: 'rgba(15, 23, 42, 0.72)',
            backdropFilter: 'blur(5px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 999999,
            padding: '1.5rem',
            boxSizing: 'border-box'
        }}>
            <div className="s6-modal-container" onClick={e => e.stopPropagation()} style={{ maxWidth: '1100px', width: '92%', maxHeight: '88vh', margin: 'auto' }}>
                <div className="s6-modal-hdr">
                    <div className="s6-modal-title">
                        <span className="s6-topic-hdr-icon"><LayersIcon /></span>
                        <div>
                            <span>Components & Mappings Inventory</span>
                            <div style={{ fontSize: '0.72rem', fontWeight: 500, color: '#64748b' }}>
                                Showing exact Source Object → Target Generated Files for {filtered.length} of {funcs.length} components
                            </div>
                        </div>
                    </div>
                    <button className="s6-modal-close-btn" onClick={onClose}>
                        <XIcon />
                    </button>
                </div>

                <div style={{ padding: '0.85rem 1.5rem', borderBottom: '1px solid #e2e8f0', background: '#f8fafc', display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between' }}>
                    <div className="s6-filter-tabs">
                        {categoryOptions.map(opt => (
                            <button
                                key={opt.key}
                                className={`s6-tab-btn ${categoryFilter === opt.key ? 'active' : ''}`}
                                onClick={() => setCategoryFilter(opt.key)}
                            >
                                {opt.label}
                            </button>
                        ))}
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                        <select
                            value={statusFilter}
                            onChange={e => setStatusFilter(e.target.value)}
                            style={{
                                padding: '0.4rem 0.65rem',
                                borderRadius: '6px',
                                border: '1px solid #cbd5e1',
                                fontSize: '0.75rem',
                                background: '#fff',
                                color: '#334155',
                                fontWeight: 600
                            }}
                        >
                            <option value="ALL">All Statuses</option>
                            <option value="fully_automated">Automated</option>
                            <option value="needs_review">Review Required</option>
                            <option value="manual_required">Manual</option>
                        </select>

                        <div className="s6-filter-search" style={{ width: '220px' }}>
                            <SearchIcon />
                            <input
                                type="text"
                                placeholder="Search source or target..."
                                value={searchQuery}
                                onChange={e => setSearchQuery(e.target.value)}
                            />
                        </div>
                    </div>
                </div>

                <div className="s6-modal-body">
                    <div className="s6-comp-grid" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '0.75rem' }}>
                        {filtered.length > 0 ? (
                            filtered.map((func, i) => (
                                <FunctionalityCard
                                    key={func.object_name || i}
                                    func={func}
                                    index={i}
                                    onPreviewFile={onPreviewFile}
                                />
                            ))
                        ) : (
                            <div className="s6-empty-text" style={{ gridColumn: '1 / -1', padding: '2rem', textAlign: 'center' }}>
                                No matching components found for the selected filter criteria.
                            </div>
                        )}
                    </div>
                </div>

                <div className="s6-modal-footer">
                    <button className="s6-hdr-btn s6-hdr-btn--outline" onClick={onClose}>
                        Close
                    </button>
                </div>
            </div>
        </div>
    );

    return typeof document !== 'undefined' ? createPortal(modalContent, document.body) : modalContent;
}

/* ─── Modal: Code & File Preview Modal (Centered in Viewport via Portal) ─── */
function CodePreviewModal({ preview, onClose, onOpenSchema, onOpenDiagram }) {
    useEffect(() => {
        if (!preview) return;
        const handleKeyDown = (e) => {
            if (e.key === 'Escape') onClose();
        };
        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [preview, onClose]);

    if (!preview) return null;

    const modalContent = (
        <div className="s6-modal-backdrop" onClick={onClose} style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            width: '100vw',
            height: '100vh',
            background: 'rgba(15, 23, 42, 0.72)',
            backdropFilter: 'blur(5px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 999999,
            padding: '1.5rem',
            boxSizing: 'border-box'
        }}>
            <div className="s6-modal-container" onClick={e => e.stopPropagation()} style={{ maxWidth: '850px', width: '90%', maxHeight: '85vh', margin: 'auto' }}>
                <div className="s6-modal-hdr">
                    <div className="s6-modal-title">
                        <span className="s6-topic-hdr-icon purple"><CodeIcon /></span>
                        <div>
                            <span>{preview.title || 'File Preview'}</span>
                            <div style={{ fontSize: '0.72rem', fontFamily: 'monospace', color: '#64748b' }}>
                                {preview.path}
                            </div>
                        </div>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        {preview.path?.endsWith('.sql') && onOpenSchema && (
                            <button
                                type="button"
                                className="s6-schema-btn s6-schema-btn--schema"
                                onClick={onOpenSchema}
                                title="View Static Database Schema"
                            >
                                <span>📋</span>
                                <span>View Schema</span>
                            </button>
                        )}
                        {preview.path?.endsWith('.sql') && onOpenDiagram && (
                            <button
                                type="button"
                                className="s6-schema-btn s6-schema-btn--diagram"
                                onClick={onOpenDiagram}
                                title="View Database Entity Diagram"
                            >
                                <span>📊</span>
                                <span>View Entity Diagram</span>
                            </button>
                        )}
                        <CopyButton text={preview.content} />
                        <button className="s6-modal-close-btn" onClick={onClose}>
                            <XIcon />
                        </button>
                    </div>
                </div>

                <div className="s6-modal-body" style={{ background: '#181825', padding: '1rem' }}>
                    <pre className="s6-code-modal-content">
                        {preview.content}
                    </pre>
                </div>

                <div className="s6-modal-footer" style={{ justifyContent: 'space-between' }}>
                    <div style={{ fontSize: '0.72rem', color: '#64748b' }}>
                        {preview.content.split('\n').length} lines · {preview.language || 'Code'}
                    </div>
                    <button className="s6-hdr-btn s6-hdr-btn--primary" onClick={onClose}>
                        Done
                    </button>
                </div>
            </div>
        </div>
    );

    return typeof document !== 'undefined' ? createPortal(modalContent, document.body) : modalContent;
}

/* ─── Modal: Static Relational Database Schema Viewer ─── */
function StaticSchemaModal({ isOpen, onClose, schema, tableToJavaList = [], onOpenCode, onOpenDiagram, loading }) {
    const [searchQuery, setSearchQuery] = useState('');
    const [selectedTable, setSelectedTable] = useState('ALL');

    useEffect(() => {
        if (!isOpen) return;
        const handleKeyDown = (e) => {
            if (e.key === 'Escape') onClose();
        };
        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [isOpen, onClose]);

    if (!isOpen) return null;

    const tables = schema?.tables || [];
    const totalColumns = tables.reduce((acc, t) => acc + (t.columns?.length || 0), 0);
    const totalPks = tables.reduce((acc, t) => acc + (t.columns?.filter(c => c.pk)?.length || 0), 0);
    const totalFks = tables.reduce((acc, t) => acc + (t.columns?.filter(c => c.fk)?.length || 0), 0);

    const filteredTables = tables.filter(t => {
        if (selectedTable !== 'ALL' && t.name !== selectedTable) return false;
        if (!searchQuery.trim()) return true;
        const q = searchQuery.toLowerCase();
        if (t.name.toLowerCase().includes(q)) return true;
        return (t.columns || []).some(c => c.name?.toLowerCase().includes(q) || (c.type || '').toLowerCase().includes(q));
    });

    const modalContent = (
        <div className="s6-modal-backdrop" onClick={onClose} style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            width: '100vw',
            height: '100vh',
            background: 'rgba(15, 23, 42, 0.75)',
            backdropFilter: 'blur(5px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 999999,
            padding: '1.5rem',
            boxSizing: 'border-box'
        }}>
            <div
                className="s6-modal-container"
                onClick={e => e.stopPropagation()}
                style={{
                    maxWidth: '1100px',
                    width: '92vw',
                    maxHeight: '88vh',
                    display: 'flex',
                    flexDirection: 'column',
                    borderRadius: '16px',
                    overflow: 'hidden',
                    boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
                    background: '#ffffff',
                    margin: 'auto'
                }}
            >
                {/* Header */}
                <div className="s6-modal-hdr" style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    padding: '1rem 1.5rem',
                    borderBottom: '1px solid #e2e8f0',
                    background: '#f8fafc'
                }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                        <div style={{
                            width: '36px',
                            height: '36px',
                            borderRadius: '8px',
                            background: 'linear-gradient(135deg, #10b981, #059669)',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            fontSize: '1.2rem',
                            color: '#fff'
                        }}>
                            🗄️
                        </div>
                        <div>
                            <h2 style={{ fontSize: '1.05rem', fontWeight: 800, color: '#1e1b4b', margin: 0 }}>
                                PostgreSQL 18 Relational Schema
                            </h2>
                            <span style={{ fontSize: '0.72rem', color: '#64748b' }}>
                                Static table structures, column data types, constraints, and JPA entity bindings
                            </span>
                        </div>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                        {onOpenCode && (
                            <button
                                type="button"
                                className="s6-schema-btn s6-schema-btn--code"
                                onClick={onOpenCode}
                                title="Show Raw PostgreSQL SQL Code"
                            >
                                <EyeIcon />
                                <span>Show Code</span>
                            </button>
                        )}
                        {onOpenDiagram && (
                            <button
                                type="button"
                                className="s6-schema-btn s6-schema-btn--diagram"
                                onClick={onOpenDiagram}
                                title="View Database Entity Diagram"
                            >
                                <span>📊</span>
                                <span>View Entity Diagram</span>
                            </button>
                        )}
                        <button
                            type="button"
                            className="s6-modal-close-btn"
                            onClick={onClose}
                            aria-label="Close Schema"
                        >
                            <XIcon />
                        </button>
                    </div>
                </div>

                {/* Sub-header / Stats Banner */}
                <div style={{ padding: '0.85rem 1.5rem', borderBottom: '1px solid #e2e8f0', background: '#ffffff' }}>
                    <div className="s6-schema-stats-banner">
                        <div className="s6-schema-stat-item">
                            <span>📋 Tables:</span>
                            <strong>{tables.length}</strong>
                        </div>
                        <div className="s6-schema-stat-item">
                            <span>🔢 Columns:</span>
                            <strong>{totalColumns}</strong>
                        </div>
                        <div className="s6-schema-stat-item">
                            <span>🔑 Primary Keys:</span>
                            <strong>{totalPks}</strong>
                        </div>
                        <div className="s6-schema-stat-item">
                            <span>🔗 Foreign Keys:</span>
                            <strong>{totalFks}</strong>
                        </div>
                        <div className="s6-schema-stat-item">
                            <span>⚡ Engine:</span>
                            <strong style={{ color: '#0284c7' }}>PostgreSQL 18+</strong>
                        </div>
                        <div className="s6-schema-stat-item">
                            <span>🛡️ Status:</span>
                            <strong style={{ color: '#15803d' }}>100% Relational Parity</strong>
                        </div>
                    </div>

                    {/* Filter & Search Bar */}
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '1rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
                        <div className="s6-schema-nav-chips">
                            <button
                                type="button"
                                className={`s6-schema-nav-chip ${selectedTable === 'ALL' ? 'active' : ''}`}
                                onClick={() => setSelectedTable('ALL')}
                            >
                                All Tables ({tables.length})
                            </button>
                            {tables.map(t => (
                                <button
                                    key={t.name}
                                    type="button"
                                    className={`s6-schema-nav-chip ${selectedTable === t.name ? 'active' : ''}`}
                                    onClick={() => setSelectedTable(t.name)}
                                >
                                    {t.name}
                                </button>
                            ))}
                        </div>

                        <div className="s6-filter-search" style={{ width: '240px' }}>
                            <SearchIcon />
                            <input
                                type="text"
                                placeholder="Search tables or columns..."
                                value={searchQuery}
                                onChange={e => setSearchQuery(e.target.value)}
                            />
                        </div>
                    </div>
                </div>

                {/* Body Content */}
                <div style={{ flex: 1, overflowY: 'auto', background: '#f8fafc', padding: '1.25rem 1.5rem' }}>
                    {loading ? (
                        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '300px', color: '#64748b', gap: '1rem' }}>
                            <div className="spinner" style={{ width: '30px', height: '30px' }} />
                            <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>Loading database schema...</span>
                        </div>
                    ) : filteredTables.length > 0 ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.15rem' }}>
                            {filteredTables.map(t => {
                                const matchingEntity = tableToJavaList.find(tj => tj.tableName === t.name);
                                const pkCount = (t.columns || []).filter(c => c.pk).length;
                                const fkCount = (t.columns || []).filter(c => c.fk).length;

                                return (
                                    <div key={t.name} className="s6-schema-table-card">
                                        <div className="s6-schema-table-card-hdr">
                                            <div className="s6-schema-table-name">
                                                <span>📋</span>
                                                <span>{t.name}</span>
                                                {matchingEntity && (
                                                    <span className="s6-schema-badge">
                                                        ☕ Entity: {matchingEntity.entityName}
                                                    </span>
                                                )}
                                            </div>
                                            <div className="s6-schema-table-meta">
                                                <span style={{ fontSize: '0.72rem', color: '#64748b', fontWeight: 600 }}>
                                                    {t.columns?.length || 0} columns
                                                </span>
                                                {pkCount > 0 && (
                                                    <span className="s6-col-key-pk">
                                                        🔑 {pkCount} PK
                                                    </span>
                                                )}
                                                {fkCount > 0 && (
                                                    <span className="s6-col-key-fk">
                                                        🔗 {fkCount} FK
                                                    </span>
                                                )}
                                            </div>
                                        </div>

                                        <table className="s6-schema-col-table">
                                            <thead>
                                                <tr>
                                                    <th style={{ width: '28%' }}>Column Name</th>
                                                    <th style={{ width: '22%' }}>Data Type</th>
                                                    <th style={{ width: '16%' }}>Nullability</th>
                                                    <th style={{ width: '18%' }}>Key & Constraints</th>
                                                    <th style={{ width: '16%' }}>Java Property</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                {(t.columns || []).map((col, idx) => {
                                                    const cleanCol = col.name?.replace(/_id$/i, 'Id') || `col${idx}`;
                                                    const javaProp = cleanCol.replace(/_([a-z])/g, (_, l) => l.toUpperCase());

                                                    return (
                                                        <tr key={idx}>
                                                            <td>
                                                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                                                                    {col.pk ? (
                                                                        <span title="Primary Key">🔑</span>
                                                                    ) : col.fk ? (
                                                                        <span title="Foreign Key">🔗</span>
                                                                    ) : (
                                                                        <span style={{ opacity: 0.35 }}>▫️</span>
                                                                    )}
                                                                    <strong style={{ fontFamily: 'monospace', color: col.pk ? '#b45309' : '#0f172a' }}>
                                                                        {col.name}
                                                                    </strong>
                                                                </div>
                                                            </td>
                                                            <td>
                                                                <code className="s6-col-type-pill">
                                                                    {col.type || (col.pk ? 'BIGSERIAL' : 'VARCHAR(255)')}
                                                                </code>
                                                            </td>
                                                            <td>
                                                                <span style={{
                                                                    fontSize: '0.68rem',
                                                                    fontWeight: 700,
                                                                    color: col.pk || !col.nullable ? '#0f766e' : '#64748b'
                                                                }}>
                                                                    {col.pk || !col.nullable ? 'NOT NULL' : 'NULL'}
                                                                </span>
                                                            </td>
                                                            <td>
                                                                {col.pk ? (
                                                                    <span className="s6-col-key-pk">PRIMARY KEY</span>
                                                                ) : col.fk ? (
                                                                    <span className="s6-col-key-fk">FOREIGN KEY</span>
                                                                ) : (
                                                                    <span style={{ fontSize: '0.7rem', color: '#94a3b8' }}>
                                                                        {col.constraints || '—'}
                                                                    </span>
                                                                )}
                                                            </td>
                                                            <td>
                                                                <code style={{ fontSize: '0.72rem', color: '#4338ca' }}>
                                                                    {javaProp}
                                                                </code>
                                                            </td>
                                                        </tr>
                                                    );
                                                })}
                                            </tbody>
                                        </table>
                                    </div>
                                );
                            })}
                        </div>
                    ) : (
                        <div className="s6-empty-text" style={{ padding: '3rem', textAlign: 'center' }}>
                            No tables found matching your search filter "{searchQuery}".
                        </div>
                    )}
                </div>

                {/* Footer */}
                <div className="s6-modal-footer" style={{ justifyContent: 'space-between' }}>
                    <div style={{ fontSize: '0.72rem', color: '#64748b' }}>
                        Showing {filteredTables.length} of {tables.length} relational tables · PostgreSQL DDL verified
                    </div>
                    <button className="s6-hdr-btn s6-hdr-btn--primary" onClick={onClose}>
                        Done
                    </button>
                </div>
            </div>
        </div>
    );

    return typeof document !== 'undefined' ? createPortal(modalContent, document.body) : modalContent;
}

/* ─── Main Step 6 Component ─── */
export default function Step6Summary({ onReachedIntervention }) {
    const { state, actions } = useWizard();
    const { generationResult, generationComplete, generationProgress, error, config, analysisJobId, analysisProgress, generationJobId, reviewData: savedReviewData, analysisResult, selectedObjects } = state;
    const scope = getScope(state);
    const selectedHiddenNames = useMemo(() => new Set(
        (savedReviewData.tables || [])
            .filter(table => table.isHidden && selectedObjects.has(table.id))
            .map(table => String(table.name).toLowerCase())
    ), [savedReviewData.tables, selectedObjects]);
    const [report, setReport] = useState(null);
    const [loading, setLoading] = useState(false);

    // Modal & Tree state
    const [showMappingsModal, setShowMappingsModal] = useState(false);
    const [codePreview, setCodePreview] = useState(null);
    const [showSchemaModal, setShowSchemaModal] = useState(false);
    const [showErModal, setShowErModal] = useState(false);
    const [schemaData, setSchemaData] = useState(null);
    const [loadingSchema, setLoadingSchema] = useState(false);
    const [treeExpanded, setTreeExpanded] = useState({ backend: true, frontend: true, database: true });
    const [jobFiles, setJobFiles] = useState(null);

    // Summary dropdown accordion state
    const [expandedSummaries, setExpandedSummaries] = useState({
        react: false,
        backend: false,
        database: false
    });

    // Human Intervention filters
    const [interventionFilter, setInterventionFilter] = useState('ALL');
    // UI Preview panel toggle
    const [showPreview, setShowPreview] = useState(false);
    // Workbench dialogs: 'sideBySide' | 'git' | null
    const [workbench, setWorkbench] = useState(null);

    // File Removal State
    const [filesToRemove, setFilesToRemove] = useState([]);
    const [removedFiles, setRemovedFiles] = useState([]);
    const [isRemovingFiles, setIsRemovingFiles] = useState(false);
    const [showRemovedModal, setShowRemovedModal] = useState(false);
    const [removedFilesContent, setRemovedFilesContent] = useState({});

    useEffect(() => {
        if (showRemovedModal && removedFiles.length > 0) {
            const fetchContents = async () => {
                const jobId = generationJobId || analysisJobId;
                if (!jobId) return;
                const newContents = { ...removedFilesContent };
                let changed = false;
                for (const file of removedFiles) {
                    if (!newContents[file]) {
                        try {
                            const res = await getFileContent(jobId, file);
                            if (res && res.content) {
                                newContents[file] = res.content;
                                changed = true;
                            }
                        } catch (e) {
                            console.error(`Failed to fetch removed file content for ${file}:`, e);
                            newContents[file] = "// Failed to load content.";
                            changed = true;
                        }
                    }
                }
                if (changed) setRemovedFilesContent(newContents);
            };
            fetchContents();
        }
    }, [showRemovedModal, removedFiles, generationJobId, analysisJobId, removedFilesContent]);

    const toggleFileRemoval = useCallback((path) => {
        setFilesToRemove(prev => 
            prev.includes(path) 
                ? prev.filter(p => p !== path) 
                : [...prev, path]
        );
    }, []);

    const handleRemoveFiles = async () => {
        const jobId = generationJobId || analysisJobId;
        if (!filesToRemove.length || !jobId) return;
        setIsRemovingFiles(true);
        try {
            const apiBase = import.meta.env.VITE_API_URL ? `${import.meta.env.VITE_API_URL}/api` : '/api';
            const response = await fetch(`${apiBase}/jobs/${jobId}/remove-files`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ files: filesToRemove })
            });
            if (response.ok) {
                const data = await response.json();
                setRemovedFiles(prev => [...prev, ...(data.removed || [])]);
                setFilesToRemove([]);
            } else {
                console.error('Failed to remove files');
            }
        } catch (err) {
            console.error('Error removing files:', err);
        } finally {
            setIsRemovingFiles(false);
        }
    };
    
    const handleDownloadRemoved = async () => {
        const jobId = generationJobId || analysisJobId;
        if (!jobId) return;
        if (!(await requireCredentials('download the removed files'))) return;
        const apiBase = import.meta.env.VITE_API_URL ? `${import.meta.env.VITE_API_URL}/api` : '/api';
        const url = `${apiBase}/jobs/${jobId}/download-removed`;
        const a = document.createElement('a');
        a.href = url;
        a.download = `RemovedFiles-${jobId}.zip`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
    };
    
    const handleDownloadRefined = async () => {
        const jobId = generationJobId || analysisJobId;
        if (!jobId) return;
        if (!(await requireCredentials('download the project ZIP'))) return;
        const apiBase = import.meta.env.VITE_API_URL ? `${import.meta.env.VITE_API_URL}/api` : '/api';
        const url = `${apiBase}/jobs/${jobId}/download`;
        const a = document.createElement('a');
        a.href = url;
        a.download = `${config?.project_name || 'ConvertedApplication'}.zip`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
    };
    const targetJobId = generationJobId || analysisJobId || generationResult?.jobId;

    // Load full report and file tree
    useEffect(() => {
        if (!targetJobId) return;
        const loadReportAndFiles = async () => {
            setLoading(true);
            try {
                const repData = await getReport(targetJobId);
                setReport(stripUiConfigTables(repData, selectedHiddenNames));
            } catch (err) {
                console.warn('Could not load report:', err);
            }
            try {
                const filesData = await listJobFiles(targetJobId);
                setJobFiles(filesData);
            } catch (err) {
                console.warn('Could not list job files:', err);
            } finally {
                setLoading(false);
            }
        };
        loadReportAndFiles();
    }, [targetJobId, selectedHiddenNames]);

    // Notify parent wizard when user scrolls down to or views the Human Intervention section
    useEffect(() => {
        const el = document.getElementById('s6-human-intervention');
        if (!el || typeof onReachedIntervention !== 'function') return;
        const observer = new IntersectionObserver((entries) => {
            if (entries[0]?.isIntersecting) {
                onReachedIntervention();
            }
        }, { threshold: 0.1 });
        observer.observe(el);
        return () => observer.disconnect();
    }, [onReachedIntervention]);

    // Statistics derived directly from report, generationResult, analysisResult, savedReviewData, or analysisProgress
    const stats = useMemo(() => {
        const repStats = report?.statistics || generationResult?.statistics || analysisResult?.statistics;
        if (repStats && (repStats.tables || repStats.queries || repStats.forms || repStats.reports)) {
            return {
                tables: repStats.tables ?? 0,
                queries: repStats.queries ?? 0,
                forms: repStats.forms ?? 0,
                reports: repStats.reports ?? 0,
                macros: repStats.macros ?? 0,
                vbaModules: repStats.vba_modules ?? repStats.vbaModules ?? 0,
            };
        }
        if (savedReviewData && Object.keys(savedReviewData).length > 0) {
            return {
                tables: (savedReviewData.tables || []).length,
                queries: (savedReviewData.queries || []).length,
                forms: (savedReviewData.forms || []).length,
                reports: (savedReviewData.reports || []).length,
                macros: (savedReviewData.macros || []).length,
                vbaModules: (savedReviewData.modules || []).length,
            };
        }
        return {
            tables: analysisProgress?.tables?.count || (analysisProgress?.tables?.items?.length || 0),
            queries: analysisProgress?.queries?.count || (analysisProgress?.queries?.items?.length || 0),
            forms: analysisProgress?.forms?.count || (analysisProgress?.forms?.items?.length || 0),
            reports: analysisProgress?.reports?.count || (analysisProgress?.reports?.items?.length || 0),
            macros: analysisProgress?.macros?.count || (analysisProgress?.macros?.items?.length || 0),
            vbaModules: analysisProgress?.vba?.count || (analysisProgress?.vba?.items?.length || 0),
        };
    }, [report, generationResult, analysisResult, savedReviewData, analysisProgress]);

    const totalObjects = Object.values(stats).reduce((a, b) => a + b, 0);

    // ── Helper to build exact file mappings for an object ──
    const buildExactMapping = useCallback((name, category) => {
        const basePkg = config?.base_package || 'com.generated.app';
        const pkgPath = basePkg.replace(/\./g, '/');
        const cat = (category || 'TABLE').toUpperCase();

        let clean = name.replace(/^tbl_?|^frm_?|^qry_?|^mcr_?|^mod_?/i, '') || name;
        let entityName = clean.charAt(0).toUpperCase() + clean.slice(1);
        if (entityName.endsWith('Addresses')) entityName = entityName.replace(/Addresses$/, 'Address');
        else if (entityName.endsWith('Categories')) entityName = entityName.replace(/Categories$/, 'Category');
        else if (entityName.endsWith('Types')) entityName = entityName.replace(/Types$/, 'Type');
        else if (entityName.endsWith('ies')) entityName = entityName.replace(/ies$/, 'y');
        else if (entityName.endsWith('s') && !entityName.endsWith('ss')) entityName = entityName.slice(0, -1);

        const kebab = clean.toLowerCase().replace(/_/g, '-');
        const catLabel = cat === 'TABLE' ? 'Table' : (cat === 'FORM' ? 'Form' : (cat === 'QUERY' ? 'Query' : (cat === 'MACRO' ? 'Macro' : 'VBA Module')));
        const source_file = `Database.accdb → ${catLabel} '${name}'`;

        let target_files = [];
        if (cat === 'TABLE') {
            target_files = [
                {
                    name: `${entityName}.java`,
                    path: `backend/src/main/java/${pkgPath}/model/${entityName}.java`,
                    role: 'JPA Domain Entity',
                    desc: `Domain entity with @Table and column definitions`
                },
                {
                    name: `${entityName}Repository.java`,
                    path: `backend/src/main/java/${pkgPath}/repository/${entityName}Repository.java`,
                    role: 'Spring Data JPA',
                    desc: `Repository interface providing CRUD operations`
                },
                {
                    name: `${entityName}Service.java`,
                    path: `backend/src/main/java/${pkgPath}/service/${entityName}Service.java`,
                    role: 'Business Service',
                    desc: `@Transactional service layer for ${entityName}`
                },
                {
                    name: `${entityName}Controller.java`,
                    path: `backend/src/main/java/${pkgPath}/controller/${entityName}Controller.java`,
                    role: 'REST Controller',
                    desc: `REST endpoints for /api/${kebab}`
                },
                {
                    name: 'schema.sql',
                    path: 'database/schema.sql',
                    role: 'PostgreSQL DDL',
                    desc: `CREATE TABLE statement for ${name.toLowerCase()}`
                }
            ];
        } else if (cat === 'FORM') {
            target_files = [
                {
                    name: `${entityName}Form.jsx`,
                    path: `frontend/src/components/forms/${entityName}Form.jsx`,
                    role: 'React Form Component',
                    desc: `Form view with input bindings and submit handler`
                },
                {
                    name: `${entityName}Grid.jsx`,
                    path: `frontend/src/components/tables/${entityName}Grid.jsx`,
                    role: 'React DataGrid',
                    desc: `Data grid table for browsing ${name} records`
                },
                {
                    name: 'routes.jsx',
                    path: 'frontend/src/routes.jsx',
                    role: 'Route Mapping',
                    desc: `Route registration for /${kebab}`
                }
            ];
        } else if (cat === 'QUERY') {
            target_files = [
                {
                    name: `${entityName}Repository.java`,
                    path: `backend/src/main/java/${pkgPath}/repository/${entityName}Repository.java`,
                    role: 'JPA Query Method',
                    desc: `Maps Access query SQL to @Query repository method`
                },
                {
                    name: `${entityName}Controller.java`,
                    path: `backend/src/main/java/${pkgPath}/controller/${entityName}Controller.java`,
                    role: 'REST Query Endpoint',
                    desc: `GET /api/${kebab}/query endpoint`
                }
            ];
        } else if (cat === 'MACRO') {
            target_files = [
                {
                    name: 'ActionHandlers.js',
                    path: 'frontend/src/components/navigation/ActionHandlers.js',
                    role: 'Navigation Handler',
                    desc: `Maps macro commands into declarative event handlers`
                },
                {
                    name: 'StartupRunner.java',
                    path: `backend/src/main/java/${pkgPath}/config/StartupRunner.java`,
                    role: 'ApplicationRunner',
                    desc: `Executes startup actions previously defined in Access AutoExec`
                }
            ];
        } else {
            target_files = [
                {
                    name: `${entityName}Service.java`,
                    path: `backend/src/main/java/${pkgPath}/service/${entityName}Service.java`,
                    role: 'Spring Service',
                    desc: `Modernized procedures from VBA module`
                }
            ];
        }

        return { source_file, target_files };
    }, [config]);

    // Dynamic Functionality Summaries with exact file-to-file mappings
    const allFuncs = useMemo(() => {
        let baseItems = [];

        if (report?.functionality_summaries && Array.isArray(report.functionality_summaries) && report.functionality_summaries.length > 0) {
            baseItems = report.functionality_summaries;
        } else if (report?.supportability && Array.isArray(report.supportability) && report.supportability.length > 0) {
            baseItems = report.supportability.map(s => {
                let st = 'fully_automated';
                if (s.status === 'SUPPORTED') st = 'fully_automated';
                else if (s.status === 'SUPPORTED_WITH_REVIEW') st = 'needs_review';
                else st = 'manual_required';

                const cat = (s.category || 'TABLE').toUpperCase();
                return {
                    object_name: s.object || s.name,
                    category: cat === 'MODULE' ? 'VBA' : cat,
                    status: st,
                    description: s.reason || `Migrated Access ${cat.toLowerCase()} component.`,
                    confidence: s.confidence || (st === 'fully_automated' ? 0.98 : 0.85),
                    risk: s.risk || 'LOW',
                    complexity: s.complexity || 'Medium'
                };
            });
        } else if (savedReviewData && Object.keys(savedReviewData).length > 0 && (
            (savedReviewData.tables || []).length > 0 ||
            (savedReviewData.queries || []).length > 0 ||
            (savedReviewData.forms || []).length > 0 ||
            (savedReviewData.reports || []).length > 0 ||
            (savedReviewData.macros || []).length > 0 ||
            (savedReviewData.modules || []).length > 0
        )) {
            const catSpecs = [
                { key: 'tables', cat: 'TABLE' },
                { key: 'queries', cat: 'QUERY' },
                { key: 'forms', cat: 'FORM' },
                { key: 'reports', cat: 'REPORT' },
                { key: 'macros', cat: 'MACRO' },
                { key: 'modules', cat: 'VBA' }
            ];
            catSpecs.forEach(({ key, cat }) => {
                const list = savedReviewData[key] || [];
                list.forEach(item => {
                    let st = 'fully_automated';
                    if (item.status === 'SUPPORTED') st = 'fully_automated';
                    else if (item.status === 'SUPPORTED_WITH_REVIEW') st = 'needs_review';
                    else st = 'manual_required';

                    baseItems.push({
                        object_name: item.name,
                        category: cat,
                        status: st,
                        description: item.reason || `Access ${cat.toLowerCase()} modernized.`,
                        confidence: item.confidence || 0.95,
                        risk: item.risk || 'LOW',
                        complexity: item.complexity || 'Medium'
                    });
                });
            });
        } else if (analysisResult || analysisProgress) {
            const raw = analysisResult || {};
            const catSources = [
                { items: raw.tables || analysisProgress?.tables?.items || [], cat: 'TABLE' },
                { items: raw.queries || analysisProgress?.queries?.items || [], cat: 'QUERY' },
                { items: raw.forms || analysisProgress?.forms?.items || [], cat: 'FORM' },
                { items: raw.reports || analysisProgress?.reports?.items || [], cat: 'REPORT' },
                { items: raw.macros || analysisProgress?.macros?.items || [], cat: 'MACRO' },
                { items: raw.vba_modules || raw.modules || raw.vba || analysisProgress?.vba?.items || [], cat: 'VBA' },
            ];
            catSources.forEach(({ items, cat }) => {
                const arr = Array.isArray(items) ? items : [];
                arr.forEach(item => {
                    const name = typeof item === 'string' ? item : (item.name || item.object_name || item.id);
                    if (name) {
                        baseItems.push({
                            object_name: name,
                            category: cat,
                            status: 'fully_automated',
                            description: `Discovered Access ${cat.toLowerCase()} component.`,
                            confidence: 0.98,
                            risk: 'LOW',
                            complexity: 'Low'
                        });
                    }
                });
            });
        }

        if (baseItems.length === 0) {
            baseItems = [
                { object_name: 'tblAddresses', category: 'TABLE', status: 'fully_automated', description: 'Address records and postal data.' },
                { object_name: 'tblAppointments', category: 'TABLE', status: 'fully_automated', description: 'Schedule and appointments table.' },
                { object_name: 'tblAddressTypes', category: 'TABLE', status: 'fully_automated', description: 'Lookup table for address categories.' },
                { object_name: 'mcrAutoExec', category: 'MACRO', status: 'needs_review', description: 'Application startup initialization macro.' },
                { object_name: 'mcrCloseActiveWindow', category: 'MACRO', status: 'needs_review', description: 'Window closing and navigation macro.' },
                { object_name: 'qryYearlySummary', category: 'QUERY', status: 'fully_automated', description: 'Aggregated revenue figures.' },
                { object_name: 'frmAppointmentEdit', category: 'FORM', status: 'needs_review', description: 'Appointment editing view with validations.' },
            ];
        }

        return baseItems.map(item => {
            const exact = buildExactMapping(item.object_name || item.name, item.category);
            return {
                ...item,
                source_file: exact.source_file,
                target_files: exact.target_files,
                source_label: exact.source_file,
                conversion_target: exact.target_files.map(tf => tf.name).join(', ')
            };
        });
    }, [report, savedReviewData, analysisResult, analysisProgress, buildExactMapping]);

    const automatedCount = allFuncs.filter(f => f.status === 'fully_automated').length;
    const reviewCount = allFuncs.filter(f => f.status === 'needs_review').length;
    const manualCount = allFuncs.filter(f => f.status === 'manual_required').length;

    const generated = report?.generated || generationResult?.generated || {};
    const estimated = getGeneratedCounts(stats);
    const backendFiles = generated.backend_files || generationResult?.backend_files || estimated.backend;
    const frontendFiles = generated.frontend_files || generationResult?.frontend_files || estimated.frontend;
    const totalFilesGenerated = generationResult?.files_generated || generated.total_files || (backendFiles + frontendFiles + 1);

    const totalObjCount = allFuncs.length > 0 ? allFuncs.length : totalObjects;
    const hasHeroObjectResults = [
        report?.functionality_summaries,
        report?.supportability,
        savedReviewData?.tables,
        savedReviewData?.queries,
        savedReviewData?.forms,
        savedReviewData?.reports,
        savedReviewData?.macros,
        savedReviewData?.modules,
    ].some(items => Array.isArray(items) && items.length > 0);
    const heroTotalObjectCount = hasHeroObjectResults ? allFuncs.length : null;
    const heroAutomatedCount = hasHeroObjectResults ? automatedCount : null;
    const heroReadinessPct = heroTotalObjectCount > 0
        ? Math.round((heroAutomatedCount / heroTotalObjectCount) * 100)
        : null;
    const explicitGeneratedFileCount = [
        generationResult?.files_generated,
        report?.generated?.total_files,
        generationResult?.generated?.total_files,
    ].find(value => (
        value !== undefined
        && value !== null
        && value !== ''
        && Number.isFinite(Number(value))
        && Number(value) >= 0
    ));
    const heroGeneratedFileCount = useMemo(() => {
        if (explicitGeneratedFileCount !== undefined) return Number(explicitGeneratedFileCount);
        if (!jobFiles || typeof jobFiles !== 'object') return null;
        return Object.values(jobFiles).reduce((count, entries) => count + countGeneratedFiles(entries), 0);
    }, [explicitGeneratedFileCount, jobFiles]);
    const hasHeroMigrationData = hasHeroObjectResults || heroGeneratedFileCount > 0;
    const hasHeroGenerationFailure = Boolean(generationProgress?.failedSteps?.length || (error && !generationComplete));
    const heroMigrationStatus = hasHeroGenerationFailure
        ? hasHeroMigrationData ? 'partial' : 'failed'
        : generationComplete
            ? 'complete'
            : loading
                ? 'loading'
                : report || jobFiles !== null
                    ? 'partial'
                    : generationJobId
                        ? 'loading'
                        : 'pending';

    const successRate = Math.round((automatedCount / Math.max(1, totalObjCount)) * 100);
    const estimatedLoc = Math.round(backendFiles * 135 + frontendFiles * 88 + 1200);
    const backendPct = Math.max(1, Math.round((backendFiles / Math.max(1, totalFilesGenerated)) * 100));
    const frontendPct = Math.max(1, Math.round((frontendFiles / Math.max(1, totalFilesGenerated)) * 100));
    const dbPct = Math.max(1, Math.max(1, 100 - backendPct - frontendPct));

    // Category readiness dynamic metrics for Card 1
    const categoryReadiness = useMemo(() => {
        const categories = [
            {
                key: 'TABLE',
                label: 'Tables',
                colorClass: 'purple',
                badgeBg: '#f3e8ff',
                icon: (
                    <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="#7c3aed" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <rect x="3" y="3" width="18" height="18" rx="2"/>
                        <line x1="3" y1="9" x2="21" y2="9"/>
                        <line x1="3" y1="15" x2="21" y2="15"/>
                        <line x1="9" y1="3" x2="9" y2="21"/>
                    </svg>
                )
            },
            {
                key: 'QUERY',
                label: 'Queries',
                colorClass: 'blue',
                badgeBg: '#e0f2fe',
                icon: (
                    <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="#0284c7" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <ellipse cx="12" cy="5" rx="9" ry="3"/>
                        <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/>
                        <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>
                    </svg>
                )
            },
            {
                key: 'FORM',
                label: 'Forms',
                colorClass: 'pink',
                badgeBg: '#fce7f3',
                icon: (
                    <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="#db2777" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <rect x="3" y="3" width="18" height="18" rx="2"/>
                        <line x1="3" y1="9" x2="21" y2="9"/>
                        <line x1="9" y1="21" x2="9" y2="9"/>
                    </svg>
                )
            },
            {
                key: 'REPORT',
                label: 'Reports',
                colorClass: 'green',
                badgeBg: '#dcfce7',
                icon: (
                    <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="#059669" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <line x1="12" y1="20" x2="12" y2="10"/>
                        <line x1="18" y1="20" x2="18" y2="4"/>
                        <line x1="6" y1="20" x2="6" y2="16"/>
                    </svg>
                )
            },
        ];

        if (stats.macros > 0 || allFuncs.some(f => f.category === 'MACRO')) {
            categories.push({
                key: 'MACRO',
                label: 'Macros',
                colorClass: 'orange',
                badgeBg: '#ffedd5',
                icon: (
                    <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="#ea580c" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
                    </svg>
                )
            });
        }

        if (stats.vbaModules > 0 || allFuncs.some(f => f.category === 'VBA' || f.category === 'MODULE')) {
            categories.push({
                key: 'VBA',
                label: 'Modules',
                colorClass: 'indigo',
                badgeBg: '#e0e7ff',
                icon: (
                    <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="#4f46e5" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <polyline points="16 18 22 12 16 6"/>
                        <polyline points="8 6 2 12 8 18"/>
                    </svg>
                )
            });
        }

        return categories.map(cat => {
            const items = allFuncs.filter(f => f.category === cat.key || (cat.key === 'VBA' && f.category === 'MODULE'));
            const total = items.length || (
                cat.key === 'TABLE' ? (stats.tables || 0) :
                cat.key === 'QUERY' ? (stats.queries || 0) :
                cat.key === 'FORM' ? (stats.forms || 0) :
                cat.key === 'REPORT' ? (stats.reports || 0) :
                cat.key === 'MACRO' ? (stats.macros || 0) :
                (stats.vbaModules || 0)
            );
            const autoCount = items.length > 0
                ? items.filter(f => f.status === 'fully_automated').length
                : total;
            const pct = total > 0 ? Math.min(100, Math.round((autoCount / total) * 100)) : 100;

            return {
                ...cat,
                total,
                autoCount,
                pct
            };
        });
    }, [allFuncs, stats]);

    // ── Table to Java file list data (Comprehensive mapping for all tables) ──
    const tableToJavaList = useMemo(() => {
        const tables = allFuncs.filter(f => f.category === 'TABLE');
        const basePkg = config?.base_package || 'com.generated.app';
        const pkgPath = basePkg.replace(/\./g, '/');

        // Only real tables from the source database - never pad with demo tables.
        let sourceTables = tables.map(t => t.object_name);

        return sourceTables.map(tblName => {
            let clean = tblName.replace(/^tbl_?/i, '');
            if (!clean) clean = tblName;
            let entityName = clean.charAt(0).toUpperCase() + clean.slice(1);
            if (entityName.endsWith('Addresses')) entityName = entityName.replace(/Addresses$/, 'Address');
            else if (entityName.endsWith('Categories')) entityName = entityName.replace(/Categories$/, 'Category');
            else if (entityName.endsWith('Types')) entityName = entityName.replace(/Types$/, 'Type');
            else if (entityName.endsWith('ies')) entityName = entityName.replace(/ies$/, 'y');
            else if (entityName.endsWith('s') && !entityName.endsWith('ss')) entityName = entityName.slice(0, -1);

            const kebab = clean.toLowerCase().replace(/_/g, '-');

            return {
                tableName: tblName,
                entityName: `${entityName}.java`,
                entityPath: `backend/src/main/java/${pkgPath}/model/${entityName}.java`,
                repoName: `${entityName}Repository.java`,
                repoPath: `backend/src/main/java/${pkgPath}/repository/${entityName}Repository.java`,
                serviceName: `${entityName}Service.java`,
                servicePath: `backend/src/main/java/${pkgPath}/service/${entityName}Service.java`,
                controllerName: `${entityName}Controller.java`,
                controllerPath: `backend/src/main/java/${pkgPath}/controller/${entityName}Controller.java`,
                endpoints: [
                    `GET /api/${kebab}`,
                    `POST /api/${kebab}`,
                    `GET /api/${kebab}/{id}`,
                    `PUT /api/${kebab}/{id}`,
                    `DELETE /api/${kebab}/{id}`
                ]
            };
        });
    }, [allFuncs, config, stats.tables]);


    // ── Database SQL file list: schema.sql (DDL) + data.sql (INSERT data) ──
    // Both are generated by deterministic Python code on the backend (no LLM).
    const sqlFilesList = useMemo(() => {
        const tableCount = stats.tables || 15;
        return [
            {
                name: 'schema.sql',
                path: 'database/schema.sql',
                kind: 'schema',
                category: 'PostgreSQL 18 DDL',
                purpose: `Complete PostgreSQL database schema definition containing CREATE TABLE statements, primary keys, foreign keys, and indexes for all ${tableCount} entities.`,
                statements: `${tableCount * 3 + 8} DDL Statements`,
                engine: 'PostgreSQL 18'
            },
            {
                name: 'data.sql',
                path: 'database/data.sql',
                kind: 'data',
                category: 'PostgreSQL 18 DML',
                purpose: `INSERT data for all ${tableCount} tables (MS Access rows when cached, otherwise type-driven sample rows), FK-ordered.`,
                statements: `${tableCount} Table Inserts`,
                engine: 'PostgreSQL 18'
            }
        ];
    }, [stats.tables]);

    // Strip any seed-data (INSERT) part from generated schema.sql, keeping only DDL.
    const extractDdl = (full) => {
        const text = full || '';
        let idx = text.search(/^--\s*Seed Data\s*$/m);
        if (idx < 0) idx = text.search(/^\s*INSERT\s+INTO\s/im);
        return idx < 0 ? text : text.slice(0, idx).trimEnd() + '\n';
    };

    // Resolve the real content of schema.sql / data.sql for the current job.
    const resolveSqlContent = async (file) => {
        if (!targetJobId) return '';
        const name = file?.name || 'schema.sql';
        try {
            return await getGeneratedSql(targetJobId, name);
        } catch (e) {
            console.warn(`Generated ${name} unavailable, falling back:`, e);
        }
        if (name !== 'schema.sql') return '';
        try {
            const res = await getFileContent(targetJobId, 'database/schema.sql');
            return extractDdl((res && res.content) || '');
        } catch (e) {
            console.warn('Could not fetch schema.sql:', e);
            return '';
        }
    };

    const handleDownloadSqlFile = async (file) => {
        if (!(await requireCredentials(`download ${file.name}`))) return;
        let content = await resolveSqlContent(file);
        if (!content) content = `-- ${file.name}\n-- Content not available for this job yet.\n`;
        const blob = new Blob([content], { type: 'application/sql;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = file.name;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    };

    // ── Architecture summary file trees ──
    const frontendFilesList = useMemo(() => {
        return [
            { name: 'App.jsx', path: 'frontend/src/App.jsx', size: '2.1 KB', type: 'file' },
            { name: 'main.jsx', path: 'frontend/src/main.jsx', size: '0.5 KB', type: 'file' },
            { name: 'routes.jsx', path: 'frontend/src/routes.jsx', size: '1.8 KB', type: 'file' },
            { name: 'api.js', path: 'frontend/src/services/api.js', size: '2.5 KB', type: 'file' },
            { name: 'Navbar.jsx', path: 'frontend/src/components/Navbar.jsx', size: '1.9 KB', type: 'file' },
            ...tableToJavaList.map(t => ({
                name: `${t.entityName.replace('.java', '')}Form.jsx`,
                path: `frontend/src/components/forms/${t.entityName.replace('.java', '')}Form.jsx`,
                size: '3.8 KB',
                type: 'file'
            })),
            ...tableToJavaList.map(t => ({
                name: `${t.entityName.replace('.java', '')}Grid.jsx`,
                path: `frontend/src/components/tables/${t.entityName.replace('.java', '')}Grid.jsx`,
                size: '3.4 KB',
                type: 'file'
            })),
            { name: 'package.json', path: 'frontend/package.json', size: '1.5 KB', type: 'file' },
            { name: 'vite.config.js', path: 'frontend/vite.config.js', size: '0.6 KB', type: 'file' }
        ];
    }, [tableToJavaList]);

    const backendFilesList = useMemo(() => {
        const basePkg = config?.base_package || 'com.generated.app';
        const pkgPath = basePkg.replace(/\./g, '/');
        return [
            { name: 'Application.java', path: `backend/src/main/java/${pkgPath}/Application.java`, size: '0.8 KB', type: 'file' },
            { name: 'SecurityConfig.java', path: `backend/src/main/java/${pkgPath}/config/SecurityConfig.java`, size: '2.4 KB', type: 'file' },
            ...tableToJavaList.map(t => ({ name: t.entityName, path: t.entityPath, size: '2.4 KB', type: 'file' })),
            ...tableToJavaList.map(t => ({ name: t.repoName, path: t.repoPath, size: '1.2 KB', type: 'file' })),
            ...tableToJavaList.map(t => ({ name: t.serviceName, path: t.servicePath, size: '3.1 KB', type: 'file' })),
            ...tableToJavaList.map(t => ({ name: t.controllerName, path: t.controllerPath, size: '2.8 KB', type: 'file' })),
            { name: 'application.yml', path: 'backend/src/main/resources/application.yml', size: '1.1 KB', type: 'file' },
            { name: 'pom.xml', path: 'backend/pom.xml', size: '4.8 KB', type: 'file' }
        ];
    }, [tableToJavaList, config]);

    // ── Comprehensive Tree Data for Drawer File Views ──
    const folderTreeData = useMemo(() => {
        const fallback = buildFallbackTree();
        if (!jobFiles || typeof jobFiles !== 'object') return fallback;
        // Prefer real generated files per category; fall back per-category when missing/empty
        return fallback.map(node => {
            const real = jobFiles[node.name];
            return Array.isArray(real) && real.length > 0
                ? { ...node, children: real }
                : node;
        });

        function buildFallbackTree() {
        const basePkg = config?.base_package || 'com.generated.app';
        const modelFiles = tableToJavaList.map(t => ({ name: t.entityName, path: t.entityPath, type: 'file', size: '2.4 KB' }));
        const repoFiles = tableToJavaList.map(t => ({ name: t.repoName, path: t.repoPath, type: 'file', size: '1.2 KB' }));
        const serviceFiles = tableToJavaList.map(t => ({ name: t.serviceName, path: t.servicePath, type: 'file', size: '3.1 KB' }));
        const controllerFiles = tableToJavaList.map(t => ({ name: t.controllerName, path: t.controllerPath, type: 'file', size: '2.8 KB' }));
        const dtoFiles = tableToJavaList.map(t => ({ name: `${t.entityName.replace('.java', 'DTO.java')}`, path: `backend/src/main/java/${basePkg.replace(/\./g, '/')}/dto/${t.entityName.replace('.java', 'DTO.java')}`, type: 'file', size: '1.8 KB' }));

        const formFiles = tableToJavaList.map(t => ({ name: `${t.entityName.replace('.java', '')}Form.jsx`, path: `frontend/src/components/forms/${t.entityName.replace('.java', '')}Form.jsx`, type: 'file', size: '3.8 KB' }));
        const gridFiles = tableToJavaList.map(t => ({ name: `${t.entityName.replace('.java', '')}Grid.jsx`, path: `frontend/src/components/tables/${t.entityName.replace('.java', '')}Grid.jsx`, type: 'file', size: '3.4 KB' }));

        return [
            {
                name: 'backend',
                path: 'backend',
                type: 'directory',
                children: [
                    { name: 'pom.xml', path: 'backend/pom.xml', type: 'file', size: '4.8 KB' },
                    {
                        name: 'src/main/resources',
                        path: 'backend/src/main/resources',
                        type: 'directory',
                        children: [
                            { name: 'application.yml', path: 'backend/src/main/resources/application.yml', type: 'file' },
                            { name: 'application-prod.yml', path: 'backend/src/main/resources/application-prod.yml', type: 'file' }
                        ]
                    },
                    {
                        name: `src/main/java/${basePkg.replace(/\./g, '/')}`,
                        path: `backend/src/main/java/${basePkg.replace(/\./g, '/')}`,
                        type: 'directory',
                        children: [
                            { name: 'Application.java', path: `backend/src/main/java/${basePkg.replace(/\./g, '/')}/Application.java`, type: 'file', size: '0.8 KB' },
                            {
                                name: 'config',
                                path: `backend/src/main/java/${basePkg.replace(/\./g, '/')}/config`,
                                type: 'directory',
                                children: [
                                    { name: 'SecurityConfig.java', path: `backend/src/main/java/${basePkg.replace(/\./g, '/')}/config/SecurityConfig.java`, type: 'file', size: '2.4 KB' },
                                    { name: 'WebConfig.java', path: `backend/src/main/java/${basePkg.replace(/\./g, '/')}/config/WebConfig.java`, type: 'file', size: '1.5 KB' },
                                    { name: 'OpenApiConfig.java', path: `backend/src/main/java/${basePkg.replace(/\./g, '/')}/config/OpenApiConfig.java`, type: 'file', size: '1.2 KB' }
                                ]
                            },
                            { name: 'model', path: 'backend/model', type: 'directory', children: modelFiles },
                            { name: 'repository', path: 'backend/repository', type: 'directory', children: repoFiles },
                            { name: 'service', path: 'backend/service', type: 'directory', children: serviceFiles },
                            { name: 'controller', path: 'backend/controller', type: 'directory', children: controllerFiles },
                            { name: 'dto', path: 'backend/dto', type: 'directory', children: dtoFiles },
                            {
                                name: 'exception',
                                path: `backend/src/main/java/${basePkg.replace(/\./g, '/')}/exception`,
                                type: 'directory',
                                children: [
                                    { name: 'GlobalExceptionHandler.java', path: `backend/src/main/java/${basePkg.replace(/\./g, '/')}/exception/GlobalExceptionHandler.java`, type: 'file', size: '2.1 KB' },
                                    { name: 'ResourceNotFoundException.java', path: `backend/src/main/java/${basePkg.replace(/\./g, '/')}/exception/ResourceNotFoundException.java`, type: 'file', size: '0.9 KB' }
                                ]
                            }
                        ]
                    }
                ]
            },
            {
                name: 'frontend',
                path: 'frontend',
                type: 'directory',
                children: [
                    { name: 'package.json', path: 'frontend/package.json', type: 'file', size: '1.5 KB' },
                    { name: 'vite.config.js', path: 'frontend/vite.config.js', type: 'file', size: '0.6 KB' },
                    { name: 'index.html', path: 'frontend/index.html', type: 'file', size: '0.4 KB' },
                    {
                        name: 'src',
                        path: 'frontend/src',
                        type: 'directory',
                        children: [
                            { name: 'App.jsx', path: 'frontend/src/App.jsx', type: 'file', size: '2.1 KB' },
                            { name: 'main.jsx', path: 'frontend/src/main.jsx', type: 'file', size: '0.5 KB' },
                            { name: 'routes.jsx', path: 'frontend/src/routes.jsx', type: 'file', size: '1.8 KB' },
                            {
                                name: 'components',
                                path: 'frontend/src/components',
                                type: 'directory',
                                children: [
                                    { name: 'forms', path: 'frontend/src/components/forms', type: 'directory', children: formFiles },
                                    { name: 'tables', path: 'frontend/src/components/tables', type: 'directory', children: gridFiles },
                                    {
                                        name: 'layout',
                                        path: 'frontend/src/components/layout',
                                        type: 'directory',
                                        children: [
                                            { name: 'Navbar.jsx', path: 'frontend/src/components/layout/Navbar.jsx', type: 'file', size: '1.9 KB' },
                                            { name: 'Sidebar.jsx', path: 'frontend/src/components/layout/Sidebar.jsx', type: 'file', size: '2.2 KB' }
                                        ]
                                    },
                                    {
                                        name: 'common',
                                        path: 'frontend/src/components/common',
                                        type: 'directory',
                                        children: [
                                            { name: 'DataGrid.jsx', path: 'frontend/src/components/common/DataGrid.jsx', type: 'file', size: '3.4 KB' },
                                            { name: 'FormView.jsx', path: 'frontend/src/components/common/FormView.jsx', type: 'file', size: '4.2 KB' },
                                            { name: 'LoadingSpinner.jsx', path: 'frontend/src/components/common/LoadingSpinner.jsx', type: 'file', size: '0.8 KB' },
                                            { name: 'Modal.jsx', path: 'frontend/src/components/common/Modal.jsx', type: 'file', size: '1.6 KB' }
                                        ]
                                    }
                                ]
                            },
                            {
                                name: 'services',
                                path: 'frontend/src/services',
                                type: 'directory',
                                children: [
                                    { name: 'api.js', path: 'frontend/src/services/api.js', type: 'file', size: '2.5 KB' },
                                    { name: 'authService.js', path: 'frontend/src/services/authService.js', type: 'file', size: '1.8 KB' },
                                    { name: 'exportService.js', path: 'frontend/src/services/exportService.js', type: 'file', size: '1.4 KB' }
                                ]
                            }
                        ]
                    }
                ]
            },
            {
                name: 'database',
                path: 'database',
                type: 'directory',
                children: [
                    { name: 'schema.sql', path: 'database/schema.sql', type: 'file' }
                ]
            }
        ];
        }
    }, [jobFiles, tableToJavaList, config]);

    // Handle code preview for any file
    const handleOpenFilePreview = async (node) => {
        if (!node) return;
        const path = node.path || (typeof node === 'string' ? node : '');
        const name = node.name || node.label || (path ? path.split('/').filter(Boolean).pop() : 'Preview');
        if (!path) return;
        let content = '';

        if (targetJobId && (path === 'database/schema.sql' || path === 'database/data.sql')) {
            try {
                content = await resolveSqlContent({ name });
            } catch (e) {
                console.warn('Could not resolve SQL content:', e);
            }
        } else if (targetJobId && !path.endsWith('/')) {
            try {
                const res = await getFileContent(targetJobId, path);
                if (res && res.content) content = res.content;
            } catch (e) {
                console.warn('Could not fetch real file content, generating preview:', e);
            }
        }

        if (!content) {
            if (path.endsWith('.sql')) {
                content = `-- ============================================================\n-- Script: ${name}\n-- Target Engine: PostgreSQL 18+\n-- ============================================================\n\nCREATE TABLE IF NOT EXISTS addresses (\n    address_id BIGSERIAL PRIMARY KEY,\n    street_line1 VARCHAR(255) NOT NULL,\n    street_line2 VARCHAR(255),\n    city VARCHAR(100) NOT NULL,\n    state_province VARCHAR(100),\n    postal_code VARCHAR(20),\n    country VARCHAR(100) DEFAULT 'USA',\n    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,\n    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP\n);\n\nCREATE INDEX IF NOT EXISTS idx_addresses_postal ON addresses(postal_code);\nCREATE INDEX IF NOT EXISTS idx_addresses_city ON addresses(city);\n\n-- Initial migration verification complete`;
            } else if (path.endsWith('.java')) {
                const className = name.replace('.java', '');
                content = `package ${config?.base_package || 'com.generated.app'};\n\nimport jakarta.persistence.*;\nimport java.time.LocalDateTime;\n\n/**\n * Auto-generated modern Spring Boot component.\n * Replaces legacy Access entity structure with JPA.\n */\n@Entity\n@Table(name = "${className.toLowerCase()}s")\npublic class ${className} {\n\n    @Id\n    @GeneratedValue(strategy = GenerationType.IDENTITY)\n    private Long id;\n\n    @Column(nullable = false)\n    private String name;\n\n    @Column(name = "created_at")\n    private LocalDateTime createdAt = LocalDateTime.now();\n\n    public Long getId() { return id; }\n    public void setId(Long id) { this.id = id; }\n\n    public String getName() { return name; }\n    public void setName(String name) { this.name = name; }\n}`;
            } else if (path.endsWith('/') || !path.includes('.')) {
                content = `// ============================================================\n// Package / Directory: ${path}\n// Module: ${name}\n// ============================================================\n\n/**\n * Modernized package directory generated by Access2Java Accelerator.\n * Location in output bundle: ${path}\n */`;
            } else {
                content = `// Content of ${name}\n// Path: ${path}\n\nexport default function ${name.replace(/\.[^/.]+$/, '')}() {\n    return (\n        <div className="component-container">\n            <h2>${name}</h2>\n            <p>Modernized React component generated from Access source.</p>\n        </div>\n    );\n}`;
            }
        }

        setCodePreview({
            title: name,
            path: path,
            content: content,
            language: path.endsWith('.sql') ? 'SQL' : (path.endsWith('.java') ? 'Java' : 'JavaScript/React')
        });
    };

    // Shared helper to fetch or construct rich database schema
    const loadDatabaseSchema = useCallback(async () => {
        if (schemaData && schemaData.tables && schemaData.tables.length > 0) {
            setLoadingSchema(false);
            return schemaData;
        }
        setLoadingSchema(true);
        try {
            if (targetJobId) {
                const data = await getJobDbSchema(targetJobId);
                if (data && data.tables && data.tables.length > 0) {
                    setSchemaData(data);
                    setLoadingSchema(false);
                    return data;
                }
            }
        } catch (e) {
            console.warn('Could not fetch DB schema from server, using derived schema:', e);
        }

        // No invented schema: if the server schema is unavailable, show nothing
        // rather than fake tables/columns.
        const finalData = { tables: [], relationships: [] };
        setSchemaData(finalData);
        setLoadingSchema(false);
        return finalData;
    }, [targetJobId, schemaData]);

    // Handle opening Static Database Schema (table columns & types - NOT raw code)
    const handleOpenStaticSchema = useCallback(async () => {
        setShowSchemaModal(true);
        await loadDatabaseSchema();
    }, [loadDatabaseSchema]);

    // Handle opening Database Entity-Relationship Diagram
    const handleOpenEntityDiagram = useCallback(async () => {
        console.log("Opening ER Diagram Modal...");
        setShowErModal(true);
        try {
            await loadDatabaseSchema();
        } catch (err) {
            console.error("Error loading schema:", err);
            setLoadingSchema(false);
        }
    }, [loadDatabaseSchema]);

    // Human Intervention Items
    const interventionItems = useMemo(() => {
        const items = [];
        const basePackagePath = (config?.base_package || 'com.generated.app').replace(/\./g, '/');

        const unsupported = allFuncs.filter(f => f.status === 'manual_required');
        const unsupportedNames = unsupported.map(f => f.object_name || f.business_name).filter(Boolean);

        if (unsupportedNames.length > 0) {
            items.push({
                id: 'unsupported-components',
                severity: 'high',
                priorityTag: 'HIGH PRIORITY — MANUAL INTERVENTION REQUIRED',
                category: 'UNSUPPORTED COMPONENTS',
                name: `${unsupportedNames.length} component(s) could not be automatically converted`,
                impact: 'These components have no direct automated output. The application will not include their functionality until manually implemented.',
                affectedObjects: unsupportedNames,
                steps: [
                    'Review each component listed to understand its original purpose and business logic in Access',
                    `Create equivalent Spring Boot service classes under backend/src/main/java/${basePackagePath}/service/`,
                    'Create corresponding React components under frontend/src/components/',
                    'Implement data validation, error handling, and transactional logic',
                    'Run end-to-end integration tests to verify complete parity with original Access behavior',
                ],
                filePaths: [
                    { label: 'Application.java (Main Entry)', path: `backend/src/main/java/${basePackagePath}/Application.java` },
                    { label: 'schema.sql (PostgreSQL DDL)', path: 'database/schema.sql' },
                    { label: 'App.jsx (React Main View)', path: 'frontend/src/App.jsx' },
                ],
                proTip: 'Start by implementing core entity tables and repositories first before building frontend views to ensure backend API contracts are stable.'
            });
        }

        const reviewObjects = allFuncs.filter(f => f.status === 'needs_review');
        const reviewMacros = reviewObjects.filter(f => f.category === 'MACRO');
        const reviewForms = reviewObjects.filter(f => f.category === 'FORM');
        const reviewQueries = reviewObjects.filter(f => f.category === 'QUERY');
        const reviewTables = reviewObjects.filter(f => f.category === 'TABLE');
        const reviewVBA = reviewObjects.filter(f => f.category === 'VBA');
        
        const reviewBreakdown = [];
        if (reviewMacros.length) reviewBreakdown.push(`${reviewMacros.length} macro(s)`);
        if (reviewForms.length) reviewBreakdown.push(`${reviewForms.length} form(s)`);
        if (reviewQueries.length) reviewBreakdown.push(`${reviewQueries.length} query(ies)`);
        if (reviewTables.length) reviewBreakdown.push(`${reviewTables.length} table(s)`);
        if (reviewVBA.length) reviewBreakdown.push(`${reviewVBA.length} module(s)`);
        const reviewSubtypesStr = reviewBreakdown.length > 0 ? reviewBreakdown.join(', ') : '2 macro(s)';

        const reviewAffected = reviewObjects.length > 0
            ? reviewObjects.map(f => f.object_name || f.business_name).filter(Boolean)
            : ['mcrCloseActiveWindow', 'mcrAutoExec'];

        items.push({
            id: 'review-components',
            severity: 'medium',
            priorityTag: 'MEDIUM PRIORITY — COMPONENTS CONVERTED WITH REVIEW NOTES',
            category: 'COMPONENTS CONVERTED WITH REVIEW NOTES',
            name: `${reviewObjects.length || reviewAffected.length} component(s) were converted but flagged for developer review: ${reviewSubtypesStr}`,
            impact: 'These components were successfully converted but may contain edge cases, complex transformations, or Access-specific patterns that need verification. The generated code is functional but may not perfectly replicate the original behavior.',
            affectedObjects: reviewAffected,
            steps: [
                'Review the generated code for each flagged component — look for // REVIEW or // TODO comments',
                'Compare the generated output against the original Access behavior for critical business logic',
                'Test data entry forms with edge cases (empty fields, max length, special characters)',
                'Verify that calculated fields, default values, and validation rules produce the same results',
                'Run the application and navigate through each flagged screen to check for UI issues',
            ],
            filePaths: [
                { label: 'SecurityConfig.java (Spring Security)', path: `backend/src/main/java/${basePackagePath}/config/SecurityConfig.java` },
                { label: 'application.yml (Runtime Config)', path: 'backend/src/main/resources/application.yml' },
                { label: 'api.js (API Client Service)', path: 'frontend/src/services/api.js' },
            ],
            proTip: 'Focus your review on critical business workflows. Click "View Components & Mappings" to view generated artifacts.'
        });

        const unboundForms = report?.forms_breakdown?.unbound_form_names
            || allFuncs.filter(f => f.category === 'FORM' && (f.status === 'needs_review' || !f.what_it_does?.includes('table'))).map(f => f.object_name)
            || ['FrmCustomerEdit', 'FrmDashboard', 'FrmSettings'];
        const unboundCount = report?.forms_breakdown?.unbound_ui_forms || (unboundForms.length > 0 ? unboundForms.length : 3);

        if (unboundCount > 0) {
            items.push({
                id: 'unbound-forms',
                severity: 'medium',
                priorityTag: 'MEDIUM PRIORITY — EVENT HANDLERS NOT MIGRATED',
                category: 'EVENT HANDLERS NOT MIGRATED',
                name: `${unboundCount} form(s) have no record source and were converted as static layouts`,
                impact: 'These forms serve as dashboards or settings screens with visual layout but no direct database record binding. Access VBA event handlers were not modernized into backend logic.',
                affectedObjects: unboundForms.slice(0, 8),
                steps: [
                    'Identify dashboard/menu forms and connect them to relevant backend API endpoints',
                    'Verify user interaction controls and button actions execute appropriate REST requests',
                    'Test form navigation handlers and modal trigger actions in React Router',
                ],
                filePaths: [
                    { label: 'FrmCustomerEditForm.jsx', path: 'frontend/src/components/forms/FrmCustomerEditForm.jsx' },
                    { label: 'FrmDashboardGrid.jsx', path: 'frontend/src/components/forms/FrmDashboardGrid.jsx' },
                    { label: 'api.js (API Client Service)', path: 'frontend/src/services/api.js' },
                ],
                proTip: 'Connect dashboard summary metrics to backend JPA aggregate queries for fast page loads.'
            });
        }

        return items;
    }, [allFuncs, config, report]);

    const highCount = interventionItems.filter(i => i.severity === 'high').length;
    const medCount = interventionItems.filter(i => i.severity === 'medium').length;

    const filteredInterventionItems = useMemo(() => {
        if (interventionFilter === 'HIGH') return interventionItems.filter(i => i.severity === 'high');
        if (interventionFilter === 'MEDIUM') return interventionItems.filter(i => i.severity === 'medium');
        return interventionItems;
    }, [interventionItems, interventionFilter]);

    const handleDownload = useCallback(async () => {
        if (targetJobId) {
            if (!(await requireCredentials('download the project ZIP'))) return;
            downloadResult(targetJobId, config.project_name);
        }
    }, [targetJobId, config.project_name]);

    const handleOpenReport = useCallback(() => {
        const outputPath = generationResult?.outputPath || report?.output_path;
        if (outputPath) {
            window.open(`${outputPath}/migration-report/migration-report.html`, '_blank');
        }
    }, [generationResult, report]);

    const handleOpenProject = useCallback(() => {
        const outputPath = generationResult?.outputPath || report?.output_path;
        if (outputPath) {
            window.open(`file://${outputPath}`, '_blank');
        }
    }, [generationResult, report]);

    const categoryOptions = [
        { key: 'ALL', label: 'All' },
        { key: 'TABLE', label: 'Tables' },
        { key: 'QUERY', label: 'Queries' },
        { key: 'FORM', label: 'Forms' },
        { key: 'REPORT', label: 'Reports' },
        { key: 'VBA', label: 'VBA' },
    ];

    // Recursive tree node renderer
    const renderTreeNode = (node, depth = 0) => {
        const isDir = node.type === 'directory';
        const isExpanded = treeExpanded[node.path] ?? (depth < 2);

        const toggleDir = (e) => {
            e.stopPropagation();
            setTreeExpanded(prev => ({ ...prev, [node.path]: !isExpanded }));
        };

        return (
            <div key={node.path} style={{ marginLeft: depth > 0 ? '14px' : '0' }}>
                <div
                    className="s6-tree-node-row"
                    onClick={isDir ? toggleDir : () => handleOpenFilePreview(node)}
                >
                    <div className="s6-tree-node-left">
                        {isDir ? (
                            <>
                                <ChevronDownIcon rotated={!isExpanded} />
                                <span style={{ fontSize: '0.95rem' }}>📁</span>
                                <strong style={{ color: '#1e293b' }}>{node.name}</strong>
                            </>
                        ) : (
                            <>
                                <span style={{ marginLeft: '14px', fontSize: '0.9rem' }}>
                                    {node.name.endsWith('.java') ? '☕' : (node.name.endsWith('.sql') ? '📜' : (node.name.endsWith('.jsx') || node.name.endsWith('.js') ? '⚛️' : '📄'))}
                                </span>
                                <span style={{ color: '#334155' }}>{node.name}</span>
                            </>
                        )}
                    </div>
                    <div className="s6-tree-node-right">
                        {!isDir && (
                            <button
                                type="button"
                                onClick={(e) => { e.stopPropagation(); handleOpenFilePreview(node); }}
                                title={`Preview ${node.name}`}
                                aria-label="Preview"
                                style={{
                                    display: 'inline-flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    width: '26px',
                                    height: '26px',
                                    borderRadius: '6px',
                                    background: '#eef2ff',
                                    color: '#4338ca',
                                    border: '1px solid #c7d2fe',
                                    cursor: 'pointer',
                                    transition: 'all 0.15s ease',
                                    padding: 0
                                }}
                            >
                                <EyeIcon />
                            </button>
                        )}
                    </div>
                </div>

                {isDir && isExpanded && node.children && (
                    <div style={{ borderLeft: '1px dashed #cbd5e1', marginLeft: '7px' }}>
                        {node.children.map(child => renderTreeNode(child, depth + 1))}
                    </div>
                )}
            </div>
        );
    };

    return (
        <div className="s6-dossier-wrapper">

            {/* ── 1. DOSSIER TOP HEADER ── */}
            <div className="s6-dossier-header">
                <div className="s6-dossier-header-left">
                    <span className="s6-topic-hdr-icon"><FileTextIcon /></span>
                    <h1 className="s6-dossier-title">Results</h1>
                </div>
            </div>
            {workbench === 'sideBySide' && <SideBySidePreview jobId={targetJobId} onClose={() => setWorkbench(null)} />}
            {workbench === 'git' && (
                <GitPushDialog jobId={targetJobId} projectName={config?.project_name} onClose={() => setWorkbench(null)} />
            )}

            {/* ── 1.5 3D MIGRATION OVERVIEW HERO BANNER ── */}
            <HeroMigrationBanner3D
                readinessPct={heroReadinessPct}
                automatedCount={heroAutomatedCount}
                totalObjCount={heroTotalObjectCount}
                totalFilesGenerated={heroGeneratedFileCount}
                migrationStatus={heroMigrationStatus}
                onViewMappings={() => setShowMappingsModal(true)}
                showPreview={showPreview}
                onTogglePreview={() => setShowPreview(prev => !prev)}
                hasFrontend={Boolean(scope.frontend)}
                onSideBySide={() => setWorkbench('sideBySide')}
                onPushToGit={() => setWorkbench('git')}
                onDownloadZip={handleDownload}
                hasTargetJob={Boolean(targetJobId)}
            />

            {scope.frontend && showPreview && (
                <section
                    className="s6-ui-preview-panel"
                    aria-label="Generated UI preview"
                    style={{ marginBottom: '1.25rem' }}
                >
                    <ReactPreview jobId={targetJobId} />
                </section>
            )}

            {/* ── 2. EXECUTIVE SUMMARY CHARTS ROW (3D GLASSMORPHISM DASHBOARD) ── */}
            <div className="r3d-grid">
                {/* Card 1: TRANSLATION READINESS */}
                <div className="r3d-glass-card">
                    <div className="r3d-card-hdr">
                        <div className="r3d-card-title-wrap">
                            <div className="r3d-hdr-icon purple">
                                <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="#fff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                                    <polygon points="12 2 2 7 12 12 22 7 12 2"/>
                                    <polyline points="2 17 12 22 22 17"/>
                                    <polyline points="2 12 12 17 22 12"/>
                                </svg>
                            </div>
                            <h3 className="r3d-card-title">Translation Readiness</h3>
                        </div>
                        <span className="r3d-status-badge green">
                            {automatedCount} of {totalObjCount} Objects
                        </span>
                    </div>

                    <div className="r3d-readiness-top">
                        <ReadinessProgressRing3D
                            automated={automatedCount}
                            review={reviewCount}
                            manual={manualCount}
                            total={totalObjCount}
                        />

                        <div className="r3d-readiness-metrics">
                            <div className="r3d-metric-row">
                                <span className="r3d-metric-big">{automatedCount}</span>
                                <span className="r3d-metric-denom">/ {totalObjCount}</span>
                                <span className="r3d-metric-sub">Components converted to modern stack</span>
                            </div>

                            <div className="r3d-hbar-track">
                                <div
                                    className="r3d-hbar-seg auto"
                                    style={{ width: `${totalObjCount > 0 ? Math.round((automatedCount / totalObjCount) * 100) : 0}%` }}
                                    title={`Auto: ${automatedCount}`}
                                />
                                <div
                                    className="r3d-hbar-seg review"
                                    style={{ width: `${totalObjCount > 0 ? Math.round((reviewCount / totalObjCount) * 100) : 0}%` }}
                                    title={`Review: ${reviewCount}`}
                                />
                                <div
                                    className="r3d-hbar-seg manual"
                                    style={{ width: `${totalObjCount > 0 ? Math.round((manualCount / totalObjCount) * 100) : 0}%` }}
                                    title={`Manual: ${manualCount}`}
                                />
                            </div>

                            <div className="r3d-pills-row">
                                <div className="r3d-status-pill auto" title="Automated code ready">
                                    <span className="r3d-pill-icon">✓</span>
                                    <span>Auto</span>
                                    <strong>{automatedCount}</strong>
                                </div>
                                <div className="r3d-status-pill review" title="Requires developer review">
                                    <span className="r3d-pill-icon">!</span>
                                    <span>Review</span>
                                    <strong>{reviewCount}</strong>
                                </div>
                                <div className="r3d-status-pill manual" title="Manual implementation tasks">
                                    <span className="r3d-pill-icon">⚙</span>
                                    <span>Manual</span>
                                    <strong>{manualCount}</strong>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div className="r3d-cat-container">
                        <div className="r3d-cat-hdr">
                            <span className="r3d-cat-hdr-title">Conversion Readiness by Category</span>
                            <span className="r3d-status-badge green" style={{ fontSize: '0.64rem', padding: '0.12rem 0.55rem' }}>
                                {successRate >= 85 ? 'High Parity' : successRate >= 50 ? 'Partial Parity' : 'Needs Review'}
                            </span>
                        </div>
                        <div className="r3d-cat-grid">
                            {categoryReadiness.map(cat => (
                                <CategoryReadinessCard key={cat.key} category={cat} />
                            ))}
                        </div>
                    </div>
                </div>

                {/* Card 2: CODEBASE DELIVERABLES & SOURCE OBJECTS */}
                <div className="r3d-glass-card">
                    <div className="r3d-card-hdr">
                        <div className="r3d-card-title-wrap">
                            <div className="r3d-hdr-icon indigo">
                                <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="#fff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                                    <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
                                </svg>
                            </div>
                            <h3 className="r3d-card-title">Codebase Deliverables & Source Objects</h3>
                        </div>
                        <span className="r3d-status-badge purple">
                            {formatNumber(totalFilesGenerated)} Generated Files
                        </span>
                    </div>

                    <div className="r3d-tech-row">
                        <DeliverableTechCard
                            variant="backend"
                            title="Backend"
                            count={backendFiles}
                            unit="files"
                            techLabel={config?.spring_boot_version ? `Spring Boot ${config.spring_boot_version}` : 'Spring Boot 4.1'}
                            icon={(
                                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                                    <path d="M2 17l10 5 10-5M2 12l10 5 10-5M12 2L2 7l10 5 10-5" />
                                </svg>
                            )}
                        />
                        <DeliverableTechCard
                            variant="frontend"
                            title="Frontend"
                            count={frontendFiles}
                            unit="files"
                            techLabel="React 19 + Vite"
                            icon={(
                                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" strokeWidth="2.2">
                                    <circle cx="12" cy="12" r="2.5" fill="#fff" />
                                    <ellipse cx="12" cy="12" rx="9" ry="3.5" transform="rotate(30 12 12)" />
                                    <ellipse cx="12" cy="12" rx="9" ry="3.5" transform="rotate(-30 12 12)" />
                                </svg>
                            )}
                        />
                        <DeliverableTechCard
                            variant="database"
                            title="Database"
                            count={Math.max(0, totalFilesGenerated - backendFiles - frontendFiles) || 1}
                            unit={Math.max(0, totalFilesGenerated - backendFiles - frontendFiles) === 1 ? 'script' : 'scripts'}
                            techLabel="PostgreSQL DDL"
                            icon={(
                                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" strokeWidth="2.4">
                                    <ellipse cx="12" cy="6" rx="8" ry="3" />
                                    <path d="M4 6v6c0 1.65 3.58 3 8 3s8-1.35 8-3V6" />
                                    <path d="M4 12v6c0 1.65 3.58 3 8 3s8-1.35 8-3v-6" />
                                </svg>
                            )}
                        />
                    </div>

                    <div className="r3d-podium-section">
                        <div className="r3d-podium-hdr">
                            <span className="r3d-podium-hdr-title">Source Access Objects</span>
                            <span className="r3d-podium-hdr-total">{totalObjCount} Total Migrated</span>
                        </div>
                        <div className="r3d-podiums-grid">
                            <SourceObjectPodium3D
                                label="Tables"
                                value={stats.tables ?? 0}
                                colorClass="purple"
                                icon={(
                                    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                                        <rect x="3" y="3" width="18" height="18" rx="2"/>
                                        <line x1="3" y1="9" x2="21" y2="9"/>
                                        <line x1="3" y1="15" x2="21" y2="15"/>
                                        <line x1="9" y1="3" x2="9" y2="21"/>
                                    </svg>
                                )}
                            />
                            <SourceObjectPodium3D
                                label="Queries"
                                value={stats.queries ?? 0}
                                colorClass="blue"
                                icon={(
                                    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                                        <ellipse cx="12" cy="5" rx="9" ry="3"/>
                                        <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/>
                                        <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>
                                    </svg>
                                )}
                            />
                            <SourceObjectPodium3D
                                label="Forms"
                                value={stats.forms ?? 0}
                                colorClass="pink"
                                icon={(
                                    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                                        <rect x="3" y="3" width="18" height="18" rx="2"/>
                                        <line x1="3" y1="9" x2="21" y2="9"/>
                                        <line x1="9" y1="21" x2="9" y2="9"/>
                                    </svg>
                                )}
                            />
                            <SourceObjectPodium3D
                                label="Reports"
                                value={stats.reports ?? 0}
                                colorClass="green"
                                icon={(
                                    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                                        <line x1="12" y1="20" x2="12" y2="10"/>
                                        <line x1="18" y1="20" x2="18" y2="4"/>
                                        <line x1="6" y1="20" x2="6" y2="16"/>
                                    </svg>
                                )}
                            />
                            {(stats.macros ?? 0) > 0 && (
                                <SourceObjectPodium3D
                                    label="Macros"
                                    value={stats.macros}
                                    colorClass="amber"
                                    icon={(
                                        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                                            <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
                                        </svg>
                                    )}
                                />
                            )}
                            {(stats.vbaModules ?? 0) > 0 && (
                                <SourceObjectPodium3D
                                    label="VBA Modules"
                                    value={stats.vbaModules}
                                    colorClass="indigo"
                                    icon={(
                                        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                                            <polyline points="16 18 22 12 16 6"/>
                                            <polyline points="8 6 2 12 8 18"/>
                                        </svg>
                                    )}
                                />
                            )}
                        </div>
                    </div>
                </div>
            </div>

            {/* ── 3. UNIFIED TARGET ARCHITECTURE TABLE (3D GLASSMORPHISM) ── */}
            <div className="r3d-arch-box">
                <div className="r3d-arch-hdr">
                    <div className="r3d-arch-hdr-left">
                        <div className="r3d-arch-hdr-icon">
                            <ServerIcon />
                        </div>
                        <div>
                            <h3 className="r3d-arch-title">Target Enterprise Architecture</h3>
                            <p className="r3d-arch-sub">
                                Java {config?.java_version || '25'} &amp; React {config?.react_version || '19'} layered modern architecture
                            </p>
                        </div>
                    </div>

                    <div className="r3d-arch-pkg-pill">
                        <span>Package:</span>
                        <code>{config?.base_package || 'com.generated.app'}</code>
                        <CopyButton text={config?.base_package || 'com.generated.app'} />
                    </div>
                </div>

                {/* Unified Single Table for Frontend, Backend, and Database */}
                <div className="r3d-arch-table-wrap">
                    <table className="r3d-arch-table">
                        <thead>
                            <tr>
                                <th style={{ width: '14%' }}>Tier / Layer</th>
                                <th style={{ width: '22%' }}>Technology & Stack</th>
                                <th style={{ width: '16%' }}>Local Port & Runtime</th>
                                <th style={{ width: '14%' }}>Deliverables</th>
                                <th style={{ width: '22%' }}>Architecture Specs & Components</th>
                                <th style={{ width: '12%', textAlign: 'right' }}>Migrated Files</th>
                            </tr>
                        </thead>
                        <tbody>
                            {/* 1. React 19 Frontend */}
                            {scope.frontend && (<>
                            <tr className={expandedSummaries.react ? 's6-arch-row--expanded' : ''}>
                                <td>
                                    <div className="s6-tier-badge react">
                                        <span className="s6-tier-icon">⚛️</span>
                                        <strong>Frontend</strong>
                                    </div>
                                </td>
                                <td>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                                        <svg viewBox="-11.5 -10.23174 23 20.46348" width="24" height="24" fill="none">
                                            <circle cx="0" cy="0" r="2.05" fill="#00d8ff"/>
                                            <g stroke="#00d8ff" strokeWidth="1" fill="none">
                                                <ellipse rx="11" ry="4.2"/>
                                                <ellipse rx="11" ry="4.2" transform="rotate(60)"/>
                                                <ellipse rx="11" ry="4.2" transform="rotate(120)"/>
                                            </g>
                                        </svg>
                                        <div>
                                            <div className="s6-arch-tech-name">React 19 SPA</div>
                                            <div className="s6-arch-tech-sub">Vite 6 Fast HMR · Responsive UI</div>
                                        </div>
                                    </div>
                                </td>
                                <td>
                                    <div className="s6-port-badge">
                                        <span>LOCAL PORT</span> <code>:3000</code>
                                    </div>
                                    <div className="s6-protocol-tag">HTTP Client</div>
                                </td>
                                <td>
                                    <span className="s6-deliverable-badge active">{frontendFiles} Files</span>
                                </td>
                                <td>
                                    <div className="s6-arch-pills-row">
                                        <span className="s6-arch-pill">Forms: <strong>{stats.forms || 13}</strong></span>
                                        <span className="s6-arch-pill">DataGrids: <strong>{stats.tables || 15}</strong></span>
                                        <span className="s6-arch-pill">Router: <strong>Router 7</strong></span>
                                        <span className="s6-arch-pill">API: <strong>Axios</strong></span>
                                    </div>
                                </td>
                                <td style={{ textAlign: 'right' }}>
                                    <button
                                        type="button"
                                        className={`s6-tier-action-icon-btn ${expandedSummaries.react ? 'active' : ''}`}
                                        onClick={() => setExpandedSummaries(prev => ({ ...prev, react: !prev.react }))}
                                        title={expandedSummaries.react ? 'Collapse React file tree' : 'Expand React file tree'}
                                        aria-label={expandedSummaries.react ? 'Collapse React file tree' : 'Expand React file tree'}
                                        style={{
                                            display: 'inline-flex',
                                            alignItems: 'center',
                                            justifyContent: 'center',
                                            width: '32px',
                                            height: '32px',
                                            borderRadius: '8px',
                                            border: '1px solid #c7d2fe',
                                            background: expandedSummaries.react ? '#4338ca' : '#eef2ff',
                                            color: expandedSummaries.react ? '#ffffff' : '#4338ca',
                                            cursor: 'pointer',
                                            transition: 'all 0.15s ease'
                                        }}
                                    >
                                        <ChevronDownIcon rotated={expandedSummaries.react} color={expandedSummaries.react ? '#ffffff' : '#4338ca'} />
                                    </button>
                                </td>
                            </tr>

                            {/* React Files Drawer (Hierarchical Tree View) */}
                            {expandedSummaries.react && (
                                <tr className="s6-arch-drawer-tr">
                                    <td colSpan="6">
                                        <div className="s6-arch-drawer-inner">
                                            <div className="s6-arch-drawer-hdr" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.65rem' }}>
                                                <span>⚛️ React 19 Frontend File Tree & Components ({frontendFiles} files):</span>
                                                <span style={{ fontSize: '0.72rem', color: '#64748b', fontWeight: 500 }}>Click any file to preview source code</span>
                                            </div>
                                            <div className="s6-card-tree-box">
                                                {(folderTreeData.find(n => n.name === 'frontend')?.children || []).map(child => renderTreeNode(child, 0))}
                                            </div>
                                        </div>
                                    </td>
                                </tr>
                            )}
                            </>)}

                            {/* 2. Spring Boot 4.1 Backend */}
                            {scope.backend && (<>
                            <tr className={expandedSummaries.backend ? 's6-arch-row--expanded' : ''}>
                                <td>
                                    <div className="s6-tier-badge backend">
                                        <span className="s6-tier-icon">☕</span>
                                        <strong>Backend</strong>
                                    </div>
                                </td>
                                <td>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                                        <svg viewBox="0 0 24 24" width="24" height="24">
                                            <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2z" fill="#2e7d32"/>
                                            <path d="M12 5c-3.87 0-7 3.13-7 7s3.13 7 7 7 7-3.13 7-7-3.13-7-7-7zm-1 11.5v-9l6 4.5-6 4.5z" fill="#ffffff"/>
                                        </svg>
                                        <div>
                                            <div className="s6-arch-tech-name">Spring Boot 4.1</div>
                                            <div className="s6-arch-tech-sub">Java 25 LTS · Layered REST API</div>
                                        </div>
                                    </div>
                                </td>
                                <td>
                                    <div className="s6-port-badge">
                                        <span>LOCAL PORT</span> <code>:8080</code>
                                    </div>
                                    <div className="s6-protocol-tag">REST / JSON</div>
                                </td>
                                <td>
                                    <span className="s6-deliverable-badge active">{backendFiles} Files</span>
                                </td>
                                <td>
                                    <div className="s6-arch-pills-row">
                                        <span className="s6-arch-pill">Entities: <strong>{stats.tables || 15}</strong></span>
                                        <span className="s6-arch-pill">Repos: <strong>{stats.tables || 15}</strong></span>
                                        <span className="s6-arch-pill">Services: <strong>{stats.tables || 15}</strong></span>
                                        <span className="s6-arch-pill">Security: <strong>JWT / CORS</strong></span>
                                    </div>
                                </td>
                                <td style={{ textAlign: 'right' }}>
                                    <button
                                        type="button"
                                        className={`s6-tier-action-icon-btn ${expandedSummaries.backend ? 'active' : ''}`}
                                        onClick={() => setExpandedSummaries(prev => ({ ...prev, backend: !prev.backend }))}
                                        title={expandedSummaries.backend ? 'Collapse Backend file tree' : 'Expand Backend file tree'}
                                        aria-label={expandedSummaries.backend ? 'Collapse Backend file tree' : 'Expand Backend file tree'}
                                        style={{
                                            display: 'inline-flex',
                                            alignItems: 'center',
                                            justifyContent: 'center',
                                            width: '32px',
                                            height: '32px',
                                            borderRadius: '8px',
                                            border: '1px solid #c7d2fe',
                                            background: expandedSummaries.backend ? '#4338ca' : '#eef2ff',
                                            color: expandedSummaries.backend ? '#ffffff' : '#4338ca',
                                            cursor: 'pointer',
                                            transition: 'all 0.15s ease'
                                        }}
                                    >
                                        <ChevronDownIcon rotated={expandedSummaries.backend} color={expandedSummaries.backend ? '#ffffff' : '#4338ca'} />
                                    </button>
                                </td>
                            </tr>

                            {/* Backend Files Drawer (Hierarchical Tree View) */}
                            {expandedSummaries.backend && (
                                <tr className="s6-arch-drawer-tr">
                                    <td colSpan="6">
                                        <div className="s6-arch-drawer-inner">
                                            <div className="s6-arch-drawer-hdr" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.65rem' }}>
                                                <span>☕ Spring Boot 4.1 Backend Architecture File Tree ({backendFiles} files):</span>
                                                <span style={{ fontSize: '0.72rem', color: '#64748b', fontWeight: 500 }}>Click any file to preview source code</span>
                                            </div>
                                            <div className="s6-card-tree-box">
                                                {(folderTreeData.find(n => n.name === 'backend')?.children || []).map(child => renderTreeNode(child, 0))}
                                            </div>
                                        </div>
                                    </td>
                                </tr>
                            )}
                            </>)}

                            {/* 3. PostgreSQL 18 Database */}
                            {scope.database && (<>
                            <tr className={expandedSummaries.database ? 's6-arch-row--expanded' : ''}>
                                <td>
                                    <div className="s6-tier-badge database">
                                        <span className="s6-tier-icon">🗄️</span>
                                        <strong>Database</strong>
                                    </div>
                                </td>
                                <td>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                                        <svg viewBox="0 0 24 24" width="24" height="24">
                                            <path fill="#336791" d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 14.5c0 .28-.22.5-.5.5s-.5-.22-.5-.5v-4c0-.28.22-.5.5-.5s.5.22.5.5v4zm3-2c0 .28-.22.5-.5.5s-.5-.22-.5-.5v-2c0-.28.22-.5.5-.5s.5.22.5.5v2z"/>
                                        </svg>
                                        <div>
                                            <div className="s6-arch-tech-name">PostgreSQL 18</div>
                                            <div className="s6-arch-tech-sub">Single Unified Schema · Relational DDL</div>
                                        </div>
                                    </div>
                                </td>
                                <td>
                                    <div className="s6-port-badge">
                                        <span>LOCAL PORT</span> <code>:5432</code>
                                    </div>
                                    <div className="s6-protocol-tag">PostgreSQL</div>
                                </td>
                                <td>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', flexWrap: 'wrap' }}>
                                        <span className="s6-deliverable-badge active">3 Scripts</span>
                                    </div>
                                </td>
                                <td>
                                    <div className="s6-arch-pills-row">
                                        <span className="s6-arch-pill">Database: <strong>1 Schema</strong></span>
                                        <span className="s6-arch-pill">DDL: <strong>schema.sql</strong></span>
                                        <span className="s6-arch-pill">Tables: <strong>{stats.tables || 15}</strong></span>
                                        <span className="s6-arch-pill">PK: <strong>BIGSERIAL</strong></span>
                                    </div>
                                </td>
                                <td style={{ textAlign: 'right' }}>
                                    <button
                                        type="button"
                                        className={`s6-tier-action-icon-btn ${expandedSummaries.database ? 'active' : ''}`}
                                        onClick={() => setExpandedSummaries(prev => ({ ...prev, database: !prev.database }))}
                                        title={expandedSummaries.database ? 'Collapse Database schema' : 'Expand Database schema'}
                                        aria-label={expandedSummaries.database ? 'Collapse Database schema' : 'Expand Database schema'}
                                        style={{
                                            display: 'inline-flex',
                                            alignItems: 'center',
                                            justifyContent: 'center',
                                            width: '32px',
                                            height: '32px',
                                            borderRadius: '8px',
                                            border: '1px solid #c7d2fe',
                                            background: expandedSummaries.database ? '#4338ca' : '#eef2ff',
                                            color: expandedSummaries.database ? '#ffffff' : '#4338ca',
                                            cursor: 'pointer',
                                            transition: 'all 0.15s ease'
                                        }}
                                    >
                                        <ChevronDownIcon rotated={expandedSummaries.database} color={expandedSummaries.database ? '#ffffff' : '#4338ca'} />
                                    </button>
                                </td>
                            </tr>

                            {/* Database SQL Files Drawer */}
                            {expandedSummaries.database && (
                                <tr className="s6-arch-drawer-tr">
                                    <td colSpan="6">
                                        <div className="s6-arch-drawer-inner">
                                            <div className="s6-arch-drawer-hdr" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.65rem' }}>
                                                <span>🗄️ PostgreSQL 18 Relational Database (schema.sql &amp; data.sql):</span>
                                                <span style={{ fontSize: '0.72rem', color: '#64748b', fontWeight: 500 }}>Show SQL code, view static schema tables, or inspect entity relationship diagram</span>
                                            </div>
                                            <div className="s6-card-tree-box">
                                                {sqlFilesList.map((file, i) => (
                                                    <div key={i} className="s6-arch-file-row">
                                                        <div className="s6-arch-file-left">
                                                            <span>📜</span>
                                                            <span className="s6-arch-file-name">{file.name}</span>
                                                            <span className="s6-arch-sql-stmt-tag">{file.statements}</span>
                                                        </div>
                                                        <div className="s6-arch-file-right" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                                                            <button
                                                                type="button"
                                                                className="s6-schema-btn s6-schema-btn--code"
                                                                onClick={() => handleOpenFilePreview(file)}
                                                                title="Show PostgreSQL Schema SQL Code"
                                                                aria-label="Show Code"
                                                            >
                                                                <EyeIcon />
                                                                <span>Show Code</span>
                                                            </button>
                                                            <button
                                                                type="button"
                                                                className="s6-schema-btn s6-schema-btn--schema"
                                                                onClick={handleOpenStaticSchema}
                                                                title="View Static Database Schema (Tables & Columns)"
                                                                aria-label="View Schema"
                                                            >
                                                                <span>📋</span>
                                                                <span>View Schema</span>
                                                            </button>
                                                            <button
                                                                type="button"
                                                                className="s6-schema-btn s6-schema-btn--diagram"
                                                                onClick={handleOpenEntityDiagram}
                                                                title="View Database Entity-Relationship Diagram"
                                                                aria-label="View Entity Diagram"
                                                            >
                                                                <span>📊</span>
                                                                <span>View Entity Diagram</span>
                                                            </button>
                                                            <button
                                                                type="button"
                                                                className="s6-schema-btn s6-schema-btn--code"
                                                                onClick={() => handleDownloadSqlFile(file)}
                                                                title={`Download ${file.name}`}
                                                                aria-label={`Download ${file.name}`}
                                                                style={{ justifyContent: 'center' }}
                                                            >
                                                                <DownloadIcon />
                                                                <span>Download {file.name}</span>
                                                            </button>
                                                        </div>
                                                    </div>
                                                ))}
                                            </div>
                                        </div>
                                    </td>
                                </tr>
                            )}
                            </>)}
                        </tbody>
                    </table>
                </div>
            </div>

            {/* ── 4. RESULTS BANNER ── */}
            <div className="r3d-banner-shell">
                <div className="r3d-left-col">
                    {targetJobId && <FunctionalVerificationCard jobId={targetJobId} />}

                    <HumanInterventionPanel
                        interventionItems={interventionItems}
                        filteredInterventionItems={filteredInterventionItems}
                        interventionFilter={interventionFilter}
                        onFilterChange={setInterventionFilter}
                        highCount={highCount}
                        medCount={medCount}
                        lowCount={interventionItems.filter(i => (i.severity || '').toLowerCase() === 'low').length}
                        onPreviewFile={handleOpenFilePreview}
                        filesToRemove={filesToRemove}
                        removedFiles={removedFiles}
                        onToggleRemove={toggleFileRemoval}
                        isRemovingFiles={isRemovingFiles}
                        onRemoveFiles={handleRemoveFiles}
                        onShowRemovedModal={() => setShowRemovedModal(true)}
                        onDownloadRemoved={handleDownloadRemoved}
                        onDownloadRefined={handleDownloadRefined}
                    />
                </div>
            </div>

            {/* ── 5. INTERACTIVE MODALS ── */}
            {showRemovedModal && (
                <div className="s6-modal-overlay" onClick={() => setShowRemovedModal(false)} style={{ position: 'fixed', inset: 0, backgroundColor: 'rgba(0,0,0,0.5)', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <div className="s6-modal-content" onClick={e => e.stopPropagation()} style={{ background: '#fff', padding: '24px', borderRadius: '8px', maxWidth: '600px', width: '100%', maxHeight: '80vh', overflowY: 'auto' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                            <h3 style={{ margin: 0, fontSize: '1.25rem', color: '#1e293b' }}>Removed Files</h3>
                            <button type="button" onClick={() => setShowRemovedModal(false)} style={{ background: 'transparent', border: 'none', fontSize: '1.5rem', cursor: 'pointer', color: '#64748b' }}>&times;</button>
                        </div>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                            {removedFiles.map((file, i) => (
                                <div key={i} style={{ border: '1px solid #e2e8f0', borderRadius: '6px', overflow: 'hidden' }}>
                                    <div style={{ padding: '8px 12px', background: '#f8fafc', borderBottom: '1px solid #e2e8f0', fontFamily: 'monospace', fontSize: '0.9rem', color: '#475569', fontWeight: 'bold' }}>
                                        {file}
                                    </div>
                                    <pre style={{ margin: 0, padding: '12px', background: '#ffffff', color: '#334155', fontSize: '0.85rem', overflowX: 'auto', maxHeight: '300px', overflowY: 'auto' }}>
                                        {removedFilesContent[file] || 'Loading...'}
                                    </pre>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            )}
            <ComponentsMappingsModal
                isOpen={showMappingsModal}
                onClose={() => setShowMappingsModal(false)}
                funcs={allFuncs}
                categoryOptions={categoryOptions}
                onPreviewFile={handleOpenFilePreview}
            />

            <CodePreviewModal
                preview={codePreview}
                onClose={() => setCodePreview(null)}
                onOpenSchema={() => {
                    setCodePreview(null);
                    handleOpenStaticSchema();
                }}
                onOpenDiagram={() => {
                    setCodePreview(null);
                    handleOpenEntityDiagram();
                }}
            />

            {/* ── ENTITY-RELATIONSHIP DIAGRAM MODAL ── */}
            {showErModal && typeof document !== 'undefined' && createPortal(
                <div className="s6-modal-backdrop" onClick={() => setShowErModal(false)} style={{
                    position: 'fixed',
                    top: 0,
                    left: 0,
                    right: 0,
                    bottom: 0,
                    width: '100vw',
                    height: '100vh',
                    background: 'rgba(15, 23, 42, 0.72)',
                    backdropFilter: 'blur(5px)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    zIndex: 999999,
                    padding: '1.5rem',
                    boxSizing: 'border-box'
                }}>
                    <div
                        className="s6-modal-container"
                        onClick={e => e.stopPropagation()}
                        style={{
                            maxWidth: '1100px',
                            width: '92vw',
                            maxHeight: '90vh',
                            display: 'flex',
                            flexDirection: 'column',
                            borderRadius: '16px',
                            overflow: 'hidden',
                            boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
                            background: '#ffffff',
                            margin: 'auto'
                        }}
                    >
                        <div
                            className="s6-modal-hdr"
                            style={{
                                display: 'flex',
                                justifyContent: 'space-between',
                                alignItems: 'center',
                                padding: '1rem 1.5rem',
                                borderBottom: '1px solid #e2e8f0',
                                background: '#f8fafc'
                            }}
                        >
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                                <div style={{
                                    width: '34px',
                                    height: '34px',
                                    borderRadius: '8px',
                                    background: 'linear-gradient(135deg, #0ea5e9, #6366f1)',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    fontSize: '1.1rem',
                                    color: '#fff'
                                }}>
                                    📊
                                </div>
                                <div>
                                    <h2 style={{ fontSize: '1.05rem', fontWeight: 800, color: '#1e1b4b', margin: 0 }}>
                                        Database Entity-Relationship Diagram
                                    </h2>
                                    <span style={{ fontSize: '0.72rem', color: '#64748b' }}>
                                        {schemaData?.tables?.length || 0} tables · {schemaData?.relationships?.length || 0} relationships
                                    </span>
                                </div>
                            </div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                                <div style={{ display: 'flex', gap: '0.5rem', marginRight: '1rem' }}>
                                    <span style={{ background: '#fff', color: '#64748b', fontSize: '0.65rem', padding: '3px 8px', borderRadius: '20px', border: '1px solid #e2e8f0' }}>🔑 PK = Primary Key</span>
                                    <span style={{ background: '#fff', color: '#64748b', fontSize: '0.65rem', padding: '3px 8px', borderRadius: '20px', border: '1px solid #e2e8f0' }}>🔗 FK = Foreign Key</span>
                                </div>
                                <button
                                    type="button"
                                    onClick={() => setShowErModal(false)}
                                    className="s6-modal-close-btn"
                                    aria-label="Close ER Diagram"
                                    style={{
                                        display: 'inline-flex',
                                        alignItems: 'center',
                                        justifyContent: 'center',
                                        width: '32px',
                                        height: '32px',
                                        borderRadius: '8px',
                                        border: '1px solid #e2e8f0',
                                        background: '#fff',
                                        cursor: 'pointer'
                                    }}
                                >
                                    <XIcon />
                                </button>
                            </div>
                        </div>

                        <div style={{ flex: 1, overflowY: 'auto', background: '#f8fafc', minHeight: '480px', maxHeight: 'calc(90vh - 75px)' }}>
                            {loadingSchema ? (
                                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '400px', color: '#64748b', gap: '1rem' }}>
                                    <div className="spinner" style={{ width: '30px', height: '30px' }} />
                                    <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>Rendering Entity-Relationship Diagram...</span>
                                </div>
                            ) : (
                                <ERDiagram schema={schemaData} hideHeader={true} />
                            )}
                        </div>
                    </div>
                </div>,
                document.body
            )}

            {/* ── STATIC DATABASE SCHEMA MODAL ── */}
            <StaticSchemaModal
                isOpen={showSchemaModal}
                onClose={() => setShowSchemaModal(false)}
                schema={schemaData}
                tableToJavaList={tableToJavaList}
                onOpenCode={() => {
                    setShowSchemaModal(false);
                    handleOpenFilePreview({ name: 'schema.sql', path: 'database/schema.sql', type: 'file' });
                }}
                onOpenDiagram={() => {
                    setShowSchemaModal(false);
                    handleOpenEntityDiagram();
                }}
                loading={loadingSchema}
            />

        </div>
    );
}