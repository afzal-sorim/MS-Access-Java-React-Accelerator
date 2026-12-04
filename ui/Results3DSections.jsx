import React from 'react';
import './Results3DSections.css';

/**
 * Glossy 3D Circular Progress Ring for Translation Readiness
 */
export function ReadinessProgressRing3D({
    automated = 0,
    review = 0,
    manual = 0,
    total = 0,
}) {
    const safeTotal = Math.max(1, total || automated + review + manual);
    const r = 38;
    const c = 2 * Math.PI * r;

    const pctA = automated / safeTotal;
    const pctR = review / safeTotal;
    const pctM = manual / safeTotal;

    const dashA = pctA * c;
    const dashR = pctR * c;
    const dashM = pctM * c;

    const offsetA = 0;
    const offsetR = -dashA;
    const offsetM = -(dashA + dashR);

    const readyPct = total > 0 ? Math.round((automated / total) * 100) : 0;

    return (
        <div className="r3d-ring-wrap">
            <svg viewBox="0 0 100 100" className="r3d-ring-svg">
                <defs>
                    <linearGradient id="r3dReadyGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stopColor="#34d399" />
                        <stop offset="50%" stopColor="#10b981" />
                        <stop offset="100%" stopColor="#059669" />
                    </linearGradient>
                    <linearGradient id="r3dReviewGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stopColor="#fbbf24" />
                        <stop offset="100%" stopColor="#f59e0b" />
                    </linearGradient>
                    <linearGradient id="r3dManualGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stopColor="#94a3b8" />
                        <stop offset="100%" stopColor="#64748b" />
                    </linearGradient>
                </defs>

                {/* Glossy outer track */}
                <circle
                    cx="50"
                    cy="50"
                    r={r}
                    fill="none"
                    stroke="#e2e8f0"
                    strokeWidth="11"
                />

                {automated > 0 && (
                    <circle
                        className="r3d-ring-arc"
                        cx="50"
                        cy="50"
                        r={r}
                        fill="none"
                        stroke="url(#r3dReadyGrad)"
                        strokeWidth="11"
                        strokeDasharray={`${dashA} ${c}`}
                        strokeDashoffset={offsetA}
                        transform="rotate(-90 50 50)"
                        strokeLinecap="round"
                    />
                )}

                {review > 0 && (
                    <circle
                        className="r3d-ring-arc"
                        cx="50"
                        cy="50"
                        r={r}
                        fill="none"
                        stroke="url(#r3dReviewGrad)"
                        strokeWidth="11"
                        strokeDasharray={`${dashR} ${c}`}
                        strokeDashoffset={offsetR}
                        transform="rotate(-90 50 50)"
                        strokeLinecap="round"
                    />
                )}

                {manual > 0 && (
                    <circle
                        className="r3d-ring-arc"
                        cx="50"
                        cy="50"
                        r={r}
                        fill="none"
                        stroke="url(#r3dManualGrad)"
                        strokeWidth="11"
                        strokeDasharray={`${dashM} ${c}`}
                        strokeDashoffset={offsetM}
                        transform="rotate(-90 50 50)"
                        strokeLinecap="round"
                    />
                )}

                <text x="50" y="48" textAnchor="middle" fontSize="17" fontWeight="900" fill="#0f172a">
                    {readyPct}%
                </text>
                <text x="50" y="61" textAnchor="middle" fontSize="7" fontWeight="800" fill="#059669" letterSpacing="0.04em">
                    Ready
                </text>
            </svg>
        </div>
    );
}

/**
 * Category Readiness Mini Card
 */
