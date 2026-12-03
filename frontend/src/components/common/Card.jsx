import React from 'react';

/**
 * Card container with optional title and accent color.
 */
export default function Card({ title, accent, children, className = '' }) {
  return (
    <div
      className={`card ${className}`}
      style={accent ? { borderTopColor: accent } : undefined}
    >
      {title && <h2>{title}</h2>}
      {children}
    </div>
  );
}
