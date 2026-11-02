import React, { useEffect, useState } from 'react';
import { useWizard } from '../../../context/WizardContext';

/**
 * Step 3: Conversion Configuration
 */
export default function Step3Configure() {
    const { state, actions } = useWizard();
    const { config, availableVersions } = state;
    const migrationScope = state.migrationScope || { frontend: true, backend: true, database: true };
    const [localConfig, setLocalConfig] = useState(config);

    // Filtered sidebar nav items based on migration scope
    const navItems = [
        ['project', '▤', 'Project settings', true],
        ['backend', '⚙', 'Backend (Spring Boot)', migrationScope.backend],
        ['frontend', '◫', 'Frontend (React)', migrationScope.frontend],
        ['database', '▦', 'Database (PostgreSQL)', migrationScope.database],
        ['auth', '▣', 'Authentication strategy', migrationScope.backend || migrationScope.frontend],
        ['reports', '↔', 'Reports & migration', migrationScope.database || migrationScope.backend],
        ['ui_style', '🎨', 'UI Design Style', migrationScope.frontend],
    ].filter(([_, __, ___, show]) => show);

    const [activeSection, setActiveSection] = useState(() => navItems[0]?.[0] || 'project');

    // Ensure active section is valid if migration scope changes
    useEffect(() => {
        if (!navItems.some(([key]) => key === activeSection)) {
            if (navItems.length > 0) {
                setActiveSection(navItems[0][0]);
            }
        }
    }, [migrationScope, activeSection]);

    // Sync local config with context
    useEffect(() => {
        setLocalConfig(config);
    }, [config]);

    const handleConfigChange = (key, value) => {
        const newConfig = { ...localConfig, [key]: value };
        setLocalConfig(newConfig);
        actions.updateConfig(newConfig);
    };

    // Java versions
    const javaVersions = [
        { value: 17, label: '17 LTS' },
        { value: 21, label: '21 LTS' },
        { value: 25, label: '25 LTS (Recommended)' },
    ];

    // Version lists
    const springBootVersions = availableVersions?.backend?.versions || ['4.1.0'];
    const reactVersions = availableVersions?.frontend?.versions || ['19.2.8'];
    const nodeVersions = availableVersions?.frontend?.node_versions || [20, 22, 24];
    const postgresVersions = availableVersions?.database?.versions || ['16', '17', '18'];

    // Dynamic Summary Items
    const summaryItems = [
        { icon: '🛡️', value: localConfig.project_name, label: 'Project Name', color: '#4338ca', bg: '#e0e7ff', show: true },
        { icon: '⚙️', value: localConfig.spring_boot_version, label: 'Spring Boot', color: '#0f766e', bg: '#ccfbf1', show: migrationScope.backend },
        { icon: '☕', value: `Java ${localConfig.java_version}`, label: 'Java Version', color: '#b45309', bg: '#fef3c7', show: migrationScope.backend },
        { icon: '⚛️', value: `React ${localConfig.react_version}`, label: 'React Version', color: '#0369a1', bg: '#e0f2fe', show: migrationScope.frontend },
        { icon: '🟢', value: `Node ${localConfig.node_version}`, label: 'Node.js', color: '#15803d', bg: '#dcfce7', show: migrationScope.frontend },
        { icon: '🐘', value: `PostgreSQL ${localConfig.postgres_version}`, label: 'Database', color: '#6d28d9', bg: '#ede9fe', show: migrationScope.database },
        { icon: '🔐', value: (localConfig.authentication_strategy || 'JWT').toUpperCase(), label: 'Auth Strategy', color: '#be123c', bg: '#ffe4e6', show: migrationScope.backend || migrationScope.frontend },
        { icon: '🔄', value: (localConfig.migration_strategy || 'flyway').charAt(0).toUpperCase() + (localConfig.migration_strategy || 'flyway').slice(1), label: 'Migration', color: '#0f766e', bg: '#ccfbf1', show: migrationScope.database || migrationScope.backend },
        { icon: '🎨', value: ({ classic: 'Classic', modern_dashboard: 'Modern', material: 'Material', exact: 'Exact', operations_workspace: 'Operations' })[localConfig.ui_style] || 'Classic', label: 'UI Style', color: '#7c3aed', bg: '#ede9fe', show: migrationScope.frontend },
    ].filter(item => item.show);

    return (
        <div className="strategy-page" style={{ paddingBottom: '2rem' }}>
            <div className="card-header strategy-heading" style={{ marginBottom: '1.25rem' }}>
                <h2 className="card-title">Conversion Configuration</h2>
                <p className="card-subtitle">
                    Choose the target stack for the generated application. Each choice below updates the build plan.
                </p>
            </div>

            {/* Target Scope Switcher / Filter Bar */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem', background: '#ffffff', padding: '0.85rem 1.25rem', borderRadius: '12px', border: '1px solid #e2e8f0', boxShadow: '0 1px 3px rgba(0,0,0,0.05)', flexWrap: 'wrap', gap: '0.75rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '0.8rem', fontWeight: 800, color: '#334155', textTransform: 'uppercase', letterSpacing: '0.04em' }}>Target Components Scope:</span>
                    <span style={{ fontSize: '0.72rem', color: '#64748b' }}>(Select components to include in target generation)</span>
                </div>
                <div style={{ display: 'flex', gap: '0.65rem' }}>
                    {[
                        { key: 'frontend', label: 'Frontend (React)', icon: '⚛️', color: '#0284c7', bg: '#e0f2fe' },
                        { key: 'backend', label: 'Backend (Spring Boot)', icon: '☕', color: '#d97706', bg: '#fef3c7' },
                        { key: 'database', label: 'Database (PostgreSQL)', icon: '🗄️', color: '#059669', bg: '#dcfce7' },
                    ].map(item => {
                        const isSelected = migrationScope[item.key];
                        return (
                            <button
                                key={item.key}
                                type="button"
                                onClick={() => {
                                    const activeCount = [migrationScope.frontend, migrationScope.backend, migrationScope.database].filter(Boolean).length;
                                    if (isSelected && activeCount <= 1) return; // keep at least 1 active
                                    actions.setMigrationScope({ [item.key]: !isSelected });
                                }}
                                style={{
                                    display: 'inline-flex',
                                    alignItems: 'center',
                                    gap: '0.45rem',
                                    padding: '0.4rem 0.85rem',
                                    borderRadius: '20px',
                                    fontSize: '0.82rem',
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
                                    width: '18px', height: '18px', borderRadius: '50%',
                                    background: isSelected ? item.color : '#cbd5e1',
                                    color: '#fff', fontSize: '0.65rem', display: 'inline-flex',
                                    alignItems: 'center', justifyContent: 'center', marginLeft: '0.2rem'
                                }}>
                                    {isSelected ? '✓' : '+'}
                                </span>
                            </button>
                        );
                    })}
                </div>
            </div>
            
            {/* Configuration Summary Banner — Stepper style */}
            <div style={{ marginTop: '0.5rem', padding: '1.5rem 2rem 1rem', borderRadius: '16px', background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                <h3 style={{ fontSize: '0.75rem', fontWeight: 800, color: '#3730a3', marginBottom: '1.75rem', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
                    ● Configuration Summary
                </h3>
                <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', position: 'relative' }}>

                    {summaryItems.map((item, idx, arr) => (
                        <div key={item.label} style={{ display: 'flex', alignItems: 'flex-start', flex: 1 }}>
                            {/* Step Item */}
                            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', flex: 1 }}>
                                {/* Circle */}
                                <div style={{
                                    width: '54px', height: '54px', borderRadius: '50%',
                                    background: item.bg, display: 'flex', alignItems: 'center', justifyContent: 'center',
                                    fontSize: '1.4rem', marginBottom: '0.6rem',
                                    border: `2px solid ${item.color}22`,
                                    boxShadow: `0 4px 12px ${item.color}22`
                                }}>
                                    {item.icon}
                                </div>
                                {/* Value */}
                                <div style={{ fontSize: '0.8rem', fontWeight: 700, color: item.color, marginBottom: '2px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: '90px' }}>
                                    {item.value}
                                </div>
                                {/* Label */}
                                <div style={{ fontSize: '0.65rem', color: '#94a3b8', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                                    {item.label}
                                </div>
                            </div>

                            {/* Arrow connector */}
                            {idx < arr.length - 1 && (
                                <div style={{ display: 'flex', alignItems: 'center', paddingTop: '16px', color: '#cbd5e1', flexShrink: 0 }}>
                                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                        <polyline points="9 18 15 12 9 6" />
                                    </svg>
                                </div>
                            )}
                        </div>
                    ))}
                </div>
            </div>

            <div className="strategy-layout" style={{ display: 'grid', gridTemplateColumns: '280px minmax(0, 1fr)', gap: 0, marginTop: '1.5rem' }}>
                <nav className="strategy-nav" aria-label="Configuration sections">
                    {navItems.map(([key, icon, label]) => (
                        <button
                            key={key}
                            type="button"
                            className={`strategy-nav-item ${activeSection === key ? 'active' : ''}`}
                            onClick={() => setActiveSection(key)}
                        >
                            <span className="strategy-nav-icon">{icon}</span>
                            <span>{label}</span>
                            <span className="strategy-nav-status" aria-hidden="true">●</span>
                        </button>
                    ))}
                </nav>
                <div className="strategy-panel">
                    <div className="strategy-panel-header">
                        <h3>{[
                            ['project', 'Project settings'],
                            ['backend', 'Backend - Spring Boot'],
                            ['frontend', 'Frontend - React'],
                            ['database', 'Database - PostgreSQL'],
                            ['auth', 'Authentication strategy'],
                            ['reports', 'Reports & migration'],
                            ['ui_style', 'UI Design Style'],
                        ].find(([key]) => key === activeSection)?.[1]}</h3>
                        <p>Configure the selected target for your generated application.</p>
                    </div>
                {/* Project Settings */}
                {activeSection === 'project' && <div className="card" style={{ padding: '1.5rem', borderRadius: '12px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem', color: '#4338ca' }}>
                        <span style={{ fontSize: '1.25rem' }}>📝</span>
                        <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0 }}>Project Settings</h3>
                    </div>

                    <div className="form-group">
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b' }}>Project Name</label>
                        <input
                            type="text"
                            className="form-control"
                            value={localConfig.project_name}
                            onChange={(e) => handleConfigChange('project_name', e.target.value)}
                            placeholder="ConvertedApplication"
                            style={{ padding: '0.6rem 0.85rem' }}
                        />
                    </div>

                    <div className="form-group" style={{ marginBottom: 0 }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b' }}>Base Java Package</label>
                        <input
                            type="text"
                            className="form-control"
                            value={localConfig.base_package}
                            onChange={(e) => handleConfigChange('base_package', e.target.value)}
                            placeholder="com.generated.app"
                            style={{ padding: '0.6rem 0.85rem' }}
                        />
                    </div>
                </div>}

                {/* Backend Configuration */}
                {activeSection === 'backend' && <div className="card" style={{ padding: '1.5rem', borderRadius: '12px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem', color: '#4338ca' }}>
                        <span style={{ fontSize: '1.25rem' }}>☕</span>
                        <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0 }}>Backend (Spring Boot)</h3>
                    </div>

                    <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', alignItems: 'center' }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b', marginBottom: 0 }}>Framework</label>
                        <select className="form-control" value="spring-boot" disabled style={{ background: '#f8fafc' }}>
                            <option>Spring Boot</option>
                        </select>
                    </div>

                    <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', alignItems: 'center' }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b', marginBottom: 0 }}>Spring Boot Version</label>
                        <select
                            className="form-control"
                            value={localConfig.spring_boot_version}
                            onChange={(e) => handleConfigChange('spring_boot_version', e.target.value)}
                        >
                            {springBootVersions.map(v => <option key={v} value={v}>{v}</option>)}
                        </select>
                    </div>

                    <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', alignItems: 'center', marginBottom: 0 }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b', marginBottom: 0 }}>Java Version</label>
                        <select
                            className="form-control"
                            value={localConfig.java_version}
                            onChange={(e) => handleConfigChange('java_version', parseInt(e.target.value, 10))}
                        >
                            {javaVersions.map(v => <option key={v.value} value={v.value}>{v.label}</option>)}
                        </select>
                    </div>
                </div>}

                {/* Frontend Configuration */}
                {activeSection === 'frontend' && <div className="card" style={{ padding: '1.5rem', borderRadius: '12px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem', color: '#4338ca' }}>
                        <span style={{ fontSize: '1.25rem' }}>⚛️</span>
                        <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0 }}>Frontend (React)</h3>
                    </div>

                    <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', alignItems: 'center' }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b', marginBottom: 0 }}>Framework</label>
                        <select className="form-control" value="react" disabled style={{ background: '#f8fafc' }}>
                            <option>React</option>
                        </select>
                    </div>

                    <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', alignItems: 'center' }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b', marginBottom: 0 }}>React Version</label>
                        <select
                            className="form-control"
                            value={localConfig.react_version}
                            onChange={(e) => handleConfigChange('react_version', e.target.value)}
                        >
                            {reactVersions.map(v => <option key={v} value={v}>{v}</option>)}
                        </select>
                    </div>

                    <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', alignItems: 'center' }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b', marginBottom: 0 }}>Node.js Version</label>
                        <select
                            className="form-control"
                            value={localConfig.node_version}
                            onChange={(e) => handleConfigChange('node_version', parseInt(e.target.value, 10))}
                        >
                            {nodeVersions.map(v => <option key={v} value={v}>{v} {v === 24 ? '(LTS)' : ''}</option>)}
                        </select>
                    </div>

                    <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', alignItems: 'center', marginBottom: 0 }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b', marginBottom: 0 }}>Build Tool</label>
                        <select className="form-control" value="vite" disabled style={{ background: '#f8fafc' }}>
                            <option>Vite 8.1+</option>
                        </select>
                    </div>
                </div>}

                {/* Database Configuration */}
                {activeSection === 'database' && <div className="card" style={{ padding: '1.5rem', borderRadius: '12px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem', color: '#4338ca' }}>
                        <span style={{ fontSize: '1.25rem' }}>🗄️</span>
                        <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0 }}>Database (PostgreSQL)</h3>
                    </div>

                    <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', alignItems: 'center' }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b', marginBottom: 0 }}>Database Engine</label>
                        <select className="form-control" value="postgresql" disabled style={{ background: '#f8fafc' }}>
                            <option>PostgreSQL</option>
                        </select>
                    </div>

                    <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', alignItems: 'center', marginBottom: 0 }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b', marginBottom: 0 }}>PostgreSQL Version</label>
                        <select
                            className="form-control"
                            value={localConfig.postgres_version}
                            onChange={(e) => handleConfigChange('postgres_version', e.target.value)}
                        >
                            {postgresVersions.map(v => <option key={v} value={v}>{v} {v === '18' ? '(Latest)' : ''}</option>)}
                        </select>
                    </div>
                </div>}

                {/* Authentication Strategy */}
                {activeSection === 'auth' && <div className="card" style={{ padding: '1.5rem', borderRadius: '12px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem', color: '#4338ca' }}>
                        <span style={{ fontSize: '1.25rem' }}>🔗</span>
                        <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0 }}>Authentication Strategy</h3>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                        {[
                            { value: 'jwt', label: 'JWT (JSON Web Tokens)' },
                            { value: 'session', label: 'Session/Cookie' },
                            { value: 'oauth2', label: 'OAuth 2.0 / OIDC' }
                        ].map((strategy) => (
                            <label key={strategy.value} style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', cursor: 'pointer' }}>
                                <input
                                    type="radio"
                                    name="auth"
                                    checked={localConfig.authentication_strategy === strategy.value}
                                    onChange={() => handleConfigChange('authentication_strategy', strategy.value)}
                                    style={{ width: '18px', height: '18px', accentColor: '#4338ca' }}
                                />
                                <span style={{ fontSize: '0.9rem', fontWeight: 500, color: '#1e293b' }}>{strategy.label}</span>
                            </label>
                        ))}
                    </div>
                </div>}

                {/* Reports & Migration Strategy */}
                {activeSection === 'reports' && <div className="card" style={{ padding: '1.5rem', borderRadius: '12px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem', color: '#4338ca' }}>
                        <span style={{ fontSize: '1.25rem' }}>🔄</span>
                        <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0 }}>Reports & Migration</h3>
                    </div>

                    <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', alignItems: 'center' }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b', marginBottom: 0 }}>Report Strategy</label>
                        <select
                            className="form-control"
                            value={localConfig.report_strategy}
                            onChange={(e) => handleConfigChange('report_strategy', e.target.value)}
                        >
                            <option value="pdf">PDF Reports</option>
                            <option value="excel">Excel Reports</option>
                            <option value="html">HTML Reports</option>
                        </select>
                    </div>

                    <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', alignItems: 'center', marginBottom: 0 }}>
                        <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', color: '#64748b', marginBottom: 0 }}>Migration Strategy</label>
                        <select
                            className="form-control"
                            value={localConfig.migration_strategy}
                            onChange={(e) => handleConfigChange('migration_strategy', e.target.value)}
                        >
                            <option value="flyway">Flyway</option>
                            <option value="liquibase">Liquibase</option>
                            <option value="hibernate">Hibernate Auto</option>
                        </select>
                    </div>
                </div>}

                {/* UI Design Style */}
                {activeSection === 'ui_style' && <div className="card" style={{ padding: '1.5rem', borderRadius: '12px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem', color: '#7c3aed' }}>
                        <span style={{ fontSize: '1.25rem' }}>🎨</span>
                        <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0 }}>UI Design Style</h3>
                    </div>

                    <p style={{ fontSize: '0.85rem', color: '#64748b', marginBottom: '1.25rem', lineHeight: '1.6' }}>
                        Choose the visual design style for the generated React application. This transforms the same functional code into different UI aesthetics.
                    </p>

                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem', marginBottom: '1.5rem' }}>
                        {[
                            {
                                key: 'classic',
                                name: 'Classic Enterprise',
                                desc: 'Clean top navigation, traditional tables, blue/gray palette',
                                emoji: '🏢',
                                color: '#3b82f6',
                                bg: 'linear-gradient(135deg, #dbeafe, #eff6ff)',
                            },
                            {
                                key: 'modern_dashboard',
                                name: 'Modern Dashboard',
                                desc: 'Dark sidebar, card-based layouts, gradient accents, stat widgets',
                                emoji: '🌙',
                                color: '#6366f1',
                                bg: 'linear-gradient(135deg, #1e1b4b, #312e81)',
                                darkText: true,
                            },
                            {
                                key: 'material',
                                name: 'Material Design',
                                desc: 'Google Material-inspired with elevation shadows, outlined inputs, FABs',
                                emoji: '📐',
                                color: '#1976d2',
                                bg: 'linear-gradient(135deg, #e3f2fd, #bbdefb)',
                            },
                            {
                                key: 'exact',
                                name: 'Exact Layout (Access replica)',
                                desc: '1:1 pixel-perfect replication of MS Access layouts using absolute positioning.',
                                emoji: '🎯',
                                color: '#d97706',
                                bg: 'linear-gradient(135deg, #fef3c7, #fde68a)',
                            },
                            {
                                key: 'operations_workspace',
                                name: 'Operations Workspace',
                                desc: 'Access-to-web translation: sectioned workspaces, record rail, detail panels, and report views.',
                                emoji: '▦',
                                color: '#0b3b82',
                                bg: 'linear-gradient(135deg, #e8f0fb, #f8fbff)',
                            },
                        ].map(style => (
                            <button
                                key={style.key}
                                type="button"
                                onClick={() => handleConfigChange('ui_style', style.key)}
                                style={{
                                    padding: '1.25rem',
                                    borderRadius: '12px',
                                    border: localConfig.ui_style === style.key
                                        ? `2px solid ${style.color}`
                                        : '2px solid #e2e8f0',
                                    background: localConfig.ui_style === style.key ? style.bg : '#ffffff',
                                    cursor: 'pointer',
                                    textAlign: 'left',
                                    transition: 'all 0.2s',
                                    position: 'relative',
                                    boxShadow: localConfig.ui_style === style.key
                                        ? `0 4px 12px ${style.color}33`
                                        : '0 1px 3px rgba(0,0,0,0.06)',
                                }}
                            >
                                {localConfig.ui_style === style.key && (
                                    <span style={{
                                        position: 'absolute', top: '8px', right: '8px',
                                        background: style.color, color: 'white',
                                        borderRadius: '50%', width: '20px', height: '20px',
                                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                                        fontSize: '0.65rem', fontWeight: 800,
                                    }}>✓</span>
                                )}
                                <div style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>{style.emoji}</div>
                                <div style={{
                                    fontSize: '0.85rem', fontWeight: 700, marginBottom: '0.35rem',
                                    color: style.darkText && localConfig.ui_style === style.key ? '#e2e8f0' : '#1e293b',
                                }}>
                                    {style.name}
                                </div>
                                <div style={{
                                    fontSize: '0.7rem', lineHeight: '1.4',
                                    color: style.darkText && localConfig.ui_style === style.key ? '#94a3b8' : '#64748b',
                                }}>
                                    {style.desc}
                                </div>
                            </button>
                        ))}
                    </div>

                    <div style={{ borderTop: '1px solid #e2e8f0', paddingTop: '1.25rem', marginTop: '0.5rem' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}>
                            <span style={{ fontSize: '0.9rem' }}>🤖</span>
                            <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#1e293b' }}>LLM-Assisted Layout</span>
                        </div>
                        <p style={{ fontSize: '0.78rem', color: '#64748b', marginBottom: '1rem', lineHeight: '1.5' }}>
                            For complex forms, the LLM can determine optimal page layouts and component grouping.
                            Automatic mode uses the LLM only for ambiguous forms; Fully Leverage LLM uses it for all screens.
                        </p>
                        <div style={{ display: 'flex', gap: '0.5rem' }}>
                            {[
                                { key: 'automatic', label: 'Automatic', desc: 'Smart: LLM only for complex forms' },
                                { key: 'deterministic', label: 'No LLM', desc: 'Purely rule-based transformation' },
                                { key: 'llm', label: 'Fully Leverage LLM', desc: 'LLM plans all screen layouts' },
                            ].map(mode => (
                                <button
                                    key={mode.key}
                                    type="button"
                                    onClick={() => handleConfigChange('ui_reasoning', mode.key)}
                                    style={{
                                        padding: '0.6rem 1rem',
                                        borderRadius: '8px',
                                        border: localConfig.ui_reasoning === mode.key
                                            ? '2px solid #7c3aed'
                                            : '1px solid #e2e8f0',
                                        background: localConfig.ui_reasoning === mode.key ? '#f5f3ff' : '#fff',
                                        cursor: 'pointer',
                                        flex: 1,
                                        textAlign: 'center',
                                    }}
                                >
                                    <div style={{ fontSize: '0.8rem', fontWeight: 700, color: localConfig.ui_reasoning === mode.key ? '#7c3aed' : '#475569' }}>
                                        {mode.label}
                                    </div>
                                    <div style={{ fontSize: '0.65rem', color: '#94a3b8', marginTop: '2px' }}>
                                        {mode.desc}
                                    </div>
                                </button>
                            ))}
                        </div>
                    </div>
                </div>}
            </div>
            </div>

        </div>
    );
}