export function CategoryReadinessCard({ category }) {
    const pct = Number.isFinite(category.pct) ? category.pct : 0;
    const total = Number(category.total || 0);
    const autoCount = Number(category.autoCount || 0);

    let barColor = 'linear-gradient(90deg, #10b981, #34d399)';
    let pctColor = '#059669';

    if (total > 0 && pct === 0) {
        barColor = 'linear-gradient(90deg, #ef4444, #f87171)';
        pctColor = '#dc2626';
    } else if (pct < 90) {
        barColor = 'linear-gradient(90deg, #f59e0b, #fbbf24)';
        pctColor = '#d97706';
    }

    return (
        <div className="r3d-cat-card">
            <div className="r3d-cat-card-top">
                <div className="r3d-cat-icon-box" style={{ background: category.badgeBg }}>
                    {category.icon}
                </div>
                <span className="r3d-cat-name">{category.label}</span>
                <strong className="r3d-cat-pct" style={{ color: pctColor }}>
                    {pct}%
                </strong>
            </div>
            <div className="r3d-cat-bar-track">
                <div
                    className="r3d-cat-bar-fill"
                    style={{ width: `${pct}%`, background: barColor }}
                />
            </div>
            <div className="r3d-cat-sub">
                {autoCount} of {total} ready
            </div>
        </div>
    );
}

/**
 * Deliverable Technology Card (Backend / Frontend / Database)
 */
export function DeliverableTechCard({ variant, title, count, unit, techLabel, icon }) {
    return (
        <div className={`r3d-tech-card ${variant}`}>
            <div className={`r3d-tech-icon-3d ${variant === 'backend' ? 'purple' : variant === 'frontend' ? 'cyan' : 'gold'}`}>
                {icon}
            </div>
            <div className="r3d-tech-info">
                <div className="r3d-tech-name">{title}</div>
                <div className="r3d-tech-count">
                    {count} <small>{unit}</small>
                </div>
                <div className="r3d-tech-sub" title={techLabel}>{techLabel}</div>
            </div>
        </div>
    );
}

/**
 * 3D Cylindrical Podium Card for Source Access Objects
 */
export function SourceObjectPodium3D({ label, value = 0, colorClass = 'purple', icon }) {
    return (
        <div className="r3d-podium-item">
            <div className={`r3d-podium-float-icon ${colorClass}`}>
                {icon}
            </div>
            <div className={`r3d-cylinder-wrap ${colorClass}`}>
                <div className="r3d-cylinder-top" />
                <div className="r3d-cylinder-body">
                    <div className="r3d-podium-count">{value}</div>
                    <div className="r3d-podium-label">{label}</div>
                </div>
            </div>
        </div>
    );
}


/**
 * 3D Migration Overview Hero Banner
 */
