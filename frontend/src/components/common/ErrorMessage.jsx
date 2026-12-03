import React from 'react';

/**
 * Accessible error message display.
 */
export default function ErrorMessage({ message, onRetry }) {
  if (!message) return null;

  return (
    <div
      role="alert"
      style={{
        padding: '1rem 1.25rem',
        borderRadius: 'var(--radius-md, 8px)',
        background: '#fef2f2',
        border: '1px solid #fecaca',
        color: '#991b1b',
        fontSize: '0.875rem',
        display: 'flex',
        alignItems: 'center',
        gap: '0.75rem',
      }}
    >
      <span style={{ flex: 1 }}>{message}</span>
      {onRetry && (
        <button
          onClick={onRetry}
          style={{
            background: 'none',
            border: '1px solid #991b1b',
            borderRadius: '4px',
            color: '#991b1b',
            padding: '0.25rem 0.75rem',
            cursor: 'pointer',
            fontSize: '0.8125rem',
          }}
        >
          Retry
        </button>
      )}
    </div>
  );
}
