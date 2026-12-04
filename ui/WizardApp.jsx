import React from 'react';
import { Link } from 'react-router-dom';
import { WizardProvider } from './WizardContext';
import WizardContainer from './WizardContainer';
import Access2JavaLogo from './Access2JavaLogo';
import { Bell, ChevronDown, LogOut } from 'lucide-react';
import LlmUsagePopup from './LlmUsagePopup';

/**
 * Main wizard application component with modern 3D enterprise navigation header.
 */
export default function WizardApp() {
    return (
        <WizardProvider>
            <div className="app-container">
                {/* ── Top Navigation Bar ── */}
                <header className="app-header" style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    borderBottom: '1px solid #e2e8f0',
                    background: 'linear-gradient(180deg, #ffffff 0%, #f8fafc 100%)',
                    minHeight: '64px',
                    padding: '0.5rem 2rem',
                    boxShadow: '0 4px 12px rgba(15, 23, 42, 0.03)',
                    position: 'relative',
                    zIndex: 100
                }}>
                    {/* Left: Logo */}
                    <div className="app-logo" style={{ display: 'flex', alignItems: 'center' }}>
                        <Access2JavaLogo size="sm" header />
                    </div>

                    {/* Right: LLM Usage, Notifications, Profile & Sign Out */}
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
                        <LlmUsagePopup inline />

                        {/* Notification Bell */}
                        <button
                            type="button"
                            title="Notifications"
                            style={{
                                position: 'relative',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                width: '36px',
                                height: '36px',
                                borderRadius: '50%',
                                background: '#ffffff',
                                border: '1px solid #cbd5e1',
                                color: '#475569',
                                cursor: 'pointer',
                                transition: 'all 0.15s ease',
                                boxShadow: '0 2px 5px rgba(0,0,0,0.04)'
                            }}
                            onMouseEnter={e => { e.currentTarget.style.borderColor = '#818cf8'; e.currentTarget.style.color = '#4f46e5'; }}
                            onMouseLeave={e => { e.currentTarget.style.borderColor = '#cbd5e1'; e.currentTarget.style.color = '#475569'; }}
                        >
                            <Bell size={17} />
                            <span style={{
                                position: 'absolute',
                                top: '2px',
                                right: '2px',
                                width: '15px',
                                height: '15px',
                                borderRadius: '50%',
                                background: '#ef4444',
                                color: '#ffffff',
                                fontSize: '0.62rem',
                                fontWeight: 800,
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                border: '2px solid #ffffff'
                            }}>
                                1
                            </span>
                        </button>

                        {/* Profile Pill */}
                        <div style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: '0.55rem',
                            padding: '0.35rem 0.75rem 0.35rem 0.4rem',
                            borderRadius: '999px',
                            background: '#ffffff',
                            border: '1px solid #cbd5e1',
                            boxShadow: '0 2px 6px rgba(0,0,0,0.04)'
                        }}>
                            <div style={{
                                width: '28px',
                                height: '28px',
                                borderRadius: '50%',
                                background: 'linear-gradient(135deg, #8b5cf6 0%, #6366f1 100%)',
                                color: '#ffffff',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                fontSize: '0.75rem',
                                fontWeight: 800
                            }}>
                                A
                            </div>
                            <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#1e293b' }}>
                                Administrator
                            </span>
                            <ChevronDown size={14} color="#64748b" />
                        </div>

                        {/* Sign Out Button */}
                        <Link
                            to="/login"
                            onClick={() => {
                                try {
                                    localStorage.removeItem('token');
                                    localStorage.removeItem('user');
                                } catch {}
                            }}
                            title="Sign Out"
                            style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '0.4rem',
                                padding: '0.45rem 0.95rem',
                                borderRadius: '10px',
                                background: '#ffffff',
                                color: '#334155',
                                fontSize: '0.8rem',
                                fontWeight: 700,
                                textDecoration: 'none',
                                border: '1px solid #cbd5e1',
                                boxShadow: '0 2px 5px rgba(0,0,0,0.04)',
                                transition: 'all 0.15s ease'
                            }}
                            onMouseEnter={e => {
                                e.currentTarget.style.borderColor = '#fca5a5';
                                e.currentTarget.style.color = '#dc2626';
                                e.currentTarget.style.backgroundColor = '#fef2f2';
                            }}
                            onMouseLeave={e => {
                                e.currentTarget.style.borderColor = '#cbd5e1';
                                e.currentTarget.style.color = '#334155';
                                e.currentTarget.style.backgroundColor = '#ffffff';
                            }}
                        >
                            <LogOut size={15} />
                            <span>Sign Out</span>
                        </Link>
                    </div>
                </header>

                <main className="app-content">
                    <WizardContainer />
                </main>
            </div>
        </WizardProvider>
    );
}