export function HeroMigrationBanner3D({
    readinessPct = null,
    automatedCount = null,
    totalObjCount = null,
    totalFilesGenerated = null,
    migrationStatus = 'pending',
    onViewMappings,
    showPreview = false,
    onTogglePreview,
    hasFrontend = true,
    onSideBySide,
    onPushToGit,
    onDownloadZip,
    hasTargetJob = false,
}) {
    const statusLabels = {
        loading: 'Loading migration results',
        complete: 'Migration complete',
        partial: 'Partial migration results',
        failed: 'Migration failed',
        pending: 'Awaiting migration results',
    };
    const status = Object.prototype.hasOwnProperty.call(statusLabels, migrationStatus)
        ? migrationStatus
        : 'pending';
    const safePct = Number.isFinite(readinessPct)
        ? Math.max(0, Math.min(100, Math.round(readinessPct)))
        : null;
    const objectCountsAvailable = Number.isFinite(automatedCount) && Number.isFinite(totalObjCount);
    const statusLabel = statusLabels[status];

    return (
        <div className={`r3d-hero-banner r3d-hero-banner--${status}`}>
            {/* Top-Right Action Buttons */}
            <div className="r3d-hero-actions-bar">
                <HeroActionButton variant="purple" onClick={onViewMappings}>
                    <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
                        <rect x="3" y="3" width="7" height="7" rx="1" />
                        <rect x="14" y="3" width="7" height="7" rx="1" />
                        <rect x="14" y="14" width="7" height="7" rx="1" />
                        <rect x="3" y="14" width="7" height="7" rx="1" />
                    </svg>
                    View Components &amp; Mappings
                </HeroActionButton>

                {hasFrontend && (
                    <HeroActionButton variant="blue" onClick={onTogglePreview}>
                        <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
                            <rect x="2" y="3" width="20" height="14" rx="2" />
                            <line x1="8" y1="21" x2="16" y2="21" />
                            <line x1="12" y1="17" x2="12" y2="21" />
                        </svg>
                        {showPreview ? 'Hide UI Preview' : 'Show UI Preview'}
                    </HeroActionButton>
                )}

                <HeroActionButton
                    variant="glass"
                    onClick={onSideBySide}
                    disabled={!hasTargetJob}
                    title="Compare each Access object with the code generated from it"
                >
                    <svg aria-hidden="true" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M3 8h14m0 0-3-3m3 3-3 3M21 16H7m0 0 3-3m-3 3 3 3" />
                    </svg>
                    Side-by-side
                </HeroActionButton>

                <HeroActionButton
                    variant="glass"
                    onClick={onPushToGit}
                    disabled={!hasTargetJob}
                    title="Commit and push the generated project to a git repository"
                >
                    <svg aria-hidden="true" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <circle cx="6" cy="4" r="2" />
                        <circle cx="18" cy="7" r="2" />
                        <circle cx="18" cy="17" r="2" />
                        <path d="M6 6v14m0-7c0-4 3-6 7-6h3m-10 6c0 2 2 4 5 4h3" />
                    </svg>
                    Push to Git
                </HeroActionButton>

                <HeroActionButton variant="purple" onClick={onDownloadZip}>
                    <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                        <polyline points="7 10 12 15 17 10" />
                        <line x1="12" y1="15" x2="12" y2="3" />
                    </svg>
                    Download ZIP
                </HeroActionButton>
            </div>

            {/* 4-Section Horizontal Hero Body */}
            <div className="r3d-hero-body">
                {/* Section 1: Migration Overview Text */}
                <div className="r3d-hero-text">
                    <span className="r3d-hero-pill">ACCESS-TO-JAVA MIGRATION</span>
                    <h1 className="r3d-hero-heading">Migration Overview</h1>
                    <p className="r3d-hero-desc">
                        Results, readiness, generated artifacts, and next actions for your application migration.
                    </p>
                    <span className={`r3d-hero-status r3d-hero-status--${status}`} role="status">
                        <span className="r3d-hero-status-dot" aria-hidden="true" />
                        {statusLabel}
                    </span>
                </div>

                <MigrationIllustration3D />

                {/* Section 3: Neon Readiness Indicator */}
                <MigrationReadinessIndicator percentage={safePct} />

                {/* Section 4: Vertically Stacked Statistics Cards */}
                <div className="r3d-hero-stats-col">
                    <HeroMetricCard
                        variant="purple"
                        value={objectCountsAvailable ? automatedCount : '—'}
                        suffix={objectCountsAvailable ? ` of ${totalObjCount}` : ' objects'}
                        label="Objects converted to modern stack"
                        icon={(
                            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                                <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
                                <polyline points="3.27 6.96 12 12.01 20.73 6.96" />
                                <line x1="12" y1="22.08" x2="12" y2="12" />
                            </svg>
                        )}
                    />
                    <HeroMetricCard
                        variant="blue"
                        value={Number.isFinite(totalFilesGenerated) ? totalFilesGenerated : '—'}
                        label="Generated files"
                        icon={(
                            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                                <polyline points="14 2 14 8 20 8" />
                                <line x1="16" y1="13" x2="8" y2="13" />
                                <line x1="16" y1="17" x2="8" y2="17" />
                            </svg>
                        )}
                    />
                </div>
            </div>
        </div>
    );
}

function HeroActionButton({ variant, onClick, disabled = false, title, children }) {
    return (
        <button
            type="button"
            className={`r3d-hero-btn ${variant}`}
            onClick={onClick}
            disabled={disabled}
            title={title}
        >
            {children}
        </button>
    );
}

