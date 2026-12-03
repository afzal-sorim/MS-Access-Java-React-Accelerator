import React from 'react';

/**
 * Read-only label/value pair for detail views.
 */
export default function InfoField({ label, value }) {
  return (
    <div className="info-field">
      <span className="info-label">
        {label}
      </span>
      <span className="info-value">
        {value ?? '—'}
      </span>
    </div>
  );
}
