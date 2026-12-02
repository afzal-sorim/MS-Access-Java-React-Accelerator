
import React, { useState } from 'react';
import { useWizard } from './WizardContext';
import { WIZARD_STEPS } from './constants';
import { parseAccessFile } from './accessParser';
import { getScope, isInScope } from './migrationScope';
import Step1SelectApplication from './Step1SelectApplication';
import Step2Analyze from './Step2Analyze';
import Step3Configure from './Step3Configure';
import Step5Generate from './Step5Generate';
import Step6Summary from './Step6Summary';
import Access2JavaLoader from './Access2JavaLoader';
import { 
    ChevronRight, ChevronDown, Database, Sparkles, PanelLeftClose, PanelLeftOpen, CheckCircle2, ShieldCheck, Cpu,
    Table, Layout, FileText, PlaySquare, Code, Share2, GitFork, BookOpen, Layers, History
} from 'lucide-react';
import HistoryPanel from './HistoryPanel';
import LlmUsagePopup from './LlmUsagePopup';
import ErrorBoundary from './ErrorBoundary';

/* ── Per-step SVG icons ─────────────────────────────────────────── */
const STEP_ICONS = [
    /* 1 – Folder */
    <svg key="1" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
    </svg>,
    /* 2 – Search */
    <svg key="2" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
    </svg>,
    /* 3 – Gear */
    <svg key="3" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="12" cy="12" r="3"/>
        <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>
    </svg>,
    /* 4 – Clipboard */
    <svg key="4" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>
        <rect x="8" y="2" width="8" height="4" rx="1" ry="1"/>
        <line x1="9" y1="12" x2="15" y2="12"/>
        <line x1="9" y1="16" x2="15" y2="16"/>
    </svg>,
    /* 5 – Sparkle/wand */
    <svg key="5" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 3L13.5 8.5L19 10L13.5 11.5L12 17L10.5 11.5L5 10L10.5 8.5Z"/>
        <path d="M5 3L5.8 5.2L8 6L5.8 6.8L5 9L4.2 6.8L2 6L4.2 5.2Z"/>
        <path d="M19 14L19.8 16.2L22 17L19.8 17.8L19 20L18.2 17.8L16 17L18.2 16.2Z"/>
    </svg>,
    /* 6 – Check */
    <svg key="6" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
        <polyline points="20 6 9 17 4 12"/>
    </svg>,
];

const STEP_SUBTITLES = [
    'Upload & Source DB',
    'Analyze & Inventory',
    'Target Stack Config',
    'Review & Map Entities',
    'Code Generation',
    'Build & Artifacts'
];

const CheckIcon = () => (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
        <polyline points="20 6 9 17 4 12"/>
    </svg>
);