function MigrationIllustration3D() {
    return (
        <div className="r3d-hero-stage" aria-hidden="true">
            <div className="r3d-neon-floor-ring" />
            <svg viewBox="0 0 360 140" className="r3d-hero-svg-scene">
                <defs>
                    <linearGradient id="accBodyGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stopColor="#f472e6" />
                        <stop offset="55%" stopColor="#c72c48" />
                        <stop offset="100%" stopColor="#881337" />
                    </linearGradient>
                    <linearGradient id="accSideGrad" x1="0%" y1="0%" x2="0%" y2="100%">
                        <stop offset="0%" stopColor="#fda4af" />
                        <stop offset="100%" stopColor="#9f1239" />
                    </linearGradient>
                    <linearGradient id="accDbGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                        <stop offset="0%" stopColor="#be123c" />
                        <stop offset="45%" stopColor="#fb7185" />
                        <stop offset="100%" stopColor="#9f1239" />
                    </linearGradient>
                    <linearGradient id="chevGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                        <stop offset="0%" stopColor="#ffffff" />
                        <stop offset="55%" stopColor="#e2deff" />
                        <stop offset="100%" stopColor="#287bff" />
                    </linearGradient>
                    <linearGradient id="platGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stopColor="#b8c9ff" />
                        <stop offset="50%" stopColor="#6945f5" />
                        <stop offset="100%" stopColor="#287bff" />
                    </linearGradient>
                    <linearGradient id="glassPanelGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stopColor="rgba(255,255,255,0.92)" />
                        <stop offset="100%" stopColor="rgba(226,222,255,0.72)" />
                    </linearGradient>
                </defs>

                <g className="r3d-float-access">
                    <rect x="26" y="22" width="64" height="78" rx="14" fill="url(#accSideGrad)" />
                    <rect x="32" y="22" width="62" height="76" rx="13" fill="url(#accBodyGrad)" stroke="rgba(255,255,255,0.65)" strokeWidth="1.5" />
                    <rect x="40" y="42" width="28" height="36" rx="5" fill="#9f1239" stroke="rgba(255,255,255,0.45)" strokeWidth="1" />
                    <text x="54" y="67" textAnchor="middle" fontSize="20" fontWeight="900" fill="#ffffff">A</text>
                    <path d="M72 44 v36 c0 5 12 9 26 9 s26-4 26-9 V44" fill="url(#accDbGrad)" stroke="rgba(255,255,255,0.5)" strokeWidth="1.2" />
                    <ellipse cx="98" cy="44" rx="26" ry="8" fill="#fecdd3" stroke="#ffffff" strokeWidth="1.2" />
                    <path d="M72 56 c0 5 12 8 26 8 s26-3 26-8" fill="none" stroke="rgba(255,255,255,0.45)" strokeWidth="1.2" />
                    <path d="M72 68 c0 5 12 8 26 8 s26-3 26-8" fill="none" stroke="rgba(255,255,255,0.45)" strokeWidth="1.2" />
                </g>

                <g transform="translate(138, 52)">
                    <path className="r3d-chev-1" d="M0 0 L10 10 L0 20 L6 20 L16 10 L6 0 Z" fill="url(#chevGrad)" />
                    <path className="r3d-chev-2" d="M14 0 L24 10 L14 20 L20 20 L30 10 L20 0 Z" fill="url(#chevGrad)" />
                    <path className="r3d-chev-3" d="M28 0 L38 10 L28 20 L34 20 L44 10 L34 0 Z" fill="url(#chevGrad)" />
                </g>

                <g className="r3d-float-target">
                    <polygon points="188,108 262,88 336,108 262,128" fill="url(#platGrad)" opacity="0.9" />
                    <polygon points="196,98 262,80 328,98 262,116" fill="#e2deff" stroke="#ffffff" strokeWidth="1.2" />
                    <path d="M294 58 v26 c0 4 10 7 22 7 s22-3 22-7 V58" fill="#287bff" stroke="rgba(255,255,255,0.6)" strokeWidth="1" />
                    <ellipse cx="316" cy="58" rx="22" ry="6.5" fill="#93c5fd" stroke="#ffffff" strokeWidth="1" />
                    <g transform="skewY(6) translate(0, -16)">
                        <rect x="200" y="24" width="114" height="68" rx="13" fill="url(#glassPanelGrad)" stroke="#ffffff" strokeWidth="2" />
                        <path d="M207 31h58" stroke="rgba(255,255,255,0.9)" strokeWidth="2" strokeLinecap="round" />
                        <g transform="translate(216, 36)">
                            <path d="M14 26 c6 2 16 1 18-2 c-4 4-16 5-22 2 Z" fill="#ea580c" />
                            <path d="M12 21 c5 2 14 1 16-1 c-3 3-13 4-18 1 Z" fill="#2563eb" />
                            <path d="M20 4 c3 4-3 7 0 11 c-4-3 1-7 0-11 Z" fill="#ea580c" />
                            <text x="19" y="39" textAnchor="middle" fontSize="10" fontWeight="800" fill="#dc2626">Java</text>
                        </g>
                        <g transform="translate(278, 56)">
                            <circle cx="0" cy="0" r="3.2" fill="#0ea5e9" />
                            <ellipse cx="0" cy="0" rx="16" ry="6" fill="none" stroke="#0ea5e9" strokeWidth="1.8" />
                            <ellipse cx="0" cy="0" rx="16" ry="6" fill="none" stroke="#0ea5e9" strokeWidth="1.8" transform="rotate(60)" />
                            <ellipse cx="0" cy="0" rx="16" ry="6" fill="none" stroke="#0ea5e9" strokeWidth="1.8" transform="rotate(-60)" />
                        </g>
                    </g>
                </g>
            </svg>
        </div>
    );
}

