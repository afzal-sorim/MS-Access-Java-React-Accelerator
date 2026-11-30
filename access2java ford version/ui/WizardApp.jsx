import React from 'react';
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
                {/* ── Top Header with Access2Java Logo on Left ── */}
                <header className="app-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #e2e8f0', background: '#ffffff', minHeight: '64px', padding: '0.65rem 2rem' }}>
                    {/* Left: Logo */}
                    <div className="app-logo">
                        <Access2JavaLogo size="sm" header />
                    </div>
                </header>

                <main className="app-content">
                    <WizardContainer />
                </main>
            </div>
        </WizardProvider>
    );
}