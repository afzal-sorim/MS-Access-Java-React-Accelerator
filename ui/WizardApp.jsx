import React from 'react';
import { Link } from 'react-router-dom';
import { WizardProvider } from './WizardContext';
import WizardContainer from './WizardContainer';
import Access2JavaLogo from './Access2JavaLogo';

/**
 * Main wizard application component.
 */
export default function WizardApp() {
    return (
        <WizardProvider>
            <div className="app-container">
                {/* ── Top Header with Access2Java Logo on Left & Sign Out on Right ── */}
                <header className="app-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #e2e8f0', background: '#ffffff', minHeight: '64px', padding: '0.65rem 2rem' }}>
                    {/* Left: Logo */}
                    <div className="app-logo">
                        <Access2JavaLogo size="sm" header />
                    </div>

                    {/* Right: User / Logout */}
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                        <span style={{ fontSize: '0.85rem', fontWeight: 600, color: '#334155' }}>
                            Administrator
                        </span>
                        <Link
                            to="/login"
                            onClick={() => {
                                try {
                                    localStorage.removeItem('token');
                                    localStorage.removeItem('user');
                                } catch {}
                            }}
                            style={{
                                padding: '0.4rem 0.9rem',
                                borderRadius: '6px',
                                background: '#f1f5f9',
                                color: '#1e293b',
                                fontSize: '0.8rem',
                                fontWeight: 600,
                                textDecoration: 'none',
                                border: '1px solid #cbd5e1',
                                transition: 'all 0.15s ease'
                            }}
                        >
                            Sign Out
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