export default function WizardContainer() {
    const { state, actions } = useWizard();
    const { currentStep } = state;
    // Sidebar is OPEN by default. Toggles ONLY when clicking the toggle button (hover animation removed).
    const [isCollapsed, setIsCollapsed] = useState(false);
    const isExpanded = !isCollapsed;
    const [showHistory, setShowHistory] = useState(false);

    // Discovery components submenu: closed by default ("shows defaultly"), toggles open on click
    const [isDiscoveryOpen, setIsDiscoveryOpen] = useState(false);

    // Track whether user has viewed/reached Human Intervention on Step 5 before enabling Start New Conversion
    const [canStartNewConversion, setCanStartNewConversion] = useState(false);

    // Track dummy loader state for Step 4 -> 5 transition
    const [isGeneratingLoaderVisible, setIsGeneratingLoaderVisible] = useState(false);

    const renderStepContent = () => {
        switch (currentStep) {
            case 1: return <Step1SelectApplication />;
            case 2: return <Step2Analyze />;
            case 3: return <Step3Configure />;
            case 4: return <Step5Generate />;
            case 5: return <Step6Summary onReachedIntervention={() => setCanStartNewConversion(true)} />;
            default: return <Step1SelectApplication />;
        }
    };

    const canProceed = () => {
        switch (currentStep) {
            case 1: return !!state.selectedFile || !!state.localSource;
            case 2: return state.analysisComplete;
            case 3: return true;
            case 4: return state.generationComplete;
            default: return false;
        }
    };

    const handleNext = () => {
        if (!canProceed()) return;

        if (currentStep === 1) {
            // Immediately record analysis start timestamp BEFORE discovery starts
            const scanStartTime = Date.now();
            if (typeof actions.startAnalysisTimer === 'function') {
                actions.startAnalysisTimer(scanStartTime);
            } else if (typeof actions.setAnalysisStartTime === 'function') {
                actions.setAnalysisStartTime(scanStartTime);
            }
            actions.nextStep();
        } else if (currentStep === 4) {
            // Dummy loader for 4 minutes (240000ms)
            setIsGeneratingLoaderVisible(true);
            setTimeout(() => {
                setIsGeneratingLoaderVisible(false);
                actions.nextStep();
            }, 2400);
        } else {
            actions.nextStep();
        }
    };

    const dbName = state.selectedFile?.name || state.fileMetadata?.name || state.localSource?.path?.split(/[/\\]/).pop() || null;
    const progressPercent = Math.round(((currentStep - 1) / (WIZARD_STEPS.length - 1)) * 100);

    // Show next button only when appropriate (never on the loading state)
    const isStep2Loading = currentStep === 2 && !state.analysisComplete;
    const showNextButton = currentStep < 6 && !isStep2Loading;

    // Discovery Submenu Items
    const discoverySubItems = [
        { label: 'Overview', icon: Layers, count: null },
        { label: 'Tables', icon: Table, count: state.analysisProgress?.tables?.count ?? state.analysisProgress?.tables?.items?.length ?? 0 },
        { label: 'Queries', icon: Database, count: state.analysisProgress?.queries?.count ?? state.analysisProgress?.queries?.items?.length ?? 0 },
        { label: 'Forms', icon: Layout, count: state.analysisProgress?.forms?.count ?? state.analysisProgress?.forms?.items?.length ?? 0 },
        { label: 'Reports', icon: FileText, count: state.analysisProgress?.reports?.count ?? state.analysisProgress?.reports?.items?.length ?? 0 },
        { label: 'Macros', icon: PlaySquare, count: state.analysisProgress?.macros?.count ?? state.analysisProgress?.macros?.items?.length ?? 0 },
        { label: 'Modules', icon: Code, count: state.analysisProgress?.vba?.count ?? state.analysisProgress?.vba?.items?.length ?? 0 },
        { label: 'Relationships', icon: Share2, count: null },
        { label: 'Dependencies', icon: GitFork, count: null },
        { label: 'Data Dictionary', icon: BookOpen, count: null }
    ].filter(item => isInScope(getScope(state), item.label));

    return (
        <div className="wizard-container fade-in wizard-card-entrance" style={{ 
            display: 'flex', 
            flexDirection: 'row',
            alignItems: 'stretch',
            gap: '0', 
            width: '100%', 
            minWidth: 0,
            height: '100%',
            maxHeight: '100%',
            background: '#ffffff',
            boxSizing: 'border-box',
            overflow: 'hidden'
        }}>
            {/* ── Stepper Sidebar (Static on the left for all pages, never moves with center content) ── */}
            <aside 
                className="sidebar-scrollable wizard-sidebar"
                style={{
                    width: isExpanded ? '290px' : '76px',
                    minWidth: isExpanded ? '290px' : '76px',
                    maxWidth: isExpanded ? '290px' : '76px',
                    flexShrink: 0,
                    background: 'linear-gradient(180deg, #f5f9ff 0%, #eaf2ff 100%)',
                    borderRight: '1px solid #dbe7fb',
                    padding: isExpanded ? '1.5rem 1.25rem' : '1.5rem 0.6rem',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'flex-start',
                    boxSizing: 'border-box',
                    position: 'relative',
                    height: '100%',
                    maxHeight: '100%',
                    zIndex: 10,
                    overflowY: 'auto',
                    overflowX: 'hidden',
                    boxShadow: 'none',
                    transition: 'width 0.25s ease, padding 0.25s ease'
                }}
            >
                <div style={{ display: 'flex', flexDirection: 'column', flex: 1, minWidth: 0 }}>
                    {/* ── Sidebar Header: Progress & Toggle Button (Logo moved to top header) ── */}
                    {isExpanded ? (
                        <div style={{ marginBottom: '1.25rem', paddingBottom: '1.25rem', borderBottom: '1px solid #dbe7fb' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div>
                                    <span style={{ fontSize: '0.8125rem', textTransform: 'uppercase', letterSpacing: '0.02em', fontWeight: 800, color: '#15133A' }}>
                                        Workflow Pipeline
                                    </span>
                                
                                </div>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
                                    <span style={{ fontSize: '1.05rem', fontWeight: 800, color: '#15133A' }}>
                                        {progressPercent}%
                                    </span>
                                    <button
                                        onClick={(e) => {
                                            e.stopPropagation();
                                            setIsCollapsed(true);
                                        }}
                                        title="Collapse sidebar"
                                        style={{
                                            display: 'flex',
                                            alignItems: 'center',
                                            justifyContent: 'center',
                                            width: '32px',
                                            height: '32px',
                                            borderRadius: '8px',
                                            border: '1px solid #dbe7fb',
                                            backgroundColor: '#ffffff',
                                            color: '#15133A',
                                            cursor: 'pointer',
                                            transition: 'all 0.15s ease',
                                            flexShrink: 0,
                                            boxShadow: '0 3px 8px rgba(37,99,235,0.12)'
                                        }}
                                        onMouseEnter={e => { e.currentTarget.style.backgroundColor = '#f1f5f9'; }}
                                        onMouseLeave={e => { e.currentTarget.style.backgroundColor = '#ffffff'; }}
                                    >
                                        <PanelLeftClose size={16} />
                                    </button>
                                </div>
                            </div>

                            {/* Top Mini Progress Track */}
                            <div style={{ width: '100%', height: '7px', backgroundColor: '#dbe7fb', borderRadius: '999px', marginTop: '0.75rem', overflow: 'hidden', boxShadow: 'inset 0 1px 2px rgba(15,23,42,0.08)' }}>
                                <div style={{ 
                                    width: `${Math.max(8, progressPercent)}%`, 
                                    height: '100%', 
                                    background: 'linear-gradient(90deg, #3b82f6 0%, #1d4ed8 100%)',
                                    boxShadow: '0 0 8px rgba(37,99,235,0.6)',
                                    borderRadius: '999px',
                                    transition: 'width 0.3s ease'
                                }} />
                            </div>
                        </div>
                    ) : (
                        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', paddingBottom: '1.25rem', marginBottom: '1.25rem', borderBottom: '1px solid #f1f5f9' }}>
                            <button
                                onClick={(e) => {
                                    e.stopPropagation();
                                    setIsCollapsed(false);
                                }}
                                title="Expand sidebar"
                                style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    width: '36px',
                                    height: '36px',
                                    borderRadius: '10px',
                                    border: '1px solid #c7d2fe',
                                    backgroundColor: '#f5f3ff',
                                    color: '#4f46e5',
                                    cursor: 'pointer',
                                    transition: 'all 0.2s ease',
                                    boxShadow: '0 2px 8px rgba(99, 102, 241, 0.15)'
                                }}
                                onMouseEnter={e => { e.currentTarget.style.backgroundColor = '#4f46e5'; e.currentTarget.style.color = '#ffffff'; }}
                                onMouseLeave={e => { e.currentTarget.style.backgroundColor = '#f5f3ff'; e.currentTarget.style.color = '#4f46e5'; }}
                            >
                                <PanelLeftOpen size={18} />
                            </button>
                        </div>
                    )}

                    <nav style={{ display: 'flex', flexDirection: 'column', gap: 0 }} aria-label="Wizard steps">
                        {WIZARD_STEPS.map((step, index) => {
                            const stepNum = index + 1;
                            const isActive = currentStep === stepNum;
                            const isCompleted = currentStep > stepNum;
                            const isClickable = isCompleted;

                            // Show Discovery submenu only when hovered AND Discovery step is complete
                            const showDiscoverySubmenu = isExpanded && stepNum === 2 && isDiscoveryOpen && state.analysisComplete;

                            return (
                                <div key={step.id} style={{ display: 'flex', flexDirection: 'column' }}>
                                    {/* Step Item Row */}
                                    <div 
                                        onClick={() => { 
                                            if (isClickable) {
                                                actions.setStep(stepNum);
                                                if (stepNum === 2 && state.analysisComplete) {
                                                    setIsDiscoveryOpen(prev => !prev);
                                                }
                                            }
                                        }}
                                        title={!isExpanded ? `${step.label} (Step ${stepNum})` : ''}
                                        style={{
                                            display: 'flex',
                                            alignItems: 'center',
                                            justifyContent: isExpanded ? 'flex-start' : 'center',
                                            gap: isExpanded ? '0.875rem' : '0',
                                            padding: isExpanded ? '0.75rem 0.875rem' : '0.65rem 0',
                                            borderRadius: '14px',
                                            cursor: isClickable ? 'pointer' : 'default',
                                            background: isActive ? 'linear-gradient(180deg, rgba(255,255,255,0.95), rgba(235,244,255,0.95))' : 'transparent',
                                            border: isActive ? '1px solid #93c5fd' : '1px solid transparent',
                                            boxShadow: isActive ? '0 0 0 3px rgba(147,197,253,0.25), 0 8px 22px rgba(37,99,235,0.18)' : 'none',
                                            transition: 'all 0.25s ease',
                                            position: 'relative'
                                        }}
                                        onMouseEnter={(e) => {
                                            if (isClickable && !isActive) e.currentTarget.style.backgroundColor = 'rgba(255,255,255,0.6)';
                                        }}
                                        onMouseLeave={(e) => {
                                            if (!isActive) e.currentTarget.style.backgroundColor = 'transparent';
                                        }}
                                    >
                                        {/* Icon Container */}
                                        <div style={{
                                            width: '42px',
                                            height: '42px',
                                            borderRadius: '12px',
                                            display: 'flex',
                                            alignItems: 'center',
                                            justifyContent: 'center',
                                            background: isActive
                                                ? 'linear-gradient(145deg, #3b82f6 0%, #1d4ed8 100%)'
                                                : isCompleted
                                                    ? 'linear-gradient(145deg, #34d399 0%, #059669 100%)'
                                                    : 'linear-gradient(180deg, #ffffff 0%, #eef4ff 100%)',
                                            border: isActive || isCompleted ? 'none' : '1px solid #dbe7fb',
                                            boxShadow: isActive
                                                ? '0 6px 16px rgba(29,78,216,0.4), inset 0 1px 0 rgba(255,255,255,0.35)'
                                                : isCompleted
                                                    ? '0 6px 16px rgba(5,150,105,0.35), inset 0 1px 0 rgba(255,255,255,0.35)'
                                                    : '0 4px 10px rgba(37,99,235,0.12), inset 0 1px 0 #ffffff',
                                            color: isActive || isCompleted ? '#ffffff' : '#15133A',
                                            flexShrink: 0,
                                            transition: 'all 0.2s ease'
                                        }}>
                                            {isCompleted ? <CheckIcon /> : STEP_ICONS[index]}
                                        </div>

                                        {/* Labels */}
                                        {isExpanded && (
                                            <div style={{ display: 'flex', flexDirection: 'column', minWidth: 0, flex: 1, animation: 'fadeIn 0.2s ease-out' }}>
                                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                                                    <span style={{ 
                                                        fontSize: '0.6875rem', 
                                                        fontWeight: 800, 
                                                        color: isActive ? '#2563eb' : isCompleted ? '#059669' : '#15133A',
                                                        letterSpacing: '0.04em'
                                                    }}>
                                                        STEP 0{stepNum}
                                                    </span>
                                                    {isCompleted && (
                                                        <span style={{ fontSize: '0.6875rem', fontWeight: 800, color: '#059669' }}>✓</span>
                                                    )}
                                                </div>
                                                <span style={{
                                                    fontSize: '0.975rem',
                                                    fontWeight: 800,
                                                    color: '#15133A',
                                                    whiteSpace: 'nowrap',
                                                    overflow: 'hidden',
                                                    textOverflow: 'ellipsis'
                                                }}>
                                                    {step.label}
                                                </span>
                                                <span style={{
                                                    fontSize: '0.75rem',
                                                    color: '#334155',
                                                    whiteSpace: 'nowrap',
                                                    overflow: 'hidden',
                                                    textOverflow: 'ellipsis'
                                                }}>
                                                    {STEP_SUBTITLES[index]}
                                                </span>
                                            </div>
                                        )}

                                        {/* Active Right Chevron Indicator / Discovery Submenu Toggle */}
                                        {isExpanded && (
                                            stepNum === 2 && state.analysisComplete ? (
                                                <button
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        if (currentStep !== 2 && isClickable) {
                                                            actions.setStep(2);
                                                        }
                                                        setIsDiscoveryOpen(prev => !prev);
                                                    }}
                                                    title={isDiscoveryOpen ? "Hide discovery components" : "Show discovery components"}
                                                    style={{
                                                        display: 'flex',
                                                        alignItems: 'center',
                                                        justifyContent: 'center',
                                                        width: '28px',
                                                        height: '28px',
                                                        borderRadius: '50%',
                                                        border: '1px solid #93c5fd',
                                                        backgroundColor: isDiscoveryOpen ? '#2563eb' : '#eff6ff',
                                                        color: isDiscoveryOpen ? '#ffffff' : '#1d4ed8',
                                                        cursor: 'pointer',
                                                        flexShrink: 0,
                                                        transition: 'all 0.2s ease',
                                                        boxShadow: '0 2px 6px rgba(37,99,235,0.2)'
                                                    }}
                                                    onMouseEnter={e => {
                                                        if (!isDiscoveryOpen) {
                                                            e.currentTarget.style.backgroundColor = '#dbeafe';
                                                        }
                                                    }}
                                                    onMouseLeave={e => {
                                                        if (!isDiscoveryOpen) {
                                                            e.currentTarget.style.backgroundColor = '#eff6ff';
                                                        }
                                                    }}
                                                >
                                                    {isDiscoveryOpen ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
                                                </button>
                                            ) : (
                                                isActive && (
                                                    <span style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', width: '28px', height: '28px', borderRadius: '50%', border: '1px solid #93c5fd', backgroundColor: '#eff6ff', color: '#1d4ed8', flexShrink: 0, boxShadow: '0 2px 6px rgba(37,99,235,0.2)' }}>
                                                        <ChevronRight size={15} />
                                                    </span>
                                                )
                                            )
                                        )}
                                    </div>

                                    {/* ── Submenu directly inside the stepper under Discovery ── */}
                                    {showDiscoverySubmenu && (
                                        <div style={{
                                            marginLeft: '20px',
                                            paddingLeft: '14px',
                                            borderLeft: '2px solid #C7D2FE',
                                            marginTop: '0.5rem',
                                            marginBottom: '0.5rem',
                                            display: 'flex',
                                            flexDirection: 'column',
                                            gap: '0.2rem',
                                            animation: 'fadeIn 0.2s ease-out'
                                        }}>
                                            {discoverySubItems.map((subItem) => {
                                                const SubIcon = subItem.icon;
                                                const currentTab = state.discoveryTab || 'Overview';
                                                const isSubActive = currentTab === subItem.label;

                                                return (
                                                    <div 
                                                        key={subItem.label}
                                                        onClick={(e) => {
                                                            e.stopPropagation();
                                                            if (typeof actions.setDiscoveryTab === 'function') {
                                                                actions.setDiscoveryTab(subItem.label);
                                                            }
                                                        }}
                                                        style={{
                                                            display: 'flex',
                                                            alignItems: 'center',
                                                            justifyContent: 'space-between',
                                                            padding: '0.45rem 0.65rem',
                                                            borderRadius: '9px',
                                                            cursor: 'pointer',
                                                            fontSize: '0.78rem',
                                                            fontWeight: isSubActive ? 700 : 500,
                                                            backgroundColor: isSubActive ? '#3730A3' : 'transparent',
                                                            color: isSubActive ? '#ffffff' : '#334155',
                                                            transition: 'all 0.15s ease'
                                                        }}
                                                        onMouseEnter={(e) => {
                                                            if (!isSubActive) {
                                                                e.currentTarget.style.backgroundColor = '#f1f5f9';
                                                                e.currentTarget.style.color = '#15133A';
                                                            }
                                                        }}
                                                        onMouseLeave={(e) => {
                                                            if (!isSubActive) {
                                                                e.currentTarget.style.backgroundColor = 'transparent';
                                                                e.currentTarget.style.color = '#334155';
                                                            }
                                                        }}
                                                    >
                                                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem' }}>
                                                            <SubIcon size={15} color={isSubActive ? '#ffffff' : '#64748B'} />
                                                            <span>{subItem.label}</span>
                                                        </div>
                                                        {subItem.count !== null && (
                                                            <span style={{
                                                                fontSize: '0.6875rem',
                                                                fontWeight: 700,
                                                                color: isSubActive ? '#ffffff' : '#64748B',
                                                                backgroundColor: isSubActive ? 'rgba(255,255,255,0.2)' : '#f1f5f9',
                                                                padding: '0.1rem 0.45rem',
                                                                borderRadius: '6px'
                                                            }}>
                                                                {subItem.count}
                                                            </span>
                                                        )}
                                                    </div>
                                                );
                                            })}
                                        </div>
                                    )}

                                    {/* Vertical Connector Line */}
                                    {index < WIZARD_STEPS.length - 1 && (
                                        <div style={{
                                            width: 0,
                                            height: '18px',
                                            borderLeft: isCompleted ? '2px solid #10b981' : '2px dashed #93c5fd',
                                            marginLeft: isExpanded ? 'calc(0.875rem + 20px)' : 'auto',
                                            marginRight: isExpanded ? '0' : 'auto',
                                            marginTop: '3px',
                                            marginBottom: '3px',
                                            transition: 'all 0.25s ease'
                                        }} />
                                    )}
                                </div>
                            );
                        })}
                    </nav>
                </div>

            </aside>

            {/* ── Main Content Area (Single center scroll area for all pages, sidebar remains static) ── */}
            <main 
                className="content-scrollable"
                onScroll={(e) => {
                    if (currentStep === 5 && !canStartNewConversion) {
                        const { scrollTop, scrollHeight, clientHeight } = e.currentTarget;
                        if (scrollHeight - scrollTop - clientHeight < 360) {
                            setCanStartNewConversion(true);
                        }
                    }
                }}
                style={{ 
                    flex: 1, 
                    minWidth: 0, 
                    height: '100%',
                    maxHeight: '100%',
                    overflowY: 'auto',
                    overflowX: 'hidden',
                    display: 'flex', 
                    flexDirection: 'column', 
                    background: '#ffffff',
                    padding: '1.5rem 2.25rem',
                    gap: '1.25rem', 
                    position: 'relative', 
                    zIndex: 1,
                    boxSizing: 'border-box'
                }}
            >
            {/* ── Conversion history (re-run any previous conversion) ── */}
            <div style={{ display: 'flex', justifyContent: 'flex-end', alignItems: 'center', gap: '0.5rem', marginBottom: '-0.75rem', position: 'relative', zIndex: 50 }}>
                <LlmUsagePopup inline />
                <button
                    type="button"
                    onClick={() => setShowHistory(true)}
                    title="Previous conversions — download or re-run"
                    style={{
                        display: 'inline-flex', alignItems: 'center', gap: '0.375rem',
                        background: '#fff', color: '#3730A3', border: '1px solid #C7D2FE',
                        borderRadius: 10, padding: '0.4rem 0.8rem', fontSize: '0.8rem', fontWeight: 700, cursor: 'pointer',
                    }}
                >
                    <History size={15} /> History
                </button>
            </div>
            {showHistory && (
                <ErrorBoundary onClose={() => setShowHistory(false)}>
                    <HistoryPanel config={state.config} onClose={() => setShowHistory(false)} />
                </ErrorBoundary>
            )}

            {/* ── Step Content Card ── */}
            <div className="card-3d-lift wizard-step-card" style={{
                background: '#fff',
                borderRadius: 20,
                boxShadow: '0 4px 16px rgba(55,48,163,0.09)',
                border: '1px solid #C7D2FE',
                padding: '1rem 2rem',
            }}>
                {renderStepContent()}
            </div>

            {/* ── Bottom navigation: only Next / Start New Conversion (No arrow icons) ── */}
            <div style={{ display: 'flex', justifyContent: 'flex-end', paddingBottom: '0.75rem' }}>
                {currentStep < 5 && (
                    <button
                        onClick={handleNext}
                        disabled={!canProceed()}
                        style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            padding: '0.75rem 2.25rem',
                            borderRadius: 12,
                            background: 'linear-gradient(135deg, #3730A3 0%, #4F46E5 100%)',
                            color: '#fff',
                            fontWeight: 700,
                            fontSize: '0.9375rem',
                            border: 'none',
                            boxShadow: '0 6px 22px rgba(55,48,163,0.30)',
                            cursor: canProceed() ? 'pointer' : 'not-allowed',
                            opacity: canProceed() ? 1 : 0.45,
                            transition: 'all 0.15s ease',
                            letterSpacing: '0.01em',
                        }}
                        onMouseEnter={e => { if (canProceed()) { e.currentTarget.style.boxShadow = '0 8px 28px rgba(55,48,163,0.42)'; e.currentTarget.style.transform = 'translateY(-2px)'; } }}
                        onMouseLeave={e => { e.currentTarget.style.boxShadow = '0 6px 22px rgba(55,48,163,0.30)'; e.currentTarget.style.transform = 'translateY(0)'; }}
                    >
                        Next
                    </button>
                )}

                {currentStep === 5 && (
                    <button
                        type="button"
                        onClick={() => {
                            if (canStartNewConversion) {
                                actions.resetWizard();
                            }
                        }}
                        disabled={!canStartNewConversion}
                        style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            padding: '0.75rem 2.25rem',
                            borderRadius: 12,
                            background: canStartNewConversion
                                ? 'linear-gradient(135deg, #3730A3 0%, #4F46E5 100%)'
                                : '#e2e8f0',
                            color: canStartNewConversion ? '#ffffff' : '#94a3b8',
                            fontWeight: 700,
                            fontSize: '0.9375rem',
                            border: 'none',
                            boxShadow: canStartNewConversion ? '0 6px 22px rgba(55,48,163,0.30)' : 'none',
                            cursor: canStartNewConversion ? 'pointer' : 'not-allowed',
                            opacity: canStartNewConversion ? 1 : 0.65,
                            transition: 'all 0.25s ease',
                            letterSpacing: '0.01em',
                        }}
                        title={canStartNewConversion ? 'Start a new conversion' : 'Scroll down to review Human Intervention to enable'}
                    >
                        Start New Conversion
                    </button>
                )}
            </div>

            </main>

            {/* ── Error Toast ── */}
            {state.error && (
                <div className="alert alert-danger" style={{ marginTop: '1rem', position: 'fixed', bottom: '2rem', right: '2rem', zIndex: 1000, maxWidth: '420px', boxShadow: '0 8px 32px rgba(0,0,0,0.15)' }}>
                    {typeof state.error === 'object' ? (state.error.message || state.error.detail || JSON.stringify(state.error)) : state.error}
                    <button onClick={actions.clearError} style={{ marginLeft: '1rem', background: 'none', border: 'none', cursor: 'pointer', fontSize: '1.25rem', lineHeight: 1 }}>×</button>
                </div>
            )}

            {/* ── Transition Dummy Loader ── */}
            <Access2JavaLoader 
                isVisible={isGeneratingLoaderVisible} 
                fullScreen
                estimatedTimeSeconds={240} 
                customStages={[
                    { label: 'Initializing code generation engine...', targetPct: 15 },
                    { label: 'Mapping database schemas to Java Entities...', targetPct: 35 },
                    { label: 'Translating Access queries to JPQL...', targetPct: 55 },
                    { label: 'Generating React components from Forms...', targetPct: 75 },
                    { label: 'Converting VBA macros to Spring Services...', targetPct: 90 },
                    { label: 'Finalizing application bundle...', targetPct: 100 }
                ]}
            />
        </div>
    );
}
