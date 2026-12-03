import React from 'react';

/**
 * Placeholder component for pages/tables with no data.
 */
export default function EmptyState({
  title = 'No records found',
  description = 'There is no data to display at this time.',
  actionLabel,
  onAction,
}) {
  return (
    <div
      style={{
        textAlign: 'center',
        padding: '3rem 1rem',
        color: 'var(--color-text-muted, #6b7280)',
      }}
    >
      <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem', color: 'var(--color-text, #1f2937)' }}>
        {title}
      </h3>
      <p style={{ fontSize: '0.875rem', marginBottom: '1.5rem' }}>{description}</p>
      {actionLabel && onAction && (
        <button
          onClick={onAction}
          style={{
            padding: '0.5rem 1rem',
            background: 'var(--color-primary, #3b82f6)',
            color: '#fff',
            border: 'none',
            borderRadius: 'var(--radius-md, 8px)',
            cursor: 'pointer',
            fontWeight: 600,
          }}
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}
