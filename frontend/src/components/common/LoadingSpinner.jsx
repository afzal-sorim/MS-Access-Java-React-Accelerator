import React from 'react';
import styles from './LoadingSpinner.module.css';

/**
 * Accessible loading spinner with optional message.
 */
export default function LoadingSpinner({ message = 'Loading…' }) {
  return (
    <div className={styles.container} role="status" aria-live="polite">
      <div className={styles.spinner} aria-hidden="true" />
      <p className={styles.message}>{message}</p>
    </div>
  );
}
