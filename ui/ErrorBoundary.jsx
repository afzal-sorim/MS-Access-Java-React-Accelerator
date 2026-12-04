import React from 'react';

/** Keeps a crashing component or panel from blanking the whole wizard. */
export default class ErrorBoundary extends React.Component {
    constructor(props) {
        super(props);
        this.state = { error: null };
    }

    static getDerivedStateFromError(error) {
        return { error };
    }

    componentDidCatch(error, info) {
        console.error('Component crashed in ErrorBoundary:', error, info?.componentStack);
    }

    render() {
        if (!this.state.error) return this.props.children;

        if (this.props.inline || !this.props.onClose) {
            return (
                <div role="alert" style={{ padding: '2rem', background: '#fff1f2', border: '1px solid #fecaca', borderRadius: '14px', margin: '1rem 0' }}>
                    <h3 style={{ marginTop: 0, color: '#991b1b', fontSize: '1.1rem', fontWeight: 800 }}>Something went wrong displaying this page</h3>
                    <p style={{ fontSize: '0.85rem', color: '#7f1d1d', margin: '0.5rem 0 1rem' }}>
                        An unexpected error occurred. Click "Try Again" to retry rendering.
                    </p>
                    <pre style={{ whiteSpace: 'pre-wrap', fontSize: '0.82rem', color: '#334155', background: '#fff', padding: '0.75rem', borderRadius: '8px', border: '1px solid #e2e8f0', maxHeight: '200px', overflowY: 'auto' }}>
                        {String(this.state.error?.message || this.state.error)}
                    </pre>
                    <button
                        type="button"
                        onClick={() => this.setState({ error: null })}
                        style={{ marginTop: '1rem', padding: '0.55rem 1.25rem', background: '#3730a3', color: '#fff', border: 'none', borderRadius: '8px', fontWeight: 700, cursor: 'pointer' }}
                    >
                        Try Again
                    </button>
                </div>
            );
        }

        return (
            <div style={{
                position: 'fixed', inset: 0, background: 'rgba(15,23,42,.55)', zIndex: 3000,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
                <div style={{ background: '#fff', borderRadius: 10, padding: '1.25rem 1.5rem', maxWidth: 560 }}>
                    <h3 style={{ marginTop: 0, color: '#b91c1c' }}>This panel failed to load</h3>
                    <pre style={{ whiteSpace: 'pre-wrap', fontSize: '.8rem', color: '#334155' }}>
                        {String(this.state.error?.message || this.state.error)}
                    </pre>
                    <button className="wb-btn" onClick={() => { this.setState({ error: null }); this.props.onClose?.(); }}>
                        Close
                    </button>
                </div>
            </div>
        );
    }
}

