import React from 'react';

/** Keeps a crashing dialog from blanking the whole wizard. */
export default class ErrorBoundary extends React.Component {
    constructor(props) {
        super(props);
        this.state = { error: null };
    }

    static getDerivedStateFromError(error) {
        return { error };
    }

    componentDidCatch(error, info) {
        console.error('Workbench panel crashed:', error, info?.componentStack);
    }

    render() {
        if (!this.state.error) return this.props.children;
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
