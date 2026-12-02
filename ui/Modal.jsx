import React, { useEffect } from 'react';
import { createPortal } from 'react-dom';
import { X } from 'lucide-react';
import './workbench.css';

export default function Modal({ title, subtitle, onClose, children, actions, width = '92vw', className = '' }) {
    useEffect(() => {
        const onKey = (e) => e.key === 'Escape' && onClose?.();
        window.addEventListener('keydown', onKey);
        return () => window.removeEventListener('keydown', onKey);
    }, [onClose]);

    return createPortal(
        <div className="wb-backdrop" onClick={onClose}>
            <div className={`wb-modal ${className}`.trim()} style={{ width }} onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
                <header className="wb-header">
                    <div>
                        <h2>{title}</h2>
                        {subtitle && <p>{subtitle}</p>}
                    </div>
                    <div className="wb-header-actions">
                        {actions}
                        <button className="wb-icon-btn" onClick={onClose} aria-label="Close"><X size={18} /></button>
                    </div>
                </header>
                <div className="wb-body">{children}</div>
            </div>
        </div>,
        document.body
    );
}