function MigrationReadinessIndicator({ percentage }) {
    const radius = 44;
    const circumference = 2 * Math.PI * radius;
    const dash = percentage === null ? 0 : (percentage / 100) * circumference;

    return (
        <div className="r3d-neon-ring-group">
            <div
                className="r3d-neon-ring-wrap"
                role="img"
                aria-label={`Migration readiness ${percentage === null ? 'unavailable' : `${percentage}%`}`}
            >
                <svg viewBox="0 0 110 110" className="r3d-neon-ring-svg">
                    <defs>
                        <linearGradient id="neonRingGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                            <stop offset="0%" stopColor="#22d3ee" />
                            <stop offset="35%" stopColor="#287bff" />
                            <stop offset="70%" stopColor="#8b5cf6" />
                            <stop offset="100%" stopColor="#10b981" />
                        </linearGradient>
                        <radialGradient id="neonInnerBg" cx="50%" cy="40%" r="60%">
                            <stop offset="0%" stopColor="#312e81" />
                            <stop offset="100%" stopColor="#151336" />
                        </radialGradient>
                    </defs>
                    <circle cx="55" cy="55" r={radius} fill="url(#neonInnerBg)" stroke="rgba(255,255,255,0.28)" strokeWidth="10" />
                    <circle
                        className="r3d-neon-ring-progress"
                        cx="55"
                        cy="55"
                        r={radius}
                        fill="none"
                        stroke="url(#neonRingGrad)"
                        strokeWidth="10"
                        strokeDasharray={`${dash} ${circumference}`}
                        transform="rotate(-90 55 55)"
                        strokeLinecap="round"
                    />
                    <ellipse cx="55" cy="27" rx="31" ry="5" fill="rgba(255,255,255,0.08)" />
                    <text x="55" y="54" textAnchor="middle" fontSize="22" fontWeight="900" fill="#ffffff">
                        {percentage === null ? '—' : `${percentage}%`}
                    </text>
                    <text x="55" y="69" textAnchor="middle" fontSize="7.5" fontWeight="800" fill="#a5f3fc" letterSpacing="0.1em">
                        READINESS
                    </text>
                </svg>
            </div>
            <span className="r3d-readiness-note">
                Conversion readiness only · functional verification is separate
            </span>
        </div>
    );
}

function HeroMetricCard({ variant, value, suffix, label, icon }) {
    return (
        <div className="r3d-hero-stat-card">
            <div className={`r3d-stat-icon-box ${variant}`}>
                {icon}
            </div>
            <div className="r3d-hero-stat-content">
                <div className="r3d-stat-val">
                    {value}
                    {suffix && <small>{suffix}</small>}
                </div>
                <div className="r3d-stat-lbl">{label}</div>
            </div>
        </div>
    );
}


/**
 * Reusable Tier Badge & Specification Pill for Target Enterprise Architecture
 */
export function ArchitectureTierBadge({ tier, label, icon }) {
    return (
        <div className={`r3d-tier-badge ${tier}`}>
            <span>{icon}</span>
            <span>{label}</span>
        </div>
    );
}

export function ArchitectureSpecPill({ label, value }) {
    return (
        <span className="r3d-spec-pill">
            {label}: <strong>{value}</strong>
        </span>
    );
}
